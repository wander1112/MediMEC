// Browser-only assertions: load index.html#check (runs after player initialization).
// Also exercises all three renderer paths without modifying source traces.
(function(){
 const assert=(x,m)=>{if(!x)throw Error('Playback test: '+m)};
 for(const name of Object.keys(runs)){
  loadRun(name);setPlaying(false);
  for(const stamp of [0,2,21,39,42,48.5,65,run.summary.trip_s]){
   const t=Math.max(run.frames[0].t,Math.min(stamp,run.summary.trip_s));
   el('seek').value=t;el('seek').dispatchEvent(new Event('input'));
   const state=sampleTrace(run,t);
   assert(!playing,'seek pauses');assert(Math.abs(time-t)<1e-8,'seek time');
   assert(el('owner').textContent.includes('MEC '+(state.frame.done?run.frames[Math.max(0,state.index-1)].owner:state.frame.owner)),'owner HUD');
   assert(el('events').children.length===run.events.filter(e=>e.t<=t).length,'event list');
   for(const renderer of ['webgl','perspective','cinematic','classic']){
    el('renderer').value=renderer;el('renderer').dispatchEvent(new Event('change'));
    assert(Math.abs(time-t)<1e-8,'renderer must not move time');
   }
  }
 }
 loadRun('Assisted');setPlaying(false);time=27;el('renderer').value='perspective';render();
 document.body.dataset.playbackTests='passed';
 console.log('PASS browser playback: All loaded cases, pause/seek, events, owner, three renderers');
})();
