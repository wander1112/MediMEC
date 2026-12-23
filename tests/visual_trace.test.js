'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const {sampleTrace}=require('../web/visual.js');
const original=path.resolve(__dirname,'../web/data.js');
const input=process.argv[2]||original;
const runs=vm.runInNewContext(fs.readFileSync(input,'utf8')+(process.argv[2]?'':fs.readFileSync(path.join(__dirname,'..','web','r1.js'),'utf8'))+'\nruns');
let checks=0;
for(const [name,run] of Object.entries(runs)){
 const frames=run.frames;
 for(let i=0;i<frames.length;i++){
  const f=frames[i],s=sampleTrace(run,f.t);
  assert.equal(s.index,i,`${name} frame index`);
  assert.equal(s.frame,f);assert.deepEqual(Object.keys(s.cars).sort(),Object.keys(f.cars).sort());
  for(const id of Object.keys(f.cars))assert.deepEqual(Array.from(s.cars[id]),Array.from(f.cars[id]));
  assert.deepEqual(Array.from(s.frame.lights),Array.from(f.lights));
  assert.equal(s.frame.owner,f.owner);checks++;
 }
 for(let i=0;i<frames.length-1;i++){
  const a=frames[i],b=frames[i+1],t=(a.t+b.t)/2,s=sampleTrace(run,t);
  assert.equal(s.frame,a,'discrete state must remain at prior sample');
  assert.equal(s.frame.owner,a.owner);assert.deepEqual(Array.from(s.frame.lights),Array.from(a.lights));
  assert.deepEqual(Object.keys(s.cars).sort(),Object.keys(a.cars).sort());
  for(const [id,v] of Object.entries(a.cars))if(b.cars[id]){
   assert.ok(Math.abs(s.cars[id][0]-(v[0]+b.cars[id][0])/2)<1e-8);
   assert.ok(Math.abs(s.cars[id][1]-(v[1]+b.cars[id][1])/2)<1e-8);
  }checks++;
 }
 // Pause/seek: repeated sampling is deterministic and case selection has no cross-run state.
 for(const t of [2,21,39,42,48.5,65,run.summary.trip_s]){
  const a=sampleTrace(run,Math.min(t,run.summary.trip_s));
  const b=sampleTrace(run,Math.min(t,run.summary.trip_s));
  assert.deepEqual(a,b);checks++;
 }
}
console.log(`PASS: ${Object.keys(runs).length} cases; ${checks} exact-frame, midpoint, pause/seek checks`);
