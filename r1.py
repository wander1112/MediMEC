"""Build the two optional playback entries from recorded V4 data."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent

def build(folder):
    runs={}
    for key,label in [('predictive','Predictive'),('restart','Restart')]:
        p,=list((folder/key).glob('*/trace.json'))
        d=json.loads(p.read_text())
        # Earlier V4 appended diagnostic messages at arrival. Keep originals on disk.
        d['events']=[e for e in d['events'] if e['kind'] not in
                     ('Worker restarted and restored','Predictive ownership committed','Old owner fenced')]
        runs[label]=d
    (root/'web/r1.js').write_text('Object.assign(runs,'+json.dumps(runs)+');',encoding='utf8')

def verify(d,restart):
    s=d['summary']
    expected={'V3 predictive transfer':'Predictive ownership committed',
              'Old owner fenced':'Predictive ownership committed'}
    if restart:expected['V3 worker restarted']='Worker restarted and restored'
    for a,b in expected.items():
        x,y=([e['t'] for e in d['events'] if e['kind']==k] for k in (a,b))
        if len(x)!=1 or x!=y or x[0]>=s['trip_s']:raise ValueError((a,b,x,y))
    if not (s['transfer_ms']>0 and s['v3_restarts']==int(restart) and s['unique_alerts']==1):
        raise ValueError(s)
    print('Transfer wall ms',s['transfer_ms'])

if __name__=='__main__':
    import os,sys,subprocess,datetime
    env={**os.environ,'MEDIMEC_LED_ENABLED':'0'}
    for i in range(3):env.pop(f'MEDIMEC_ZONE{i}_ENDPOINT',None)
    folder=root/'v4_results'/datetime.datetime.now().strftime('R1_%Y%m%d_%H%M%S_%f')
    folder.mkdir(parents=True)
    for key,case,args in [('predictive','Assisted',[]),('restart','Hospital outage',['--restart-tick','40'])]:
        env['MEDIMEC_RECOVERY_DB']=str(folder/(key+'{zone}.db'))
        subprocess.run([sys.executable,'-B','v4_experiments.py','--cases',case,'--output',str(folder/key),*args],cwd=root,env=env,check=True)
        p,=list((folder/key).glob('*/trace.json'))
        verify(json.loads(p.read_text()),key=='restart')
    build(folder)
    print('Verified both runs',folder)
