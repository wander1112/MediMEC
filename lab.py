"""MediMEC review suite. No routes to physical traffic equipment."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import time
import statistics
import platform
import hashlib
import psutil
import zmq
from edge.transport import Node
from led.publisher import publish as publish_led

ROOT=Path(__file__).resolve().parent
HOME=Path(os.environ.get('SUMO_HOME') or r'C:\Program Files\SUMO')
os.environ['SUMO_HOME']=str(HOME)
sys.path.insert(0,str(HOME/'tools'))
import traci

SCENARIOS={
    'Baseline':('FCFS',False,'normal'),
    'Assisted':('Priority',True,'normal'),
    'FCFS load':('FCFS',True,'normal'),
    'Cloud outage':('Priority',True,'cloud'),
    'Hospital outage':('Priority',True,'hospital'),
}
SID='EMG001'
AMB='AMB001'


def validate(req, owner, now, seen):
    if req['epoch']!=owner or req['zone']!=owner or req['session']!=SID:
        return 'stale owner'
    if req['id'] in seen:
        return 'duplicate'
    if req['created']>now or req['expires']<=now+4 or req['expires']>req['created']+16:
        return 'expiry'
    return 'valid'


def control(req,owner,now,seen):
    reason=validate(req,owner,now,seen)
    if reason!='valid':
        return reason
    key='J'+str(owner)
    tls=traci.trafficlight
    phase=tls.getPhase(key)
    remaining=tls.getNextSwitch(key)-now
    if phase==0:
        change=max(0.5,8-tls.getSpentDuration(key))
        if change+4>=req['expires']-now:
            return 'too late'
        if change<remaining:
            tls.setPhaseDuration(key,change)
    elif phase==3:
        if remaining<req['expires']-now:
            tls.setPhaseDuration(key,req['expires']-now)
    elif phase in (4,5):
        return 'transition'
    seen.add(req['id'])
    return 'accepted'


def start(seed):
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0))
        port=probe.getsockname()[1]
    command=[str(HOME/'bin/sumo.exe'),'-c',str(ROOT/'mobility/sumo/lab.sumocfg'),
             '--seed',str(seed),'--remote-port',str(port)]
    proc=subprocess.Popen(command)
    try:
        time.sleep(.35)
        traci.init(port,numRetries=4,host='127.0.0.1',proc=proc)
    except Exception:
        proc.terminate()
        proc.wait()
        raise


def run_case(name,seed, *, v3_live=False, v3_failure_tick=None):
    policy,assist,fault=SCENARIOS[name]
    nodes={}
    recovery=None
    rows,frames,events=[],[],[]
    seen=set()
    owner=1
    waiting=0
    transfer=None
    acked=False
    count=0
    cloud_queue=[]
    cloud_log=[]
    now=0
    def event(kind,**detail):
        events.append(dict(t=now,kind=kind,**detail))
    start(seed)
    try:
        for zone in (0,1,2):
            nodes[zone]=Node(zone)
        nodes[1].ask('start',session=SID)
        if v3_live:
            if not os.environ.get('MEDIMEC_RECOVERY_DB'):
                raise RuntimeError('Set MEDIMEC_RECOVERY_DB to a fresh per-zone path with {zone} placeholder')
            if '{zone}' not in os.environ['MEDIMEC_RECOVERY_DB']:
                raise RuntimeError('MEDIMEC_RECOVERY_DB must contain {zone} for isolated worker journals')
            from edge.live_v4 import LiveRecovery
            recovery=LiveRecovery(nodes, SID)
        event('Session opened',owner=1)
        for tick in range(480):
            traci.simulationStep()
            now=traci.simulation.getTime()
            if traci.simulation.getCollidingVehiclesNumber() or traci.simulation.getStartingTeleportNumber():
                raise RuntimeError('Collision or teleport')
            cars={i:[round(v,3) for v in (*traci.vehicle.getPosition(i),traci.vehicle.getAngle(i),
                                          traci.vehicle.getSpeed(i))] for i in traci.vehicle.getIDList()}
            lights=[traci.trafficlight.getRedYellowGreenState(k) for k in ('J1','J2')]
            publish_led(lights)
            if any(s not in ['Gr','yr','rr','rG','ry'] for s in lights):
                raise RuntimeError('Unrecognized phases')
            if AMB in traci.simulation.getArrivedIDList():
                event('Ambulance arrived')
                frames.append(dict(t=now,cars=cars,lights=lights,done=True))
                break
            if AMB not in cars:
                continue
            x,y,angle,speed=cars[AMB]
            waiting+=.5 if speed<.1 else 0
            if recovery is not None and v3_failure_tick is not None and tick == v3_failure_tick:
                recovery.restart()
                event('V3 worker restarted', owner=recovery.owner, epoch=recovery.epoch)
            if recovery is not None:
                transfer_start=time.perf_counter()
            if recovery is not None and recovery.maybe_transfer(x, speed):
                transfer=round(1000*(time.perf_counter()-transfer_start),4)
                owner=recovery.owner
                event('V3 predictive transfer', exchange_ms=transfer, epoch=recovery.epoch, seq=recovery.seq)
            if recovery is not None:
                for detail in recovery.events:
                    detail.setdefault('t',now)
            if recovery is None and owner==1 and x>=400:
                begin=time.perf_counter()
                snapshot=nodes[1].ask('snapshot',epoch=1,session=SID)
                event('Snapshot prepared',last_seq=snapshot['seq'],pending=bool(snapshot['pending']))
                ready=nodes[2].ask('prepare',state=snapshot)
                if ready['seq']!=len(rows)-1:
                    raise RuntimeError('State mismatch')
                event('MEC 2 ready')
                nodes[1].ask('retire',session=SID,epoch=1)
                nodes[2].ask('commit',session=SID,epoch=2)
                owner=2
                transfer=round(1000*(time.perf_counter()-begin),4)
                event('Ownership committed',epoch=2,exchange_ms=transfer)
                old=nodes[1].ask('probe',session=SID,epoch=1)
                stale=control(dict(epoch=1,zone=1,session=SID,id='old',created=now,expires=now+16),owner,now,seen)
                if old.get('error')!='inactive owner' or stale!='stale owner':
                    raise RuntimeError('Fencing failed')
                event('Stale owner rejected',worker=old['error'],controller=stale)
            load=6 if tick%10==0 else 0
            msg=dict(session=SID,epoch=owner,seq=len(rows),t=now,x=x,y=y,speed=speed,
                     event='Synthetic ECG flag',assist=assist,load=load,policy=policy)
            if recovery is not None:
                recovery.update(msg['seq'], dict(synthetic_x=x, synthetic_speed=speed, synthetic_t=now))
            begin=time.perf_counter()
            result=nodes[owner].ask('update',**msg)
            elapsed=round((time.perf_counter()-begin)*1000,4)
            decision=''
            if result['request']:
                req=result['request']
                decision=control(req,owner,now,seen)
                event('J%d priority %s'%(owner,decision),request=req)
                if decision=='accepted':
                    if control(req,owner,now,seen)!='duplicate':
                        raise RuntimeError('Duplicate command accepted')
                    event('Duplicate rejected',id=req['id'])
            # Model only the independent asynchronous analytics link.
            outage=fault=='cloud' and 15<=now<55
            delay=3 if fault=='cloud' else 0
            if tick%4==0:
                cloud_queue.append((now,dict(x=x,owner=owner,seq=msg['seq'])))
            if not outage:
                while cloud_queue and cloud_queue[0][0]+delay<=now:
                    sent,payload=cloud_queue.pop(0)
                    cloud_log.append(dict(sent=sent,received=now,**payload))
            if fault=='cloud' and now in (15,55):
                event('Cloud disconnected' if outage else 'Cloud recovered')
            down=fault=='hospital' and now<45
            if fault=='hospital' and now==45:
                event('Hospital link restored')
            if result['alert']:
                alert=result['alert']
                if down:
                    event('Alert buffered',attempt=result['attempts'],id=alert['id'])
                else:
                    receipt=nodes[0].ask('alert',alert=alert)
                    count=receipt['count']
                    event('Hospital received' if receipt['fresh'] else 'Hospital deduplicated',
                          alert=alert,receiver=receipt['pid'])
                    if fault=='hospital' and receipt['fresh']:
                        event('ACK dropped for test')
                    else:
                        nodes[owner].ask('ack',session=SID,epoch=owner,id=receipt['ack'])
                        acked=True
                        event('Hospital ACK',id=receipt['ack'])
            if recovery is not None:
                recovery.checkpoint(msg['seq'])
            row=dict(t=now,x=x,y=y,speed=speed,seq=msg['seq'],owner=owner,pid=result['pid'],
                     j1=lights[0],j2=lights[1],decision=decision,eta=result['eta'],wait=waiting,
                     ecg=msg['event'],hospital_down=down,acked=acked,alerts=count,attempt=result['attempts'],
                     cloud_down=outage,cloud_pending=len(cloud_queue),policy=policy,depth=result['depth'],
                     queue_ms=result['queue_ms'],service_ms=result['service_ms'],late=result['late'],
                     cpu=result['cpu_pct'],ram=result['rss_mb'],rtt_ms=elapsed,
                     civilians=len(cars)-1)
            rows.append(row)
            frames.append(dict(t=now,cars=cars,lights=lights,**{k:v for k,v in row.items() if k!='t'}))
        else:
            raise RuntimeError('No arrival')
    finally:
        for node in nodes.values():
            node.close()
        traci.close()
    if recovery is not None:
        events.extend(recovery.events)
        events.sort(key=lambda item:item["t"])
    if not acked or count!=1 or owner!=2:
        raise RuntimeError('Incomplete session')
    busy=[r for r in rows if r['depth']>1]
    summary=dict(name=name,seed=seed,trip_s=now,stopped_s=waiting,accepted=len(seen),
        unique_alerts=count,ack_s=next(e['t'] for e in events if e['kind']=='Hospital ACK'),
        transfer_ms=transfer,burst_n=len(busy),burst_wait_ms=round(statistics.mean(r['queue_ms'] for r in busy),4),
        missed=sum(r['late'] for r in rows),updates=len(rows),max_cloud_queue=max(r['cloud_pending'] for r in rows),
        avg_rtt_ms=round(statistics.mean(r['rtt_ms'] for r in rows),4))
    if recovery is not None:
        summary.update(v3_predictive=True, v3_restarts=recovery.restarts,
                       v3_handover_events=sum(e['kind']=='Predictive ownership committed' for e in recovery.events))
    return summary,rows,frames,events,cloud_log


def csvwrite(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def suite(seeds):
    folder=ROOT/'results'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    folder.mkdir(parents=True)
    data={}
    totals=[]
    for seed in seeds:
        for name in SCENARIOS:
            print('Running',seed,name,flush=True)
            summary,rows,frames,events,analytics=run_case(name,seed)
            totals.append(summary)
            sub=folder/(str(seed)+'_'+name.replace(' ','_'))
            sub.mkdir()
            csvwrite(sub/'telemetry.csv',rows)
            csvwrite(sub/'analytics.csv',analytics)
            bundle=dict(summary=summary,events=events,frames=frames)
            (sub/'trace.json').write_text(json.dumps(bundle),encoding='utf8')
            if seed==seeds[0]:
                data[name]=bundle
    csvwrite(folder/'summary.csv',totals)
    versions=dict(python=sys.version,platform=platform.platform(),zmq=zmq.__version__,psutil=psutil.__version__,
        sumo=subprocess.check_output([str(HOME/'bin/sumo.exe'),'--version'],text=True).splitlines()[0],
        seeds=seeds,scenarios=SCENARIOS,step_s=.5,deadline_ms=5,cloud_delay_s=3,
        cloud_outage_s=[15,55],hospital_restore_s=45,burst_size=6,burst_period_s=5,
        hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [ROOT/'lab.py',*sorted((ROOT/'edge').glob('*.py')),*sorted((ROOT/'mobility/sumo').glob('*'))]})
    (folder/'manifest.json').write_text(json.dumps(versions,indent=2),encoding='utf8')
    from plots import chart
    chart(totals,folder)
    output=ROOT/'web/data.js'
    tmp=folder/'data.tmp'
    tmp.write_text('const runs='+json.dumps(data,separators=(',',':'))+';',encoding='utf8')
    tmp.replace(output)
    print('Saved',folder)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seeds',type=int,nargs='+',default=[42,43,44])
    args=parser.parse_args()
    suite(list(dict.fromkeys(args.seeds)))

