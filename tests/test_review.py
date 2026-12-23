import csv
import json
import unittest
import hashlib
from edge.services import Worker, dispatch
from lab import ROOT, SID, validate, run_case


class Policies(unittest.TestCase):
    def test_deadlines_and_fcfs(self):
        tasks=[(2,3,'a'),(0,9,'b'),(0,5,'c')]
        self.assertEqual(dispatch(tasks,'FCFS'),tasks)
        self.assertEqual([x[-1] for x in dispatch(tasks,'Priority')],['c','b','a'])

    def test_ownership_and_expiry(self):
        cmd=dict(session=SID,zone=1,epoch=1,id='A',created=0,expires=16)
        self.assertEqual(validate(cmd,1,1,set()),'valid')
        self.assertEqual(validate(cmd,2,1,set()),'stale owner')
        self.assertEqual(validate(cmd,1,12,set()),'expiry')
        self.assertEqual(validate(cmd,1,1,{'A'}),'duplicate')
        self.assertEqual(validate(dict(cmd,expires=50),1,1,set()),'expiry')

    def test_hospital(self):
        h=Worker(0)
        m=dict(op='alert',alert=dict(id='x'))
        self.assertTrue(h.handle(m)['fresh'])
        self.assertFalse(h.handle(m)['fresh'])
        self.assertEqual(len(h.alerts),1)

    def test_state_transfer(self):
        a,b=Worker(1),Worker(2)
        a.handle(dict(op='start',session=SID))
        m=dict(op='update',session=SID,epoch=1,seq=0,t=0,x=0,speed=10,assist=True,
               load=0,policy='FCFS',event='synthetic')
        reply=a.handle(m)
        self.assertEqual(reply['eta'],30)
        self.assertIn('error',a.handle(m))
        state=a.handle(dict(m,op='snapshot'))
        b.handle(dict(op='prepare',state=state))
        new=dict(m,epoch=2,seq=1,t=4)
        self.assertEqual(b.handle(new)['error'],'inactive owner')
        a.handle(dict(m,op='retire'))
        b.handle(dict(new,op='commit'))
        self.assertEqual(a.handle(dict(m,seq=1))['error'],'inactive owner')
        self.assertEqual(b.handle(m)['error'],'stale owner')
        self.assertEqual(b.handle(new)['alert'],reply['alert'])


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=sorted((ROOT/'results').glob('*/summary.csv'))[-1].parent
        cls.man=json.loads((cls.folder/'manifest.json').read_text())
        cls.runs={path.parent.name:json.loads(path.read_text()) for path in cls.folder.glob('*/trace.json')}

    def test_provenance(self):
        for name,digest in self.man['hashes'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(len(self.runs),len(self.man['seeds'])*5)
        replay=json.loads((ROOT/'web/data.js').read_text().split('=',1)[1].rstrip(';'))
        for key,data in replay.items():
            self.assertEqual(data,self.runs[str(self.man['seeds'][0])+'_'+key.replace(' ','_')])

    def test_signals_and_frames(self):
        cycle=['Gr','yr','rr','rG','ry','rr']
        for data in self.runs.values():
            f=data['frames']
            self.assertTrue(f[-1]['done'])
            self.assertTrue(all(b['t']-a['t']==.5 for a,b in zip(f,f[1:])))
            self.assertTrue(all('AMB001' in row['cars'] for row in f[:-1]))
            self.assertGreater(max(len(r['cars']) for r in f),3)
            for index in (0,1):
                states=[r['lights'][index] for r in f]
                for a,b in zip(states,states[1:]):
                    if a!=b:
                        self.assertIn((a,b),list(zip(cycle,cycle[1:]+cycle[:1])))
                from itertools import groupby
                groups=[(k,len(list(g))*.5) for k,g in groupby(states)]
                for state,duration in groups[1:-1]:
                    if 'y' in state:self.assertEqual(duration,3)
                    if state=='rr':self.assertEqual(duration,1)
                    if 'G' in state:self.assertGreaterEqual(duration,8)

    def test_paired_outcomes(self):
        for seed in self.man['seeds']:
            runs=[self.runs[str(seed)+'_'+n] for n in ('Baseline','FCFS_load','Assisted')]
            self.assertEqual([r['summary']['accepted'] for r in runs],[0,2,2])
            self.assertEqual([x['depth'] for x in runs[1]['frames'][:-1]],
                             [x['depth'] for x in runs[2]['frames'][:-1]])
            for r in runs:
                self.assertEqual(len(set(x['pid'] for x in r['frames'][:-1])),2)
                self.assertIn('Stale owner rejected',[e['kind'] for e in r['events']])

    def test_cloud(self):
        for seed in self.man['seeds']:
            name=str(seed)+'_Cloud_outage'
            with (self.folder/name/'analytics.csv').open() as src:
                records=list(csv.DictReader(src))
            self.assertTrue(all(float(r['received'])-float(r['sent'])>=3 for r in records))
            self.assertFalse(any(15<=float(r['received'])<55 for r in records))
            self.assertTrue(any(float(r['sent'])<55<=float(r['received']) for r in records))
            self.assertEqual(self.runs[name]['summary']['accepted'],2)

    def test_hospital_fault(self):
        for seed in self.man['seeds']:
            data=self.runs[str(seed)+'_Hospital_outage']
            events={e['kind']:e for e in data['events']}
            self.assertTrue(events['Snapshot prepared']['pending'])
            self.assertGreater(events['Hospital ACK']['t'],events['ACK dropped for test']['t'])
            self.assertIn('Hospital deduplicated',events)
            self.assertEqual(data['summary']['unique_alerts'],1)

    def test_live_sumo(self):
        summary,rows,frames,events,cloud=run_case('Hospital outage',42)
        self.assertEqual(summary['accepted'],2)
        self.assertEqual(summary['unique_alerts'],1)
        self.assertGreater(summary['ack_s'],45)
        self.assertEqual(len({r['pid'] for r in rows}),2)

