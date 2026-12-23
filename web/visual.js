'use strict';
// Exact discrete trace state: only continuous vehicle attributes are interpolated.
function sampleTrace(run,t){
 const fs=run.frames;
 if(!Number.isFinite(t))throw Error('Invalid simulation time');
 t=Math.max(fs[0].t,Math.min(fs[fs.length-1].t,t));
 let lo=0,hi=fs.length-1;
 while(lo<hi){let mid=(lo+hi+1)>>1;if(fs[mid].t<=t)lo=mid;else hi=mid-1}
 const f=fs[lo],n=fs[lo+1],cars={};
 const u=n?Math.max(0,Math.min(1,(t-f.t)/(n.t-f.t))):0;
 for(const [id,v] of Object.entries(f.cars)){
  const nv=n?.cars[id];
  // Do not create cars that have not yet spawned, or extrapolate cars that disappear.
  if(nv && u>0){let delta=((nv[2]-v[2]+540)%360)-180;cars[id]=[v[0]+(nv[0]-v[0])*u,v[1]+(nv[1]-v[1])*u,(v[2]+delta*u+360)%360,v[3]+(nv[3]-v[3])*u]}
  else cars[id]=v.slice();
 }
 return {frame:f,cars,index:lo,t};
}
// Offline 2.5D artwork: all scenery is static; only recorded vehicle objects move.
function detailedScene(frame,cars,t,wide){
 const ctx=document.getElementById('scene').getContext('2d'),W=1800,H=874;
 const amb=cars.AMB001,focus=amb?amb[0]:(frame.x??750),center=wide?375:focus+20;
 const unit=wide?1.94:10.8, cy=H*.56;
 const sx=x=>W/2+(x-center)*unit, sy=y=>cy-(y+1.6)*unit*.65;
 const rr=(x,y,w,h,r,fill,stroke)=>{ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=2;ctx.stroke()}};
 const line=(x,y,X,Y,color,width=2)=>{ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()};
 ctx.clearRect(0,0,W,H);
 let bg=ctx.createLinearGradient(0,0,0,H);bg.addColorStop(0,'#a9c3b5');bg.addColorStop(.5,'#8fb09b');bg.addColorStop(1,'#6b907c');ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
 // Buildings and trees are fixed, deterministic street furniture, not simulated vehicles.
 for(let k=-8;k<=32;k++){
  let x=sx(k*75),w=60*unit;if(x+w<0||x>W)continue;
  for(let side of [-1,1]){
   let y=sy(side*39),h=(wide?35:110),bw=Math.min(w-8,wide?115:330);
   ctx.fillStyle='#263f3b33';ctx.fillRect(x+9,y+12,bw,h);
   rr(x,y,bw,h,wide?4:10,['#d2d5c7','#c6d0c9','#e1d6c3','#b7c5c2'][Math.abs(k)%4],'#8eaba4');
   rr(x+7,y+7,Math.max(2,bw-14),Math.max(2,h-14),3,'#ffffff16');
   for(let j=0;j<3;j++)rr(x+13+j*(bw/4),y+15,Math.max(3,bw/9),Math.max(3,h/6),2,'#55757b');
  }
 }
 const roadY=sy(0),roadHalf=wide?29:110;
 rr(0,roadY-roadHalf-18,W,roadHalf*2+36,0,'#c3c7bb');
 const asphalt=ctx.createLinearGradient(0,roadY-roadHalf,0,roadY+roadHalf);
 asphalt.addColorStop(0,'#354752');asphalt.addColorStop(.5,'#455763');asphalt.addColorStop(1,'#2e404b');rr(0,roadY-roadHalf,W,roadHalf*2,0,asphalt);
 for(let side of [-1,1]){line(0,roadY+side*(roadHalf-8),W,roadY+side*(roadHalf-8),'#e9e7d6',wide?2:4)}
 for(let x=Math.floor((center-W/unit)/20)*20;x<center+W/unit;x+=20){let xx=sx(x);rr(xx,roadY,Math.max(3,unit*9),wide?2:4,2,'#f2f1e2aa')}
 for(let i=0;i<2;i++){
  const x=sx(300+i*300),cw=wide?33:112;
  if(x<-cw*2||x>W+cw*2)continue;
  rr(x-cw,0,cw*2,H,0,'#c6c9be');
  rr(x-cw+5,0,cw*2-10,H,0,'#394d58');
  // Road is overdrawn only within the intersection to keep crossing aligned with actual map.
  rr(x-cw,roadY-roadHalf,cw*2,roadHalf*2,0,'#435660');
  for(let z=-7;z<=7;z++){
   let yy=roadY+z*(wide?9:23);if(yy<0||yy>H)continue;
   rr(x-cw+7,yy,Math.max(4,cw*.4),wide?3:9,1,'#f3f0e0b0');
  }
  // Traffic signal: horizontal (eastbound) and vertical directions, both from recorded state.
  const states=frame.lights[i];
  const light=(px,py,state,label)=>{
   rr(px-43,py-22,86,45,10,'#132d3ceF','#597080');
   for(let j=0;j<3;j++){let key=['r','y','G'][j],active=state===key;
    ctx.beginPath();ctx.arc(px-23+j*23,py,8,0,7);ctx.fillStyle=active?lamp[key]:'#40515a';ctx.fill();
    if(active){ctx.strokeStyle='#ffffff88';ctx.lineWidth=2;ctx.stroke()}
   }
   ctx.font='bold 16px Segoe UI';ctx.fillStyle='#f5f7f6';ctx.fillText(label,px-37,py-29);
  };
  light(x,roadY-roadHalf-54,states[1],'J'+(i+1)+' · E');
  light(x,roadY+roadHalf+54,states[0],'J'+(i+1)+' · N');
 }
 // Draw recorded cars back to front. Heading comes directly from SUMO's angle field.
 const entries=Object.entries(cars).sort((a,b)=>a[1][1]-b[1][1]);
 for(const [id,v] of entries){
  const px=sx(v[0]),py=sy(v[1]);if(px< -160||px>W+160||py< -150||py>H+150)continue;
  const ambulance=id==='AMB001';
  ctx.save();ctx.translate(px,py);ctx.rotate((v[2]-90)*Math.PI/180);
  const scale=wide?.38:1.13;ctx.scale(scale,scale);
  const length=ambulance?115:75,width=ambulance?42:33;
  // SUMO position is at front bumper, body extends backwards.
  ctx.translate(-length,0);
  rr(3-width*.03,8,length+8,width,'#10202b66');
  rr(8,-width/2-5,18,8,4,'#182832');rr(length-26,-width/2-5,18,8,4,'#182832');
  rr(8,width/2-3,18,8,4,'#182832');rr(length-26,width/2-3,18,8,4,'#182832');
  const palette=['#d7e0e5','#1c566b','#b74d42','#c7aa73','#354b62','#e2e0d8'];
  const num=Number(id.split('.').pop())||0,color=ambulance?'#f4f6f5':palette[num%palette.length];
  rr(0,-width/2,length,width,ambulance?7:12,color,'#263b4999');
  rr(ambulance?20:13,-width/2+4,ambulance?60:45,width-8,8,ambulance?'#e1e8e9':'#294653');
  rr(ambulance?22:15,-width/2+6,ambulance?56:41,width-12,7,ambulance?'#d7e2e8':'#4c7182');
  if(ambulance){
   rr(0,-width/2,75,width,5,'#f7faf9');
   rr(3,-3,72,6,2,'#e44b44');rr(3,7,72,3,1,'#1e83a3');
   rr(76,-width/2+4,21,width-8,4,'#294d65');
   rr(78,-width/2-2,12,6,2,'#e34e4c');rr(78,width/2-4,12,6,2,'#4ca9e5');
   ctx.fillStyle='#245c81';ctx.font='bold 10px Segoe UI';ctx.textAlign='center';ctx.fillText('+',45,4);
  }else{rr(12,-width/2+3,10,width-6,3,'#b4cad7');rr(length-19,-width/2+3,10,width-6,3,'#b4cad7')}
  for(let side of [-1,1]){
   rr(length-5,side*(width/2-6)-3,5,6,1,'#fff0b4');
   rr(0,side*(width/2-6)-3,4,6,1,'#f37b69');
  }
  ctx.restore();
 }
 const hud=(x,y,w,txt)=>{rr(x,y,w,56,12,'#102c3ce9');ctx.fillStyle='#f2f8f6';ctx.font='bold 23px Segoe UI';ctx.fillText(txt,x+18,y+36)};
 hud(24,22,390,'AMB001 · '+Math.round(focus)+' m');
 hud(W-390,22,365,(wide?'WIDE':'FOLLOW')+' · MEC '+(frame.owner??'—'));
 if(frame.done)hud(W/2-190,H/2-28,380,'Hospital reached');
}
if(typeof module!=='undefined')module.exports={sampleTrace};
