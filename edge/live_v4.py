"""Opt-in V3 authority for the synthetic SUMO session; single coordinator only.

Not distributed consensus: a partitioned former coordinator must never continue.
"""
from pathlib import Path
from .recovery import predict_crossing, transfer
from .transport import Node

class LiveRecovery:
    def __init__(self, nodes, session, *, boundary=400., horizon=12., fail_tick=None, fail_phase='before_transfer'):
        self.nodes, self.session = nodes, session
        self.boundary, self.horizon = boundary, horizon
        self.fail_tick, self.fail_phase = fail_tick, fail_phase
        self.owner, self.epoch, self.seq = 1, 1, -1
        self.restarts = 0
        self.events = []
        self.nodes[1].ask('v3_start', session=session, epoch=1)

    def log(self, kind, **kwargs):
        self.events.append(dict(kind=kind, **kwargs))

    def update(self, seq, payload):
        # V3 is the authoritative gate. The legacy worker may only be updated after it accepts.
        answer = self.nodes[self.owner].ask('v3_update', session=self.session,
                    epoch=self.epoch, seq=seq, payload=payload)
        if answer.get('accepted') is not True:
            raise RuntimeError('V3 update not accepted')
        self.seq = seq

    def checkpoint(self, seq):
        # Durable V3 checkpoint contains the *entire* synthetic legacy state.
        state = self.nodes[self.owner].ask('snapshot', session=self.session, epoch=self.epoch)
        answer = self.nodes[self.owner].ask('v3_checkpoint', session=self.session,
                     epoch=self.epoch, seq=seq, legacy=state)
        if not answer.get('checkpointed'):
            raise RuntimeError('V3 checkpoint failed')

    def maybe_transfer(self, x, speed):
        if self.owner != 1:
            return False
        eta = predict_crossing(x, speed, self.boundary, self.horizon)
        if eta is None:
            return False
        # V3 snapshot/prepare/retire/commit is ordered and durable; target legacy
        # state is installed only after V3 fencing has been acknowledged.
        response = transfer(self.nodes[1], self.nodes[2], self.session, 1)
        if response['seq'] != self.seq:
            raise RuntimeError('V3 sequence mismatch')
        self.nodes[2].ask('v3_restore_legacy', session=self.session, epoch=2)
        self.owner, self.epoch = 2, 2
        self.log('Predictive ownership committed', eta_s=eta, epoch=2, seq=self.seq)
        try:
            self.nodes[1].ask('v3_update', session=self.session, epoch=1,
                              seq=self.seq+1, payload={'synthetic': True})
        except RuntimeError as exc:
            if 'inactive owner' not in str(exc):
                raise
            stale_error = 'inactive owner'
        else:
            raise RuntimeError('old owner not fenced')
        self.log('Old owner fenced', error=stale_error)
        return True

    def restart(self):
        node = self.nodes[self.owner]
        if node.process is None:
            raise RuntimeError('Injected restart requires locally managed Node; remote restart is manual')
        node.process.terminate()
        node.process.join(timeout=3)
        node.close()
        self.nodes[self.owner] = Node(self.owner)
        status = self.nodes[self.owner].ask('v3_status', session=self.session)
        if status.get('epoch') != self.epoch or status.get('stage') != 'active':
            raise RuntimeError('restart did not restore active ownership')
        self.nodes[self.owner].ask('v3_restore_legacy', session=self.session, epoch=self.epoch)
        self.restarts += 1
        self.log('Worker restarted and restored', epoch=self.epoch, seq=status['state']['seq'])
