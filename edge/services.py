"""Loopback request/reply workers for the SUMO review lab."""
from time import perf_counter, process_time
from .recovery import Journal, RecoveryWorker
import os
import argparse
import ipaddress
import psutil
import zmq


def dispatch(jobs, policy):
    if policy == 'FCFS':
        return jobs
    if policy != 'Priority':
        raise ValueError(policy)
    return sorted(jobs, key=lambda j: (j[0], j[1]))


def background():
    # Repeatable offered work, variable real runtime.
    return sum(i*i for i in range(30000))


class Worker:
    def __init__(self, zone):
        self.zone = zone
        self.proc = psutil.Process()
        self.proc.cpu_percent()
        self.stage = 'empty'
        self.state = None
        self.alerts = {}
        self.recovery = None

    def handle(self, m):
        op = m['op']
        if op == 'v3_restore_legacy':
            if self.recovery is None:
                return {'error': 'v3 recovery disabled'}
            saved = self.recovery.handle({'op': 'v3_status', 'session': m.get('session')})
            if saved.get('stage') != 'active' or saved.get('epoch') != m.get('epoch'):
                return {'error': 'stale owner'}
            legacy = saved['state'].get('legacy')
            if not isinstance(legacy, dict) or legacy.get('epoch') not in (m['epoch'], m['epoch'] - 1):
                return {'error': 'missing legacy checkpoint'}
            self.state = dict(legacy, epoch=m['epoch'])
            self.stage = 'active'
            return {'restored': True, 'seq': self.state['seq']}
        if op.startswith('v3_'):
            if self.recovery is None:
                return {'error': 'v3 recovery disabled; configure MEDIMEC_RECOVERY_DB'}
            return self.recovery.handle(m)
        # In opt-in V3 sessions, durable epoch/stage fences legacy writes too.
        # V2-only sessions have no journal entry and remain unchanged.
        if self.recovery is not None and op in ('update', 'ack') and isinstance(m.get('session'), str):
            saved = self.recovery.handle({'op': 'v3_status', 'session': m['session']})
            if saved.get('stage') != 'empty':
                if saved.get('stage') != 'active':
                    return {'error': 'inactive owner'}
                if m.get('epoch') != saved.get('epoch'):
                    return {'error': 'stale owner'}
                # Coordinator must submit v3_update before the matching legacy update.
                if op == 'update' and m.get('seq') != saved['state'].get('seq'):
                    return {'error': 'missing v3 update'}
        if op == 'health':
            return dict(ok=True, zone=self.zone, stage=self.stage, pid=os.getpid())
        if self.zone == 0:
            if op != 'alert':
                return {'error':'invalid operation'}
            a = m['alert']
            fresh = a['id'] not in self.alerts
            self.alerts.setdefault(a['id'], a)
            return dict(ack=a['id'], fresh=fresh, count=len(self.alerts), pid=os.getpid())
        if op == 'start' and self.zone == 1 and self.stage == 'empty':
            self.state = dict(session=m['session'], epoch=1, seq=-1, issued=[],
                              pending=None, retry=0, attempts=0, acked=False)
            self.stage = 'active'
            return {'started':True}
        if op == 'prepare' and self.stage == 'empty' and self.zone == 2 and m['state']['epoch']==1:
            self.state = dict(m['state'],epoch=2)
            self.stage = 'ready'
            return {'seq':self.state['seq']}
        s = self.state
        if not s or m.get('epoch') != s['epoch'] or m.get('session') != s['session']:
            return {'error':'stale owner'}
        if op == 'commit' and self.stage == 'ready':
            self.stage = 'active'
            return {'active':True}
        if self.stage != 'active':
            return {'error':'inactive owner'}
        if op == 'snapshot':
            return dict(s)
        if op == 'retire':
            self.stage = 'retired'
            return {'retired':True}
        if op == 'ack' and s['pending'] and m['id'] == s['pending']['id']:
            s.update(pending=None,acked=True)
            return {'acknowledged':True}
        if op != 'update' or m['seq'] <= s['seq']:
            return {'error':'duplicate or invalid'}
        s['seq'] = m['seq']
        started = perf_counter()
        jobs = [(2,500,'background')]*m['load'] + [(0,5,'telemetry')]
        for priority, deadline, name in dispatch(jobs,m['policy']):
            if name == 'background':
                background()
                continue
            wait = 1000*(perf_counter()-started)
            result = self.process(m)
            finish = 1000*(perf_counter()-started)
        result.update(queue_ms=round(wait,4), service_ms=round(finish-wait,4), late=finish>5,
                      cpu_pct=self.proc.cpu_percent(),rss_mb=round(self.proc.memory_info().rss/1048576,2),
                      pid=os.getpid(), depth=len(jobs), cpu_seconds=process_time())
        return result

    def process(self,m):
        s = self.state
        t = m['t']
        d = self.zone*300-m['x']
        eta = d/m['speed'] if d >= 0 and m['speed'] > 0.1 else None
        req = None
        if m['assist'] and eta is not None and eta <= 12 and self.zone not in s['issued']:
            req = dict(zone=self.zone,epoch=s['epoch'],session=s['session'],
                       id=s['session']+'-J'+str(self.zone),expires=t+16,created=t)
            s['issued'].append(self.zone)
        if not s['pending'] and not s['acked']:
            s['pending'] = dict(id=s['session']+'-A1',event=m['event'],created=t,
                                eta_at_capture_s=round((750-m['x'])/max(m['speed'],0.1),1))
        alert = None
        if s['pending'] and t>=s['retry']:
            alert = s['pending']
            s['attempts']+=1
            s['retry']=t+3
        return dict(request=req,alert=alert,attempts=s['attempts'],eta=eta)


def serve(zone, pipe=None, bind='127.0.0.1', port=0, shutdown_token=None):
    ip = ipaddress.ip_address(bind)
    if not (ip.is_private or ip.is_loopback):
        raise ValueError('Bind must be an explicit private or loopback IP; wildcard/public forbidden')
    sock=zmq.Context.instance().socket(zmq.REP)
    if port:
        sock.bind(f'tcp://{bind}:{port}')
    else:
        port=sock.bind_to_random_port(f'tcp://{bind}')
    if pipe is not None:
        pipe.send(port)
        pipe.close()
    worker=Worker(zone)
    recovery_db=os.environ.get('MEDIMEC_RECOVERY_DB')
    if recovery_db and zone in (1,2):
        worker.recovery=RecoveryWorker(zone,Journal(recovery_db.format(zone=zone)))
    try:
        while True:
            m=sock.recv_json()
            if m.get('op')=='stop':
                if shutdown_token is not None and m.get('token') != shutdown_token:
                    sock.send_json({'error':'shutdown unauthorized'})
                    continue
                sock.send_json({'ok':True})
                return
            sock.send_json(worker.handle(m))
    finally:
        if worker.recovery is not None:
            worker.recovery.journal.close()
        sock.close(0)



if __name__ == '__main__':
    parser=argparse.ArgumentParser(description='Private lab MEC worker; no real signal connections')
    parser.add_argument('--zone',type=int,choices=(0,1,2),required=True)
    parser.add_argument('--bind',required=True,help='Explicit local/private interface IP, never 0.0.0.0')
    parser.add_argument('--port',type=int,required=True)
    args=parser.parse_args()
    token=os.environ.get('MEDIMEC_SHUTDOWN_TOKEN')
    if not token:
        parser.error('Set MEDIMEC_SHUTDOWN_TOKEN for remote workers')
    serve(args.zone,bind=args.bind,port=args.port,shutdown_token=token)
