import os
import tempfile
import unittest
from unittest.mock import patch
from edge.recovery import Journal, RecoveryWorker, predict_crossing, transfer
from edge.services import Worker

class Endpoint:
    def __init__(self, worker, fail=None):
        self.worker, self.zone, self.fail = worker, worker.zone, fail or {}
    def ask(self, op, **kw):
        remaining = self.fail.get(op, 0)
        if remaining:
            self.fail[op] = remaining - 1
            raise TimeoutError('synthetic transport outage')
        return self.worker.handle(dict(op=op, **kw))

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.paths = [os.path.join(self.tmp.name, f'zone{z}.db') for z in (1,2)]
        self.j1, self.j2 = [Journal(p) for p in self.paths]
        self.a, self.b = RecoveryWorker(1,self.j1), RecoveryWorker(2,self.j2)
        self.x, self.y = Endpoint(self.a), Endpoint(self.b)
        self.assertTrue(self.x.ask('v3_start',session='lab',epoch=1)['started'])
    def tearDown(self):
        self.j1.close(); self.j2.close(); self.tmp.cleanup()
    def update(self, seq, worker=None, epoch=1):
        return (worker or self.x).ask('v3_update',session='lab',epoch=epoch,seq=seq,payload={'synthetic':seq})
    def test_prediction_boundaries(self):
        self.assertEqual(predict_crossing(300,10),10)
        self.assertEqual(predict_crossing(400,10),0)
        self.assertIsNone(predict_crossing(100,10))
        self.assertIsNone(predict_crossing(399,0))
        for bad in (float('nan'),float('inf')):
            with self.assertRaises(ValueError): predict_crossing(bad,10)
    def test_transfer_and_old_owner_fence(self):
        self.update(0)
        result=transfer(self.x,self.y,'lab',1)
        self.assertEqual(result['epoch'],2)
        self.assertEqual(self.update(1)['error'],'inactive owner')
        self.assertEqual(self.update(1,self.y,2)['seq'],1)
        self.assertEqual(self.update(2,self.y,1)['error'],'stale owner')
    def test_duplicate_out_of_order_and_gap(self):
        self.assertTrue(self.update(0)['accepted'])
        self.assertEqual(self.update(0)['error'],'duplicate or out of order')
        self.assertEqual(self.update(2)['error'],'sequence gap')
        self.assertEqual(self.update(1)['seq'],1)
        self.assertEqual(self.update(0)['error'],'duplicate or out of order')
    def test_idempotent_prepare_and_retire(self):
        self.update(0)
        snap=self.x.ask('v3_snapshot',session='lab',epoch=1)['state']
        for _ in range(2):
            self.assertTrue(self.y.ask('v3_prepare',session='lab',epoch=2,state=snap)['prepared'])
            self.assertTrue(self.x.ask('v3_retire',session='lab',epoch=1)['retired'])
        self.assertEqual(self.y.ask('v3_prepare',session='lab',epoch=2,state={'seq':99})['error'],'conflicting preparation')
    def test_restart_durable_checkpoint_and_fence(self):
        self.update(0)
        self.j1.close()
        self.j1=Journal(self.paths[0]);self.a=RecoveryWorker(1,self.j1);self.x=Endpoint(self.a)
        self.assertEqual(self.x.ask('v3_status',session='lab')['state']['seq'],0)
        transfer(self.x,self.y,'lab',1)
        self.j1.close();self.j1=Journal(self.paths[0]);self.a=RecoveryWorker(1,self.j1);self.x=Endpoint(self.a)
        self.assertEqual(self.update(1)['error'],'inactive owner')
        self.j2.close();self.j2=Journal(self.paths[1]);self.b=RecoveryWorker(2,self.j2);self.y=Endpoint(self.b)
        self.assertEqual(self.update(1,self.y,2)['seq'],1)
    def test_bounded_source_outage_no_promotion(self):
        self.x.fail={'v3_snapshot':5}
        with self.assertRaisesRegex(TimeoutError,'3 attempts'):transfer(self.x,self.y,'lab',1)
        self.assertEqual(self.y.ask('v3_status',session='lab')['stage'],'empty')
    def test_ambiguous_retirement_fails_closed(self):
        self.x.fail={'v3_retire':4}
        with self.assertRaises(TimeoutError):transfer(self.x,self.y,'lab',1)
        self.assertEqual(self.y.ask('v3_status',session='lab')['stage'],'ready')
        self.assertEqual(self.y.ask('v3_update',session='lab',epoch=2,seq=0,payload={})['error'],'inactive owner')
    def test_transient_failure_bounded_recovery(self):
        self.x.fail={'v3_snapshot':1,'v3_retire':1}
        self.y.fail={'v3_prepare':1,'v3_commit':1}
        self.assertEqual(transfer(self.x,self.y,'lab',1,max_attempts=2)['owner'],2)
    def test_restart_after_retire_before_commit(self):
        self.update(0)
        snap=self.x.ask('v3_snapshot',session='lab',epoch=1)['state']
        self.y.ask('v3_prepare',session='lab',epoch=2,state=snap)
        self.x.ask('v3_retire',session='lab',epoch=1)
        self.j2.close();self.j2=Journal(self.paths[1]);self.b=RecoveryWorker(2,self.j2);self.y=Endpoint(self.b)
        self.assertTrue(self.y.ask('v3_commit',session='lab',epoch=2)['active'])
        self.assertEqual(self.update(1,self.y,2)['seq'],1)
    def test_v2_default_unchanged(self):
        w=Worker(1)
        self.assertEqual(w.handle({'op':'v3_status','session':'lab'})['error'],'v3 recovery disabled; configure MEDIMEC_RECOVERY_DB')
        self.assertEqual(w.handle({'op':'start','session':'old'}),{'started':True})
    def test_invalid_sequence_epoch(self):
        self.assertEqual(self.update(-1)['error'],'invalid sequence')
        self.assertEqual(self.x.ask('v3_update',session='lab',epoch=True,seq=0,payload={})['error'],'invalid epoch')
        self.assertEqual(self.update(0)['seq'],0)

if __name__=='__main__':unittest.main()
