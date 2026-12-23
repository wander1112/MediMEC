'use strict';
const el=id=>document.getElementById(id);
const strip=el('strip').getContext('2d');
let selected,run,time,playing=true,wide=false,last=performance.now(),lastEvent='';
for(let name of Object.keys(runs))el('case').add(new Option(name,name));
function loadRun(name){
 lastEvent=-1;selected=name;run=runs[name];el('case').value=name;
 time=run.frames[0].t;el('seek').min=time;el('seek').max=run.summary.trip_s;
 el('caption').textContent='SUMO replay  /  Seed '+run.summary.seed+'  /  '+({
 'Predictive':'Predictive transfer','Restart':'Worker restart and hospital outage','Baseline':'Ordinary signals · FCFS','Assisted':'Signal priority · Deadline queue',
 'FCFS load':'Signal priority · Arrival-order queue','Cloud outage':'Analytics delayed 3 s · Offline 15–55 s',
 'Hospital outage':'Link offline until 45 s · First ACK dropped'})[name];
 const s=run.summary;
 el('summary').textContent='Full run · '+s.trip_s+' s travel · '+s.accepted+' priority requests accepted · '+s.missed+' of '+s.updates+' worker deadlines missed. Times on the road are simulated. CPU and queue readings are measured locally.';
 lastEvent='';setPlaying(true);render()
}
function setPlaying(value){playing=value;el('play').textContent=value?'Pause':time>=run.summary.trip_s?'Replay':'Play'}
function route(x,lights){
 strip.clearRect(0,0,1650,150);
 const X=v=>75+2*v;
 strip.fillStyle='#d9e4eb';strip.fillRect(75,72,1500,9);
 strip.fillStyle='#008674';strip.fillRect(75,72,x*2,9);
 strip.font='600 23px Segoe UI';strip.textAlign='center';
 for(let [metre,label,i] of [[0,'Start'],[300,'J1',0],[400,'Handover'],[600,'J2',1],[750,'Hospital']]){
  let px=X(metre);strip.fillStyle='#274858';strip.fillText(label,px,128);
  strip.beginPath();strip.arc(px,76,11,0,7);strip.fillStyle=i==null?'#536979':lamp[lights[i][1]];strip.fill();
 }
 strip.fillStyle='#536979';strip.fillText('MEC 1',450,42);strip.fillText('MEC 2',1220,42);
 strip.fillStyle='#092f41';strip.beginPath();strip.arc(X(x),76,16,0,7);strip.fill()
}
function render(){
 const state=sampleTrace(run,time);
 let f=state.frame,cars=state.cars;
 let s=f.done?run.frames[Math.max(0,state.index-1)]:f;
 const useGL=el('renderer').value==='webgl' && webgl3d.available;
 webgl3d.canvas.style.display=useGL?'block':'none';el('scene').style.display=useGL?'none':'block';
 if(useGL)webgl3d.render(f,cars,time,wide);
 else if(el('renderer').value==='classic')scene(f,cars,time,wide);
 else if(el('renderer').value==='cinematic')detailedScene(f,cars,time,wide);
 else perspectiveScene(f,cars,time,wide);
 route(cars.AMB001?.[0]??(f.x??750),f.lights);
 let fields={speed:f.done?'Arrived':((cars.AMB001?.[3]??s.speed??0)*3.6).toFixed(1)+' km/h',wait:s.wait+' s',
 eta:f.done||s.eta==null?'—':s.eta.toFixed(1)+' s',cars:Object.keys(cars).length-(f.done?0:1),
 timer:time.toFixed(1)+' / '+run.summary.trip_s+' s',owner:'MEC '+s.owner+' · Epoch '+s.owner,
 cpu:s.cpu.toFixed(0)+'% / '+s.ram.toFixed(1)+' MB',queue:s.queue_ms.toFixed(3)+' ms',
 rtt:s.rtt_ms.toFixed(2)+' ms',policy:s.policy,attempt:s.attempt,count:s.alerts,
 ack:s.acked?'Acknowledged':s.hospital_down?'Offline · buffered':'Awaiting ACK',
 ecg:s.alerts?'Synthetic flag':'Pending',cloud:(s.cloud_down?'Offline':'Online')+' · '+s.cloud_pending+' queued'};
 for(let [k,v] of Object.entries(fields))el(k).textContent=v;
 el('seek').value=time;
 let events=run.events.filter(e=>e.t<=time).reverse();
 if(lastEvent!==events.length){
  lastEvent=events.length;el('events').replaceChildren(...events.map(e=>{
   let d=document.createElement('div'),stamp=document.createElement('span');
   stamp.textContent=e.t+' s';d.append(stamp,e.kind);return d
  }))
 }
}
el('case').onchange=e=>loadRun(e.target.value);
el('renderer').onchange=()=>render();
el('view').onclick=()=>{wide=!wide;el('view').textContent=wide?'Follow ambulance':'Wide view';render()};
el('play').onclick=()=>{if(time>=run.summary.trip_s)time=run.frames[0].t;setPlaying(!playing);render()};
el('restart').onclick=()=>loadRun(selected);
el('seek').oninput=e=>{time=+e.target.value;setPlaying(false);render()};
function loop(now){
 if(playing){
  time=Math.min(run.summary.trip_s,time+Math.min(.1,(now-last)/1000)*Number(el('rate').value));
  if(time>=run.summary.trip_s)setPlaying(false);
  render()
 }
 last=now;requestAnimationFrame(loop)
}
loadRun('Assisted');
if(location.hash==='#inspect'){time=27;setPlaying(false);render()}
requestAnimationFrame(loop);

if(location.hash==='#check'){let script=document.createElement('script');script.src='../tests/replay_check.js';document.body.appendChild(script)}
