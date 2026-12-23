// Browser smoke test, loaded only on the explicit #check URL.
function check(b){if(!b)throw Error('Replay check failed')}
for(const name of Object.keys(runs)){
 el('case').value=name;el('case').dispatchEvent(new Event('change'));
 for(const t of [2,21,39,42,48.5,65,run.summary.trip_s]){
  el('seek').value=t;el('seek').dispatchEvent(new Event('input'));
  check(!playing && time===t);
  check(el('owner').textContent.includes('MEC '+(run.frames.filter(r=>r.t<=t&&!r.done).pop().owner)));
  if(t===42 && name==='Hospital outage')check(el('ack').textContent.includes('Offline'));
  if(t===48.5 && name==='Hospital outage')check(el('count').textContent==='1');
  if(t===21 && name==='Cloud outage')check(el('cloud').textContent.includes('Offline'));
 }
 el('restart').click();check(playing);
 el('play').click();check(!playing);
}
el('view').click();check(wide);
loadRun('Hospital outage');setPlaying(false);time=42;render();
document.querySelector('h1').textContent='Replay checks passed';


