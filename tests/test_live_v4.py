"""Run with python -m unittest discover -s tests -p test_live_v4.py -v."""
import os
import tempfile
import unittest
from unittest.mock import patch
from edge.transport import Node
from edge.live_v4 import LiveRecovery

class LiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ, {'MEDIMEC_RECOVERY_DB':self.tmp.name+'/zone{zone}.db'}, clear=False)
        self.env.start()
        self.nodes={1:Node(1),2:Node(2)}
        self.nodes[1].ask('start',session='test')
        self.live=LiveRecovery(self.nodes,'test')

    def tearDown(self):
        for node in self.nodes.values():
            node.close()
        self.env.stop()
        self.tmp.cleanup()

    def step(self,seq,x=200.,speed=10.):
        self.live.update(seq,dict(synthetic_x=x,synthetic_speed=speed))
        self.nodes[self.live.owner].ask('update',session='test',epoch=self.live.epoch,seq=seq,
                 t=seq+.5,x=x,y=0.,speed=speed,event='synthetic',assist=True,load=0,policy='FCFS')
        self.live.checkpoint(seq)

    def test_real_node_zone_and_health(self):
        self.assertEqual(self.nodes[1].zone,1)
        self.assertEqual(self.nodes[1].health()['zone'],1)

    def test_prediction_transfer_and_old_owner_rejection(self):
        self.step(0)
        self.assertFalse(self.live.maybe_transfer(200,10))
        self.assertTrue(self.live.maybe_transfer(310,10))
        self.assertEqual(self.live.owner,2)
        with self.assertRaisesRegex(RuntimeError,'inactive owner'):
            self.nodes[1].ask('update',session='test',epoch=1,seq=1,t=1,x=320,y=0,speed=10,event='synthetic',assist=True,load=0,policy='FCFS')
        with self.assertRaisesRegex(RuntimeError,'inactive owner'):
            self.nodes[1].ask('v3_update',session='test',epoch=1,seq=1,payload={})
        with self.assertRaisesRegex(RuntimeError,'stale owner'):
            self.nodes[2].ask('v3_update',session='test',epoch=1,seq=1,payload={})
        self.step(1,x=315)
        with self.assertRaisesRegex(RuntimeError,'duplicate or out of order'):
            self.nodes[2].ask('v3_update',session='test',epoch=2,seq=1,payload={})
        with self.assertRaisesRegex(RuntimeError,'sequence gap'):
            self.nodes[2].ask('v3_update',session='test',epoch=2,seq=3,payload={})

    def test_restart_before_handover(self):
        self.step(0)
        self.live.restart()
        self.assertEqual(self.live.restarts,1)
        self.step(1)
        self.assertTrue(self.live.maybe_transfer(310,10))
        self.step(2,x=320)

    def test_restart_after_handover(self):
        self.step(0)
        self.live.maybe_transfer(310,10)
        self.live.restart()
        self.step(1,x=320)
        self.assertEqual(self.nodes[1].ask('v3_status',session='test')['stage'],'retired')

    def test_checkpoint_rejects_mismatch(self):
        self.step(0)
        with self.assertRaisesRegex(RuntimeError,'checkpoint sequence mismatch'):
            self.nodes[1].ask('v3_checkpoint',session='test',epoch=1,seq=3,legacy={})

    def test_bounded_failure_no_promotion(self):
        self.step(0)
        old=self.nodes[1]
        original=old.ask
        def fail(op,**kw):
            if op=='v3_retire': raise TimeoutError('injected lost retirement ack')
            return original(op,**kw)
        with patch.object(old,'ask',side_effect=fail):
            with self.assertRaises(TimeoutError): self.live.maybe_transfer(310,10)
        self.assertEqual(self.live.owner,1)
        self.assertEqual(self.nodes[2].ask('v3_status',session='test')['stage'],'ready')

if __name__=='__main__':unittest.main()

class TimingRegression(unittest.TestCase):
    def test_live_restart_timing(self):
        from lab import run_case
        from r1 import verify
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{
            'MEDIMEC_RECOVERY_DB':tmp+'/zone{zone}.db','MEDIMEC_LED_ENABLED':'0',
            **{f'MEDIMEC_ZONE{i}_ENDPOINT':'' for i in range(3)}}):
            s,rows,frames,events,_=run_case('Hospital outage',42,v3_live=True,v3_failure_tick=40)
            verify(dict(summary=s,events=events),True)
            self.assertEqual([e['t'] for e in events],sorted(e['t'] for e in events))
            self.assertEqual(next(e['t'] for e in events if e['kind']=='Worker restarted and restored'),20.5)
            self.assertEqual(next(e['t'] for e in events if e['kind']=='Old owner fenced'),next(r['t'] for r in rows if r['owner']==2))
