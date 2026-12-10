(() => {
'use strict';
const canvas=document.getElementById('world3d'); if(!canvas)return;
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,depth:true});
if(!gl){window.Aim3D={supported:false,render(){},info(){return{supported:false}}};return;}
const V="attribute vec3 p;attribute vec3 n;attribute vec3 c;uniform mat4 mvp;varying vec3 N;varying vec3 C;varying float F;varying vec3 W;void main(){vec4 wp=vec4(p,1.0);gl_Position=mvp*wp;N=n;C=c;W=p;F=clamp((length(p)-24.0)/160.0,0.0,.82);}";
const F="precision mediump float;varying vec3 N;varying vec3 C;varying float F;varying vec3 W;uniform vec3 fog;void main(){vec3 n=normalize(N);vec3 light=normalize(vec3(-.4,.9,.3));float diffuse=max(dot(n,light),0.0);float grain=fract(sin(dot(floor(W.xz*2.7),vec2(127.1,311.7)))*43758.5453);float shade=.34+diffuse*.78;vec3 albedo=C*(.82+grain*.24);float spec=pow(max(dot(reflect(-light,n),normalize(vec3(.2,.5,1.0))),0.0),22.0)*.08;vec3 color=albedo*shade+spec;gl_FragColor=vec4(mix(color,fog,F),1.0);}";
function sh(t,s){let x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
let pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,V));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,F));gl.linkProgram(pr);gl.useProgram(pr);
const L={p:gl.getAttribLocation(pr,'p'),n:gl.getAttribLocation(pr,'n'),c:gl.getAttribLocation(pr,'c'),m:gl.getUniformLocation(pr,'mvp'),fog:gl.getUniformLocation(pr,'fog')};
let a=[],meta={trees:0,broadleaf:0,grass:0,rocks:0,clouds:0,mountains:0,weaponParts:0};
const P=(x,y,z)=>[x,y,z], sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)};
function tri(A,B,C,col){let N=norm(cross(sub(B,A),sub(C,A)));for(let q of [A,B,C])a.push(...q,...N,...col);}
function quad(A,B,C,D,col){tri(A,B,C,col);tri(A,C,D,col);}
function box(x,y,z,w,h,d,c){let x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-d/2,z1=z+d/2;quad(P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),c);quad(P(x1,y0,z0),P(x0,y0,z0),P(x0,y1,z0),P(x1,y1,z0),c);quad(P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),c);quad(P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),c);quad(P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),c);quad(P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),c);}
function cone(x,y,z,r,h,c){for(let i=0;i<9;i++){let t=i*Math.PI*2/9,u=(i+1)*Math.PI*2/9;tri(P(x,y+h/2,z),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),c);}}
function ball(x,y,z,r,c,lat=5,lon=8){for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){let pt=(v,t)=>P(x+r*Math.cos(v)*Math.cos(t),y+r*Math.sin(v),z+r*Math.cos(v)*Math.sin(t)),v0=-Math.PI/2+j*Math.PI/lat,v1=v0+Math.PI/lat,t0=i*Math.PI*2/lon,t1=t0+Math.PI*2/lon;quad(pt(v0,t0),pt(v0,t1),pt(v1,t1),pt(v1,t0),c);}}
function cyl(x,y,z,r,h,c){for(let i=0;i<10;i++){let t=i*Math.PI/5,u=(i+1)*Math.PI/5;quad(P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(u)*r,y+h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y+h/2,z+Math.sin(t)*r),c);}}
function cylZ(x,y,z,r,len,c){for(let i=0;i<12;i++){let t=i*Math.PI/6,u=(i+1)*Math.PI/6;quad(P(x+Math.cos(t)*r,y+Math.sin(t)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z-len),P(x+Math.cos(t)*r,y+Math.sin(t)*r,z-len),c);}}
function build(){
 for(let iz=0;iz<110;iz++)for(let ix=0;ix<160;ix++){let x=(ix-80)*3,z=4.5-iz*2.8,h=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07),path=Math.abs(x+1.2*Math.sin(iz*.07)),c=path<Math.max(.6,5*(1-iz/125))?[.34,.29,.20]:[.18+((ix*13+iz*7)%9)*.004,.23+((ix*7+iz*11)%8)*.004,.12+((ix*5+iz*3)%6)*.003];quad(P(x,h(x,z),z),P(x+3,h(x+3,z),z),P(x+3,h(x+3,z-2.8),z-2.8),P(x,h(x,z-2.8),z-2.8),c);}
 for(let k=0;k<3;k++){let z=-75-k*34,old=P(-170,k*.35,z);for(let i=1;i<=75;i++){let x=-170+i*4.5,y=k*.35+Math.sin(i*.2+k)*3+Math.sin(i*.08+k)*5,n=P(x,y,z);tri(P(old[0],-1,z),old,n,[.29+k*.04,.36+k*.04,.30+k*.04]);old=n;}meta.mountains++;}
 for(let i=0;i<74;i++){let x=(i%2?1:-1)*(9+Math.random()*60),z=-8-Math.random()*90,h=4+Math.random()*9,r=.9+Math.random()*1.3;cyl(x,h*.32,z,.17,h*.64,[.25,.18,.11]);for(let j=0;j<3;j++)cone(x+(Math.random()-.5)*.3,h*.4+j*h*.17,z,r*(1-j*.23),h*.58,[.10+Math.random()*.05,.21+Math.random()*.08,.12+Math.random()*.04]);meta.trees++;}
 for(let i=0;i<30;i++){let x=(i%2?1:-1)*(12+Math.random()*52),z=-12-Math.random()*78,h=3.8+Math.random()*4.8;cyl(x,h*.34,z,.22,h*.68,[.28,.20,.12]);let y=h*.78;ball(x,y,z,1.65,[.25+Math.random()*.06,.32+Math.random()*.08,.17]);ball(x-.9,y-.2,z+.2,1.15,[.19,.29,.15]);ball(x+.85,y-.1,z-.2,1.2,[.28,.35,.18]);meta.broadleaf++;meta.trees++;}
 for(let i=0;i<5200;i++){let x=(Math.random()-.5)*116,z=-2-Math.random()*110,y=-.1+Math.sin(x*.12+z*.04)*.1,h=.12+Math.random()*.4;tri(P(x,y,z),P(x-.07,y,z-.02),P(x+(Math.random()-.5)*.15,y+h,z),[.23,.31,.14]);meta.grass++;}
 for(let i=0;i<620;i++){let x=(Math.random()-.5)*108,z=-2-Math.random()*120;ball(x,-.02,z,.04+Math.random()*.13,[.34,.30,.23],3,5);meta.rocks++;}
 for(let i=0;i<13;i++){let x=(Math.random()-.5)*130,y=18+Math.random()*13,z=-55-Math.random()*100;for(let j=0;j<4;j++)ball(x+(j-1.5)*2.4,y,z,2.6,[.80,.86,.9],4,6);meta.clouds++;}
 for(let i=0;i<9;i++){let x=(i-4)*5;box(x,.7,-24,.14,1.4,.14,[.42,.44,.38]);box(x,.16,-24,.9,.2,.5,[.32,.35,.30]);}
}
build();const env=a.length/9,buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
const stride=36,envData=new Float32Array(a);gl.bufferData(gl.ARRAY_BUFFER,envData.byteLength+65536,gl.DYNAMIC_DRAW);gl.bufferSubData(gl.ARRAY_BUFFER,0,envData);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);
function persp(f,asp,n,far){let q=1/Math.tan(f/2),nf=1/(n-far);return[q/asp,0,0,0,0,q,0,0,0,0,(far+n)*nf,-1,0,0,2*far*n*nf,0];}
function view(eye,center){let z=norm(sub(eye,center)),x=norm(cross([0,1,0],z)),y=cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-x.reduce((s,v,i)=>s+v*eye[i],0),-y.reduce((s,v,i)=>s+v*eye[i],0),-z.reduce((s,v,i)=>s+v*eye[i],0),1];}
function mult(a,b){let o=Array(16);for(let r=0;r<4;r++)for(let c=0;c<4;c++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}
function render(o){let d=Math.min(devicePixelRatio||1,2),w=Math.floor(innerWidth*d),h=Math.floor(innerHeight*d);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);
 let ya=(o.yaw||0)*Math.PI/180,pi=(o.pitch||0)*Math.PI/180,eye=[0,1.7,7],dir=[Math.sin(ya)*Math.cos(pi),Math.sin(pi),-Math.cos(ya)*Math.cos(pi)],center=eye.map((v,i)=>v+dir[i]*20),m=mult(persp(68*Math.PI/180,w/h,.1,420),view(eye,center));gl.uniformMatrix4fv(L.m,false,m);gl.uniform3f(L.fog,.62,.72,.78);
 gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.drawArrays(gl.TRIANGLES,0,env);gl.clear(gl.DEPTH_BUFFER_BIT);
 // FPSのビューモデルはワールドカメラと分離し、旋回・上下視点移動でも画面右下に固定する
 const vm=mult(persp(68*Math.PI/180,w/h,.1,420),view([0,0,0],[0,0,-1]));gl.uniformMatrix4fv(L.m,false,vm);
 let start=a.length;let x=1.02,y=-.78,z=-2.1-(o.kick||0)*.08,metal=[.18,.21,.22],dark=[.06,.075,.08],steel=[.42,.46,.47],wood=[.25,.19,.12];
 box(x,y,z,.38,.2,.9,metal);box(x,y+.12,z-.1,.32,.04,.75,steel);box(x,y-.18,z+.2,.22,.36,.24,dark);box(x,y-.31,z+.16,.2,.08,.3,wood);box(x,y+.02,z-.62,.12,.1,.45,dark);cylZ(x,y+.02,z-.72,.065,.55,dark);
 let type=o.weapon||'assault';
 if(type==='handgun'){box(x,y-.08,z-.4,.23,.13,.28,steel);box(x,y-.27,z+.14,.16,.33,.16,dark);box(x,y-.15,z-.18,.04,.12,.22,wood);box(x+.12,y-.12,z-.30,.05,.035,.16,dark);}
 if(type==='shotgun'){box(x,y+.02,z-.92,.2,.16,.52,steel);cylZ(x-.06,y+.02,z-.70,.055,.72,dark);box(x,y-.07,z-.52,.3,.14,.35,wood);box(x,y-.05,z-.30,.25,.12,.28,wood);box(x,y+.16,z-.25,.06,.05,.18,steel);}
 if(type==='sniper'){box(x,y+.2,z-.34,.14,.14,.6,dark);cylZ(x,y+.21,z-.58,.09,.62,steel);box(x,y+.22,z-.78,.09,.1,.16,steel);cyl(x,y+.22,z-.28,.13,.34,dark,12);box(x,y-.40,z-.55,.035,.30,.05,steel);box(x+.12,y-.40,z-.55,.035,.30,.05,steel);}
 if(type==='smg'){box(x,y+.03,z-.73,.22,.13,.32,steel);box(x,y-.29,z+.14,.17,.4,.16,dark);box(x,y+.16,z-.4,.14,.08,.2,dark);box(x,y-.25,z-.44,.13,.26,.18,dark);}
 if(type==='assault'){box(x,y+.04,z-.62,.18,.13,.35,steel);box(x,y-.3,z+.15,.17,.4,.16,dark);box(x,y+.18,z-.42,.16,.09,.2,dark);box(x,y+.24,z-.25,.12,.05,.36,steel);box(x,y-.12,z-.50,.16,.24,.13,dark);}
 meta.weaponParts=(a.length-start)/9;const gunData=new Float32Array(a.slice(start));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,gunData);gl.drawArrays(gl.TRIANGLES,env,gunData.length/9);a.length=start;
}
window.Aim3D={supported:true,render,cameraInfo(o={}){let ya=(o.yaw||0)*Math.PI/180,pi=(o.pitch||0)*Math.PI/180;return{yaw:o.yaw||0,pitch:o.pitch||0,direction:[Math.sin(ya)*Math.cos(pi),Math.sin(pi),-Math.cos(ya)*Math.cos(pi)],weaponAnchoredToView:true};},info(){return{supported:true,renderer:'WebGL 3D',...meta,vertices:env,groundNearZ:4.5,groundFarZ:4.5-109*2.8,groundHalfWidth:240};}};
})();