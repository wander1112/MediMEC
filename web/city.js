'use strict';
const canvas=document.getElementById('scene'), c=canvas.getContext('2d');
const colors=['#214f77','#bb543b','#fff7e7','#6c8196','#dadcdd','#155b61','#b79a71'];
const lamp={G:'#41f4aa',y:'#ffbc47',r:'#ff5958'};
function box(x,y,w,h,color,r=0){c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
function circle(x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill()}
function poly(points,fill){c.fillStyle=fill;c.beginPath();for(const [x,y] of points)c.lineTo(x,y);c.closePath();c.fill()}
function text(s,x,y,size,color='#fff',align='center'){c.font='bold '+size+'px "Segoe UI",sans-serif';c.fillStyle=color;c.textAlign=align;c.fillText(s,x,y)}
function gradient(y,h,...stops){let g=c.createLinearGradient(0,y,0,y+h);stops.forEach((v,i)=>g.addColorStop(i/(stops.length-1),v));return g}
function tree(x,y,size){
 c.save();c.translate(x,y);c.scale(size,size);
 circle(12,16,24,'#25352c35');circle(4,5,21,'#335b4b');circle(-6,0,18,'#48775c');
 circle(7,-6,15,'#54825a');circle(-6,-9,13,'#78a464');circle(-10,-12,7,'#8ab470');c.restore()
}
function building(x,y,w,h,k){
 c.save();c.translate(x,y);
 box(15,29,w+8,h+4,'#1a374134',3);
 box(0,0,w,h+18,'#7d8989',2);
 for(let i=8;i<w-14;i+=22)box(i,h,14,13,'#43606a');
 box(0,0,w,h,['#e0d9c9','#c3cdd0','#d5beaa','#b5b8b5'][k%4],3);
 box(5,5,w-10,h-10,'#818d8930');box(8,8,w-16,h-16,'#ffffff28');
 box(14,15,35,22,'#59686b50');box(12,12,35,22,'#e7e5dc');circle(24,23,8,'#788687');circle(24,23,5,'#53636b');
 if(k%3===2){box(58,15,36,36,'#899997');circle(76,33,14,'#607579');circle(76,33,8,'#b7c5be')}
 if(k%3==1){for(let i=0;i<3;i++)box(60+i*21,16,19,32,'#375c72')}
 c.restore()
}
function vehicle(x,y,angle,med,color,t,scale){
 c.save();c.translate(x,y);c.rotate((angle-90)*Math.PI/180);c.scale(scale,scale);
 // Local origin is the front bumper measured by SUMO.
 c.translate(med?-116:-74,0);
 box(3,-12,med?118:76,39,'#10222f50',12);
 if(!med){
  box(0,-16,74,33,gradient(-16,33,color,'#ecebea',color,color),9);
  box(13,-14,44,28,'#1b3345',8);
  box(24,-13,21,25,color,4);
  box(63,-9,8,17,'#fff3',3);box(70,-12,4,7,'#fff8c7',2);box(70,6,4,7,'#fff8c7',2);
  box(0,-11,4,6,'#ff6957',2);box(0,6,4,6,'#ff6957',2);
  box(45,-18,5,4,color,2);box(45,14,5,4,color,2);
 }else{
  box(-2,-21,83,49,'#243643',4);
  box(0,-21,80,47,gradient(-21,47,'#fff','#f2f7fa','#b7ccd8'),3);
  box(1,7,78,5,'#ed4b37');box(1,14,78,4,'#0b7395');
  box(3,-20,74,24,'#fcfdfd',3);
  box(5,-18,4,20,'#e7483c',1);box(4,20,5,5,'#ffb642',1);
  box(11,-14,23,12,'#d9e3e8',2);box(13,-13,18,9,'#acbdc6',2);
  for(let i=0;i<4;i++)box(15+i*4,-12,2,7,'#eef5f5');
  c.save();c.translate(51,-8);for(let i=0;i<3;i++){c.rotate(Math.PI/3);box(-3,-10,6,20,'#1472a7',1)}c.restore();
  text('AMBULANCE',41,11,7.5);
  poly([[79,-18],[96,-18],[104,-10],[115,-6],[117,18],[112,25],[79,25]],'#e1eaef');
  poly([[91,-16],[99,-13],[106,1],[93,2]],'#1b3c55');
  poly([[81,4],[94,4],[101,12],[81,12]],'#2f5267');
  box(80,15,33,4,'#ec533d');box(105,1,9,9,'#fff',2);
  box(112,12,5,7,'#fff5b6',2);box(108,21,10,5,'#2e3d4a',2);
  for(const i of [19,94]){circle(i,24,8,'#132431');circle(i,24,4,'#adbfcc');circle(i,24,2,'#415161')}
  const flash=Math.floor(t*4)%2;
  box(79,-18,8,19,'#223d50',2);
  c.shadowBlur=16;c.shadowColor=flash?'#ff514b':'#2593ff';
  box(80,-17,6,8,flash?'#ff4239':'#b04543',1);box(80,-8,6,8,flash?'#2a6eac':'#39beff',1)
 }
 c.restore()
}
function scene(frame,cars,t,wide){
 let a=cars.AMB001, pos=a?a[0]:750;
 const zoom=wide?1:12, cam=wide?375:pos+12;
 const X=x=>900+(x-cam)*(wide?2.16:zoom), Y=y=>436-(y+1.6)*(wide?2.16:zoom);
 const scale=wide?.30:1.36;
 c.save();box(0,0,1800,874,'#9bb992');
 const s=wide?.21:1;
 c.translate(0,436);c.scale(s,s);
 // Repeatable city scenery in map coordinates. Active roads occupy the center and both crossings.
 let base=X(0)/s, step=(X(20)-X(0))/s;
 for(let k=Math.floor(-base/step)-1;k<=(1800/s-base)/step+1;k++){
  let x=base+k*step, i=Math.abs(k+1000);
  for(let sign of [-1,1]){
   c.save();c.translate(x,sign*130);
   box(0,sign<0?-1950:0,step-2,1950,'#b7c8a7');
   {
    for(let b=0;b<(wide?7:2);b++){
     let y=sign*(85+260*b);
     if((i+b+(sign>0?1:0))%5!==0)building(19,y-67,step-43-(i%3)*10,100+12*(i%4),i+b);
     else{box(12,y-55,step-24,110,'#89b47e',12);tree(64,y,1.8);tree(157,y+14,1.2)}
    }
   }
   c.restore()
  }
 }
 const max=1800/s;
 box(0,-112,max,224,'#ddd7c9');box(0,-83,max,166,'#a6aaa5');box(0,-78,max,156,gradient(-78,156,'#3c4854','#53616e','#414c57'));
 for(let y of [-64,64])box(0,y,max,3,'#ebe8d6');
 for(let k=Math.floor(-base/step)-1;k<=(max-base)/step+1;k++){
  let x=base+k*step;
  for(let sign of [-1,1]){tree(x+42,sign*142,1.12);tree(x+137,sign*148,.87)}
  for(let dy of [-99,94]){box(x+7,dy,40,6,'#e3be65');box(x+47,dy,40,6,'#475360')}
  for(let y of [-42,42]) box(x,y,52,2,'#d9dedb99');
  poly([[x+108,36],[x+133,43],[x+108,50],[x+114,43]],'#c1c9c8');
 }
 for(let n=0;n<2;n++){
  const x=X(298.4+n*300)/s;
  for(let y of [-2300,78]){box(x-98,y,196,2222,'#dad6cb');box(x-75,y,150,2222,'#475360')}
  box(x-75,-110,150,220,'#475360');
  for(let sign of [-1,1]){
   box(x+sign*60,-2300,3,2222,'#f1ecd9');box(x+sign*60,78,3,2222,'#f1ecd9');
   for(let j=0;j<10;j++){
    box(x-63+13*j,sign*85,7,26,'#c8cfce');
    box(x+sign*89,-62+13*j,24,7,'#c8cfce')
   }
  }
  box(x-129,-64,5,128,'#eee');box(x-60,-126,120,5,'#eee');
 }
 c.restore();
 for(const [id,v] of Object.entries(cars)){
   if(id==='AMB001')continue;
   let px=X(v[0]),py=Y(v[1]);if(px< -150||px>1950||py< -150||py>1024)continue;
   vehicle(px,py,v[2],false,colors[(Number(id.split('.')[1])||0)%colors.length],t,wide?.17:.87)
 }
 if(a)vehicle(X(a[0]),Y(a[1]),a[2],true,null,t,wide?.42:scale);
 for(let i=0;i<2;i++){
  let x=X(298.4+i*300)-(wide?0:196),y=wide?345:268;
  if(x< -90||x>1890)continue;
  box(x-96,y-30,192,60,'#0b2435ed',14);
  text('J'+(i+1),x-62,y+9,26);
  ['r','y','G'].forEach((v,j)=>circle(x-16+j*39,y,13,frame.lights[i][1]===v?lamp[v]:'#4b5b64'));
  if(!wide){box(x+296,300,55,98,'#162d3c',9);['r','y','G'].forEach((v,j)=>circle(x+323,317+j*31,11,frame.lights[i][0]===v?lamp[v]:'#4b5b64'))}
 }
 if(X(750)<1850){
  let x=X(750);box(x-105,wide?540:603,210,64,'#154758',12);text('HOSPITAL',x,wide?582:645,26)
 }
 box(30,28,344,61,'#102c3cef',12);text('AMB001    /    '+Math.round(pos)+' m',54,69,29,'white','left');
 box(1510,28,257,61,'#102c3cef',12);text(wide?'CORRIDOR':'FOLLOW CAM',1638,69,26);
 if(frame.done){box(659,378,482,112,'#102c3ceb',20);text('Hospital reached',900,450,43)}
}

