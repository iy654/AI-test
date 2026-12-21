(() => {
'use strict';
const canvas=document.getElementById('world3d'); if(!canvas)return;
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,depth:true});
if(!gl){window.Aim3D={supported:false,render(){},info(){return{supported:false}}};return;}
const V="attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute vec2 material;uniform mat4 mvp;uniform vec3 cameraPos;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;void main(){vec4 wp=vec4(p,1.0);gl_Position=mvp*wp;N=n;C=c;Material=material;W=p;F=material.x<0.0?0.0:clamp((length(p-cameraPos)-24.0)/160.0,0.0,.82);}";
const F="precision mediump float;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform float weaponPass;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform vec3 sunColor;uniform float lightGain;uniform sampler2D texGround;uniform sampler2D texGroundN;uniform sampler2D texGroundR;uniform sampler2D texGroundAO;uniform sampler2D texBark;uniform sampler2D texBarkN;uniform sampler2D texBarkR;float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),f.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),f.x),f.y);}vec3 triGround(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texGround,p.zy*s).rgb*w.x+texture2D(texGround,p.xz*s).rgb*w.y+texture2D(texGround,p.xy*s).rgb*w.z;}vec3 triBark(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texBark,p.zy*s).rgb*w.x+texture2D(texBark,p.xz*s).rgb*w.y+texture2D(texBark,p.xy*s).rgb*w.z;}void main(){vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 viewDir=normalize(cameraPos-W);vec3 halfDir=normalize(light+viewDir);float ndl=max(dot(n,light),0.0);float ground=1.0-smoothstep(.025,.48,W.y);float bark=smoothstep(.035,.13,C.r-C.g)*(1.0-ground);float foliage=smoothstep(.12,.32,C.g-C.r);float stone=smoothstep(.02,.10,C.r-C.b)*(1.0-ground-bark);float broad=noise(W.xz*.12),mid=noise(W.xz*.65),fine=noise(W.xz*3.7),grain=noise(W.xz*13.0);float earth=(broad-.5)*.32+(mid-.5)*.22+(fine-.5)*.12;vec3 groundAlbedo=triGround(W,n,.46);vec3 barkAlbedo=triBark(W,n,.34);vec3 groundN=texture2D(texGroundN,W.xz*.46).rgb*2.0-1.0;vec3 barkN=texture2D(texBarkN,W.xz*.34).rgb*2.0-1.0;vec3 detailN=normalize(mix(groundN,barkN,bark));n=normalize(n+detailN*.16*(ground+bark));ndl=max(dot(n,light),0.0);halfDir=normalize(light+viewDir);float roughG=texture2D(texGroundR,W.xz*.46).r;float roughB=texture2D(texBarkR,W.xz*.34).r;float ao=texture2D(texGroundAO,W.xz*.46).r;vec3 proceduralGround=mix(vec3(.19,.23,.13),vec3(.35,.31,.22),broad);vec3 albedo=C*(.92+earth);albedo=mix(albedo,groundAlbedo,ground*.96);albedo=mix(albedo,barkAlbedo,bark*.94);albedo=mix(albedo,albedo*vec3(.74,.79,.68),stone*.42);albedo*=1.0+(grain-.5)*.08*foliage;albedo=mix(albedo,proceduralGround,ground*.06);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+ndl*1.02*lightGain;float metalness=mix(smoothstep(.36,.55,C.b)*(1.0-ground-bark)*.72,Material.y,weaponPass);float roughness=mix(mix(mix(.86,.28,metalness),mix(roughG,roughB,bark),max(ground,bark)),Material.x,weaponPass);float specPower=mix(7.0,76.0,1.0-roughness);float spec=pow(max(dot(n,halfDir),0.0),specPower)*mix(.018,.28,metalness)*ndl;float rim=pow(1.0-max(dot(n,viewDir),0.0),3.0)*.055*(1.0-ground);vec3 color=albedo*(diffuse+sunColor.r*ndl*.10)*mix(1.0,ao,ground*.48)+sunColor*(spec+rim)+emissive;vec3 mapped=vec3(1.0)-exp(-color*1.18);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
const F_LITE="precision mediump float;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform float lightGain;uniform vec3 sunColor;void main(){vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+max(dot(n,light),0.0)*1.02*lightGain;vec3 color=C*diffuse+sunColor*max(dot(n,light),0.0)*.10+vec3((1.0-Material.x)*Material.y*.12)+emissive;vec3 mapped=vec3(1.0)-exp(-color*1.12);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
function sh(t,s){let x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
function program(fragment){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,V));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let pr,textured=true;try{pr=program(F);}catch(error){console.warn("PBR shader unavailable; keeping 3D with the compatibility shader:",error);textured=false;try{pr=program(F_LITE);}catch(fallbackError){console.error("WebGL 3D shader initialization failed:",fallbackError);window.Aim3D={supported:false,render(){},info(){return{supported:false,error:String(fallbackError)}}};return;}}gl.useProgram(pr);
const L={p:gl.getAttribLocation(pr,'p'),n:gl.getAttribLocation(pr,'n'),c:gl.getAttribLocation(pr,'c'),material:gl.getAttribLocation(pr,'material'),m:gl.getUniformLocation(pr,'mvp'),fog:gl.getUniformLocation(pr,'fog'),cameraPos:gl.getUniformLocation(pr,'cameraPos'),weaponPass:gl.getUniformLocation(pr,'weaponPass'),emissive:gl.getUniformLocation(pr,'emissive'),sunDirection:gl.getUniformLocation(pr,'sunDirection'),skyAmbient:gl.getUniformLocation(pr,'skyAmbient'),groundAmbient:gl.getUniformLocation(pr,'groundAmbient'),sunColor:gl.getUniformLocation(pr,'sunColor'),lightGain:gl.getUniformLocation(pr,'lightGain')};
function texture(path,unit){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([128,128,128,255]));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);const img=new Image();img.onload=()=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);};img.src=path;return t;}
const texPaths=['forrest_ground_01_diff','forrest_ground_01_nor_gl','forrest_ground_01_rough','forrest_ground_01_ao'];
const barkPaths=['bark_brown_02_diff','bark_brown_02_nor_gl','bark_brown_02_rough'];
const texUnits=[...texPaths.map((name,i)=>({name,path:'./assets/polyhaven/forrest_ground_01/'+name+'_1k.jpg',unit:i})),...barkPaths.map((name,i)=>({name,path:'./assets/polyhaven/bark_brown_02/'+name+'_1k.jpg',unit:i+4}))];
if(textured)for(const q of texUnits){texture(q.path,q.unit);const loc=gl.getUniformLocation(pr,'tex'+(q.unit<4?'Ground':'Bark')+(q.unit===1||q.unit===5?'N':q.unit===2||q.unit===6?'R':q.unit===3?'AO':''));gl.uniform1i(loc,q.unit);}gl.activeTexture(gl.TEXTURE0);
let a=[],blockers=[],activeMaterial=[.82,.04],weaponMotion=0,meta={trees:0,broadleaf:0,grass:0,rocks:0,rockFragments:0,foliageClusters:0,groundDetail:0,softShadowLayers:0,targetShadows:0,lightingModel:'hemisphere-plus-directional',clouds:0,mountains:0,weaponParts:0,materialAttributes:2,muzzleFlash:true,hitExplosionDraws:0,tracerBufferCapacity:30};
// 2026-12-16: 30本分の固定Float32Arrayを再利用し、トレーサー表示中の毎フレームTypedArray生成を避ける。
const tracerBuffer=new Float32Array(30*6*11);
let targetFrame=null;
const P=(x,y,z)=>{if(!targetFrame){if(weaponMotion>0){const angle=weaponMotion*.52,ca=Math.cos(angle),sa=Math.sin(angle),px=x-.72,pz=z+1.15;return[.72+px*ca+pz*sa+weaponMotion*.10,y+weaponMotion*.10,-1.15-px*sa+pz*ca+weaponMotion*.12];}return[x,y,z];}const dx=x-targetFrame.x,dz=z-targetFrame.z,c=Math.cos(targetFrame.yaw),s=Math.sin(targetFrame.yaw);return[targetFrame.x+dx*c+dz*s,y,targetFrame.z-dx*s+dz*c];}, sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)};
function tri(A,B,C,col){let N=norm(cross(sub(B,A),sub(C,A)));for(let q of [A,B,C])a.push(...q,...N,...col,...activeMaterial);}
function quad(A,B,C,D,col){tri(A,B,C,col);tri(A,C,D,col);}
function targetColorFromHex(hex){const match=/^#([0-9a-f]{6})$/i.exec(String(hex||''));const value=match?match[1]:'687568';return [0,2,4].map(i=>parseInt(value.slice(i,i+2),16)/255);}
// 2026-12-15: 旧平板標的の円盤・2D着弾マーク専用。旧標的描画ブロックも無効化済みで現行の人型3D標的では参照されないため未使用ロジックとして保留。
/* function discXY(x,y,z,r,col){for(let i=0;i<32;i++){let t=i*Math.PI/16,u=(i+1)*Math.PI/16;tri(P(x,y,z),P(x+Math.cos(t)*r,y+Math.sin(t)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z),col);}} */
function box(x,y,z,w,h,d,c){let x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-d/2,z1=z+d/2;quad(P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),c);quad(P(x1,y0,z0),P(x0,y0,z0),P(x0,y1,z0),P(x1,y1,z0),c);quad(P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),c);quad(P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),c);quad(P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),c);quad(P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),c);}
function withMaterial(roughness,metalness,draw){const previous=activeMaterial;activeMaterial=[roughness,metalness];try{draw();}finally{activeMaterial=previous;}}
function matBox(x,y,z,w,h,d,c,roughness,metalness){withMaterial(roughness,metalness,()=>box(x,y,z,w,h,d,c));}
function matCyl(x,y,z,r,h,c,segments,roughness,metalness){withMaterial(roughness,metalness,()=>cyl(x,y,z,r,h,c,segments));}
function matCylZ(x,y,z,r,len,c,roughness,metalness){withMaterial(roughness,metalness,()=>cylZ(x,y,z,r,len,c));}

// 2026-12-14: HP用の黒背景・水平ワールドバーは、背景なしのプレイヤー向きゲージに置換。
// function hpBar(x,y,z,r,hp,hpMax,scale=1,lift=1.55){const ratio=Math.max(0,Math.min(1,hp/hpMax));box(x,y+r*lift*scale,z,r*2.5*scale,r*.16*scale,r*.08*scale,[.055,.065,.055]);box(x,y,z,r*2.5*ratio*scale,r*.1*scale,r*.1*scale,[.1,.9,.1]);}
function billboardHpBar(x,y,z,r,hp,hpMax,scale,camera){if(hp==null||hpMax<=0)return;const ratio=Math.max(0,Math.min(1,hp/hpMax));if(ratio<=0)return;const width=r*2.5*scale,height=Math.max(.014,r*.16*scale),left=-width/2,right=left+width*ratio,up=camera.up,side=camera.right,point=(u,v)=>[x+side[0]*u+up[0]*v,y+side[1]*u+up[1]*v,z+side[2]*u+up[2]*v],color=[.10,.92,.12];quad(point(left,-height/2),point(right,-height/2),point(right,height/2),point(left,height/2),color);}
function cone(x,y,z,r,h,c){for(let i=0;i<20;i++){let t=i*Math.PI*2/20,u=(i+1)*Math.PI*2/20,shade=.9+.1*Math.sin(i*2.4);tri(P(x,y+h/2,z),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),c.map(v=>v*shade));}}
function ball(x,y,z,r,c,lat=9,lon=14){for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){let pt=(v,t)=>P(x+r*Math.cos(v)*Math.cos(t),y+r*Math.sin(v),z+r*Math.cos(v)*Math.sin(t)),v0=-Math.PI/2+j*Math.PI/lat,v1=v0+Math.PI/lat,t0=i*Math.PI*2/lon,t1=t0+Math.PI*2/lon;quad(pt(v0,t0),pt(v0,t1),pt(v1,t1),pt(v1,t0),c);}}
function ellipsoid(x,y,z,rx,ry,rz,c,lat=4,lon=7){for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){let pt=(v,t)=>P(x+rx*Math.cos(v)*Math.cos(t),y+ry*Math.sin(v),z+rz*Math.cos(v)*Math.sin(t)),v0=-Math.PI/2+j*Math.PI/lat,v1=v0+Math.PI/lat,t0=i*Math.PI*2/lon,t1=t0+Math.PI*2/lon;quad(pt(v0,t0),pt(v0,t1),pt(v1,t1),pt(v1,t0),c);}}
function blade(x,z,h,w,rot,col){const sx=Math.cos(rot)*w,sz=Math.sin(rot)*w,lean=Math.cos(rot+1.4)*h*.22,leanZ=Math.sin(rot+1.4)*h*.22,y=groundY(x,z)+.025;tri(P(x-sx,y,z-sz),P(x+lean,y+h,z+leanZ),P(x+sx,y,z+sz),col);}
function cyl(x,y,z,r,h,c){for(let i=0;i<10;i++){let t=i*Math.PI/5,u=(i+1)*Math.PI/5;quad(P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(u)*r,y+h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y+h/2,z+Math.sin(t)*r),c);}}
function branch(ax,ay,az,bx,by,bz,r,c){const start=[ax,ay,az],end=[bx,by,bz],axis=norm(sub(end,start)),ref=Math.abs(axis[1])<.88?[0,1,0]:[1,0,0],u=norm(cross(axis,ref)),v=norm(cross(axis,u));for(let i=0;i<7;i++){const t=i*Math.PI*2/7,q=(i+1)*Math.PI*2/7,ring=(p,rad,a)=>P(p[0]+(u[0]*Math.cos(a)+v[0]*Math.sin(a))*rad,p[1]+(u[1]*Math.cos(a)+v[1]*Math.sin(a))*rad,p[2]+(u[2]*Math.cos(a)+v[2]*Math.sin(a))*rad);quad(ring(start,r,t),ring(start,r,q),ring(end,r*.22,q),ring(end,r*.22,t),c);}}
function cylZ(x,y,z,r,len,c){for(let i=0;i<12;i++){let t=i*Math.PI/6,u=(i+1)*Math.PI/6;quad(P(x+Math.cos(t)*r,y+Math.sin(t)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z-len),P(x+Math.cos(t)*r,y+Math.sin(t)*r,z-len),c);}}
function groundY(x,z){return-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);}
// 2026-12-16 15:16 JST: 旧2段の硬い接地影を4段の濃淡リングへ置換。影マップを使わず柔らかさを近似し、ブラウザ負荷を抑える。
function treeShadow(x,z,rx,rz){const radii=[1,.76,.48,.22,0],tones=[[.20,.22,.17],[.16,.18,.14],[.125,.145,.115],[.10,.12,.095]];for(let band=0;band<4;band++){const inner=radii[band+1],outer=radii[band],col=tones[band];for(let i=0;i<12;i++){const t=i*Math.PI/6,u=(i+1)*Math.PI/6,pt=(r,q)=>P(x+Math.cos(q)*rx*r,groundY(x+Math.cos(q)*rx*r,z+Math.sin(q)*rz*r)+.022,z+Math.sin(q)*rz*r);const a0=pt(inner,t),b=pt(outer,t),c=pt(outer,u),d=pt(inner,u);if(band===3){const center=P(x,groundY(x,z)+.022,z);tri(center,c,b,col);}else quad(a0,d,c,b,col);}}meta.softShadowLayers+=4;}

// 2026-12-21 焼野原マップ（ゾンビモード専用の2つ目の舞台）。森と同じバッファ内に別領域として一度だけ生成し、map切替で描画範囲を変える。
// 地面は灰色寄りの焦土で明るめ、遠景に焼けた幹・岩、周囲に燃え上がる炎（drawFires）を置いて敵の輪郭を見やすくする。乱数は固定シードで毎回同じ配置。
function seeded(seed){let s=seed>>>0;return()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
// 草原火災の炎: 燃え広がる「火線」(FRONTS: 長さ5〜14mに炎の舌を密に並べる)と、点在する小さな燃え残り(TUFTS)。位置は固定シード。
const FRONTS=(()=>{const r=seeded(20261221),list=[];for(let i=0;i<16;i++){const ang=i*2.399963+r()*.4,dist=i<6?12+r()*9:22+r()*40,len=5+r()*9,dir=r()*Math.PI,cx=Math.cos(ang)*dist,cz=7+Math.sin(ang)*dist,n=Math.round(len*3.4),tongues=[];for(let k=0;k<n;k++){const u=(k/(n-1)-.5)*len,env=1-Math.abs(u)/(len*.62);tongues.push({x:cx+Math.cos(dir)*u+(r()-.5)*.5,z:cz+Math.sin(dir)*u+(r()-.5)*.5,r:.16+r()*.2,h:(.8+r()*2.3)*(.45+.55*env),ph:r()*6.28,lean:(r()-.5)*.5});}list.push({x:cx,z:cz,len,dir,tongues});}return list;})();
const TUFTS=(()=>{const r=seeded(4242),list=[];for(let i=0;i<90;i++){const ang=r()*Math.PI*2,dist=8+r()*66,x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist;for(let k=0;k<3;k++)list.push({x:x+(r()-.5)*.7,z:z+(r()-.5)*.7,r:.08+r()*.1,h:.3+r()*.7,ph:r()*6.28,lean:(r()-.5)*.4});}return list;})();
function buildBurnt(){const r=seeded(777);
 for(let iz=0;iz<180;iz++)for(let ix=0;ix<160;ix++){const x=(ix-80)*3,z=222-iz*3,h=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07),v=((ix*13+iz*7)%9)*.006,scorch=(ix*5+iz*11)%7===0,c=scorch?[.10+v,.085+v,.075+v]:[.26+v,.225+v,.20+v];quad(P(x,h(x,z),z),P(x+3,h(x+3,z),z),P(x+3,h(x+3,z-3),z-3),P(x,h(x,z-3),z-3),c);}
 for(let i=0;i<70;i++){const ang=r()*Math.PI*2,dist=9+r()*78;let x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist;const h=1.2+r()*4.8,g=groundY(x,z);cyl(x,g+h/2,z,.12+r()*.1,h,[.07,.06,.055]);
  if(i%2===0){branch(x,g+h*.7,z,x+(r()-.5)*1.4,g+h*.95,z+(r()-.5)*1.4,.035,[.06,.05,.045]);branch(x,g+h*.5,z,x+(r()-.5)*1.2,g+h*.75,z+(r()-.5)*1.2,.03,[.06,.05,.045]);}
  if(i%3===0)blockers.push({x,y:h*.5,z,r:.55});}
 for(let i=0;i<46;i++){const ang=r()*Math.PI*2,dist=8+r()*70,x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist,s=.25+r()*.7,sh=.8+r()*.3;ellipsoid(x,groundY(x,z)+s*.3,z,s*1.3,s*.6,s,[.2*sh,.19*sh,.18*sh],3,6);}
 for(const f of FRONTS){ellipsoid(f.x,groundY(f.x,f.z)+.04,f.z,f.len*.62,.05,2.2,[.045,.035,.03],2,12);}
}
function flameTongue(x,y,z,r,h,lx,lz,fade){// 下=黄橙の芯 → 中=橙 → 先端=赤、と縦方向に色が変わる炎の舌（根元から傾きが増す）
 const hs=[0,.38,.78],rs=[1,.86,.4],cs=[[1,.86,.38],[1,.6,.12],[.98,.34,.05]],ring=(k)=>{const lean=(hs[k]*hs[k]+.15*hs[k])*h;return Array.from({length:6},(_,i)=>{const t=i*Math.PI/3;return P(x+Math.cos(t)*r*rs[k]+lx*lean,y+hs[k]*h,z+Math.sin(t)*r*rs[k]+lz*lean);});},r0=ring(0),r1=ring(1),r2=ring(2),ap=P(x+lx*h*.9,y+h,z+lz*h*.9);
 for(let i=0;i<6;i++){const n=(i+1)%6;quad(r0[i],r0[n],r1[n],r1[i],cs[0]);quad(r1[i],r1[n],r2[n],r2[i],cs[1]);tri(r2[i],r2[n],ap,cs[2]);}}
function drawFires(o){const t=performance.now()/1000*.35,b=basis(o),ex=b.eye[0],ez=b.eye[2];meta.fires=0;targetFrame=null;
 const ok=(x,z,lim)=>{const dx=x-ex,dz=z-ez,d2=dx*dx+dz*dz;return d2<lim*lim&&(dx*b.forward[0]+dz*b.forward[2]>-8||d2<400);};
 const tongue=(q,k)=>{const g=groundY(q.x,q.z),fl=1+.1*Math.sin(t*5+q.ph),h=q.h*.5*fl,lx=q.lean*.25+.05*Math.sin(t*2+q.ph),lz=.04*Math.sin(t*1.7+q.ph*1.3);
  flameTongue(q.x,g,q.z,q.r*1.7,h,lx,lz);meta.fires++;};
 let first=a.length;
 for(const f of FRONTS){if(!ok(f.x,f.z,90))continue;const g=groundY(f.x,f.z);ellipsoid(f.x,g+.06,f.z,f.len*.6,.03,1.6,[1,.3,.05],2,12);for(let k=0;k<f.tongues.length;k+=3)tongue(f.tongues[k]);}
 for(let k=0;k<TUFTS.length;k+=2){const q=TUFTS[k];if(ok(q.x,q.z,55))tongue(q);}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,.9,.34,.05);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}
 // 炎の上にたなびく黒煙（発光なし・暗色）
 first=a.length;for(const f of FRONTS){if(!ok(f.x,f.z,90))continue;for(let k=0;k<2;k++){const rise=4.2+k*2.2+.5*Math.sin(t*.7+k+f.x),rr=.8+k*.45,x=f.x+Math.cos(f.dir)*(k-1.5)*1.4+Math.sin(t*.5+k)*.6;ellipsoid(x,groundY(f.x,f.z)+rise,f.z+Math.sin(f.dir)*(k-1.5)*1.4,rr*1.3,rr*.8,rr,[.055,.045,.04],4,7);}}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);a.length=first;}}
// 2026-12-21 撃破エフェクト「血しぶき」: 命中点から血滴が放物線で飛び散り、着地点に染みが残り、足元の血溜まりが広がる。染みと血溜まりは数秒残って縮んで消える。
// 位置は経過時間からの解析式(等加速度)で求めるため状態を持たない。設定でオフにできる(o.deathFxが空)。
function drawDeathFx(o){const list=Array.isArray(o.deathFx)?o.deathFx.slice(-10):[];meta.deathFxDraws=0;targetFrame=null;if(!list.length)return;const first=a.length;
 for(const e of list){const life=Math.max(0,Math.min(1,e.life/e.maxLife));if(life<=0)continue;const sec=(1-life)*e.maxLife,c=e.position,gy=groundY(c[0],c[2]),shrink=Math.min(1,life/.22);
  for(let i=0;i<30;i++){const ang=i*2.39996,cs=Math.cos(ang),sn=Math.sin(ang),up=1.4+(i%4)*.9,hv=.9+(i%6)*.55,tl=(up+Math.sqrt(up*up+19.6*Math.max(.05,c[1]-gy)))/9.8;
   if(sec<tl){const x=c[0]+cs*hv*sec,z=c[2]+sn*hv*sec,y=c[1]+up*sec-4.9*sec*sec,r=.022+(i%3)*.012;ball(x,y,z,r,[.5,.03,.04],3,5);branch(x,y,z,x-cs*hv*.035,y-(up-9.8*sec)*.035,z-sn*hv*.035,r*.7,[.4,.02,.03]);}
   else{const x=c[0]+cs*hv*tl,z=c[2]+sn*hv*tl,r=(.05+(i%4)*.025)*Math.min(1,(sec-tl)*8+.3)*shrink;ellipsoid(x,groundY(x,z)+.026+(i%5)*.002,z,r*1.5,.008,r,[.30,.015,.02],2,7);}}
  const pool=Math.min(1,Math.max(0,(sec-.25)/1.3))*shrink;if(pool>0)ellipsoid(c[0],gy+.02,c[2],.12+.8*pool,.008,.1+.55*pool,[.22,.01,.015],2,14);
  meta.deathFxDraws++;}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,.07,0,0);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}}
const seg={};let forestBlockers=[],burntBlockers=[],curMap='forest',nightGain=.30;
function build(){
 // Extend the continuous ground plane around and behind the firing position.
 for(let iz=0;iz<180;iz++)for(let ix=0;ix<160;ix++){let x=(ix-80)*3,z=222-iz*3,h=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07),path=Math.abs(x+1.2*Math.sin(iz*.07)),c=path<Math.max(.6,5*(1-Math.abs(iz-75)/125))?[.34,.29,.20]:[.18+((ix*13+iz*7)%9)*.004,.23+((ix*7+iz*11)%8)*.004,.12+((ix*5+iz*3)%6)*.003];quad(P(x,h(x,z),z),P(x+3,h(x+3,z),z),P(x+3,h(x+3,z-3),z-3),P(x,h(x,z-3),z-3),c);}
 seg.g1=a.length/11;for(let k=0;k<3;k++){let z=-75-k*34,old=P(-170,k*.35,z);for(let i=1;i<=75;i++){let x=-170+i*4.5,y=k*.35+Math.sin(i*.2+k)*3+Math.sin(i*.08+k)*5,n=P(x,y,z);tri(P(old[0],-1,z),old,n,[.29+k*.04,.36+k*.04,.30+k*.04]);old=n;}meta.mountains++;}
 seg.g2=a.length/11;for(let i=0;i<74;i++){let ang=Math.random()*Math.PI*2,dist=18+Math.random()*72,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=4+Math.random()*9,r=.9+Math.random()*1.3;treeShadow(x+r*.4,z-r*.25,r*1.75,r*1.35);blockers.push({x,y:h*.8,z,r:r*1.6+h*.16});cyl(x,h*.32,z,.17,h*.64,[.25,.18,.11]);for(let j=0;j<3;j++){const by=h*.28+j*h*.19,reach=r*(1.24-j*.24);for(let k=0;k<7;k++){const t=k*Math.PI*2/7+j*.29,twist=(Math.random()-.5)*.2;branch(x,by,z,x+Math.cos(t+twist)*reach,by+h*.21,z+Math.sin(t+twist)*reach,.045-j*.006,[.25,.18,.12]);}cone(x+(Math.random()-.5)*.3,h*.4+j*h*.17,z,r*(1-j*.23),h*.58,[.16+Math.random()*.07,.29+Math.random()*.10,.16+Math.random()*.06]);}meta.trees++;}
 for(let i=0;i<30;i++){let ang=Math.random()*Math.PI*2,dist=24+Math.random()*58,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=3.8+Math.random()*4.8;treeShadow(x+1,z-.7,3.4,2.8);blockers.push({x,y:h*.78,z,r:2.8});cyl(x,h*.34,z,.22,h*.68,[.28,.20,.12]);let y=h*.78;for(let k=0;k<5;k++){const t=k*Math.PI*2/5,ex=x+Math.cos(t)*1.7,ez=z+Math.sin(t)*1.7;branch(x,h*.36,z,ex,y-.3,ez,.075,[.28,.20,.13]);}const foliageBase=[.24+Math.random()*.05,.34+Math.random()*.07,.17+Math.random()*.04];for(let leaf=0;leaf<7;leaf++){const angle=leaf*Math.PI*2/7+(Math.random()-.5)*.22,spread=.72+Math.random()*.18,lx=x+Math.cos(angle)*spread,lz=z+Math.sin(angle)*spread,ly=y+(Math.random()-.5)*.48,scale=.72+Math.random()*.18,leafColor=[foliageBase[0]*(.88+Math.random()*.22),foliageBase[1]*(.88+Math.random()*.20),foliageBase[2]*(.86+Math.random()*.24)];ellipsoid(lx,ly,lz,1.02*scale,.78*scale,.91*scale,leafColor,3,6);meta.foliageClusters++;}meta.broadleaf++;meta.trees++;}
 for(let i=0;i<76;i++){let ang=Math.random()*Math.PI*2,dist=10+Math.random()*74,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7) x+=(x<0?-1:1)*7;let s=.28+Math.random()*.8,y=groundY(x,z)+s*.34,c=[.28+Math.random()*.09,.27+Math.random()*.08,.22+Math.random()*.06];treeShadow(x+s*.25,z-s*.15,s*1.6,s*1.25);ellipsoid(x,y,z,s,s*.55,s*.72,c,3,6);for(let fragment=0;fragment<2;fragment++){const angle=fragment*Math.PI+Math.random()*.7,offset=s*(.48+Math.random()*.18),fx=x+Math.cos(angle)*offset,fz=z+Math.sin(angle)*offset,fs=s*(.24+Math.random()*.12);ellipsoid(fx,groundY(fx,fz)+fs*.34,fz,fs,fs*.48,fs*.72,c.map(v=>v*(.82+Math.random()*.18)),2,5);meta.rockFragments++;}meta.rocks+=36;}
 for(let i=0;i<250;i++){let ang=Math.random()*Math.PI*2,dist=9+Math.random()*48,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7)x+=(x<0?-1:1)*7;for(let j=0;j<7;j++)blade(x+(Math.random()-.5)*.55,z+(Math.random()-.5)*.55,.28+Math.random()*.72,.035+Math.random()*.06,Math.random()*Math.PI*2,[.12+Math.random()*.07,.22+Math.random()*.10,.10+Math.random()*.05]);meta.grass+=21;}
 for(let i=0;i<160;i++){const x=(Math.random()-.5)*110,z=20-Math.random()*205,size=.035+Math.random()*.075,shade=.72+Math.random()*.28;ellipsoid(x,groundY(x,z)+size*.55,z,size*1.5,size*.55,size,[.29*shade,.28*shade,.22*shade],2,5);meta.groundDetail++;}
 seg.c0=a.length/11;for(let i=0;i<13;i++){let x=(Math.random()-.5)*130,y=18+Math.random()*13,z=-55-Math.random()*100;for(let j=0;j<4;j++)ball(x+(j-1.5)*2.4,y,z,2.6,[.80,.86,.9],9,14);meta.clouds++;}
 seg.c1=a.length/11;for(let i=0;i<9;i++){let x=(i-4)*5;box(x,.7,-24,.14,1.4,.14,[.42,.44,.38]);box(x,.16,-24,.9,.2,.5,[.32,.35,.30]);}
 seg.b0=a.length/11;forestBlockers=blockers.slice();buildBurnt();burntBlockers=blockers.slice(forestBlockers.length);blockers.length=forestBlockers.length;
}
build();const env=a.length/11,buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
const stride=44,envData=new Float32Array(a);// 2026-12-16: 大型爆発の複数同時描画で一時頂点が増えるため、動的描画領域を1MBから8MBへ拡張。
gl.bufferData(gl.ARRAY_BUFFER,envData.byteLength+8388608,gl.DYNAMIC_DRAW);gl.bufferSubData(gl.ARRAY_BUFFER,0,envData);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);gl.enableVertexAttribArray(L.material);gl.vertexAttribPointer(L.material,2,gl.FLOAT,false,stride,36);
function persp(f,asp,n,far){let q=1/Math.tan(f/2),nf=1/(n-far);return[q/asp,0,0,0,0,q,0,0,0,0,(far+n)*nf,-1,0,0,2*far*n*nf,0];}
function view(eye,center,right){let z=norm(sub(eye,center)),x=right||norm(cross([0,1,0],z)),y=cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-x.reduce((s,v,i)=>s+v*eye[i],0),-y.reduce((s,v,i)=>s+v*eye[i],0),-z.reduce((s,v,i)=>s+v*eye[i],0),1];}
function mult(a,b){let o=Array(16);for(let r=0;r<4;r++)for(let c=0;c<4;c++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}
function basis(o={}){let ya=(o.yaw||0)*Math.PI/180,pi=(o.pitch||0)*Math.PI/180,forward=[Math.sin(ya)*Math.cos(pi),Math.sin(pi),-Math.cos(ya)*Math.cos(pi)],right=[Math.cos(ya),0,Math.sin(ya)],player=o.player||{};const up=norm(cross(right,forward));return{eye:[player.x||0,(player.height||1.7)+(player.jumpY||0),7+(player.z||0)],forward,right,up};}
function weaponViewmodelPose(o={}){
 const ads=Math.max(0,Math.min(1,o.ads||0)),type=o.weapon||'assault';
 const sightHeight={handgun:.155,shotgun:.135,sniper:.24,assault:.35,smg:.30}[type]??.35;
 const sightZ={handgun:-.10,shotgun:-1.30,sniper:-.55,assault:-.30,smg:-.18}[type]??-.30;
 // 2026-12-16 13:54 JST: cylZ()は開始Zから-Z方向へlen全長を延ばす仕様。半長として扱った旧暫定値を修正し、各モデルの実際の銃身終端に合わせる。
 const muzzleOffsetZ={handgun:-.72,shotgun:-1.80,sniper:-2.53,assault:-1.78,smg:-.70}[type]??-1.78;
 const muzzleOffsetY={handgun:.015,shotgun:.015,sniper:.025,assault:.02,smg:.015}[type]??.02;
 const reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32;
 // 2026-12-16 10:00 JST: ADS時に武器モデルがHUDクロスヘアと中央標的を隠す問題を修正。ADS量に応じてビューモデルのみ下げる。
 // 旧処理（ADS時の武器モデル下降なし）は上記理由で未使用化。照準・射線・命中判定は変更しない。
 // const x=1.02*(1-ads),y=-.78*(1-ads)-sightHeight*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads;
 // 2026-12-16 14:42 JST: スナイパーの大型スコープがADS時に画面中央の標的を覆うため、スナイパーだけ追加で下げる。
 // 既存の共通下降量は維持し、スナイパーの光学照準器を中央視界から退避。HUD照準・カメラ・射線・命中判定は変更しない。
 const sniperClearanceDrop=type==='sniper'?.55*ads:0;
 const viewmodelDrop=.14*ads+sniperClearanceDrop;
 const x=1.02*(1-ads),y=-.78*(1-ads)-sightHeight*ads-reloadDip-viewmodelDrop,z=-2.1-(o.kick||0)*.08+.48*ads;
 return{x,y,z,type,ads,sightHeight,sightZ,viewmodelDrop,muzzleZ:z+muzzleOffsetZ,muzzleY:y+muzzleOffsetY};
}
function viewmodelWorldPoint(local,o={}){
 const b=basis(o),baseFov=o.baseFov||o.fov||90,currentFov=o.fov||baseFov;
 // The viewmodel keeps baseFov while the world camera narrows during ADS; compensate so projected muzzle coordinates remain registered to the rendered model.
 const screenScale=Math.tan(currentFov*Math.PI/360)/Math.tan(baseFov*Math.PI/360);
 return b.eye.map((value,index)=>value+b.right[index]*local[0]*screenScale+b.up[index]*local[1]*screenScale+b.forward[index]*(-local[2]));
}
function inspectionTransform(local,inspect){
 const amount=Math.max(0,Math.min(1,inspect||0));
 if(amount<=0)return local;
 const angle=amount*.52,ca=Math.cos(angle),sa=Math.sin(angle),px=local[0]-.72,pz=local[2]+1.15;
 return[.72+px*ca+pz*sa+amount*.10,local[1]+amount*.10,-1.15-px*sa+pz*ca+amount*.12];
}

function pointFromScreen(x,y,depth,o={}){let b=basis(o),w=o.width||innerWidth,h=o.height||innerHeight,t=Math.tan((o.fov||90)*Math.PI/360),nx=(x/w*2-1),ny=(1-y/h*2);return b.eye.map((v,i)=>v+b.forward[i]*depth+b.right[i]*nx*depth*t+b.up[i]*ny*depth*t*h/w);}
function projectPoint(point,o={}){let b=basis(o),rel=point.map((v,i)=>v-b.eye[i]),depth=rel.reduce((s,v,i)=>s+v*b.forward[i],0),w=o.width||innerWidth,h=o.height||innerHeight,t=Math.tan((o.fov||90)*Math.PI/360);if(depth<=.05)return{x:NaN,y:NaN,depth,visible:false};let rx=rel.reduce((s,v,i)=>s+v*b.right[i],0),uy=rel.reduce((s,v,i)=>s+v*b.up[i],0),x=w/2+rx/depth*w/(2*t),y=h/2-uy/depth*w/(2*t);return{x,y,depth,visible:x>=-100&&x<=w+100&&y>=-100&&y<=h+100};}
function isOccluded(point,o={}){const eye=basis(o).eye,d=point.map((v,i)=>v-eye[i]),len2=d.reduce((s,v)=>s+v*v,0);for(const q of blockers){const rel=[q.x-eye[0],q.y-eye[1],q.z-eye[2]],u=rel.reduce((s,v,i)=>s+v*d[i],0)/len2;if(u<=0||u>=.985)continue;const dx=rel.map((v,i)=>v-u*d[i]);if(dx.reduce((s,v)=>s+v*v,0)<q.r*q.r)return true;}return false;}
// 2026-12-21 夜空: 月と星はワールド固定方向（カメラ位置にのみ追従し、視点回転では動かない）。
const MOON_DIR=(()=>{const v=[-.40,.30,-.86],l=Math.hypot(...v);return v.map(x=>x/l);})();
let starVerts=null;
function skyDisc(out,c,right,up,r,col,seg){const cl=Math.hypot(...c),n=c.map(x=>-x/cl);// 法線は原点(観測者)向き。material.x<0 は空オブジェクト(フォグなし)
 for(let i=0;i<seg;i++){const t=i*2*Math.PI/seg,u=(i+1)*2*Math.PI/seg;out.push(c[0],c[1],c[2],n[0],n[1],n[2],col[0],col[1],col[2],-1,0);for(const k of [t,u]){const q=c.map((x,j)=>x+(right[j]*Math.cos(k)+up[j]*Math.sin(k))*r);out.push(q[0],q[1],q[2],n[0],n[1],n[2],col[0],col[1],col[2],-1,0);}}}
function skyBasis(d){let right=[-d[2],0,d[0]];const rl=Math.hypot(right[0],right[2]);right=[right[0]/rl,0,right[2]/rl];
 const cr=[right[1]*d[2]-right[2]*d[1],right[2]*d[0]-right[0]*d[2],right[0]*d[1]-right[1]*d[0]],ul=Math.hypot(...cr);return{right,up:cr.map(x=>x/ul)};}
function buildStars(){const out=[];let seed=20261221;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};let n=0;
 for(let i=0;i<260;i++){const az=rnd()*2*Math.PI,el=.04+Math.asin(rnd())*.98,h=Math.cos(el),d=[Math.cos(az)*h,Math.sin(el),Math.sin(az)*h],{right,up}=skyBasis(d);
  const size=.35+rnd()*rnd()*1.0,b=.55+rnd()*.45,tint=rnd()<.25?[.8,.88,1]:rnd()<.3?[1,.93,.8]:[1,1,1];
  skyDisc(out,d.map(x=>x*300),right,up,size,tint.map(x=>x*b),4);n++;}
 meta.stars=n;return new Float32Array(out);}
function drawNightSky(eye){if(!starVerts)starVerts=buildStars();
 const mc=MOON_DIR.map((x,j)=>eye[j]+x*298),hc=MOON_DIR.map((x,j)=>eye[j]+x*306),{right,up}=skyBasis(MOON_DIR);// ハローは月より奥(306)に置き、同一平面のZファイティングを避ける
 const stars=Float32Array.from(starVerts);for(let i=0;i<stars.length;i+=11){stars[i]+=eye[0];stars[i+1]+=eye[1];stars[i+2]+=eye[2];}
 const halo=[],moon=[];skyDisc(halo,hc,right,up,31,[.20,.26,.42],40);skyDisc(moon,mc,right,up,13,[.93,.94,.86],40);
 gl.enable(gl.DEPTH_TEST);let at=envData.byteLength;
 const draw=(arr,em)=>{const f=arr instanceof Float32Array?arr:new Float32Array(arr);gl.bufferSubData(gl.ARRAY_BUFFER,at,f);gl.uniform3f(L.emissive,em[0],em[1],em[2]);gl.drawArrays(gl.TRIANGLES,at/stride,f.length/11);at+=f.byteLength;};
 gl.uniform1f(L.lightGain,0);// 空オブジェクトは月光の陰影を受けず、発光のみで描く
 draw(halo,[.05,.07,.13]);draw(stars,[.55,.58,.72]);draw(moon,[1.25,1.25,1.1]);
 gl.uniform3f(L.emissive,0,0,0);gl.uniform1f(L.lightGain,nightGain);meta.moon=true;meta.nightSky=true;}
// 2026-12-21 ゾンビの関節リグ。描画(drawZombie)と当たり判定(index.htmlのhumanRegions)が同じ姿勢計算を共有する。
// 座標は足元を原点とするローカル座標（+zが前方、+yが上）。yaw回転とワールド位置は呼び出し側で適用する。
function zombieRig(t){const z=t.zombie,v=z.variant,fade=Math.max(.015,Math.min(1,t.alpha)),s=v.build*fade,ph=z.walkPhase,run=z.runner?1:0,state=z.state;
 const fall=state==='dying'?Math.min(1,z.dyingT/z.dyingDuration):0,stag=state==='stun'?.9:z.stagger>0?Math.min(1,z.stagger/.18):0,att=state==='attack'?Math.sin(Math.PI*Math.min(1,z.stateT/z.attackLength)):0;
 const turn=Math.max(-1,Math.min(1,z.turnVel/3)),idle=(1-fall)*(1-Math.min(1,Math.abs(turn)*2)),sw=Math.sin(z.idleT*1.6),lean=.14+.16*run+.30*att-.30*stag+.035*sw*idle,amp=(.5+.3*run)*(1-fall),hipY=.95,cl=Math.cos(lean),sl=Math.sin(lean),th=-fall*Math.PI/2*.98,cf=Math.cos(th),sf=Math.sin(th);
 const fl=q=>[q[0],q[1]*cf-q[2]*sf+.13*fall,q[1]*sf+q[2]*cf],lt=(x,y,zz)=>{const dy=y-hipY;return[x+turn*.12*dy+.03*Math.sin(z.idleT*1.1)*idle*dy,hipY+dy*cl-zz*sl,dy*sl+zz*cl];};
 const U=(x,y,zz)=>fl(lt(x,y,zz)).map(c=>c*s),Lw=(x,y,zz)=>fl([x,y,zz]).map(c=>c*s);
 const dir=(a)=>[0,-Math.cos(a),Math.sin(a)],add=(A,B,k)=>[A[0]+B[0]*k,A[1]+B[1]*k,A[2]+B[2]*k];
 const arms=[-1,1].map(side=>{const sh=[side*.26,1.43,0],a1=1.15+.22*att+.12*Math.sin(ph+(side>0?.8:2.4))*(1-fall)+.5*stag*-1,a2=a1+.35,el=add(sh,dir(a1),.30),ha=add(el,dir(a2),.28);el[0]+=side*.03;ha[0]+=side*.04;
  return{side,sh:U(...sh),el:U(...el),ha:U(...ha),hit:{c:U((sh[0]+ha[0])/2,(sh[1]+ha[1])/2,(sh[2]+ha[2])/2),rx:.10*s,ry:(Math.abs(ha[1]-sh[1])/2+.08)*s,rz:(Math.abs(ha[2]-sh[2])/2+.08)*s}};});
 const legs=[-1,1].map(side=>{const hip=[side*.10,hipY,0],sw=Math.sin(ph+(side>0?0:Math.PI)),a1=.55*amp*sw,flex=Math.max(0,Math.sin(ph+(side>0?0:Math.PI)+.8))*.9*amp*1.2,a2=a1-flex,kn=add(hip,dir(a1),.46),an=add(kn,dir(a2),.46);
  return{side,hip:Lw(...hip),kn:Lw(...kn),an:Lw(...an),foot:Lw(an[0],an[1]-.04,an[2]+.07),hit:{c:Lw((hip[0]+an[0])/2,(hip[1]+an[1])/2,(hip[2]+an[2])/2),rx:.11*s,ry:(Math.abs(an[1]-hip[1])/2+.06)*s,rz:(Math.abs(an[2]-hip[2])/2+.10)*s}};});
 return{s,fall,head:{c:U(0,1.62,.03),r:.115*s},torso:{c:U(0,1.20,0),rx:.21*s,ry:.31*s,rz:.13*s},pelvis:Lw(0,.95,0),neck:[U(0,1.46,.01),U(0,1.56,.025)],arms,legs};}
function zSeg(A,B,r0,r1,col){const d=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],len=Math.hypot(...d),u=d.map(x=>x/len),ref=Math.abs(u[1])<.9?[0,1,0]:[1,0,0],e0=cross(u,ref),l0=Math.hypot(...e0),e1=e0.map(x=>x/l0),e2=cross(u,e1);
 const ring=(C,r)=>Array.from({length:8},(_,i)=>{const a=i*Math.PI/4,cs=Math.cos(a)*r,sn=Math.sin(a)*r;return P(C[0]+e1[0]*cs+e2[0]*sn,C[1]+e1[1]*cs+e2[1]*sn,C[2]+e1[2]*cs+e2[2]*sn);}),R0=ring(A,r0),R1=ring(B,r1);
 for(let i=0;i<8;i++){const j=(i+1)%8;quad(R0[i],R0[j],R1[j],R1[i],col);}}
const ZLOD_DIST=22;// 2026-12-21 遠距離(22m超)・低品質ではゾンビの小ディテール(目・口・髪・血痕・顎)を省き、頂点数を削減する
const ZSKIN=[[.52,.60,.45],[.60,.60,.49],[.46,.55,.48],[.58,.52,.44]],ZSHIRT=[[.34,.14,.12],[.16,.23,.34],[.36,.34,.29],[.12,.27,.16],[.40,.28,.14],[.23,.23,.26]],ZPANTS=[[.12,.14,.21],[.21,.19,.14],[.09,.10,.11],[.25,.27,.33]];
function drawZombie(t,p,lod){const rig=zombieRig(t),v=t.zombie.variant,bp=t.zombie.boss|0,at=q=>[p[0]+q[0],p[1]+q[1],p[2]+q[2]],s=rig.s,
 BOSSC=bp?[[[.42,.44,.47],[.20,.21,.24],[.12,.12,.14]],[[.50,.30,.52],[.30,.12,.30],[.16,.08,.18]],[[.17,.12,.12],[.10,.06,.06],[.06,.04,.04]]][bp-1]:null,
 skin=bp?BOSSC[0]:ZSKIN[Math.floor(v.skin*4)%4],shirt=bp?BOSSC[1]:ZSHIRT[Math.floor(v.cloth*6)%6],pants=bp?BOSSC[2]:ZPANTS[Math.floor((v.cloth*37%1)*4)%4],skinDark=skin.map(x=>x*.72),shoe=[.07,.065,.06],blood=[.30,.03,.03];
 ellipsoid(p[0],groundY(p[0],p[2])+.024,p[2],.5*s,.012,.28*s,[.105,.12,.095],2,12);meta.targetShadows++;
 targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
 const E=(c,rx,ry,rz,col,la=6,lo=9)=>{const q=at(c);ellipsoid(q[0],q[1],q[2],rx*s,ry*s,rz*s,col,la,lo);};
 // 胴体・骨盤・首・頭
 E(rig.pelvis,.17,.11,.11,pants);
 {const q=at(rig.torso.c);ellipsoid(q[0],q[1],q[2],rig.torso.rx,rig.torso.ry,rig.torso.rz,shirt,lod?5:7,lod?7:10);
  if(!lod){ellipsoid(q[0]+(v.skin>.5?.07:-.08)*s,q[1]+.02*s,q[2]+.115*s,.07*s,.10*s,.025*s,blood,4,6);// 控えめな血痕
  ellipsoid(q[0],q[1]-.27*s,q[2]+.005*s,.19*s,.07*s,.115*s,pants.map(x=>x*1.15),4,8);}}// 裾の破れ/ベルト付近
 zSeg(at(rig.neck[0]),at(rig.neck[1]),.05*s,.045*s,skinDark);
 {const q=at(rig.head.c),r=rig.head.r;ball(q[0],q[1],q[2],r,skin,lod?5:8,lod?8:12);if(!lod){ellipsoid(q[0],q[1]-.035*s,q[2]+.03*s,.085*s,.07*s,.085*s,skinDark,4,8);// 顎
  ellipsoid(q[0],q[1]+.05*s,q[2]-.025*s,.115*s,.07*s,.105*s,[.07,.06,.05].map(x=>x*(.7+v.skin*.9)),4,8);// 髪(個体差)
  for(const sd of [-1,1])ball(q[0]+sd*.045*s,q[1]+.015*s,q[2]+.1*s,.017*s,[.95,.88,.42],4,6);// 濁った目
  ellipsoid(q[0],q[1]-.05*s,q[2]+.105*s,.04*s,.012*s,.012*s,[.06,.02,.02],3,6);}}// 口
 // 腕: 袖(上腕)→素肌の前腕→手
 for(const a of rig.arms){const sh=at(a.sh),el=at(a.el),ha=at(a.ha);ball(sh[0],sh[1],sh[2],.062*s,shirt,5,8);zSeg(sh,el,.052*s,.045*s,shirt);ball(el[0],el[1],el[2],.045*s,skin,4,6);zSeg(el,ha,.042*s,.034*s,skin);ellipsoid(ha[0],ha[1]-.01*s,ha[2]+.02*s,.04*s,.03*s,.06*s,skinDark,4,7);}
 // 脚: ズボン→（個体により）裸の下腿→靴
 for(const l of rig.legs){const hp=at(l.hip),kn=at(l.kn),an=at(l.an),ft=at(l.foot);ball(hp[0],hp[1],hp[2],.08*s,pants,5,8);zSeg(hp,kn,.078*s,.062*s,pants);ball(kn[0],kn[1],kn[2],.062*s,pants,4,6);zSeg(kn,an,.06*s,.045*s,v.cloth>.55?skinDark:pants);ellipsoid(ft[0],ft[1],ft[2],.055*s,.045*s,.13*s,shoe,4,8);}
 if(bp){const T=at(rig.torso.c),H=at(rig.head.c),hr=rig.head.r,steel=[.55,.57,.62],bone=[.88,.84,.70],glow=[1,.45,.06],sp=(A,B,r0)=>zSeg(A,B,r0*s,.004*s,bone);
  if(bp===1){// ブルート: 鉄板の肩当て・胸当て・鉄兜
   for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.04*s,q[1]+.05*s,q[2],.15*s,.08*s,.14*s,steel,5,8);}
   ellipsoid(T[0],T[1]+.03*s,T[2]+.09*s,.2*s,.26*s,.07*s,[.38,.40,.44],5,8);ellipsoid(T[0],T[1]-.1*s,T[2]+.14*s,.12*s,.03*s,.03*s,[.7,.6,.2],3,6);
   ellipsoid(H[0],H[1]+.04*s,H[2]-.01*s,hr*1.12,hr*.8,hr*1.1,steel,5,9);zSeg([H[0],H[1]+.02*s,H[2]+hr*.9],[H[0],H[1]-.1*s,H[2]+hr*.95],.012*s,.012*s,[.1,.1,.1]);}
  else if(bp===2){// ミュータント: 紫の肌・背中と肩の骨棘・肥大した拳・寄生瘤
   for(const a of rig.arms){const q=at(a.sh),h=at(a.ha);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.16*s,q[1]+.26*s,q[2]-.05*s],.035);ellipsoid(h[0],h[1]-.02*s,h[2]+.03*s,.1*s,.09*s,.13*s,skin.map(x=>x*.85),5,8);}
   for(let i=0;i<4;i++)sp([T[0],T[1]+.2*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.27*s],.03);
   ellipsoid(T[0]-.12*s,T[1]+.05*s,T[2]+.1*s,.1*s,.09*s,.06*s,[.62,.2,.45],4,7);ellipsoid(H[0]+.07*s,H[1]+.02*s,H[2]+.06*s,.06*s,.06*s,.05*s,[.62,.2,.45],4,7);
   for(const sd of [-1,1])ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.026*s,[.9,.95,.3],4,6);}
  else{// バーサーカー: 黒焦げの肌・燃える亀裂・巨大な角・赤熱する目
   for(const sd of [-1,1]){zSeg([H[0]+sd*hr*.5,H[1]+hr*.7,H[2]],[H[0]+sd*hr*1.5,H[1]+hr*1.5,H[2]-hr*.1],.05*s,.02*s,bone);zSeg([H[0]+sd*hr*1.5,H[1]+hr*1.5,H[2]-hr*.1],[H[0]+sd*hr*1.3,H[1]+hr*2.5,H[2]+hr*.3],.02*s,.004*s,bone);ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.032*s,[1,.7,.15],4,6);}
   for(const a of rig.arms){const q=at(a.sh);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.18*s,q[1]+.3*s,q[2]-.06*s],.04);}
   for(let i=0;i<3;i++)sp([T[0],T[1]+.18*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.3*s],.035);
   for(const [dx,dy,rx,ry] of [[0,.1,.015,.2],[-.1,0,.012,.14],[.1,-.05,.012,.16],[0,-.15,.02,.1]])ellipsoid(T[0]+dx*s,T[1]+dy*s,T[2]+.125*s,rx*s,ry*s,.01*s,glow,3,6);
   ellipsoid(H[0],H[1]-.05*s,H[2]+.1*s,.05*s,.012*s,.012*s,glow,3,6);}}
 targetFrame=null;}
// 2026-12-21 ゾンビモードの陣地小物（夜のみ・見た目専用で判定/遮蔽なし）: 陣地外周の木柵と、周囲の墓石。AIM練習(昼)では描かない。
function yardProps(o){const q=o.boundary,zo=7,x0=q.x0-.6,x1=q.x1+.6,z0=zo+q.z0-.6,z1=zo+q.z1+.6,wood=[.20,.15,.11],wood2=[.15,.11,.08],stone=[.30,.32,.36],moss=[.17,.24,.16];let n=0;
 const post=(x,z)=>{const g=groundY(x,z);box(x,g+.45,z,.09,.9,.09,wood);n++;};
 const rail=(ax,az,bx,bz)=>{const g=groundY((ax+bx)/2,(az+bz)/2),w=Math.abs(bx-ax)||.05,d=Math.abs(bz-az)||.05;for(const h of [.38,.72])box((ax+bx)/2,g+h,(az+bz)/2,w,.06,d,wood2);};
 for(let x=x0;x<=x1+1e-6;x+=1){post(x,z0);post(x,z1);}for(let z=z0+1;z<z1-1e-6;z+=1){post(x0,z);post(x1,z);}
 rail(x0,z0,x1,z0);rail(x0,z1,x1,z1);rail(x0,z0,x0,z1);rail(x1,z0,x1,z1);
 const cx=(q.x0+q.x1)/2,cz=zo+(q.z0+q.z1)/2;
 for(let i=0;i<16;i++){const ang=i*2.399963,rad=9.5+(i%5)*1.1,x=cx+Math.sin(ang)*rad,z=cz+Math.cos(ang)*rad,g=groundY(x,z),h=.55+.18*(i%3),w=.38+.06*(i%2);
  box(x,g+h/2,z,w,h,.1,i%4===0?moss:stone);ellipsoid(x,g+h,z,w/2,.11,.05,i%4===0?moss:stone,3,8);box(x,g+.04,z,w+.2,.08,.32,[.11,.12,.1]);n+=3;}
 meta.yardProps=n;}
// 2026-12-21 木の柵: 陣地境界(青枠)の上に支柱と2段の横木を並べる。ゾンビが取り付いて攻撃している付近は横木が外れて垂れ下がる。
function drawFence(o){const q=o.boundary;if(!q)return;const zoff=7,x0=q.x0,x1=q.x1,z0=zoff+q.z0,z1=zoff+q.z1,brk=(o.fence&&o.fence.breaks)||[],col=[.33,.22,.12],dark=[.22,.14,.08],first=a.length,N=8,segs=[];
 const hit=(x,z)=>{for(const p of brk){const dx=p[0]-x,dz=p[1]-z;if(dx*dx+dz*dz<2.6)return true;}return false;},gy=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);
 for(const [ax,az,bx,bz] of [[x0,z0,x1,z0],[x1,z0,x1,z1],[x1,z1,x0,z1],[x0,z1,x0,z0]])for(let i=0;i<N;i++)segs.push([ax+(bx-ax)*i/N,az+(bz-az)*i/N,ax+(bx-ax)*(i+1)/N,az+(bz-az)*(i+1)/N]);
 for(const [px,pz,nx,nz] of segs){const g=gy(px,pz),g2=gy(nx,nz),mx=(px+nx)/2,mz=(pz+nz)/2;
  cyl(px,g+.55,pz,.07,1.1,col);
  if(hit(mx,mz)){branch(px,g+.95,pz,nx,g2+.22,nz,.045,dark);branch(px,g+.55,pz,mx,g+.08,mz,.045,dark);}
  else{branch(px,g+.95,pz,nx,g2+.95,nz,.045,col);branch(px,g+.55,pz,nx,g2+.55,nz,.045,col);}}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);a.length=first;}}
function drawBoundary(o){const q=o.boundary;if(!q)return;const zoff=7,pts=[[q.x0,zoff+q.z0],[q.x1,zoff+q.z0],[q.x1,zoff+q.z1],[q.x0,zoff+q.z1]],v=[];for(let i=0;i<4;i++){const p=pts[i],n=pts[(i+1)%4],h=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);for(const [x,z] of [p,n])v.push(x,h(x,z)+.09,z,0,1,0,.24,.95,1,.82,.04);}gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,new Float32Array(v));gl.enable(gl.DEPTH_TEST);gl.lineWidth(2);gl.drawArrays(gl.LINES,env,v.length/11);}
function drawTracers(o,cameraBasis){
 const traces=Array.isArray(o.tracers)?o.tracers:[];
 if(!traces.length)return;
 const first=a.length;
 let strongest=0;
 for(let ti=Math.max(0,traces.length-30);ti<traces.length;ti++){
  const trace=traces[ti];
  if(!trace||!Array.isArray(trace.start)||!Array.isArray(trace.end))continue;
  const life=Math.max(0,Math.min(1,(trace.life||0)/(trace.maxLife||.12)));
  if(life<=0)continue;
  strongest=Math.max(strongest,life);
  const direction=norm(sub(trace.end,trace.start));
  let side=cross(direction,cameraBasis.up),sideLength=Math.hypot(...side);
  side=sideLength<1e-5?cameraBasis.right:side.map(value=>value/sideLength);
  const width=.004+life*.007;
  const p0=trace.start.map((value,index)=>value+side[index]*width);
  const p1=trace.start.map((value,index)=>value-side[index]*width);
  const p2=trace.end.map((value,index)=>value-side[index]*width*.35);
  const p3=trace.end.map((value,index)=>value+side[index]*width*.35);
  withMaterial(.24,.03,()=>quad(p0,p1,p2,p3,[1,.76,.30]));
 }
 if(a.length>first){
  const count=a.length-first;
  for(let i=0;i<count;i++)tracerBuffer[i]=a[first+i];
  const data=tracerBuffer.subarray(0,count);
  gl.uniform3f(L.emissive,1.15*strongest,.62*strongest,.13*strongest);
  gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);
  gl.drawArrays(gl.TRIANGLES,env,data.length/11);
  gl.uniform3f(L.emissive,0,0,0);
  a.length=first;
 }
}

// 2026-12-16 16:xx JST: 命中時の視認性・爽快感を高めるため、旧小型火球演出を大規模3D爆発へ拡張。
function drawHitExplosions(o){
 const effects=Array.isArray(o.explosions)?o.explosions.slice(-8):[];meta.hitExplosionDraws=0;targetFrame=null;
 if(!effects.length)return;
 const first=a.length;let strength=0;
 for(const effect of effects){
  if(!effect||!Array.isArray(effect.position)||effect.position.length!==3)continue;
  const life=Math.max(0,Math.min(1,(effect.life||0)/(effect.maxLife||.9)));if(life<=0)continue;
  const progress=1-life,center=effect.position,base=Math.max(.55,effect.radius||1.0),radius=base*(.8+progress*4.2),fade=life;
  strength=Math.max(strength,fade);
  withMaterial(.34,.025,()=>{
   // 高温の中心火球と外側の橙色火炎層
   ball(center[0],center[1],center[2],radius*.34,[1,.19,.012],9,14);
   ball(center[0],center[1],center[2],radius*.22,[1,.48,.025],8,12);
   ball(center[0],center[1],center[2],radius*.105,[1,.91,.34],7,11);
   // 外周へ走る3層の衝撃波リング
   for(let ring=0;ring<3;ring++){
    const ringRadius=radius*(.72+ring*.19),ringY=center[1]+(ring-1)*radius*.10;
    for(let i=0;i<32;i++){
     const a0=i*Math.PI*2/32,a1=(i+1)*Math.PI*2/32;
     const p0=[center[0]+Math.cos(a0)*ringRadius,ringY,center[2]+Math.sin(a0)*ringRadius];
     const p1=[center[0]+Math.cos(a1)*ringRadius,ringY,center[2]+Math.sin(a1)*ringRadius];
     branch(p0[0],p0[1],p0[2],p1[0],p1[1],p1[2],Math.max(.012,base*.025*fade),ring===0?[1,.78,.20]:[1,.34,.035]);
    }
   }
   // 24方向へ飛び散る長い火花・燃焼片
   for(let i=0;i<24;i++){
    const y=1-2*(i+.5)/24,angle=i*2.39996323,h=Math.sqrt(Math.max(0,1-y*y)),dir=[Math.cos(angle)*h,y,Math.sin(angle)*h];
    const reach=radius*(.82+((i%5)*.16)),end=center.map((v,k)=>v+dir[k]*reach),start=center.map((v,k)=>v+dir[k]*radius*.16);
    branch(start[0],start[1],start[2],end[0],end[1],end[2],Math.max(.006,base*.035*fade),i%4===0?[1,1,.55]:i%3===0?[1,.72,.12]:[1,.30,.018]);
    const tip=center.map((v,k)=>v+dir[k]*reach*.92);
    ball(tip[0],tip[1],tip[2],Math.max(.025,base*.035*fade),[1,.62,.12],4,6);
   }
   // 上昇する複数の黒煙塊
   for(let i=0;i<9;i++){
    const angle=i*2.39996323+progress*.8,spread=radius*(.20+(i%3)*.12),x=center[0]+Math.cos(angle)*spread,z=center[2]+Math.sin(angle)*spread,y=center[1]+radius*(.24+progress*.55+(i%4)*.08);
    const smoke=base*(.13+progress*.11);
    ellipsoid(x,y,z,smoke*1.25,smoke*1.55,smoke,[.19,.19,.17],5,7);
   }
   // 地面方向へ広がる熱・土煙の輪
   for(let i=0;i<18;i++){
    const angle=i*Math.PI*2/18,dist=radius*(.48+progress*.16),x=center[0]+Math.cos(angle)*dist,z=center[2]+Math.sin(angle)*dist,y=center[1]-radius*.18;
    ellipsoid(x,y,z,base*.13,base*.075,base*.13,[.30,.22,.13],3,6);
   }
  });
  meta.hitExplosionDraws++;
 }
 if(a.length>first){
  const data=new Float32Array(a.slice(first));
  gl.uniform3f(L.emissive,4.8*strength,2.0*strength,.32*strength);
  gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);
  gl.uniform3f(L.emissive,0,0,0);a.length=first;
 }
}

function render(o){let q=o.quality||'standard',cap=q==='low'?1:q==='high'?2:1.5,d=Math.min(devicePixelRatio||1,cap),w=Math.floor(innerWidth*d),h=Math.floor(innerHeight*d);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);
 let b=basis(o),eye=b.eye,center=eye.map((v,i)=>v+b.forward[i]*20),fov=2*Math.atan(Math.tan((o.fov||68)*Math.PI/360)/(w/h)),m=mult(persp(fov,w/h,.1,420),view(eye,center,b.right));gl.uniformMatrix4fv(L.m,false,m);gl.uniform3f(L.cameraPos,eye[0],eye[1],eye[2]);meta.nightSky=!!o.night;const map=o.map==='burnt'?'burnt':'forest';meta.map=map;if(map!==curMap){blockers.length=0;blockers.push(...(map==='burnt'?burntBlockers:forestBlockers));curMap=map;}if(o.night){// 2026-12-21 ゾンビモード専用の夜間ライティング。月明かりは弱い方向光、環境光は青暗く、フォグは暗い夜色。
 gl.uniform3f(L.sunDirection,...MOON_DIR);gl.uniform3f(L.skyAmbient,.17,.21,.34);gl.uniform3f(L.groundAmbient,.075,.085,.12);gl.uniform3f(L.sunColor,.42,.52,.78);gl.uniform3f(L.fog,.06,.085,.15);nightGain=.30;
  if(map==='burnt'){gl.uniform3f(L.skyAmbient,.36,.28,.30);gl.uniform3f(L.groundAmbient,.22,.145,.11);gl.uniform3f(L.sunColor,.66,.52,.62);gl.uniform3f(L.fog,.17,.085,.055);nightGain=.52;}// 焼野原: 炎の照り返しで明るく暖色
  gl.uniform1f(L.lightGain,nightGain);}
 else{gl.uniform3f(L.sunDirection,-.42,.88,.24);gl.uniform3f(L.skyAmbient,.48,.58,.72);gl.uniform3f(L.groundAmbient,.22,.20,.15);gl.uniform3f(L.sunColor,1.0,.91,.76);gl.uniform3f(L.fog,.62,.72,.78);gl.uniform1f(L.lightGain,1.0);}
 gl.uniform1f(L.weaponPass,0);gl.uniform3f(L.emissive,0,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,buf);if(map==='burnt'){for(const[s,e]of[[seg.g1,seg.g2],[seg.c0,seg.c1],[seg.b0,env]])gl.drawArrays(gl.TRIANGLES,s,e-s);drawFires(o);}else gl.drawArrays(gl.TRIANGLES,0,seg.b0);drawBoundary(o);if(o.fence)drawFence(o);if(o.night)drawNightSky(eye);
 // 2026-12-15: 旧的平板標的・支柱・同心円描画は、人型3D標的への置換で不要。
 /*
 a.length=0;for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,k=projectPoint(p,o);if(!k.visible)continue;targetFrame={x:p[0],y:p[1],z:p[2],yaw:Math.atan2(basis(o).eye[0]-p[0],basis(o).eye[2]-p[2])};const ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),fade=Math.max(.015,Math.min(1,t.alpha??1)),hh=r*2.5*fade,ww=r*2.65*fade,by=p[1]-hh/2,shade=[.12,.13,.11],board=t.kind==='steel'?[.43,.46,.48]:[.48,.47,.39];quad(P(p[0]-r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]-r*.62*fade),P(p[0]+r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]+r*.62*fade),shade);box(p[0],ground+(by-ground)/2,p[2],.075*fade,Math.max(.01,by-ground),.075*fade,[.24,.25,.23]);box(p[0],by+hh/2,p[2],ww,hh,.10*fade,board);box(p[0],ground+.09*fade,p[2],r*1.5*fade,.16*fade,r*.75*fade,[.27,.28,.25]);box(p[0]-ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);box(p[0]+ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);
   for(const side of [-1,1]){let zz=p[2]+side*.056*fade;discXY(p[0],p[1],zz,r*.98*fade,[.18,.19,.17]);discXY(p[0],p[1],zz+side*.001*fade,r*.66*fade,[.69,.68,.59]);discXY(p[0],p[1],zz+side*.002*fade,r*.33*fade,[.16,.17,.15]);for(const hit of t.marks||[])discXY(p[0]+hit.dx*r*fade,p[1]+hit.dy*r*fade,zz+side*.004*fade,r*.055*fade,[.055,.06,.055]);}
   billboardHpBar(p[0],p[1]+r*1.55*fade,p[2],r,t.trackHp,t.trackHpMax,fade,b);
 targetFrame=null;}
 */
 // Heads and torsos are separate world-space meshes; local vertical dimensions are shared with humanRegions().
 meta.targetShadows=0;meta.yardProps=0;meta.zombieLod=0;
 a.length=0;if(o.night&&o.boundary)yardProps(o);for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,projection=projectPoint(p,o);if(!projection.visible)continue;if(t.targetType==='zombie'){drawZombie(t,p,projection.depth>ZLOD_DIST||o.quality==='low');meta.zombieLod+=projection.depth>ZLOD_DIST||o.quality==='low'?1:0;continue;}const targetGround=groundY(p[0],p[2]);ellipsoid(p[0],targetGround+.024,p[2],r*.62,.012,r*.25,[.105,.12,.095],2,12);meta.targetShadows++;
   const shape=t.humanShape||{height:1.7,headCenter:.90,bodyCenter:.38,headRadius:.10,torsoWidth:.32,torsoHeight:.78,torsoDepth:.18,crouchHeadDrop:.22,crouchBodyDrop:.08,crouchTorsoShorten:.34},fade=Math.max(.015,Math.min(1,t.alpha??1)),motion=t.humanMotion||{},crouch=Math.max(0,Math.min(1,motion.crouchBlend||0)),offset=motion.offset||0,size=shape.height*fade,ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),headR=shape.headRadius*size,torsoW=shape.torsoWidth*size,torsoH=shape.torsoHeight*size*(1-shape.crouchTorsoShorten*crouch),torsoD=shape.torsoDepth*size,bodyY=p[1]+offset+size*(shape.bodyCenter-shape.crouchBodyDrop*crouch),headY=p[1]+offset+size*(shape.headCenter-shape.crouchHeadDrop*crouch);
    const selectedColor=targetColorFromHex(o.targetColor),bodyColor=selectedColor.map(v=>Math.min(1,v*.82)),headColor=selectedColor.map(v=>Math.min(1,v*1.45));
   targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // 2026-12-15: 地面型標的の固定グレー/緑色をユーザー選択色へ置換。旧固定色は body [0.34,0.38,0.35] / head [0.66,0.68,0.62]。
   ellipsoid(p[0],bodyY,p[2],torsoW*.5,torsoH*.5,torsoD*.5,bodyColor,7,10);
   ball(p[0],headY,p[2],headR,headColor,8,12);
   const shadowR=.42*r*fade;quad(P(p[0]-shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]-shadowR*.6),P(p[0]+shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]+shadowR*.6),[.12,.14,.11]);
   // 2026-12-15: 旧2D標的相対マーク描画はワールド座標の人型着弾へ置換。
   /* for(const hit of t.marks||[])discXY(p[0]+hit.dx*r*fade,p[1]+hit.dy*r*fade,p[2]+.03*r*fade,r*.045*fade,[.055,.06,.055]); */
   targetFrame=null;for(const hit of t.marks||[])if(hit.position)ball(hit.position[0],hit.position[1],hit.position[2],r*.045*fade,[.055,.06,.055],4,6);
   billboardHpBar(p[0],headY+headR*1.8,p[2],r,t.trackHp,t.trackHpMax,fade,b);targetFrame=null;}
 for(const t of o.targets||[]){if(t.targetType!=='drone')continue;const p=t.position,k=projectPoint(p,o);if(!k.visible)continue;const droneGround=groundY(p[0],p[2]);ellipsoid(p[0],droneGround+.024,p[2],(t.radius||.43)*.78,.012,(t.radius||.43)*.32,[.105,.12,.095],2,12);meta.targetShadows++;const fade=Math.max(.05,Math.min(1,t.alpha??1)),s=fade*(t.radius||.43)/.43;targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // A compact quadcopter body, four arms and raised rotor pods are ordinary world-space meshes.
   box(p[0],p[1],p[2],.48*s,.18*s,.34*s,[.19,.23,.24]);
   box(p[0],p[1]+.11*s,p[2],.22*s,.10*s,.24*s,[.36,.40,.39]);
   for(const side of [-1,1])for(const fore of [-1,1]){const x=p[0]+side*.29*s,z=p[2]+fore*.22*s;box((p[0]+x)/2,p[1]-.015*s,(p[2]+z)/2,.42*s,.055*s,.055*s,[.28,.32,.32]);cyl(x,p[1]+.085*s,z,.125*s,.05*s,[.15,.18,.18]);ellipsoid(x,p[1]+.15*s,z,.13*s,.014*s,.03*s,[.48,.54,.51],3,8);ball(x,p[1]-.02*s,z,.045*s,side===fore?[.94,.36,.12]:[.12,.72,.88],5,8);}
   box(p[0],p[1]-.16*s,p[2],.22*s,.045*s,.16*s,[.12,.15,.16]);billboardHpBar(p[0],p[1]+(t.radius||.43)*1.35*s,p[2],t.radius||.43,t.trackHp,t.trackHpMax,s,b);targetFrame=null;}
 if(a.length){const td=new Float32Array(a);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,td);gl.drawArrays(gl.TRIANGLES,env,td.length/11);a.length=0;}drawHitExplosions(o);drawDeathFx(o);drawTracers(o,b);gl.clear(gl.DEPTH_BUFFER_BIT);
 // FPSのビューモデルはワールドカメラと分離し、旋回・上下視点移動でも画面右下に固定する
 const vmFov=2*Math.atan(Math.tan((o.baseFov||90)*Math.PI/360)/(w/h)),vm=mult(persp(vmFov,w/h,.1,420),view([0,0,0],[0,0,-1]));gl.uniformMatrix4fv(L.m,false,vm);gl.uniform3f(L.cameraPos,0,0,0);gl.uniform1f(L.weaponPass,1);
 weaponMotion=Math.max(0,Math.min(1,o.inspect||0));
 // 2026-12-16 13:52 JST: 旧siteX/siteY固定補正は照準器中心と不一致になり、ADS時に武器ごとの左右・上下ずれを発生させたため無効化。
 // 代替処理: weaponViewmodelPose()が各武器の実際のサイト中心からADS位置を算出する。
 /*
 let start=a.length,ads=o.ads||0,reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32,type=o.weapon||'assault',siteX={handgun:-.12,shotgun:0,sniper:0,assault:.18,smg:.19}[type]||0,siteY={handgun:.15,shotgun:.16,sniper:.24,assault:.23,smg:.19}[type]||.2;let x=1.02*(1-ads)-siteX*ads,y=-.78*(1-ads)-siteY*ads-.42*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads;
 */
 const pose=weaponViewmodelPose(o);let start=a.length,ads=pose.ads,type=pose.type,x=pose.x,y=pose.y,z=pose.z;
 const mat={rubber:{c:[.035,.045,.052],r:.92,m:.01},polymer:{c:[.12,.15,.17],r:.76,m:.03},coated:{c:[.19,.22,.25],r:.48,m:.38},steel:{c:[.48,.53,.58],r:.24,m:.92},wood:{c:[.25,.19,.12],r:.82,m:.02},glass:{c:[.10,.22,.29],r:.16,m:.04},brass:{c:[.56,.34,.13],r:.28,m:.78}};
 const B=(px,py,pz,w,h,d,k)=>matBox(px,py,pz,w,h,d,mat[k].c,mat[k].r,mat[k].m);
 const CZ=(px,py,pz,r,len,k)=>matCylZ(px,py,pz,r,len,mat[k].c,mat[k].r,mat[k].m);
 const CY=(px,py,pz,r,h,k)=>matCyl(px,py,pz,r,h,mat[k].c,12,mat[k].r,mat[k].m);
 // 2026-12-16 13:10 JST: 旧簡易武器モデル群は、部位別roughness/metalness属性と武器固有ディテールを追加する対応で実行対象外。
 // 代替処理: 下記のmatBox/CZ/CYと武器カテゴリ別モデル定義。旧描画を復元する場合は新材質属性と頂点stride=11を維持すること。
 /*
 // 旧実装（コメントアウト保存）
 let start=a.length,ads=o.ads||0,reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32,type=o.weapon||'assault',siteX={handgun:-.12,shotgun:0,sniper:0,assault:.18,smg:.19}[type]||0,siteY={handgun:.15,shotgun:.16,sniper:.24,assault:.23,smg:.19}[type]||.2;let x=1.02*(1-ads)-siteX*ads,y=-.78*(1-ads)-siteY*ads-.42*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads,metal=[.18,.21,.22],dark=[.06,.075,.08],steel=[.42,.46,.47],wood=[.25,.19,.12];
 // Five viewmodels use distinct receiver, barrel, stock, magazine and sight silhouettes.
 if(type==='handgun'){box(x,y,z-.18,.34,.18,.48,metal);box(x,y+.11,z-.2,.3,.045,.42,steel);box(x,y+.015,z-.55,.095,.09,.34,dark);box(x,y-.20,z+.02,.19,.32,.20,dark);box(x,y-.30,z+.03,.17,.07,.14,wood);box(x+.19,y-.08,z-.29,.045,.035,.15,dark);box(x-.12,y+.15,z-.12,.035,.04,.08,steel);box(x+.12,y+.16,z-.08,.045,.045,.16,steel);}
 else if(type==='shotgun'){box(x,y,z+.03,.38,.23,.55,wood);box(x,y+.02,z-.43,.31,.18,.35,metal);box(x,y+.04,z-.95,.18,.15,.78,steel);cylZ(x-.065,y+.015,z-.88,.052,.92,dark);cylZ(x+.065,y+.015,z-.88,.052,.92,dark);box(x,y-.12,z-.44,.30,.13,.35,wood);box(x,y-.22,z+.20,.22,.28,.22,dark);box(x,y+.16,z-.20,.055,.045,.18,steel);}
 else if(type==='sniper'){box(x,y,z+.20,.36,.22,.78,wood);box(x,y+.02,z-.38,.28,.17,.50,metal);cylZ(x,y+.025,z-1.15,.052,1.38,steel);box(x,y+.23,z-.46,.09,.12,.55,dark);cyl(x,y+.24,z-.38,.125,.32,dark,12);cyl(x,y+.24,z-.70,.105,.12,steel,12);box(x,y-.26,z-.55,.045,.32,.06,steel);box(x+.14,y-.26,z-.55,.045,.32,.06,steel);box(x,y-.12,z-.24,.17,.28,.16,dark);}
 else if(type==='smg'){box(x,y,z-.08,.34,.19,.42,metal);box(x,y+.10,z-.11,.29,.045,.34,steel);box(x,y+.015,z-.53,.105,.10,.34,dark);box(x,y-.20,z+.12,.20,.34,.18,dark);box(x,y-.24,z-.38,.15,.34,.15,dark);box(x,y+.19,z-.08,.13,.075,.17,dark);box(x,y-.10,z-.27,.19,.12,.21,steel);box(x-.19,y,z-.12,.045,.09,.30,steel);box(x+.19,y,z-.12,.045,.09,.30,steel);}
 else {box(x,y,z+.18,.36,.20,.68,wood);box(x,y,z-.25,.34,.20,.45,metal);box(x,y+.02,z-.68,.22,.15,.48,steel);cylZ(x,y+.02,z-1.02,.052,.76,dark);box(x,y-.28,z-.11,.19,.38,.19,dark);box(x,y+.18,z-.27,.18,.09,.23,dark);box(x,y+.23,z-.29,.11,.06,.19,steel);box(x,y-.13,z-.48,.18,.25,.13,dark);box(x,y-.02,z-.68,.30,.12,.22,wood);box(x-.19,y+.10,z-.24,.045,.07,.38,steel);box(x+.19,y+.10,z-.24,.045,.07,.38,steel);box(x,y+.24,z-.25,.08,.08,.34,dark);box(x,y+.29,z-.25,.045,.045,.26,steel);}
 meta.weaponParts=(a.length-start)/9;const gunData=new Float32Array(a.slice(start));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,gunData);gl.drawArrays(gl.TRIANGLES,env,gunData.length/9);a.length=start;
 */
 // 2026-12-16: 既存の5カテゴリと配置・ADS位置を維持し、部位ごとにroughness/metalnessを明示。
 if(type==='handgun'){
   B(x,y,z-.18,.34,.18,.48,'coated');B(x,y+.11,z-.2,.30,.045,.42,'steel');B(x,y+.015,z-.55,.095,.09,.34,'steel');
   B(x,y-.20,z+.02,.19,.32,.20,'polymer');B(x,y-.30,z+.03,.17,.07,.14,'rubber');
   B(x+.19,y-.08,z-.29,.045,.035,.15,'rubber');B(x-.12,y+.15,z-.12,.035,.04,.08,'steel');B(x+.12,y+.16,z-.08,.045,.045,.16,'steel');
   for(let i=0;i<5;i++)B(x-.105+i*.052,y+.135,z-.30,.012,.012,.11,'rubber');
   B(x+.035,y+.142,z-.30,.075,.018,.11,'rubber');B(x,y-.105,z-.27,.12,.018,.16,'steel');
   B(x-.085,y+.19,z-.10,.045,.055,.035,'coated');B(x+.085,y+.19,z-.10,.045,.055,.035,'coated');
 }else if(type==='shotgun'){
   B(x,y,z+.03,.38,.23,.55,'wood');B(x,y+.02,z-.43,.31,.18,.35,'coated');B(x,y+.04,z-.95,.18,.15,.78,'steel');
   CZ(x-.065,y+.015,z-.88,.052,.92,'steel');CZ(x+.065,y+.015,z-.88,.052,.92,'coated');
   B(x,y-.12,z-.44,.30,.13,.35,'wood');B(x,y-.22,z+.20,.22,.28,.22,'rubber');B(x,y+.16,z-.20,.055,.045,.18,'steel');
   for(let i=0;i<6;i++)B(x-.13+i*.052,y-.045,z-.48,.014,.105,.25,'rubber');
   B(x,y+.04,z-.80,.22,.035,.07,'coated');CY(x,y+.135,z-1.30,.025,.055,'brass');
   B(x,y+.18,z-.35,.11,.035,.10,'coated');
 }else if(type==='sniper'){
   B(x,y,z+.20,.36,.22,.78,'wood');B(x,y+.02,z-.38,.28,.17,.50,'coated');CZ(x,y+.025,z-1.15,.052,1.38,'steel');
   B(x,y+.23,z-.46,.09,.12,.55,'rubber');CY(x,y+.24,z-.38,.125,.32,'rubber');CY(x,y+.24,z-.70,.105,.12,'steel');
   B(x,y-.26,z-.55,.045,.32,.06,'steel');B(x+.14,y-.26,z-.55,.045,.32,.06,'steel');B(x,y-.12,z-.24,.17,.28,.16,'polymer');
   CY(x,y+.24,z-.52,.115,.38,'coated');CY(x,y+.24,z-.86,.10,.055,'steel');CY(x,y+.24,z-.19,.11,.055,'steel');
   CY(x,y+.39,z-.55,.052,.12,'coated');CY(x,y+.24,z-.55,.074,.018,'glass');
   B(x,y+.12,z-.55,.24,.045,.36,'coated');B(x+.20,y+.02,z-.31,.06,.06,.15,'steel');
   B(x+.12,y-.10,z-.45,.045,.05,.16,'steel');
 }else if(type==='smg'){
   B(x,y,z-.08,.34,.19,.42,'coated');B(x,y+.10,z-.11,.29,.045,.34,'steel');B(x,y+.015,z-.53,.105,.10,.34,'steel');
   B(x,y-.20,z+.12,.20,.34,.18,'polymer');B(x,y-.24,z-.38,.15,.34,.15,'rubber');B(x,y+.19,z-.08,.13,.075,.17,'rubber');
   B(x,y-.10,z-.27,.19,.12,.21,'coated');B(x-.19,y,z-.12,.045,.09,.30,'steel');B(x+.19,y,z-.12,.045,.09,.30,'steel');
   for(let i=0;i<4;i++)B(x-.105+i*.07,y+.12,z-.16,.025,.018,.16,'rubber');
   B(x,y-.31,z-.30,.10,.13,.10,'polymer');B(x,y+.22,z-.12,.14,.035,.24,'coated');
   B(x,y+.30,z-.18,.18,.10,.16,'rubber');B(x,y+.30,z-.18,.12,.055,.12,'glass');
   B(x+.18,y+.015,z-.05,.035,.05,.10,'brass'); // 独立セレクター部品
 }else{
   B(x,y,z+.18,.36,.20,.68,'wood');B(x,y,z-.25,.34,.20,.45,'coated');B(x,y+.02,z-.68,.22,.15,.48,'steel');
   CZ(x,y+.02,z-1.02,.052,.76,'steel');B(x,y-.28,z-.11,.19,.38,.19,'polymer');
   B(x,y+.18,z-.27,.18,.09,.23,'rubber');B(x,y+.23,z-.29,.11,.06,.19,'steel');
   B(x,y-.13,z-.48,.18,.25,.13,'rubber');B(x,y-.02,z-.68,.30,.12,.22,'wood');
   B(x-.19,y+.10,z-.24,.045,.07,.38,'steel');B(x+.19,y+.10,z-.24,.045,.07,.38,'steel');
   B(x,y+.24,z-.25,.08,.08,.34,'rubber');B(x,y+.29,z-.25,.045,.045,.26,'steel');
   for(let i=0;i<7;i++)B(x-.15+i*.05,y+.18,z-.34,.018,.025,.16,'rubber');
   B(x+.20,y+.01,z-.22,.035,.05,.12,'brass');B(x-.19,y+.04,z-.36,.045,.07,.12,'coated');
   B(x,y+.34,z-.30,.22,.12,.20,'coated');B(x,y+.35,z-.30,.15,.075,.12,'glass');
   B(x,y+.25,z-.30,.30,.035,.20,'rubber');
 }
 // 2026-12-16 13:52 JST: 旧固定銃口Zは実際の銃身終端と一致せず、武器ごとにトレーサー始点が浮いて見えたため無効化。
 // 代替処理: weaponViewmodelPose()の武器別銃身終端オフセットを使用。
 /* const muzzleZ=({handgun:z-.76,shotgun:z-1.83,sniper:z-2.53,smg:z-.90,assault:z-1.78})[type]??(z-1.78); */
 const muzzleZ=pose.muzzleZ;
 meta.weaponParts=(a.length-start)/11;const gunData=new Float32Array(a.slice(start));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,gunData);gl.drawArrays(gl.TRIANGLES,env,gunData.length/11);a.length=start;
 const flash=Math.max(0,Math.min(1,o.flash||0));
 if(flash>.015){
   const flashStart=a.length,sz=.055+flash*.12;
   withMaterial(.22,.02,()=>{ball(x,pose.muzzleY,muzzleZ,sz,[1,.52,.12],6,9);cone(x,pose.muzzleY,muzzleZ-.055,sz*.62,.22+flash*.12,[1,.88,.42]);});
   const flashData=new Float32Array(a.slice(flashStart));
   gl.uniform3f(L.emissive,2.2*flash,1.05*flash,.22*flash);
   gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,flashData);gl.drawArrays(gl.TRIANGLES,env,flashData.length/11);
   gl.uniform3f(L.emissive,0,0,0);a.length=flashStart;
 }
 gl.uniform1f(L.weaponPass,0);weaponMotion=0;
}
// 2026-12-21 視線方向を基準にした水平方位角(rad)。0=正面、+は右。画面外の敵・被弾方向の矢印表示に使う。
function bearing(point,o){const b=basis(o),ya=(o.yaw||0)*Math.PI/180,rel=point.map((v,i)=>v-b.eye[i]);return Math.atan2(rel[0]*b.right[0]+rel[2]*b.right[2],rel[0]*Math.sin(ya)-rel[2]*Math.cos(ya));}
window.Aim3D={supported:true,render,zombieRig,bearing,pointFromScreen,projectPoint,isOccluded,isPlayerBlocked(x,z,r=.48){return blockers.some(q=>Math.hypot(x-q.x,z-q.z)<q.r+r);},cameraInfo(o={}){let b=basis(o);return{yaw:o.yaw||0,pitch:o.pitch||0,direction:b.forward,weaponAnchoredToView:true};},muzzlePoint(o={}){const pose=weaponViewmodelPose(o),local=inspectionTransform([pose.x,pose.muzzleY,pose.muzzleZ],o.inspect),alignment=1-pose.ads;return viewmodelWorldPoint([local[0]*alignment,local[1]*alignment,local[2]],o);},sightPoint(o={}){const pose=weaponViewmodelPose({...o,ads:1}),local=[pose.x,pose.y+pose.sightHeight,pose.z+pose.sightZ];return viewmodelWorldPoint(local,o);},info(){return{supported:true,renderer:'WebGL 3D',...meta,vertices:env,vertexStrideFloats:11,groundNearZ:4,groundFarZ:-318,groundHalfWidth:240};}};
})();
