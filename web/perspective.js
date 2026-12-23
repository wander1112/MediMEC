'use strict';
// Deterministic camera projection of existing SUMO coordinates. Scenery is illustrative only.
// No vehicle is added, no event or signal is inferred, and no simulation values are changed.
function perspectiveScene(frame,cars,t,wide){
 const ctx=document.getElementById('scene').getContext('2d');
 const W=1800,H=874;ctx.clearRect(0,0,W,H);
 const ambulance=cars.AMB001;
 const focus=(ambulance?ambulance[0]:(frame.x??750))-(wide?115:14);
 const lateral=ambulance?ambulance[1]:-1.6;
 const horizon=208, focal=wide?1050:1600,depthOffset=wide?80:42;
 const ground=(x,y)=>{const z=Math.max(2,x-focus+depthOffset),k=focal/z;return {x:W/2+(y-lateral)*k,y:horizon+focal*15/z,k,z}};
 const polygon=(pts,fill,stroke,width=2)=>{ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}};
 const line=(a,b,color,width=2)=>{ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()};
 const quad=(x1,y1,x2,y2,fill)=>{const a=ground(x1,y1),b=ground(x1,y2),c=ground(x2,y2),d=ground(x2,y1);polygon([[a.x,a.y],[b.x,b.y],[c.x,c.y],[d.x,d.y]],fill)};
 const sky=ctx.createLinearGradient(0,0,0,H);sky.addColorStop(0,'#779cb9');sky.addColorStop(.28,'#c3d9dc');sky.addColorStop(.7,'#e7d7b8');sky.addColorStop(1,'#8f9b8b');ctx.fillStyle=sky;ctx.fillRect(0,0,W,H);
 ctx.fillStyle='#ffffff30';ctx.beginPath();ctx.ellipse(1430,108,135,38,-.08,0,Math.PI*2);ctx.fill();
 ctx.fillStyle='#839b93';ctx.fillRect(0,horizon,W,H-horizon);
 // Buildings: stationary illustrative surroundings, projected with the same camera.
 const start=Math.floor((focus-10)/42)*42;
 for(let x=start+42*14;x>=start;x-=42){
  for(const side of [-1,1]){
   const y=side*(18+(Math.abs(Math.floor(x/42))%3)*2),p=ground(x,y);
   if(p.z<5||p.x<-500||p.x>W+500)continue;
   const scale=p.k, bw=Math.min(460,25*scale),bh=Math.min(680,(12+(Math.abs(x/42)%4)*3)*scale);
   const left=side>0?p.x:p.x-bw;
   const facade=['#d6d1c3','#b4c4c9','#d2b5a4','#bdc5b9'][Math.abs(Math.round(x/42))%4];
   polygon([[left,p.y],[left+bw,p.y],[left+bw,p.y-bh],[left,p.y-bh]],facade,'#657c80',1);
   polygon([[left,p.y-bh],[left+bw,p.y-bh],[left+bw-12*scale,p.y-bh-5*scale],[left-12*scale,p.y-bh-5*scale]],'#82918e');
   const cols=3,rows=3;
   for(let i=0;i<cols;i++)for(let j=0;j<rows;j++){
    const wx=left+(i+.5)*bw/cols,wy=p.y-bh+(j+.55)*bh/(rows+0.2),ww=Math.max(2,bw*.13),wh=Math.max(3,bh*.13);
    ctx.fillStyle=(i+j)%3===0?'#e8c991':'#4c7283';ctx.fillRect(wx-ww/2,wy-wh/2,ww,wh);
    ctx.fillStyle='#f2e6ca55';ctx.fillRect(wx-ww/2,wy-wh/2,ww*.18,wh);
   }
   ctx.fillStyle='#283f45aa';ctx.fillRect(left,p.y-Math.min(18,scale),bw,Math.min(18,scale));
  }
 }
 // Road plane. All markings have fixed world coordinates; no animated/invented vehicles.
 quad(focus-8,-13,focus+1500,13,'#3b4650');
 quad(focus-8,-15,focus+1500,-13,'#b5b4a8');quad(focus-8,13,focus+1500,15,'#b5b4a8');
 for(const edge of [-12.2,12.2])quad(focus-8,edge,focus+1500,edge+.14,'#e7e3d6');
 for(let x=Math.floor((focus-8)/12)*12;x<focus+500;x+=12){
  for(const lane of [-4.2,4.2])quad(x,lane-.11,x+5,lane+.11,'#f0e9d4');
 }
 quad(focus-8,-.12,focus+1500,.12,'#e3c46d');
 for(const jx of [300,600]){
  if(jx<focus-12||jx>focus+600)continue;
  quad(jx-10,-13,jx+10,13,'#46525c');
  quad(jx-10,-130,jx+10,130,'#46525c');
  for(let y=-12;y<=12;y+=2.5)quad(jx-11,y,jx-9,y+1.3,'#e8e8df');
  for(let y=-12;y<=12;y+=2.5)quad(jx+9,y,jx+11,y+1.3,'#e8e8df');
  const i=jx===300?0:1,st=frame.lights[i],p=ground(jx+4,-14);
  if(p.z>3&&p.x>-100&&p.x<W+100){
   const sc=Math.max(.45,Math.min(1.8,p.k/24));
   line([p.x,p.y],[p.x,p.y-120*sc],'#23343e',8*sc);
   ctx.fillStyle='#182c39';ctx.fillRect(p.x-17*sc,p.y-165*sc,36*sc,55*sc);
   for(let q=0;q<3;q++){const key=['r','y','G'][q];ctx.beginPath();ctx.arc(p.x+sc,p.y-(155-q*17)*sc,6.3*sc,0,7);ctx.fillStyle=st[1]===key?lamp[key]:'#40545d';ctx.fill()}
   ctx.font=`bold ${Math.max(12,15*sc)}px Segoe UI`;ctx.fillStyle='#142c3c';ctx.fillText('J'+(i+1),p.x-17*sc,p.y-174*sc);
  }
 }
 // Draw from distant to near. Positions, headings, membership come solely from sampleTrace.
 const items=Object.entries(cars).map(([id,v])=>({id,v,p:ground(v[0],v[1])})).filter(o=>o.p.z>3&&o.p.z<650).sort((a,b)=>b.p.z-a.p.z);
 for(const {id,v,p} of items){
  const med=id==='AMB001';const k=Math.min(3.8,p.k/(med?12:21)),w=(med?67:49)*k,h=(med?91:59)*k;
  if(p.x<-w*2||p.x>W+w*2||p.y<-h*2||p.y>H+h*2)continue;
  ctx.save();ctx.translate(p.x,p.y);
  // SUMO heading controls the vehicle footprint orientation. Forward-looking cars use rear 3/4 artwork.
  const heading=((v[2]%360)+360)%360;const sideView=Math.abs(Math.sin((heading-90)*Math.PI/180));
  const mirror=Math.cos((heading-90)*Math.PI/180)<0?-1:1;
  ctx.scale(mirror,1);
  const wideBody=w*(1+.18*sideView),bodyH=h*(1-.2*sideView);
  const paint=med?'#f4f6f5':['#cdd9df','#275c77','#b84d41','#c4a16b','#384c61','#e5e3dc'][(Number(id.split('.').pop())||0)%6];
  ctx.fillStyle='#14253155';ctx.beginPath();ctx.ellipse(0,2,wideBody*.68,bodyH*.18,0,0,7);ctx.fill();
  // Wheels, underbody, bumper, cabin, roof and glass are separately drawn with perspective.
  for(const s of [-1,1]){
   ctx.fillStyle='#1a2730';ctx.beginPath();ctx.ellipse(s*wideBody*.48,-bodyH*.12,wideBody*.13,bodyH*.19,0,0,7);ctx.fill();
   ctx.fillStyle='#a9bac0';ctx.beginPath();ctx.ellipse(s*wideBody*.49,-bodyH*.12,wideBody*.055,bodyH*.09,0,0,7);ctx.fill();
  }
  polygon([[-wideBody*.49,0],[wideBody*.49,0],[wideBody*.5,-bodyH*.45],[wideBody*.36,-bodyH*.78],[-wideBody*.36,-bodyH*.78],[-wideBody*.5,-bodyH*.45]],paint,'#223b4b',Math.max(1,k));
  polygon([[-wideBody*.49,-bodyH*.45],[-wideBody*.36,-bodyH*.78],[-wideBody*.32,-bodyH*.93],[-wideBody*.43,-bodyH*.55]],'#8298a4');
  polygon([[wideBody*.49,-bodyH*.45],[wideBody*.36,-bodyH*.78],[wideBody*.32,-bodyH*.93],[wideBody*.43,-bodyH*.55]],'#6b8390');
  polygon([[-wideBody*.32,-bodyH*.92],[wideBody*.32,-bodyH*.92],[wideBody*.36,-bodyH*.78],[-wideBody*.36,-bodyH*.78]],med?'#fdfefe':'#e2e9e7');
  polygon([[-wideBody*.39,-bodyH*.57],[wideBody*.39,-bodyH*.57],[wideBody*.31,-bodyH*.77],[-wideBody*.31,-bodyH*.77]],'#23485f','#a6c3cf',Math.max(1,k));
  polygon([[-wideBody*.4,-bodyH*.52],[wideBody*.4,-bodyH*.52],[wideBody*.45,-bodyH*.14],[-wideBody*.45,-bodyH*.14]],med?'#f7f9f7':paint);
  if(med){
   ctx.fillStyle='#d83e3b';ctx.fillRect(-wideBody*.45,-bodyH*.35,wideBody*.9,Math.max(3,bodyH*.065));
   ctx.fillStyle='#1a7299';ctx.fillRect(-wideBody*.45,-bodyH*.25,wideBody*.9,Math.max(2,bodyH*.035));
   ctx.font=`bold ${Math.max(9,12*k)}px Segoe UI`;ctx.textAlign='center';ctx.fillStyle='#1a5874';ctx.fillText('AMBULANCE',0,-bodyH*.39,wideBody*.83);
   ctx.fillStyle='#e43d38';ctx.fillRect(-wideBody*.24,-bodyH*.87,wideBody*.2,Math.max(3,bodyH*.06));
   ctx.fillStyle='#2b99da';ctx.fillRect(wideBody*.04,-bodyH*.87,wideBody*.2,Math.max(3,bodyH*.06));
   ctx.fillStyle='#e43d38';ctx.fillRect(-wideBody*.045,-bodyH*.71,wideBody*.09,bodyH*.13);
   ctx.fillRect(-wideBody*.10,-bodyH*.665,wideBody*.2,bodyH*.04);
  }
  for(const s of [-1,1]){
   ctx.fillStyle='#fbe7af';ctx.fillRect(s*wideBody*.37-wideBody*.06,-bodyH*.48,wideBody*.12,Math.max(2,bodyH*.055));
   ctx.fillStyle='#e95c4c';ctx.fillRect(s*wideBody*.37-wideBody*.06,-bodyH*.12,wideBody*.12,Math.max(2,bodyH*.07));
  }
  ctx.restore();
 }
 const badge=(x,y,w,label)=>{ctx.fillStyle='#0d2939e8';ctx.beginPath();ctx.roundRect(x,y,w,56,12);ctx.fill();ctx.fillStyle='#f3f8f8';ctx.font='bold 23px Segoe UI';ctx.fillText(label,x+18,y+36)};
 badge(25,24,405,'AMB001  /  '+Math.round(ambulance?.[0]??frame.x??750)+' m');
 badge(W-440,24,415,(wide?'LONG VIEW':'FOLLOW CAMERA')+'  ·  MEC '+(frame.owner??'—'));
 if(frame.done)badge(W/2-190,H/2-30,380,'Hospital reached');
}
if(typeof module!=='undefined')module.exports={perspectiveScene};
