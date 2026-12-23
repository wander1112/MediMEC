'use strict';
// Zero-dependency WebGL1 mesh renderer. Vehicles are exclusively sourced from sampleTrace().
const webgl3d=(()=>{
 const canvas=document.createElement('canvas');canvas.id='glscene';canvas.width=1800;canvas.height=874;canvas.setAttribute('aria-label','Procedural WebGL 3D trace replay');
 const base=document.getElementById('scene');base.parentNode.insertBefore(canvas,base.nextSibling);
 canvas.style.cssText='display:none;width:100%;aspect-ratio:2.06;background:#9cbed2';
 const gl=canvas.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
 if(!gl)return {available:false,canvas,render(){return false}};
 const vs=`attribute vec3 p;attribute vec3 col;uniform mat4 vp;varying vec3 v;void main(){gl_Position=vp*vec4(p,1.);v=col;}`;
 const fs=`precision mediump float;varying vec3 v;void main(){gl_FragColor=vec4(v,1.);}`;
 function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
 const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,vs));gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);const pb=gl.createBuffer(),cb=gl.createBuffer();const pa=gl.getAttribLocation(prog,'p'),ca=gl.getAttribLocation(prog,'col'),vpLoc=gl.getUniformLocation(prog,'vp');
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));const rgb=h=>{h=h.replace('#','');return [0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255)};
 let verts=[],cols=[],counts={};
 function tri(a,b,c,color){const v=rgb(color);for(const p of [a,b,c]){verts.push(...p);cols.push(...v)}}
 function quad(a,b,c,d,color){tri(a,b,c,color);tri(a,c,d,color)}
 function box(x,y,z,sx,sy,sz,paint){const X=x+sx/2,Y=y+sy/2,Z=z+sz/2,xx=x-sx/2,yy=y-sy/2,zz=z-sz/2;const f=[ [xx,yy,Z],[X,yy,Z],[X,Y,Z],[xx,Y,Z]],back=[[X,yy,zz],[xx,yy,zz],[xx,Y,zz],[X,Y,zz]];
 quad(...f,paint);quad(...back,paint);quad(f[1],back[0],back[3],f[2],shade(paint,.77));quad(back[1],f[0],f[3],back[2],shade(paint,.67));quad(f[3],f[2],back[3],back[2],shade(paint,1.12));quad(back[1],back[0],f[1],f[0],shade(paint,.55));}
 function shade(hex,k){const c=rgb(hex).map(v=>Math.round(clamp(v*k,0,1)*255).toString(16).padStart(2,'0'));return '#'+c.join('')}
 function rotatedBox(cx,cy,cz,sx,sy,sz,angle,paint){const v0=verts.length;box(0,0,0,sx,sy,sz,paint);const a=Math.sin(angle),b=Math.cos(angle);for(let i=v0;i<verts.length;i+=3){const x=verts[i],z=verts[i+2];verts[i]=cx+x*b-z*a;verts[i+1]+=cy;verts[i+2]=cz+x*a+z*b}}
 function car(id,v){const med=id==='AMB001',heading=(90-v[2])*Math.PI/180; // SUMO 90=east, 180=south
 const x=v[0],z=-v[1],co=Math.cos(heading),si=Math.sin(heading);
 const at=(u,w,h)=>[x+u*co-w*si,h,z+u*si+w*co];
 const B=(u,w,h,sx,sy,sz,color)=>{const [X,Y,Z]=at(u,w,h);rotatedBox(X,Y,Z,sx,sy,sz,heading,color)};
 const palette=['#b8c7d1','#215d7c','#b3483c','#d2b37b','#394a5b','#e1e4e5'];let n=0;for(let i=0;i<id.length;i++)n=(n*31+id.charCodeAt(i))>>>0;
 const paint=med?'#f5f7f5':palette[n%palette.length];
 // SUMO position is the front bumper: model is placed behind it along heading.
 const len=med?6.1:4.65,width=med?2.25:1.86,front=-.35,center=front-len/2;
 B(center,0,.82,len,1.15,width,paint);B(center+.05,0,1.58,len*(med?.66:.55),med?1.52:.66,width*.89,med?'#f4f5f3':'#adc0cb');
 B(center+(med?1.65:.88),0,1.58,med?1.2:.75,.51,width*.87,'#23445c');
 B(center-.8,0,1.64,.68,.48,width*.88,med?'#e6e8e8':'#3d6076');
 for(const side of [-1,1]){
  B(center+1.15,side*width*.46,1.5,.9,.48,.045,'#244c67');
  for(const u of [center-len*.28,center+len*.28]){B(u,side*(width*.51),.43,.76,.84,.26,'#17222a');B(u,side*(width*.58),.43,.38,.44,.07,'#98a5ae')}
  B(center+len*.49,side*width*.34,.86,.09,.17,.36,'#f9e6b6');
  B(center-len*.49,side*width*.34,.84,.09,.16,.32,'#c83d38');
  if(med){B(center-.3,side*(width*.5+.014),1.07,3.0,.16,.045,'#dc3f39');B(center-1.2,side*(width*.5+.02),1.78,1.05,.19,.05,'#2e81a7');}
 }
 B(center+len*.48,0,.56,.13,.21,width*.65,'#dce2e3');B(center-len*.49,0,.58,.12,.2,width*.7,'#24313b');
 if(med){B(center+.45,0,2.47,.68,.18,1.22,'#293c4d');B(center+.45,-.36,2.59,.4,.17,.38,'#e83935');B(center+.45,.36,2.59,.4,.17,.38,'#2789e9');B(center-1.4,0,2.42,.5,.08,.5,'#c83e38')}
 counts[id]=(counts[id]||0)+1;
 }
 function look(eye,target){const norm=a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l)},sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];const f=norm(sub(target,eye)),r=norm(cross(f,[0,1,0])),u=cross(r,f);return [r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-r.reduce((s,v,i)=>s+v*eye[i],0),-u.reduce((s,v,i)=>s+v*eye[i],0),f.reduce((s,v,i)=>s+v*eye[i],0),1]}
 function mul(a,b){const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o}
 function render(frame,cars,t,wide){verts=[];cols=[];counts={};const amb=cars.AMB001;const x=amb?amb[0]:(frame.x??750),z=amb?-amb[1]:1.6;
 // Fixed world markings: only vehicle meshes depend on recorded positions.
 box(x+45,0,0,300,.08,30,'#3a4149');box(x+45,0,0,300,.055,24,'#424a52');
 for(let j of [300,600])if(Math.abs(j-x)<180){box(j,.008,0,19,.07,310,'#3c454e');for(let w=-145;w<=145;w+=5){box(j-10,.07,w,1.15,.012,2.4,'#e7e4d8');box(j+10,.07,w,1.15,.012,2.4,'#e7e4d8')}
 const st=frame.lights[j===300?0:1];for(const side of [-1,1]){box(j+13,3,side*15,.32,6,.32,'#27333b');for(let i=0;i<3;i++)box(j+13,5.3-i*.55,side*15+.22,.25,.34,.32,st[1]===['r','y','G'][i]?['#f04743','#f3bc3c','#32d78d'][i]:'#28383f')}}
 for(let i=Math.floor((x-120)/12)*12;i<x+200;i+=12){for(const zz of [-4.2,4.2])box(i+2.6,.095,zz,5.4,.012,.14,'#dedbd1')}
 for(const zz of [-12.1,12.1])box(x+45,.11,zz,300,.02,.15,'#f1e9d9');box(x+45,.11,0,300,.02,.16,'#d7bb67');
 for(let i=Math.floor((x-120)/35)*35;i<x+200;i+=35)for(const side of [-1,1]){if([300,600].some(j=>Math.abs(j-i-11)<24))continue;const zz=side*24,variant=Math.abs(Math.round(i/35))%5,height=12+variant*3;
 box(i+11,height/2,zz,23,height,17,['#c8c2b8','#aab9c3','#d2bba7','#b9c1ba','#b6c5c8'][variant]);for(let level=3;level<height-1;level+=3.6)for(let col=-7;col<=7;col+=5)box(i+11+col,level,zz-side*8.6,2.6,1.6,.15,level%2?'#628092':'#d5b784');}
 for(const [id,v] of Object.entries(cars))if(Math.abs(v[0]-x)<220&&Math.abs(v[1])<180)car(id,v);
 const eye=wide?[x-43,39,z+7]:[x-12,5.4,z+3.4],target=wide?[x+43,1,z]:[x+6,1.1,z];const fov=(wide?58:65)*Math.PI/180,near=.15,far=700,a=1800/874,f=1/Math.tan(fov/2);const p=[f/a,0,0,0,0,f,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0];
 gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(.55,.72,.83,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.uniformMatrix4fv(vpLoc,false,mul(p,look(eye,target)));
 gl.bindBuffer(gl.ARRAY_BUFFER,pb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.DYNAMIC_DRAW);gl.enableVertexAttribArray(pa);gl.vertexAttribPointer(pa,3,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,cb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(cols),gl.DYNAMIC_DRAW);gl.enableVertexAttribArray(ca);gl.vertexAttribPointer(ca,3,gl.FLOAT,false,0,0);gl.drawArrays(gl.TRIANGLES,0,verts.length/3);
 canvas.dataset.vehicleIds=Object.keys(counts).sort().join(',');canvas.dataset.simTime=String(t);canvas.dataset.owner=String(frame.owner);canvas.dataset.signals=JSON.stringify(frame.lights);return true;
 }
 return {available:true,canvas,render};
})();
