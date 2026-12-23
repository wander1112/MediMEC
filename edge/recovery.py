"""Opt-in laboratory handover protocol. No physical actuation or medical decisions.

Single coordinator, durable local SQLite state, fail-closed on ambiguous fencing.
This is NOT a consensus algorithm or a distributed HA system.
"""
import copy
import json
import math
import sqlite3
from pathlib import Path


def predict_crossing(x, speed, boundary=400.0, horizon=12.0):
    """Deterministic constant-speed forecast in synthetic metres/seconds."""
    values = (x, speed, boundary, horizon)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        raise ValueError('finite numeric inputs required')
    if speed <= 0 or horizon < 0:
        return None
    eta = max(0.0, (boundary - x) / speed)
    return eta if eta <= horizon else None


class Journal:
    """Per-worker SQLite journal; use a stable, unique file on each host."""
    def __init__(self, path):
        self.path = str(Path(path))
        self.db = sqlite3.connect(self.path, timeout=5)
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS sessions (session TEXT PRIMARY KEY, epoch INTEGER NOT NULL, stage TEXT NOT NULL, state TEXT NOT NULL)')
        self.db.commit()

    def read(self, session):
        row = self.db.execute('SELECT epoch,stage,state FROM sessions WHERE session=?', (session,)).fetchone()
        return None if row is None else dict(epoch=row[0], stage=row[1], state=json.loads(row[2]))

    def write(self, session, epoch, stage, state):
        self.db.execute('INSERT OR REPLACE INTO sessions VALUES (?,?,?,?)',
                        (session, epoch, stage, json.dumps(state, sort_keys=True)))
        self.db.commit()

    def close(self):
        self.db.close()


class RecoveryWorker:
    """Idempotent versioned messages; persistent fencing and sequence checkpoint."""
    def __init__(self, zone, journal):
        if zone not in (1, 2):
            raise ValueError('zone must be 1 or 2')
        self.zone, self.journal = zone, journal

    def handle(self, m):
        op, session = m.get('op'), m.get('session')
        if not isinstance(session, str) or not session:
            return {'error': 'invalid session'}
        saved = self.journal.read(session)
        if op == 'v3_status':
            return saved or {'stage': 'empty'}
        epoch = m.get('epoch')
        if type(epoch) is not int or epoch < 1:
            return {'error': 'invalid epoch'}
        if op == 'v3_start':
            if saved:
                return {'started': saved['epoch'] == epoch and saved['stage'] == 'active', 'stage': saved['stage']}
            self.journal.write(session, epoch, 'active', {'seq': -1, 'payload': None})
            return {'started': True}
        if op == 'v3_prepare':
            if not isinstance(m.get('state'), dict) or type(m['state'].get('seq')) is not int:
                return {'error': 'invalid checkpoint'}
            if saved:
                if saved['epoch'] == epoch and saved['stage'] in ('ready', 'active') and saved['state'] == m['state']:
                    return {'prepared': True, 'seq': saved['state']['seq']}
                return {'error': 'conflicting preparation'}
            self.journal.write(session, epoch, 'ready', m['state'])
            return {'prepared': True, 'seq': m['state']['seq']}
        if not saved or saved['epoch'] != epoch:
            return {'error': 'stale owner'}
        stage, state = saved['stage'], saved['state']
        if op == 'v3_checkpoint':
            if stage != 'active':
                return {'error': 'inactive owner'}
            legacy = m.get('legacy')
            if type(m.get('seq')) is not int or m['seq'] != state['seq']:
                return {'error': 'checkpoint sequence mismatch'}
            if not isinstance(legacy, dict) or legacy.get('seq') != state['seq'] or legacy.get('epoch') != epoch:
                return {'error': 'invalid legacy checkpoint'}
            state = dict(state, legacy=copy.deepcopy(legacy))
            self.journal.write(session, epoch, 'active', state)
            return {'checkpointed': True, 'seq': state['seq']}
        if op == 'v3_snapshot':
            if stage != 'active':
                return {'error': 'inactive owner'}
            return {'state': copy.deepcopy(state), 'epoch': epoch}
        if op == 'v3_retire':
            if stage not in ('active', 'retired'):
                return {'error': 'inactive owner'}
            self.journal.write(session, epoch, 'retired', state)
            return {'retired': True}
        if op == 'v3_commit':
            if stage not in ('ready', 'active'):
                return {'error': 'inactive owner'}
            self.journal.write(session, epoch, 'active', state)
            return {'active': True}
        if stage != 'active':
            return {'error': 'inactive owner'}
        if op == 'v3_update':
            seq = m.get('seq')
            if type(seq) is not int or seq < 0:
                return {'error': 'invalid sequence'}
            if seq <= state['seq']:
                return {'error': 'duplicate or out of order', 'last_seq': state['seq']}
            if seq != state['seq'] + 1:
                return {'error': 'sequence gap', 'expected': state['seq'] + 1}
            # Payload is synthetic opaque state; no clinical inference.
            payload = m.get('payload')
            if not isinstance(payload, dict):
                return {'error': 'invalid payload'}
            state = {'seq': seq, 'payload': payload}
            self.journal.write(session, epoch, 'active', state)
            return {'accepted': True, 'seq': seq}
        return {'error': 'unknown operation'}


def transfer(source, target, session, old_epoch, *, max_attempts=3):
    """Bounded, synchronous transfer. Never activate target without retirement ACK.

    source/target expose ask(op, **fields). Retry only idempotent operations.
    A missing retirement ACK is an ambiguous state: fail closed.
    """
    if not 1 <= max_attempts <= 20:
        raise ValueError('max_attempts must be 1..20')
    def request(node, op, **fields):
        last = None
        for _ in range(max_attempts):
            try:
                response = node.ask(op, session=session, **fields)
                if response.get('error'):
                    raise RuntimeError(response['error'])
                return response
            except (TimeoutError, OSError) as exc:
                last = exc
        raise TimeoutError(f'{op} failed after {max_attempts} attempts') from last

    snap = request(source, 'v3_snapshot', epoch=old_epoch)['state']
    prepared = request(target, 'v3_prepare', epoch=old_epoch + 1, state=snap)
    if prepared.get('seq') != snap['seq']:
        raise RuntimeError('checkpoint mismatch; target not activated')
    # Critical ordering: retirement must be durably acknowledged first.
    if request(source, 'v3_retire', epoch=old_epoch).get('retired') is not True:
        raise RuntimeError('retirement not confirmed; target not activated')
    if request(target, 'v3_commit', epoch=old_epoch + 1).get('active') is not True:
        raise RuntimeError('target commit not confirmed; operator reconciliation required')
    return dict(session=session, epoch=old_epoch + 1, seq=snap['seq'], owner=target.zone)
