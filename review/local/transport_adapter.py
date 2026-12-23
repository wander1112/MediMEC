import multiprocessing as mp, os
from .services import Worker,RecoveryWorker,Journal
def run(z,r,w):
 a=Worker(z)
 if z and os.getenv('MEDIMEC_RECOVERY_DB'):
  a.recovery=RecoveryWorker(z,Journal(os.environ['MEDIMEC_RECOVERY_DB'].format(zone=z)))
 while True:
  m=r.recv()
  if m['op']=='stop':return
  w.send(a.handle(m))
class Node:
 def __init__(self,zone):
  self.zone=zone
  r,self.w=mp.Pipe(False)
  self.r,w=mp.Pipe(False)
  self.process=mp.Process(target=run,args=(zone,r,w),daemon=True)
  self.process.start()
 def ask(self,op,**kw):
  self.w.send(dict(op=op,**kw))
  if not self.r.poll(5):raise TimeoutError()
  v=self.r.recv()
  if 'error' in v and op!='probe': raise RuntimeError(v)
  return v
 def health(self):return self.ask('health')
 def close(self):
  if self.process.is_alive():self.w.send(dict(op='stop'))
  self.process.join(2)
  self.r.close();self.w.close()
