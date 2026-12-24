(() => {
'use strict';
const canvas=document.getElementById('world3d'); if(!canvas)return;
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,depth:true});
if(!gl){window.Aim3D={supported:false,render(){},info(){return{supported:false}}};return;}
const V="attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute vec2 material;uniform mat4 mvp;uniform vec3 cameraPos;uniform vec3 mist;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;void main(){vec4 wp=vec4(p,1.0);gl_Position=mvp*wp;N=n;C=c;Material=material;W=p;F=material.x<0.0?0.0:clamp((length(p-cameraPos)-mist.x)/mist.y,0.0,mist.z);}";
const FP="#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";// 2026-12-21 頂点側(highp)とcameraPosの精度が食い違いリンク失敗→PBR無効になる環境があったため、フラグメントも可能ならhighpに統一
const F=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform float weaponPass;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform vec3 sunColor;uniform float lightGain;uniform sampler2D texGround;uniform sampler2D texGroundN;uniform sampler2D texRA;uniform sampler2D texBark;uniform sampler2D texBarkN;uniform sampler2D texDetail;uniform sampler2D texFacade;uniform float winGlow,facadeOn;float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),f.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),f.x),f.y);}vec3 triGround(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texGround,p.zy*s).rgb*w.x+texture2D(texGround,p.xz*s).rgb*w.y+texture2D(texGround,p.xy*s).rgb*w.z;}vec3 triDetail(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texDetail,p.zy*s).rgb*w.x+texture2D(texDetail,p.xz*s).rgb*w.y+texture2D(texDetail,p.xy*s).rgb*w.z;}vec3 triBark(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texBark,p.zy*s).rgb*w.x+texture2D(texBark,p.xz*s).rgb*w.y+texture2D(texBark,p.xy*s).rgb*w.z;}void main(){if(Material.y>2.5&&weaponPass<.5){vec3 ln=normalize(N);float lndl=max(dot(ln,normalize(sunDirection)),0.0);vec3 alb=C,lem=vec3(0.0),lgl=vec3(0.0);if(Material.y>8.0){vec3 lg=texture2D(texGround,W.xz*.46).rgb/vec3(.568,.529,.365);lg=mix(vec3(1.0),mix(vec3(dot(lg,vec3(.333333))),lg,.35),.85);alb=C*lg*.82;}else if(Material.y<6.5){float wm=facadeOn*step(abs(ln.y),.5);if(wm>.5){vec3 lf=texture2D(texFacade,(abs(ln.x)>abs(ln.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;alb=mix(C*(lf.r*2.0),vec3(.05,.065,.085)*(.6+lf.r*1.6),lf.g*.7);lgl=vec3(1.0,.72,.38)*lf.b*lf.g*winGlow*1.1;}}else{alb=C;lem=C*1.7;}vec3 lamb=mix(groundAmbient,skyAmbient,clamp(ln.y*.5+.5,0.0,1.0));vec3 lc=alb*(dot(lamb,vec3(.333333))+lndl*1.02*lightGain+sunColor.r*lndl*.10)+lem+lgl;vec3 lm=vec3(1.0)-exp(-lc*1.18);lm=pow(max(lm,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(lm,fog,F),1.0);return;}vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 viewDir=normalize(cameraPos-W);vec3 halfDir=normalize(light+viewDir);float ndl=max(dot(n,light),0.0);float ground=(1.0-smoothstep(.025,.48,W.y))*(1.0-weaponPass);float bark=smoothstep(.035,.13,C.r-C.g)*(1.0-ground);float foliage=smoothstep(.12,.32,C.g-C.r);float stone=smoothstep(.02,.10,C.r-C.b)*(1.0-ground-bark);float broad=noise(W.xz*.12),mid=noise(W.xz*.65),fine=noise(W.xz*3.7),grain=noise(W.xz*13.0);float earth=(broad-.5)*.32+(mid-.5)*.22+(fine-.5)*.12;vec3 groundAlbedo=triGround(W,n,.46);vec3 barkAlbedo=triBark(W,n,.34);vec3 groundN=texture2D(texGroundN,W.xz*.46).rgb*2.0-1.0;vec3 barkN=texture2D(texBarkN,W.xz*.34).rgb*2.0-1.0;vec3 detailN=normalize(mix(groundN,barkN,bark));n=normalize(n+detailN*.16*(ground+bark));ndl=max(dot(n,light),0.0);halfDir=normalize(light+viewDir);vec3 raG=texture2D(texRA,W.xz*.46).rgb;float roughG=raG.r;float roughB=texture2D(texRA,W.xz*.34).b;float ao=raG.g;vec3 dt=triDetail(W,n,1.6);vec3 proceduralGround=mix(vec3(.19,.23,.13),vec3(.35,.31,.22),broad);vec3 albedo=C*(.92+earth);vec3 gr=groundAlbedo/vec3(.568,.529,.365),br=barkAlbedo/vec3(.371,.336,.249);gr=mix(vec3(1.0),mix(vec3(dot(gr,vec3(.333333))),gr,.35),.85);br=mix(vec3(1.0),mix(vec3(dot(br,vec3(.333333))),br,.35),.85);albedo=mix(albedo,albedo*gr,ground*.96);albedo=mix(albedo,albedo*br,bark*.94);albedo=mix(albedo,albedo*vec3(.74,.79,.68),stone*.42);albedo*=1.0+(grain-.5)*.08*foliage;float burnt=(1.0-ground)*(1.0-bark)*(1.0-weaponPass)*(1.0-smoothstep(.075,.11,max(C.r,max(C.g,C.b))));albedo*=mix(1.0,dt.r*2.0,foliage*.85);albedo*=mix(1.0,dt.g*2.0,burnt*.9);albedo*=mix(1.0,dt.b*2.0,stone*.8);vec3 ft=vec3(0.0);if(facadeOn>.5&&Material.y>2.5&&Material.y<6.5)ft=texture2D(texFacade,(abs(N.x)>abs(N.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;vec3 glowAdd=vec3(0.0);float emF=step(6.5,Material.y)*(1.0-weaponPass),wallM=step(2.5,Material.y)*(1.0-step(6.5,Material.y))*(1.0-weaponPass)*facadeOn*step(abs(N.y),.5);albedo=mix(albedo,mix(C*(ft.r*2.0),vec3(.05,.065,.085)*(.6+ft.r*1.6),ft.g*.7),wallM);glowAdd+=vec3(1.0,.72,.38)*ft.b*ft.g*winGlow*1.1*wallM;albedo=mix(albedo,C,emF);glowAdd+=C*1.7*emF;albedo=mix(albedo,proceduralGround,ground*.06);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+ndl*1.02*lightGain;float metalness=mix(smoothstep(.36,.55,C.b)*(1.0-ground-bark)*.72,Material.y,weaponPass);float roughness=mix(mix(mix(.86,.28,metalness),mix(roughG,roughB,bark),max(ground,bark)),Material.x,weaponPass);float specPower=mix(7.0,76.0,1.0-roughness);float spec=pow(max(dot(n,halfDir),0.0),specPower)*mix(.018,.28,metalness)*ndl;float rim=pow(1.0-max(dot(n,viewDir),0.0),3.0)*.055*(1.0-ground);vec3 color=albedo*(diffuse+sunColor.r*ndl*.10)*mix(1.0,ao,ground*.48)+sunColor*(spec+rim)+emissive+glowAdd;vec3 mapped=vec3(1.0)-exp(-color*1.18);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
const F_LITE=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform float lightGain;uniform vec3 sunColor;void main(){vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+max(dot(n,light),0.0)*1.02*lightGain;vec3 color=C*diffuse+sunColor*max(dot(n,light),0.0)*.10+vec3((1.0-Material.x)*Material.y*.12)+emissive;vec3 mapped=vec3(1.0)-exp(-color*1.12);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
function sh(t,s){let x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
function program(fragment){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,V));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let pr,textured=true;try{pr=program(F);}catch(error){console.warn("PBR shader unavailable; keeping 3D with the compatibility shader:",error);textured=false;try{pr=program(F_LITE);}catch(fallbackError){console.error("WebGL 3D shader initialization failed:",fallbackError);window.Aim3D={supported:false,render(){},info(){return{supported:false,error:String(fallbackError)}}};return;}}gl.useProgram(pr);
const L={p:gl.getAttribLocation(pr,'p'),n:gl.getAttribLocation(pr,'n'),c:gl.getAttribLocation(pr,'c'),material:gl.getAttribLocation(pr,'material'),m:gl.getUniformLocation(pr,'mvp'),fog:gl.getUniformLocation(pr,'fog'),mist:gl.getUniformLocation(pr,'mist'),cameraPos:gl.getUniformLocation(pr,'cameraPos'),weaponPass:gl.getUniformLocation(pr,'weaponPass'),emissive:gl.getUniformLocation(pr,'emissive'),sunDirection:gl.getUniformLocation(pr,'sunDirection'),skyAmbient:gl.getUniformLocation(pr,'skyAmbient'),groundAmbient:gl.getUniformLocation(pr,'groundAmbient'),sunColor:gl.getUniformLocation(pr,'sunColor'),lightGain:gl.getUniformLocation(pr,'lightGain'),winGlow:gl.getUniformLocation(pr,'winGlow'),facadeOn:gl.getUniformLocation(pr,'facadeOn')};
function texture(path,unit,o={}){const t=gl.createTexture(),wrap=o.clamp?gl.CLAMP_TO_EDGE:gl.REPEAT,ph=o.ph==null?128:o.ph;gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([ph,ph,ph,255]));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);const img=new Image();img.onload=()=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);if(o.done)o.done();};img.src=path;return t;}
// 2026-12-21 テクスチャは assets/tex の軽量版(合計約0.2MB、生成: tools/gen_textures.ps1)。旧polyhaven 1K 7枚(約5MB)は読み込まない。
// 旧: texPaths/barkPaths(diff/nor/rough/ao 計7枚)。現行: 地面diff・地面nor・RA(粗さ/AOを1枚に統合)・樹皮diff・樹皮nor・細部(葉/焼けた幹/岩)の6枚。
const TEXDIR='./assets/tex/',TEXV='?v=20261221b',TEXSRC=f=>(window.TEXDATA&&window.TEXDATA[f])||TEXDIR+f+TEXV;// file://で開くと画像がcross-origin扱いでWebGLに使えないため、tex_data.js(data URI)を優先
if(textured){for(const [name,file,unit] of [['texGround','ground_diff.jpg',0],['texGroundN','ground_nor.jpg',1],['texRA','ground_ra.png',2],['texBark','bark_diff.jpg',3],['texBarkN','bark_nor.jpg',4],['texDetail','detail.png',5]]){texture(TEXSRC(file),unit);gl.uniform1i(gl.getUniformLocation(pr,name),unit);}}gl.activeTexture(gl.TEXTURE0);
// 建物の壁面テクスチャ(facade.png)はユニット8。結合テクスチャユニットが9未満の環境では使わず、単色の壁にフォールバック。
let facadeOK=false;if(textured&&gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS)>8){texture(TEXSRC('facade.png'),8);gl.uniform1i(gl.getUniformLocation(pr,'texFacade'),8);facadeOK=true;gl.activeTexture(gl.TEXTURE0);}gl.uniform1f(L.facadeOn,facadeOK?1:0);
// 空(雲テクスチャ)と炎/煙/光だまり(スプライト)は別の小さなシェーダ。失敗しても本体(3D)は動かし、従来のCSS背景/無表示にフォールバックする。
function program2(vs,fs,attribs){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,vs));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fs));attribs.forEach((n,i)=>gl.bindAttribLocation(p,i,n));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let fxReady=false,sky=null,fx=null,skyBuf=null,fxBuf=null,SU={},FU={},lastMVP=null;
try{
 const PH="#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";
 sky=program2("attribute vec2 q;varying vec2 v;void main(){v=q;gl_Position=vec4(q,.9999,1.0);}",PH+"varying vec2 v;uniform vec3 camF,camR,camU,s0,s1,s2,cloudCol;uniform vec2 tanXY;uniform vec4 cloudP;uniform float mid,time;uniform vec3 wx,eye;uniform sampler2D tex;vec2 rot(vec2 p,float a){float c=cos(a),s=sin(a);return vec2(c*p.x-s*p.y,s*p.x+c*p.y);}void main(){vec3 d=normalize(camF+camR*(v.x*tanXY.x)+camU*(v.y*tanXY.y));float t=.5*(1.-clamp(asin(clamp(d.y,-1.,1.))/.37,-1.,1.));vec3 c=t<mid?mix(s0,s1,t/mid):mix(s1,s2,(t-mid)/(1.-mid));float hz=max(d.y,.025);vec2 wp=eye.xz+d.xz*(420./hz);vec2 uv=wp*cloudP.x*.0011+vec2(time*cloudP.y,time*cloudP.y*.37);uv+=(texture2D(tex,uv*.31+.5).rg-.5)*.22;vec3 ta=texture2D(tex,uv).rgb,tb=texture2D(tex,rot(uv,2.1)*vec2(.5,1.45)+.37).rgb,tc=texture2D(tex,rot(uv,4.2)*1.63+.71).rgb;float n=.46*dot(wx,ta)+.36*dot(wx,tb)+.18*dot(wx,tc);n=.45+(n-.45)*1.7;float dens=smoothstep(cloudP.z,cloudP.z+.42,n)*smoothstep(.0,.30,d.y);vec3 cc=cloudCol*mix(1.,.74,smoothstep(cloudP.z+.05,cloudP.z+.6,n));gl_FragColor=vec4(mix(c,cc,dens*cloudP.w),1.);}",['q']);
 fx=program2("attribute vec3 p;attribute vec2 u;attribute vec4 c;uniform mat4 mvp;varying vec2 U;varying vec4 C;void main(){U=u;C=c;gl_Position=mvp*vec4(p,1.0);}","precision mediump float;varying vec2 U;varying vec4 C;uniform sampler2D tex;uniform float mode,time;void main(){vec2 w=U;if(mode<.5)w.x+=sin(U.y*14.+time*7.+C.z*40.)*.006;float m=texture2D(tex,w).r;if(mode>2.5){vec2 q=(U-vec2(.5,0.))*vec2(2.,1.)-.5;float r=length(q)*2.;gl_FragColor=vec4(C.rgb*m*1.5,(1.-smoothstep(.95,1.,r))*C.w);return;}if(mode<.5){m*=C.x;vec3 c=mix(vec3(.98,.34,.05),vec3(1.,.6,.12),smoothstep(.22,.6,m));c=mix(c,vec3(1.,.86,.38),smoothstep(.6,.95,m));gl_FragColor=vec4(c*1.25,smoothstep(.03,.34,m)*C.w);}else gl_FragColor=vec4(C.rgb,m*C.w);}",['p','u','c']);
 for(const [n,pg] of [['camF',sky],['camR',sky],['camU',sky],['s0',sky],['s1',sky],['s2',sky],['cloudCol',sky],['tanXY',sky],['cloudP',sky],['mid',sky],["time",sky],["wx",sky],["eye",sky]])SU[n]=gl.getUniformLocation(pg,n);
 for(const n of ['mvp','mode','time'])FU[n]=gl.getUniformLocation(fx,n);
 gl.useProgram(sky);gl.uniform1i(gl.getUniformLocation(sky,'tex'),6);gl.useProgram(fx);gl.uniform1i(gl.getUniformLocation(fx,'tex'),7);gl.useProgram(pr);
 texture(TEXSRC('sky.png'),6,{ph:0});texture(TEXSRC('fx.png'),7,{clamp:true,ph:0,done:()=>{fxReady=true;}});gl.activeTexture(gl.TEXTURE0);
 skyBuf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
 fxBuf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferData(gl.ARRAY_BUFFER,1<<20,gl.DYNAMIC_DRAW);
}catch(error){console.warn("sky/fx shader unavailable; falling back to CSS sky and geometry-free effects:",error);sky=null;fx=null;gl.useProgram(pr);}
let a=[],blockers=[],activeMaterial=[.82,.04],weaponMotion=0,meta={trees:0,broadleaf:0,grass:0,rocks:0,rockFragments:0,foliageClusters:0,groundDetail:0,softShadowLayers:0,targetShadows:0,frostShells:0,powerFxDraws:0,lightingModel:'hemisphere-plus-directional',clouds:0,mountains:0,weaponParts:0,materialAttributes:2,muzzleFlash:true,hitExplosionDraws:0,tracerBufferCapacity:30};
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
// 2026-12-22 09:58 JST: 2026-12-21の武器モデル刷新(グラフィック面の向上)で唯一の呼び出し元CZ()が未使用になったためコメントアウト（GitHub Actionsエラー修正対応）。
// function matCylZ(x,y,z,r,len,c,roughness,metalness){withMaterial(roughness,metalness,()=>cylZ(x,y,z,r,len,c));}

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
// 2026-12-21 地面は「陣地まわり(x±36,z-30〜42)だけ3m格子、その外は12m格子」の段階分けに変更。以前は全域3m(約2.9万枚)で、森/焼野原/市街地の頂点の大半を占めていた。
// 細かい色むらは地面テクスチャ(texGround)が受け持つので、粗い格子でも見た目はほぼ変わらない。fn(中心x,中心z,格子幅)は色を返し、nullなら置かない。
function groundCells(fn){const emit=(x,z,s)=>{const c=fn(x+s/2,z-s/2,s);if(!c)return;quad(P(x,groundY(x,z),z),P(x+s,groundY(x+s,z),z),P(x+s,groundY(x+s,z-s),z-s),P(x,groundY(x,z-s),z-s),c);};
 for(let k=0;k<45;k++){const z=222-k*12;for(let i=0;i<40;i++){const x=-240+i*12;if(x>=-36&&x<36&&z<=42&&z>=-18)continue;emit(x,z,12);}}
 for(let z=42;z>-30;z-=3)for(let x=-36;x<36;x+=3)emit(x,z,3);}
function buildBurnt(){const r=seeded(777);
 groundCells((xc,zc,s)=>{const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),v=((ix*13+iz*7)%9)*.006,sc=(ix*5+iz*11)%7===0,base=[.26+v,.225+v,.20+v];return sc?(s>3?[base[0]*.7,base[1]*.7,base[2]*.7]:[.10+v,.085+v,.075+v]):base;});
 for(let i=0;i<70;i++){const ang=r()*Math.PI*2,dist=9+r()*78;let x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist;const h=1.2+r()*4.8,g=groundY(x,z);charTrunk(x,g,z,h,.12+r()*.1,r);
  if(i%2===0){branch(x,g+h*.7,z,x+(r()-.5)*1.4,g+h*.95,z+(r()-.5)*1.4,.035,[.06,.05,.045]);branch(x,g+h*.5,z,x+(r()-.5)*1.2,g+h*.75,z+(r()-.5)*1.2,.03,[.06,.05,.045]);}
  if(i%3===0)blockers.push({x,y:h*.5,z,r:.55});}
 for(let i=0;i<46;i++){const ang=r()*Math.PI*2,dist=8+r()*70,x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist,s=.25+r()*.7,sh=.8+r()*.3;rock(x,groundY(x,z)+s*.3,z,s*1.3,s*.6,s,[.2*sh,.19*sh,.18*sh],Math.random()*4e9);}
 for(const f of FRONTS){ellipsoid(f.x,groundY(f.x,f.z)+.04,f.z,f.len*.62,.05,2.2,[.045,.035,.03],2,12);}
}
// 2026-12-21 炎・煙・地面の照り返しは、テクスチャ(assets/tex/fx.png)付きの板ポリ(スプライト)へ移行。
// 旧: 炎の舌=6角形3段の立体(約36三角形/本)＋単色の円盤＋単色の煙の球 → 現行: 2三角形/本。色は旧パレット(黄橙の芯→橙→赤)を踏襲し、描画は加算寄りの半透明。
const FLAME_UV=[0,0,.25,1],SMOKE_UV=[.25,.5,.5,1],GLOW_UV=[.25,0,.5,.5],MOON_UV=[.5,0,1,1];
function fxQuad(arr,A,B,C,D,uv,c){const[u0,v0,u1,v1]=uv;for(const[pt,u,v]of[[A,u0,v0],[B,u1,v0],[C,u1,v1],[A,u0,v0],[C,u1,v1],[D,u0,v1]])arr.push(pt[0],pt[1],pt[2],u,v,c[0],c[1],c[2],c[3]);}
function drawFires(o){if(!fx||!fxReady||!lastMVP)return;const time=performance.now()/1000,t=time*.35,b=basis(o),ex=b.eye[0],ez=b.eye[2],R=b.right,U=b.up;meta.fires=0;
 const ok=(x,z,lim)=>{const dx=x-ex,dz=z-ez,d2=dx*dx+dz*dz;return d2<lim*lim&&(dx*b.forward[0]+dz*b.forward[2]>-8||d2<400);};
 const flame=[],smoke=[],glow=[];
 const tongue=q=>{const g=groundY(q.x,q.z),fl=1+.1*Math.sin(t*5+q.ph),h=q.h*.5*fl*1.3,w=q.r*4.6,lx=q.lean*.25+.05*Math.sin(t*2+q.ph),lz=.04*Math.sin(t*1.7+q.ph*1.3),tx=lx*h*.9,tz=lz*h*.9,rx=R[0]*w/2,rz=R[2]*w/2;
  fxQuad(flame,[q.x-rx,g,q.z-rz],[q.x+rx,g,q.z+rz],[q.x+rx*.8+tx,g+h,q.z+rz*.8+tz],[q.x-rx*.8+tx,g+h,q.z-rz*.8+tz],FLAME_UV,[.86+.14*Math.sin(q.ph*3),0,q.ph,.9]);meta.fires++;};
 for(const f of(curMap==="city"?cityFronts:FRONTS)){if(!ok(f.x,f.z,90))continue;const g=groundY(f.x,f.z)+.08,dx=Math.cos(f.dir)*f.len*.7,dz=Math.sin(f.dir)*f.len*.7,nx=-Math.sin(f.dir)*(f.w||2.2),nz=Math.cos(f.dir)*(f.w||2.2);
  fxQuad(glow,[f.x-dx-nx,g,f.z-dz-nz],[f.x+dx-nx,g,f.z+dz-nz],[f.x+dx+nx,g,f.z+dz+nz],[f.x-dx+nx,g,f.z-dz+nz],GLOW_UV,[1,.3,.05,.55]);
  for(let k=0;k<f.tongues.length;k+=3)tongue(f.tongues[k]);
  // 炎の上にたなびく黒煙（暗色の半透明スプライト）
  for(let k=0;k<(f.len<1?0:2);k++){const rise=4.2+k*2.2+.5*Math.sin(t*.7+k+f.x),s=(.8+k*.45)*2.4,x=f.x+Math.cos(f.dir)*(k-1.5)*1.4+Math.sin(t*.5+k)*.6,z=f.z+Math.sin(f.dir)*(k-1.5)*1.4,y=groundY(f.x,f.z)+rise,cx=[R[0]*s,R[1]*s,R[2]*s],cy=[U[0]*s,U[1]*s,U[2]*s];
   fxQuad(smoke,[x-cx[0]-cy[0],y-cx[1]-cy[1],z-cx[2]-cy[2]],[x+cx[0]-cy[0],y+cx[1]-cy[1],z+cx[2]-cy[2]],[x+cx[0]+cy[0],y+cx[1]+cy[1],z+cx[2]+cy[2]],[x-cx[0]+cy[0],y-cx[1]+cy[1],z-cx[2]+cy[2]],SMOKE_UV,[.055,.045,.04,.6]);}}
 if(curMap!=="city")for(let k=0;k<TUFTS.length;k+=2){const q=TUFTS[k];if(ok(q.x,q.z,55))tongue(q);}
 if(curMap==="city")for(const l of cityLamps){if(!ok(l.x,l.z,75))continue;const g=groundY(l.gx,l.gz)+.08,s=7.5,q=.9;fxQuad(glow,[l.gx-s,g,l.gz-s],[l.gx+s,g,l.gz-s],[l.gx+s,g,l.gz+s],[l.gx-s,g,l.gz+s],GLOW_UV,[1,.72,.38,.3]);fxQuad(glow,[l.x-(R[0]+U[0])*q,l.y-(R[1]+U[1])*q,l.z-(R[2]+U[2])*q],[l.x+(R[0]-U[0])*q,l.y+(R[1]-U[1])*q,l.z+(R[2]-U[2])*q],[l.x+(R[0]+U[0])*q,l.y+(R[1]+U[1])*q,l.z+(R[2]+U[2])*q],[l.x-(R[0]-U[0])*q,l.y-(R[1]-U[1])*q,l.z-(R[2]-U[2])*q],GLOW_UV,[1,.8,.5,.5]);}
 const ns=smoke.length/9,ng=glow.length/9,nf=flame.length/9,total=ns+ng+nf;if(!total)return;
 const data=new Float32Array(Math.min(total*9,(1<<20)/4));data.set(smoke.concat(glow,flame).slice(0,data.length));
 gl.useProgram(fx);gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferSubData(gl.ARRAY_BUFFER,0,data);
 for(const[loc,n,off]of[[0,3,0],[1,2,12],[2,4,20]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,36,off);}
 gl.uniformMatrix4fv(FU.mvp,false,lastMVP);gl.uniform1f(FU.time,time);gl.enable(gl.BLEND);gl.depthMask(false);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniform1f(FU.mode,1);if(ns)gl.drawArrays(gl.TRIANGLES,0,ns);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);if(ng)gl.drawArrays(gl.TRIANGLES,ns,ng);gl.uniform1f(FU.mode,0);if(nf)gl.drawArrays(gl.TRIANGLES,ns+ng,Math.min(nf,data.length/9-ns-ng));
 gl.depthMask(true);gl.disable(gl.BLEND);useMain();}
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
// 2026-12-22 ウェーブ間の強化の専用エフェクト。位置は経過時間からの解析式で求め、状態を持たない。
// blast=爆発弾(実際の爆風範囲まで広がる衝撃波と火柱) / drain=吸血(敵から自分へ飛ぶ赤い光球) / frost=氷結弾(飛び散る氷片) / phoenix=不死鳥(周囲の炎の柱と火の鳥の翼)
function fxRing(x,y,z,r,w,c,n=28){for(let i=0;i<n;i++){const a0=i*Math.PI*2/n,a1=(i+1)*Math.PI*2/n;branch(x+Math.cos(a0)*r,y,z+Math.sin(a0)*r,x+Math.cos(a1)*r,y,z+Math.sin(a1)*r,w,c);}}
const POWER_FX={
 blast:{glow:[.55,.2,.02],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),R=e.radius*Math.min(1,k*2.2),f=1-k;
  fxRing(x,y+.08,z,R,.09*f+.015,[1,.55,.08]);fxRing(x,y+.35,z,R*.7,.05*f+.01,[1,.85,.25]);
  for(let i=0;i<14;i++){const g=i*2.39996,d=R*(.25+(i%5)*.17),h=(.5+(i%3)*.45)*Math.sin(Math.PI*Math.min(1,k*1.3));if(h>.02)branch(x+Math.cos(g)*d,y,z+Math.sin(g)*d,x+Math.cos(g)*d*1.1,y+h,z+Math.sin(g)*d*1.1,.11*f+.01,i%2?[1,.3,.02]:[1,.65,.05]);}
  ball(x,y+.8,z,.7*f*f+.02,[1,.75,.2],7,10);}},
 drain:{glow:[.6,0,.05],draw(e,k){const s=e.position,t=e.to;
  for(let i=0;i<10;i++){const u=Math.max(0,Math.min(1,k*1.5-i*.05));if(u<=0||u>=1)continue;const g=i*2.39996,arc=Math.sin(Math.PI*u),q=u*u,p=[s[0]+(t[0]-s[0])*q+Math.cos(g)*arc*.6,s[1]+(t[1]-s[1])*q+arc*(.5+(i%3)*.25),s[2]+(t[2]-s[2])*q+Math.sin(g)*arc*.6];
   ball(p[0],p[1],p[2],.07*(1-u*.7),[1,.06,.14],4,6);}}},
 frost:{glow:[.12,.4,.6],draw(e,k){const[x,y,z]=e.position,f=1-k;
  for(let i=0;i<12;i++){const g=i*2.39996,d=.2+k*(.8+(i%3)*.25),h=((i%4)-1.5)*.28;branch(x+Math.cos(g)*d*.45,y+h*.5,z+Math.sin(g)*d*.45,x+Math.cos(g)*d,y+h,z+Math.sin(g)*d,.05*f+.006,i%2?[.55,.88,1]:[.92,.98,1]);}
  fxRing(x,groundY(x,z)+.06,z,.3+k*.9,.03*f+.006,[.5,.85,1],18);}},
 // 2026-12-24 手榴弾の爆発: 白い閃光→火球→地を走る衝撃波→飛び散る破片→黒煙と焦げ跡
 grenade:{glow:[.85,.34,.04],draw(e,k){const[x,py,z]=e.position,y=groundY(x,z),R=e.radius,f=1-k,burst=Math.min(1,k*5);
  ellipsoid(x,y+.015,z,R*.34,.012,R*.34,[.04,.03,.02],2,18);
  if(k<.12)ball(x,py+.4,z,R*.3*(1-k*5),[1,.98,.85],8,12);
  if(k<.55){const s=R*.3*burst*(1-k);ball(x,py+.5+k,z,s,[1,.38,.02],8,12);ball(x,py+.7+k*1.4,z,s*.65,[1,.8,.2],7,10);}
  fxRing(x,y+.08,z,R*Math.min(1,k*3.5),.16*f*f+.008,[1,.75,.25],40);fxRing(x,y+.45,z,R*.7*Math.min(1,k*3),.06*f*f+.004,[1,.95,.7],32);
  for(let i=0;i<26;i++){const g=i*2.39996,d=R*(.25+(i%6)*.15)*Math.min(1,k*2.4),h=Math.max(0,(1+(i%4)*.55)*Math.sin(Math.PI*Math.min(1,k*1.7))),ux=x+Math.cos(g)*d,uz=z+Math.sin(g)*d;
   if(k<.6)branch(ux,y+h,uz,ux+Math.cos(g)*.22*f,y+h+.12*f,uz+Math.sin(g)*.22*f,.035*f+.008,i%3?[1,.55,.04]:[1,.92,.4]);}}},
 grenadeSmoke:{glow:[0,0,0],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),R=e.radius,f=1-k;
  if(k>.15)for(let i=0;i<9;i++){const g=i*2.39996,d=R*.22*(.4+(i%3)*.4),rise=(k-.15)*(2.2+(i%3)*.8),s=(.16+(i%3)*.08)*Math.min(1,(k-.15)*5)*Math.min(1,f*2.4);if(s>.02)ball(x+Math.cos(g)*d,y+.35+rise,z+Math.sin(g)*d,s,[.11,.10,.09],5,8);}}},
 phoenix:{glow:[.65,.25,0],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),f=1-k,rise=Math.min(1,k*3);
  fxRing(x,y+.1,z,1+k*7,.14*f+.02,[1,.6,.05],40);fxRing(x,y+.5,z,.8+k*4.5,.07*f+.012,[1,.9,.3],40);
  for(let i=0;i<18;i++){const g=i*Math.PI/9+k*2,d=2.6+(i%2)*.5,h=(1.4+(i%3)*.8)*rise*f;if(h>.03)branch(x+Math.cos(g)*d,y,z+Math.sin(g)*d,x+Math.cos(g+.25)*d*.92,y+h,z+Math.sin(g+.25)*d*.92,.16*f+.015,i%2?[1,.32,.02]:[1,.72,.08]);}
  for(let i=0;i<40;i++){const g=i*2.39996,d=.9+(i%7)*.45,h=((i*.137+k*1.6)%1)*3.6;ball(x+Math.cos(g+k*3)*d,y+h,z+Math.sin(g+k*3)*d,.045*f+.008,[1,.8,.2],3,5);}
  // 正面(復活した瞬間の向き)に立ち上がる火の鳥の翼
  const l=Math.hypot(e.forward[0],e.forward[2])||1,F=[e.forward[0]/l,0,e.forward[2]/l],R=[-F[2],0,F[0]];
  for(const sd of [-1,1])for(let i=0;i<7;i++){const a=.15+i*.2,len=(1.2+i*.28)*rise,bx=x+F[0]*4,bz=z+F[2]*4,by=y+1.4+k*1.6;
   branch(bx+R[0]*sd*.2,by,bz+R[2]*sd*.2,bx+R[0]*sd*(.2+Math.cos(a-.5)*len),by+Math.sin(a-.5)*len+.3,bz+R[2]*sd*(.2+Math.cos(a-.5)*len),.11*f+.01,i%2?[1,.45,.03]:[1,.78,.12]);}}}
};
function drawPowerFx(o){const list=Array.isArray(o.powerFx)?o.powerFx.slice(-24):[];meta.powerFxDraws=0;targetFrame=null;if(!list.length)return;const first=a.length;
 for(const e of list){const d=POWER_FX[e.type],k=1-Math.max(0,Math.min(1,e.life/e.maxLife));if(!d||k>=1)continue;
  d.draw(e,k);meta.powerFxDraws++;
  if(a.length>first){const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,d.glow[0],d.glow[1],d.glow[2]);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}}}
// 氷結中の敵の体にまとわりつく氷の結晶
function drawFrostShell(p){for(let i=0;i<9;i++){const g=i*2.39996,h=.2+(i%5)*.34,x=p[0]+Math.cos(g)*.3,z=p[2]+Math.sin(g)*.3,y=p[1]+h;branch(x,y,z,x+Math.cos(g)*.16,y+.2,z+Math.sin(g)*.16,.045,i%2?[.55,.88,1]:[.9,.97,1]);}
 fxRing(p[0],groundY(p[0],p[2])+.05,p[2],.55,.025,[.5,.85,1],16);}
// 2026-12-21 岩: 球をそのまま使わず、頂点を乱数でずらした角ばった多面体にし、面ごとに明るさを変える。上向きの面は苔色寄り。
function rock(x,y,z,sx,sy,sz,c,seed,lat=5,lon=8){const r=seeded(seed),rows=[];for(let j=0;j<=lat;j++){const v=-Math.PI/2+j*Math.PI/lat,row=[];for(let i=0;i<lon;i++){const t=i*Math.PI*2/lon,k=(j===0||j===lat)?1:.78+r()*.44;row.push(P(x+sx*k*Math.cos(v)*Math.cos(t),y+sy*k*Math.sin(v)*(j===0?.6:1),z+sz*k*Math.cos(v)*Math.sin(t)));}rows.push(row);}
 for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){const n=(i+1)%lon,sh=.78+r()*.34,moss=j>=lat-2&&r()<.55;quad(rows[j][i],rows[j][n],rows[j+1][n],rows[j+1][i],moss?[c[0]*sh*.82,c[1]*sh*1.1,c[2]*sh*.8]:c.map(v=>v*sh));}}
// 2026-12-21 焼け残った幹: 根元が太く、先へ細くなり、折れた先端がギザギザの炭化した幹(旧: 単純な円筒=「筒」に見えた)。
function charTrunk(x,g,z,h,rad,r){const n=9,cols=[[.055,.047,.042],[.082,.066,.054],[.062,.052,.046]],prof=[[-.15,1.8],[.06,1.3],[.4,1],[.78,.8],[1,.6]],rings=prof.map(([t,s],k)=>{const row=[];for(let i=0;i<n;i++){const a=i*Math.PI*2/n,rr=rad*s*(.86+r()*.28);row.push(P(x+Math.cos(a)*rr+(k>2?(r()-.5)*rad*.3:0),g+h*t+(k===4?h*.1*(i%2?r():-r()*.4):0),z+Math.sin(a)*rr));}return row;});
 for(let k=0;k<4;k++)for(let i=0;i<n;i++)quad(rings[k][i],rings[k][(i+1)%n],rings[k+1][(i+1)%n],rings[k+1][i],cols[(i+k)%3]);
 const top=rings[4];for(let i=0;i<n;i++)tri(top[i],top[(i+1)%n],i%3===0?P(x,g+h*(1.05+r()*.08),z):P(x+(r()-.5)*rad*.5,g+h*(.96+r()*.05),z+(r()-.5)*rad*.5),[.05,.04,.035]);}
// 2026-12-21 市街地マップ（ゾンビモード専用の3つ目の舞台）。森・焼野原と同じバッファ内に一度だけ生成し、map切替で描画範囲を変える。
// 陣地中心(0,7)から半径CLEAR(34m)以内はスポーン範囲(14〜19m)を含めて建物・車を置かない(街灯・低い瓦礫・バリア・ドラム缶のみ)。建物・車はそれより遠い背景。
// 建物は「箱＋壁面テクスチャ(facade.png: 窓・外壁・夜に点灯する窓)」で表現し、軽さを優先。Material.y=5.0で壁面テクスチャ、7.0で自発光(街灯・テールランプ)を示す。
let cityFronts=[],cityLamps=[];
function buildCity(){const r=seeded(31337),CX=0,CZ=7,CLEAR=38,gy=groundY;
 const gq=(x0,z0,x1,z1,y,c)=>quad(P(x0,gy(x0,z0)+y,z0),P(x1,gy(x1,z0)+y,z0),P(x1,gy(x1,z1)+y,z1),P(x0,gy(x0,z1)+y,z1),c);
 const mkFront=(x,z,len,n,hmin,hr,rad,dir,w)=>{const tongues=[];for(let k=0;k<n;k++){const u=(k/Math.max(1,n-1)-.5)*len;tongues.push({x:x+Math.cos(dir)*u+(r()-.5)*rad,z:z+Math.sin(dir)*u+(r()-.5)*rad,r:.14+r()*.14,h:hmin+r()*hr,ph:r()*6.28,lean:(r()-.5)*.5});}cityFronts.push({x,z,len,dir,w:w||1.2,tongues});};
 // 地面(コンクリート/土)
  const gG=()=>{groundCells((xc,zc,s)=>{const d=Math.hypot(xc-CX,zc-CZ);if(d>155)return null;const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),v=((ix*13+iz*7)%9)*.006,dirt=s<4&&(ix*5+iz*11)%7===0,k=Math.min(1,Math.max(0,(d-CLEAR)/14));return dirt?[.16+v,.17+v,.14+v]:[.44+v-(.23*k),.43+v-(.225*k),.40+v-(.21*k)];});};
 // 道路: 60m間隔の格子。歩道(幅19)の上に車道(幅13)を重ねる
 const strip=(alongX,c0,hw,y,col,vary)=>{const t0=alongX?-240:-318,t1=alongX?240:222;for(let t=t0,i=0;t<t1;t+=12,i++){const cc=vary?col.map(q=>q+((i*7+Math.round(c0))%5)*.004):col;if(alongX)gq(t,c0-hw,t+12,c0+hw,y,cc);else gq(c0-hw,t,c0+hw,t+12,y,cc);}};
  const gS=()=>{for(let k=-4;k<=4;k++){strip(false,60*k,9.5,.09,[.46,.45,.42],true);}for(let k=-5;k<=3;k++){strip(true,CZ+60*k,9.5,.09,[.46,.45,.42],true);}};
  const gR=()=>{for(let k=-4;k<=4;k++){strip(false,60*k,6.5,.13,[.36,.365,.38],true);}for(let k=-5;k<=3;k++){strip(true,CZ+60*k,6.5,.13,[.36,.365,.38],true);}};
 // 路面標示: 中央の黄色破線と横断歩道
 const dash=(alongX,c0)=>{for(let t=-236;t<236;t+=6){const m=((t+1.5)%60+60)%60,off=Math.min(m,60-m);if(off<9)continue;if(alongX)gq(t,c0-.09,t+3,c0+.09,.22,[.72,.58,.14]);else gq(c0-.09,t,c0+.09,t+3,.22,[.72,.58,.14]);}};
  const gD=()=>{for(let k=-4;k<=4;k++)dash(false,60*k);for(let k=-5;k<=3;k++)dash(true,CZ+60*k);};
  const gX=()=>{for(let X=-60;X<=60;X+=60)for(let Z=CZ-60;Z<=CZ+60;Z+=60)for(const[dx,dz]of[[1,0],[-1,0],[0,1],[0,-1]])for(let s=0;s<9;s++){const p=-5.4+s*1.35,a=7.5,b=10.5,w=[.66,.65,.6];if(dx)gq(X+Math.min(dx*a,dx*b),Z+p-.3,X+Math.max(dx*a,dx*b),Z+p+.3,.22,w);else gq(X+p-.3,Z+Math.min(dz*a,dz*b),X+p+.3,Z+Math.max(dz*a,dz*b),.22,w);}};
 // マンホール
  const gM=()=>{for(let i=0;i<7;i++){const a=r()*6.28,d=10+r()*40,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d;if(Math.abs(x)<5.5||Math.abs(z-CZ)<5.5)ellipsoid(x,gy(x,z)+.2,z,.5,.015,.5,[.06,.06,.065],2,10);}};
 // 建物(背景): 壁面テクスチャ付きの箱。屋上にパラペット・室外機・タンク。CLEAR+2以内の区画は作らない
 const PAL=[[.55,.30,.24],[.62,.60,.56],[.66,.58,.45],[.34,.40,.46],[.46,.47,.50],[.50,.36,.30],[.58,.56,.50]];let nb=0;
 const tower=(cx,cz,w,d,h,col)=>{/* 窓が建物の端・屋上で切れないよう、幅/奥行を5m(窓1列)、高さを5.1m(1階)の整数倍に揃え、5mの格子に角を合わせる */
  w=Math.max(10,5*Math.round(w/5));d=Math.max(10,5*Math.round(d/5));h=5.1*Math.max(3,Math.round(h/5.1));cx=5*Math.round((cx-w/2)/5)+w/2;cz=5*Math.round((cz-d/2)/5)+d/2;const near=Math.hypot(cx-CX,cz-CZ)<135;
  withMaterial(.999,5.0,()=>box(cx,(h-1.5)/2,cz,w,h+1.5,d,col));withMaterial(.999,9.0,()=>box(cx,2.55,cz,w+.08,5.1,d+.08,[.11,.11,.12]));
  if(!near){box(cx,h+.2,cz,w+.2,.4,d+.2,[.2,.2,.2]);return;}
  box(cx,h+.06,cz,w+.2,.14,d+.2,[.13,.13,.13]);
  for(const[sx,sz,bw,bd]of[[0,d/2,w+.2,.35],[0,-d/2,w+.2,.35],[w/2,0,.35,d],[-w/2,0,.35,d]])box(cx+sx,h+.45,cz+sz,bw,.9,bd,[.26,.26,.25]);
  for(let q=0,n=1+Math.floor(r()*3);q<n;q++)box(cx+(r()-.5)*w*.6,h+1,cz+(r()-.5)*d*.6,1.2+r()*1.4,1.1,1+r()*1.2,[.46,.46,.45]);
  if(r()<.3){cyl(cx+(r()-.5)*w*.5,h+2.1,cz+(r()-.5)*d*.5,1.0,2.2,[.30,.22,.16]);}};
 for(let bi=-4;bi<=3;bi++)for(let bj=-5;bj<=3;bj++){const x0=60*bi+10.5,z0=CZ+60*bj+10.5,lots=[];
  // 各ブロック(60m角)に必ず1棟(25%は対角にもう1棟)だけ置き、街全体に均等に散らす。陣地に近すぎる区画は別の区画に回す
  for(let a=0;a<2;a++)for(let b=0;b<2;b++){const w=11+r()*6,d=11+r()*6,cx=x0+10+a*20+(r()-.5)*2.5,cz=z0+10+b*20+(r()-.5)*2.5,dist=Math.hypot(cx-CX,cz-CZ),h=10+r()*(dist>110?52:30),col=PAL[Math.floor(r()*PAL.length)],tall=r()<.2,ruin=r()<.25;
   const nx=Math.max(Math.abs(cx-CX)-w/2,0),nz=Math.max(Math.abs(cz-CZ)-d/2,0);lots.push({cx,cz,w,d,h,col,tall,ruin,ok:Math.hypot(nx,nz)>=CLEAR+5&&dist<135});}
  const s0=(((bi*3+bj*5)%4)+4)%4,order=[s0,s0^3,s0^1,s0^2];let want=1+(r()<.25?1:0);
  for(const i of order){if(want<=0)break;const l=lots[i];if(!l.ok)continue;want--;const{cx,cz,w,d,h,col}=l;
   tower(cx,cz,w,d,h,col);nb++;if(l.tall)tower(cx+(r()-.5)*w*.2,cz+(r()-.5)*d*.2,w*.55,d*.55,h+8+r()*14,col);
   if(l.ruin)for(let q=0;q<2;q++)rock(cx+(r()-.5)*w*.6,h+.5,cz+(r()-.5)*d*.6,1.8,.8,1.4,[.30,.29,.27],r()*4e9);}}
 meta.buildings=nb;
 // 車(背景): 箱の組み合わせ。陣地から42m以内には置かない。焼け焦げた車の一部は燃えている
 const CARC=[[.55,.10,.10],[.12,.20,.42],[.56,.56,.58],[.07,.07,.08],[.6,.5,.2],[.22,.3,.24],[.35,.36,.38],[.7,.68,.62]];let nc=0;
 const car=(x,z,yaw,col,type,burnt,light)=>{const g=groundY(x,z),L=type===2?10.5:type===1?5.2:4.4,Wd=type===2?2.5:type===1?2.0:1.8,H=type===2?2.7:1.9,c=burnt?[.07,.06,.055]:col,glass=burnt?[.05,.045,.04]:[.04,.055,.07],dark=[.03,.03,.035];
  targetFrame={x,y:0,z,yaw};
  if(type===0){box(x,g+.55,z,L,.7,Wd,c);box(x,g+.28,z,L-.1,.3,Wd-.05,dark);box(x-.25,g+1.12,z,2.3,.58,Wd-.22,c);box(x-.25,g+1.13,z,2.34,.36,Wd-.2,glass);}
  else{box(x,g+H/2+.35,z,L,H,Wd,c);box(x,g+H*.62+.35,z,L+.02,H*.3,Wd+.02,glass);box(x,g+.3,z,L-.1,.4,Wd-.05,dark);}
  for(const sx of type===2?[-3.4,3.2]:[-L*.32,L*.32]){cylZ(x+sx,g+.36,z+Wd/2+.02,.36,.26,[.03,.03,.03]);cylZ(x+sx,g+.36,z-Wd/2+.24,.36,.26,[.03,.03,.03]);}
  if(light&&!burnt)withMaterial(.999,7.0,()=>{for(const s of[-1,1])box(x-L/2,g+.62,z+s*Wd*.3,.05,.12,.3,[.55,.04,.03]);});
  targetFrame=null;nc++;if(burnt&&light)mkFront(x,z,L*.5,9,1.0,1.6,.8,yaw,1.5);};
 const lineCars=(alongX,c0)=>{for(let t=-230;t<230;t+=14+r()*16){if(r()<.55)continue;const lane=(r()<.5?-1:1)*(2+r()*1.4),x=alongX?t:c0+lane,z=alongX?c0+lane:t;if(Math.hypot(x-CX,z-CZ)<42||Math.hypot(x-CX,z-CZ)>135)continue;const m=((alongX?t:t-CZ)%60+60)%60,off=Math.min(m,60-m);if(off<9)continue;
   const ty=r(),type=ty<.1?2:ty<.28?1:0,burnt=r()<.22,yaw=(alongX?0:Math.PI/2)+(lane>0?Math.PI:0)+(r()<.25?(r()-.5)*.7:0);car(x,z,yaw,CARC[Math.floor(r()*CARC.length)],type,burnt,r()<.5);}};
 for(let k=-4;k<=4;k++)lineCars(false,60*k);for(let k=-5;k<=3;k++)lineCars(true,CZ+60*k);meta.cars=nc;
 // 街灯: 歩道沿い(遠景まで)と交差点の四隅。点灯するものは地面に光だまりが出る(drawFires)。低いので陣地の近くにも置く
 const lamp=(x,z,tx,tz,lit)=>{if(Math.hypot(x-CX,z-CZ)>135)return;const g=groundY(x,z),lean=(r()-.5)*.5,ex=x+lean,dl=Math.hypot(tx-x,tz-z)||1,ax=(tx-x)/dl,az=(tz-z)/dl,hx=ex+ax*1.7,hz=z+az*1.7;
  branch(x,g,z,ex,g+7.2,z,.1,[.10,.10,.11]);branch(ex,g+7.1,z,hx,g+7.0,hz,.05,[.10,.10,.11]);withMaterial(.999,lit?7.0:.6,()=>box(hx,g+6.93,hz,.7,.12,.35,lit?[.95,.78,.5]:[.2,.2,.21]));
  if(lit)cityLamps.push({x:hx,y:g+6.9,z:hz,gx:hx,gz:hz});if(Math.hypot(x-CX,z-CZ)<45)blockers.push({x,y:3,z,r:.3});};
 for(const sx of[-8.5,8.5])for(const sz of[-8.5,8.5])lamp(sx,CZ+sz,0,CZ,r()<.7);
 for(let k=-4;k<=4;k++)for(let t=-200;t<200;t+=45){for(const s of[-8,8]){const x=60*k+s,z=t+r()*6;if(Math.hypot(x-CX,z-CZ)>14)lamp(x,z,60*k,z,r()<.5);}}
 for(let k=-5;k<=3;k++)for(let t=-200;t<200;t+=45){for(const s of[-8,8]){const z=CZ+60*k+s,x=t+r()*6;if(Math.hypot(x-CX,z-CZ)>14)lamp(x,z,x,CZ+60*k,r()<.5);}}
 // 低い小物(陣地周辺にも置いてよい): 瓦礫・鉄筋・バリア・ドラム缶・コーン・ごみ箱
 for(let i=0;i<35;i++){const a=r()*6.28,d=9+r()*58,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,gyv=gy(x,z);
  for(let k=0,n=2+Math.floor(r()*3);k<n;k++){const s=.3+r()*.7,px=x+(r()-.5)*1.8,pz=z+(r()-.5)*1.8,sh=.8+r()*.4,brick=r()<.3;rock(px,gy(px,pz)+s*.3,pz,s*1.2,s*(r()<.4?.25:.55),s,brick?[.40*sh,.20*sh,.15*sh]:[.36*sh,.35*sh,.33*sh],r()*4e9,3,6);}
  if(r()<.3)for(let q=0;q<2;q++)branch(x,gyv+.25,z,x+(r()-.5)*1.1,gyv+.8+r()*.5,z+(r()-.5)*1.1,.012,[.25,.13,.07]);}
 for(let i=0;i<6;i++){const a=r()*6.28,d=10+r()*38,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);targetFrame={x,y:0,z,yaw:r()*6.28};box(x,g+.2,z,2.4,.4,.6,[.5,.5,.48]);box(x,g+.62,z,2.4,.42,.36,[.48,.48,.46]);targetFrame=null;blockers.push({x,y:.4,z,r:.9});}
 const DR=[[.45,.10,.08],[.10,.20,.40],[.20,.30,.15]];for(let i=0;i<6;i++){const a=r()*6.28,d=11+r()*30,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);cyl(x,g+.45,z,.3,.9,DR[i%3]);if(i<2)mkFront(x,z,.5,4,.9,.7,.2,0,.9);}
 for(let i=0;i<8;i++){const a=r()*6.28,d=9+r()*40,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d;cone(x,gy(x,z)+.25,z,.16,.5,[.9,.35,.05]);}
 for(let i=0;i<3;i++){const a=r()*6.28,d=22+r()*20,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);box(x,g+.6,z,2,1.2,1.1,[.10,.20,.12]);box(x,g+1.25,z,2.05,.1,1.15,[.07,.13,.08]);}
 // 描画順: 上に重なる層(白線→車道→歩道)を先、地面を最後にして、手前の層で隠れる部分は深度テストで早く捨てる(重いシェーダの重ね塗りを避ける)
 withMaterial(.999,9.0,()=>{gM();gD();gX();gR();gS();gG();});
}
// 市街地を60m角のチャンクに並べ替え、描画時にカメラの視錐台外・遠方のチャンクを丸ごと省く(GPU負荷の大半を占める頂点処理の削減)。
let cityChunks=[];
function chunkCity(start){const T=a.slice(start*11),n=Math.floor(T.length/33),map=new Map(),S=60;
 for(let i=0;i<n;i++){const o=i*33,cx=(T[o]+T[o+11]+T[o+22])/3,cz=(T[o+2]+T[o+13]+T[o+24])/3,k=Math.floor(cx/S)+','+Math.floor(cz/S);let g=map.get(k);if(!g){g={t:[]};map.set(k,g);}g.t.push(i);}
 a.length=start*11;cityChunks=[];
 for(const g of map.values()){const s=a.length/11;let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
  for(const i of g.t){for(let j=0;j<33;j++)a.push(T[i*33+j]);for(let v=0;v<3;v++){const x=T[i*33+v*11],y=T[i*33+v*11+1],z=T[i*33+v*11+2];x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);z0=Math.min(z0,z);z1=Math.max(z1,z);}}
  cityChunks.push({s,e:a.length/11,x:(x0+x1)/2,y:(y0+y1)/2,z:(z0+z1)/2,r:Math.hypot(x1-x0,y1-y0,z1-z0)/2});}}
function drawCityChunks(m,eye){cityChunks.sort((p,q)=>Math.hypot(p.x-eye[0],p.z-eye[2])-Math.hypot(q.x-eye[0],q.z-eye[2]));const pl=[[m[3]+m[0],m[7]+m[4],m[11]+m[8],m[15]+m[12]],[m[3]-m[0],m[7]-m[4],m[11]-m[8],m[15]-m[12]],[m[3]+m[1],m[7]+m[5],m[11]+m[9],m[15]+m[13]],[m[3]-m[1],m[7]-m[5],m[11]-m[9],m[15]-m[13]],[m[3]+m[2],m[7]+m[6],m[11]+m[10],m[15]+m[14]],[m[3]-m[2],m[7]-m[6],m[11]-m[10],m[15]-m[14]]];
 for(const c of cityChunks){if(Math.hypot(c.x-eye[0],c.z-eye[2])-c.r>125)continue;let ok=true;for(const p of pl){const l=Math.hypot(p[0],p[1],p[2])||1;if((p[0]*c.x+p[1]*c.y+p[2]*c.z+p[3])/l<-c.r){ok=false;break;}}if(ok)gl.drawArrays(gl.TRIANGLES,c.s,c.e-c.s);}}
// 遠景(125mより先)の街並みは3Dをやめ、プレイヤーを囲む円筒に貼った1枚絵(canvasで生成した夜のビル群シルエット)で表現する。
// 3Dのビルは陣地近く(約135m以内)の約20棟だけ。絵は常にプレイヤーに追従するので無限遠の背景として見える。
let skyline=null,skyBuf2=null,skyN=0,SKL={};
function initSkyline(){try{if(gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS)<=9)return;
 const cv=document.createElement('canvas');cv.width=1024;cv.height=256;const c=cv.getContext('2d'),r=seeded(777);
 const layer=(n,wmin,wmax,hmin,hmax,col,litP,dim)=>{let x=-10;while(x<cv.width){const w=wmin+r()*(wmax-wmin),h=hmin+r()*(hmax-hmin);c.fillStyle=col;c.fillRect(x,cv.height-h,w,h);
   const cw=7,ch=9;for(let yy=cv.height-h+8;yy<cv.height-14;yy+=ch)for(let xx=x+4;xx<x+w-6;xx+=cw){const q=r();if(q<litP){c.fillStyle='rgba(255,205,120,'+(.55+r()*.4)+')';c.fillRect(xx,yy,3,4);}else if(q<litP+dim){c.fillStyle='rgba(70,76,100,.55)';c.fillRect(xx,yy,3,4);}}
   if(r()<.25){c.fillStyle=col;c.fillRect(x+w*.4,cv.height-h-10,3,10);}x+=w+(r()<.3?4+r()*10:0);}};
 layer(0,26,60,70,190,'rgb(38,36,50)',.04,.12);layer(0,22,52,50,150,'rgb(27,27,38)',.05,.14);layer(0,18,44,22,90,'rgb(18,18,26)',.06,.10);
 c.fillStyle='rgb(12,12,18)';c.fillRect(0,cv.height-6,cv.width,6);
 skyline=program2("attribute vec3 p;attribute vec2 u;uniform mat4 mvp;uniform vec3 off;varying vec2 U;void main(){U=u;gl_Position=mvp*vec4(p+off,1.0);}","precision mediump float;varying vec2 U;uniform sampler2D tex;uniform float lum;void main(){vec4 t=texture2D(tex,U);if(t.a<.5)discard;gl_FragColor=vec4(t.rgb*lum,1.0);}",['p','u']);
 for(const n of['mvp','off','lum'])SKL[n]=gl.getUniformLocation(skyline,n);gl.useProgram(skyline);gl.uniform1i(gl.getUniformLocation(skyline,'tex'),9);
 gl.activeTexture(gl.TEXTURE9);const tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tx);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cv);gl.generateMipmap(gl.TEXTURE_2D);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);
 const R=165,seg=48,H0=-12,H1=100,v=[];for(let i=0;i<seg;i++){const a0=i/seg*Math.PI*2,a1=(i+1)/seg*Math.PI*2,u0=i/seg*2,u1=(i+1)/seg*2,P0=[Math.sin(a0)*R,Math.cos(a0)*R],P1=[Math.sin(a1)*R,Math.cos(a1)*R];
  const A=[P0[0],H0,P0[1],u0,1],B=[P1[0],H0,P1[1],u1,1],C=[P1[0],H1,P1[1],u1,0],D=[P0[0],H1,P0[1],u0,0];v.push(...A,...B,...C,...A,...C,...D);}
 skyN=seg*6;skyBuf2=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf2);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);gl.useProgram(pr);
 }catch(e){console.warn('skyline unavailable',e);skyline=null;gl.useProgram(pr);}}
function drawSkyline(m,eye){if(!skyline)return;gl.useProgram(skyline);gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf2);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,20,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,2,gl.FLOAT,false,20,12);
 gl.uniformMatrix4fv(SKL.mvp,false,m);gl.uniform3f(SKL.off,eye[0],0,eye[2]);gl.uniform1f(SKL.lum,1.0);gl.drawArrays(gl.TRIANGLES,0,skyN);useMain();}
const seg={};let forestBlockers=[],burntBlockers=[],cityBlockers=[],curMap='forest',nightGain=.30;
function build(){
 // Extend the continuous ground plane around and behind the firing position.
 groundCells((xc,zc,s)=>{const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),path=Math.abs(xc-s/2+1.2*Math.sin(iz*.07));return path<Math.max(.6,5*(1-Math.abs(iz-75)/125))?[.34,.29,.20]:[.18+((ix*13+iz*7)%9)*.004,.23+((ix*7+iz*11)%8)*.004,.12+((ix*5+iz*3)%6)*.003];});
 seg.g1=a.length/11;for(let k=0;k<3;k++){let z=-75-k*34,old=P(-170,k*.35,z);for(let i=1;i<=75;i++){let x=-170+i*4.5,y=k*.35+Math.sin(i*.2+k)*3+Math.sin(i*.08+k)*5,n=P(x,y,z);tri(P(old[0],-1,z),old,n,[.29+k*.04,.36+k*.04,.30+k*.04]);old=n;}meta.mountains++;}
 seg.g2=a.length/11;for(let i=0;i<74;i++){let ang=Math.random()*Math.PI*2,dist=18+Math.random()*72,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=4+Math.random()*9,r=.9+Math.random()*1.3;treeShadow(x+r*.4,z-r*.25,r*1.75,r*1.35);blockers.push({x,y:h*.8,z,r:r*1.6+h*.16});cyl(x,h*.32,z,.17,h*.64,[.25,.18,.11]);for(let j=0;j<3;j++){const by=h*.28+j*h*.19,reach=r*(1.24-j*.24);cone(x+(Math.random()-.5)*.3,h*.4+j*h*.17,z,r*(1-j*.23),h*.58,[.16+Math.random()*.07,.29+Math.random()*.10,.16+Math.random()*.06]);
  }meta.trees++;}
 for(let i=0;i<30;i++){let ang=Math.random()*Math.PI*2,dist=24+Math.random()*58,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=3.8+Math.random()*4.8;treeShadow(x+1,z-.7,3.4,2.8);blockers.push({x,y:h*.78,z,r:2.8});cyl(x,h*.34,z,.22,h*.68,[.28,.20,.12]);let y=h*.78;for(let k=0;k<5;k++){const t=k*Math.PI*2/5,ex=x+Math.cos(t)*1.7,ez=z+Math.sin(t)*1.7;branch(x,h*.36,z,ex,y-.3,ez,.075,[.28,.20,.13]);// 2026-12-21 主枝から細い小枝を2本ずつ出す
   }const foliageBase=[.24+Math.random()*.05,.34+Math.random()*.07,.17+Math.random()*.04];for(let leaf=0;leaf<12;leaf++){const angle=leaf*Math.PI*2/12+(Math.random()-.5)*.3,spread=.55+Math.random()*.55,lx=x+Math.cos(angle)*spread,lz=z+Math.sin(angle)*spread,ly=y+(Math.random()-.4)*.62,scale=.5+Math.random()*.2,leafColor=[foliageBase[0]*(.88+Math.random()*.22),foliageBase[1]*(.88+Math.random()*.20),foliageBase[2]*(.86+Math.random()*.24)];ellipsoid(lx,ly,lz,1.02*scale,.78*scale,.91*scale,leafColor,3,6);meta.foliageClusters++;}meta.broadleaf++;meta.trees++;}
 for(let i=0;i<76;i++){let ang=Math.random()*Math.PI*2,dist=10+Math.random()*74,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7) x+=(x<0?-1:1)*7;let s=.28+Math.random()*.8,y=groundY(x,z)+s*.34,c=[.28+Math.random()*.09,.27+Math.random()*.08,.22+Math.random()*.06];treeShadow(x+s*.25,z-s*.15,s*1.6,s*1.25);rock(x,y,z,s,s*.55,s*.72,c,Math.random()*4e9);for(let fragment=0;fragment<2;fragment++){const angle=fragment*Math.PI+Math.random()*.7,offset=s*(.48+Math.random()*.18),fx=x+Math.cos(angle)*offset,fz=z+Math.sin(angle)*offset,fs=s*(.24+Math.random()*.12);rock(fx,groundY(fx,fz)+fs*.34,fz,fs,fs*.48,fs*.72,c.map(v=>v*(.82+Math.random()*.18)),Math.random()*4e9,4,6);meta.rockFragments++;}meta.rocks+=36;}
 for(let i=0;i<250;i++){let ang=Math.random()*Math.PI*2,dist=9+Math.random()*48,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7)x+=(x<0?-1:1)*7;for(let j=0;j<7;j++)blade(x+(Math.random()-.5)*.55,z+(Math.random()-.5)*.55,.28+Math.random()*.72,.035+Math.random()*.06,Math.random()*Math.PI*2,[.12+Math.random()*.07,.22+Math.random()*.10,.10+Math.random()*.05]);meta.grass+=21;}
 for(let i=0;i<160;i++){const x=(Math.random()-.5)*110,z=20-Math.random()*205,size=.035+Math.random()*.075,shade=.72+Math.random()*.28;ellipsoid(x,groundY(x,z)+size*.55,z,size*1.5,size*.55,size,[.29*shade,.28*shade,.22*shade],2,5);meta.groundDetail++;}
 seg.c0=a.length/11;// 2026-12-21 雲は空シェーダ(assets/tex/cloud.jpg)へ移行。旧: 球4個×13群の立体雲(約3.9万頂点)は廃止し、描画負荷と頂点数を削減。
 // 旧: for(let i=0;i<13;i++){let x=(Math.random()-.5)*130,y=18+Math.random()*13,z=-55-Math.random()*100;for(let j=0;j<4;j++)ball(x+(j-1.5)*2.4,y,z,2.6,[.80,.86,.9],9,14);meta.clouds++;}
 meta.clouds=sky?1:0;
 seg.c1=a.length/11;for(let i=0;i<9;i++){let x=(i-4)*5;box(x,.7,-24,.14,1.4,.14,[.42,.44,.38]);box(x,.16,-24,.9,.2,.5,[.32,.35,.30]);}
 seg.b0=a.length/11;forestBlockers=blockers.slice();buildBurnt();burntBlockers=blockers.slice(forestBlockers.length);blockers.length=forestBlockers.length;seg.y0=a.length/11;buildCity();chunkCity(seg.y0);cityBlockers=blockers.slice(forestBlockers.length);blockers.length=forestBlockers.length;
}
build();initSkyline();const env=a.length/11,buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
const stride=44,envData=new Float32Array(a);// 2026-12-16: 大型爆発の複数同時描画で一時頂点が増えるため、動的描画領域を1MBから8MBへ拡張。
gl.bufferData(gl.ARRAY_BUFFER,envData.byteLength+8388608,gl.DYNAMIC_DRAW);gl.bufferSubData(gl.ARRAY_BUFFER,0,envData);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);gl.enableVertexAttribArray(L.material);gl.vertexAttribPointer(L.material,2,gl.FLOAT,false,stride,36);
function useMain(){gl.useProgram(pr);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);gl.enableVertexAttribArray(L.material);gl.vertexAttribPointer(L.material,2,gl.FLOAT,false,stride,36);}
// 2026-12-21 空: 画面全体に1枚の板を描き、視線方向から色(旧CSSグラデーションと同じ色)と雲テクスチャを求める。立体の雲(約3.9万頂点)の代わり。
// 色の並びは旧CSS(#world3d の linear-gradient)と同一。視線の仰角0°=旧の画面中央、約21°上=旧の画面上端に対応させ、見た目の色を維持する。
const SKY={day:{s:[[.471,.725,.910],[.773,.886,.933],[.898,.906,.847]],mid:.62,cloud:[.98,.985,1],p:[.9,.004,.31,.97]},
 night:{s:[[.008,.016,.043],[.027,.063,.122],[.090,.137,.239]],mid:.45,cloud:[.16,.20,.34],p:[.9,.003,.51,.34]},
  city:{s:[[.012,.018,.045],[.06,.07,.12],[.26,.17,.15]],mid:.5,cloud:[.30,.22,.24],p:[.9,.004,.50,.42]},
 burnt:{s:[[.043,.020,.027],[.169,.055,.035],[.478,.208,.071]],mid:.5,cloud:[.50,.17,.08],p:[.9,.006,.47,.50]}};
// 2026-12-22 sky.png (R=clear, G=few clouds, B=cloudy) is sampled 3x with different rotation/scale so no tile repeat is visible. Weather: one of the 3 types is picked per page load.
const SKY_WX=(()=>{const q=/[?&]sky=([0-2])/.exec(location.search),i=q?+q[1]:Math.floor(Math.random()*3),w=[.2,.2,.2];w[i]=.6;return w;})();
// 2026-12-24 天候と時間(ゾンビモード)の段階 1〜5: 霧の色 / 霧の[開始距離, 広がり, 最大濃度] / 光の色味
const STAGE_FOG=[[.06,.085,.15],[.13,.15,.18],[.055,.075,.11],[.085,.095,.12],[.17,.018,.025]],STAGE_MIST=[[24,160,.82],[13,60,.86],[12,56,.86],[8,34,.9],[10,40,.88]],STAGE_LIGHT=[[1,1,1],[.9,.92,.95],[.74,.8,.92],[.6,.66,.8],[1.15,.48,.46]];
function drawSky(o,b,tanY,asp){if(!sky)return;const k=SKY[o.night?(o.map==='burnt'?'burnt':o.map==='city'?'city':'night'):'day'];
 gl.useProgram(sky);gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
 const st=o.night?Math.max(1,Math.min(5,o.stage|0)):1,m=[0,.45,.55,.85,.72][st-1],tone=c=>c.map((v,i)=>v*(1-m)+STAGE_FOG[st-1][i]*m);
 gl.uniform3fv(SU.camF,b.forward);gl.uniform3fv(SU.camR,b.right);gl.uniform3fv(SU.camU,b.up);gl.uniform3fv(SU.s0,tone(k.s[0]));gl.uniform3fv(SU.s1,tone(k.s[1]));gl.uniform3fv(SU.s2,tone(k.s[2]));gl.uniform3fv(SU.cloudCol,tone(k.cloud));gl.uniform4fv(SU.cloudP,k.p);gl.uniform2f(SU.tanXY,tanY*asp,tanY);gl.uniform1f(SU.mid,k.mid);gl.uniform3fv(SU.eye,b.eye);gl.uniform3fv(SU.wx,o.night?[.2,.4,.4]:SKY_WX);gl.uniform1f(SU.time,performance.now()/1000);
 gl.disable(gl.DEPTH_TEST);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.enable(gl.DEPTH_TEST);useMain();}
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
// 2026-12-21 月: クレーターと海(暗い模様)を描いた画像(fx.png右半分)を板に貼る。光輪は柔らかい光だまり画像を加算。
function drawMoon(mc,hc,right,up,stage=1){if(!fx||!fxReady||!lastMVP)return;const v=[],q=(c,r,uv,col)=>fxQuad(v,c.map((x,j)=>x-(right[j]+up[j])*r+0),c.map((x,j)=>x+(right[j]-up[j])*r),c.map((x,j)=>x+(right[j]+up[j])*r),c.map((x,j)=>x-(right[j]-up[j])*r),uv,col);
 if(stage===5){q(hc,70,GLOW_UV,[.75,.06,.04,.95]);q(mc,23,MOON_UV,[1.0,.2,.14,1]);}
 else{const veil=[1,.75,.4,.15][stage-1];q(hc,44,GLOW_UV,[.20,.26,.42,.85*veil]);q(mc,14,MOON_UV,[1.0,1.0,.92,veil]);}
 gl.useProgram(fx);gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferSubData(gl.ARRAY_BUFFER,0,new Float32Array(v));
 for(const[loc,n,off]of[[0,3,0],[1,2,12],[2,4,20]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,36,off);}
 gl.uniformMatrix4fv(FU.mvp,false,lastMVP);gl.uniform1f(FU.time,0);gl.enable(gl.BLEND);gl.depthMask(false);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.uniform1f(FU.mode,1);gl.drawArrays(gl.TRIANGLES,0,6);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniform1f(FU.mode,3);gl.drawArrays(gl.TRIANGLES,6,6);
 gl.depthMask(true);gl.disable(gl.BLEND);useMain();}
function drawNightSky(eye,stage=1){if(!starVerts)starVerts=buildStars();
 const mc=MOON_DIR.map((x,j)=>eye[j]+x*298),hc=MOON_DIR.map((x,j)=>eye[j]+x*306),{right,up}=skyBasis(MOON_DIR);// ハローは月より奥(306)に置き、同一平面のZファイティングを避ける
 const stars=Float32Array.from(starVerts);for(let i=0;i<stars.length;i+=11){stars[i]+=eye[0];stars[i+1]+=eye[1];stars[i+2]+=eye[2];}
 const halo=[],moon=[];// 2026-12-21 月と光輪はテクスチャ付きの一枚絵(drawMoon)へ。旧: skyDisc 40角形の単色円盤。
 gl.enable(gl.DEPTH_TEST);let at=envData.byteLength;
 // 2026-12-22 09:58 JST: 2026-12-21の月・光輪のテクスチャ化(drawMoon)で通常配列を渡す呼び出しが無くなり、Float32Array変換は到達不能になったためコメントアウト（GitHub Actionsエラー修正対応）。
 // const f=arr instanceof Float32Array?arr:new Float32Array(arr);
 const draw=(f,em)=>{gl.bufferSubData(gl.ARRAY_BUFFER,at,f);gl.uniform3f(L.emissive,em[0],em[1],em[2]);gl.drawArrays(gl.TRIANGLES,at/stride,f.length/11);at+=f.byteLength;};
 gl.uniform1f(L.lightGain,0);// 空オブジェクトは月光の陰影を受けず、発光のみで描く
 const star=[1,.55,0,0,0][stage-1];draw(stars,[.55*star,.58*star,.72*star]);
 gl.uniform3f(L.emissive,0,0,0);gl.uniform1f(L.lightGain,nightGain);drawMoon(mc,hc,right,up,stage);meta.moon=true;meta.nightSky=true;}
// 2026-12-21 ゾンビの関節リグ。描画(drawZombie)と当たり判定(index.htmlのhumanRegions)が同じ姿勢計算を共有する。
// 座標は足元を原点とするローカル座標（+zが前方、+yが上）。yaw回転とワールド位置は呼び出し側で適用する。
function zombieRig(t){const z=t.zombie,v=z.variant,fade=Math.max(.015,Math.min(1,t.alpha)),s=v.build*fade,ph=z.walkPhase,run=z.runner?1:0,state=z.state;
 const fall=state==='dying'?Math.min(1,z.dyingT/z.dyingDuration):0,stag=state==='stun'?.9:z.stagger>0?Math.min(1,z.stagger/.18):0,att=state==='attack'?Math.sin(Math.PI*Math.min(1,z.stateT/z.attackLength)):0;
 const turn=Math.max(-1,Math.min(1,z.turnVel/3)),idle=(1-fall)*(1-Math.min(1,Math.abs(turn)*2)),sw=Math.sin(z.idleT*1.6),lean=.14+.16*run+.30*att-.30*stag+.035*sw*idle,amp=(.5+.3*run)*(1-fall),hipY=.95,cl=Math.cos(lean),sl=Math.sin(lean),th=-fall*Math.PI/2*.98,cf=Math.cos(th),sf=Math.sin(th);
 const fl=q=>[q[0],q[1]*cf-q[2]*sf+.13*fall,q[1]*sf+q[2]*cf],lt=(x,y,zz)=>{const dy=y-hipY;return[x+turn*.12*dy+.03*Math.sin(z.idleT*1.1)*idle*dy,hipY+dy*cl-zz*sl,dy*sl+zz*cl];};
 const U=(x,y,zz)=>fl(lt(x,y,zz)).map(c=>c*s),Lw=(x,y,zz)=>fl([x,y,zz]).map(c=>c*s);
 const dir=(a)=>[0,-Math.cos(a),Math.sin(a)],add=(A,B,k)=>[A[0]+B[0]*k,A[1]+B[1]*k,A[2]+B[2]*k];
 if(z.type==='crawler'){// 2026-12-24 這う敵: 胴を地面近くへ水平にし、肘を張った腕で這い進む。当たり判定も同じ姿勢を使う。
  const C=(x,y,zz)=>[x*s,y*(1-.6*fall)*s,zz*s],crawl=side=>Math.sin(ph+(side>0?0:Math.PI))*(1-fall),lunge=.16*att-.1*stag;
  const box3=(p0,p1,rx)=>({c:[(p0[0]+p1[0])/2,(p0[1]+p1[1])/2,(p0[2]+p1[2])/2],rx:rx*s,ry:Math.abs(p1[1]-p0[1])/2+.07*s,rz:Math.abs(p1[2]-p0[2])/2+.07*s});
  const arms=[-1,1].map(side=>{const k=crawl(side),sh=C(side*.24,.42,.36),el=C(side*.44,.30,.52+.14*k+lunge),ha=C(side*.36,.05+.1*Math.max(0,k),.76+.24*k+lunge);return{side,sh,el,ha,hit:box3(sh,ha,.11)};});
  const legs=[-1,1].map(side=>{const k=-crawl(side),hip=C(side*.12,.34,-.24),kn=C(side*.27,.15,-.54+.14*k),an=C(side*.22,.09,-.96+.1*k);return{side,hip,kn,an,foot:C(side*.22,.07,-1.06+.1*k),hit:box3(hip,an,.13)};});
  return{s,fall,head:{c:C(0,.56,.62+lunge),r:.125*s},torso:{c:C(0,.40,.12),rx:.23*s,ry:.17*s,rz:.38*s},pelvis:C(0,.36,-.24),neck:[C(0,.47,.42),C(0,.53,.56+lunge)],arms,legs};}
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
 const kind=t.zombie.type;
 if(kind==='armored'){const T=at(rig.torso.c),H=at(rig.head.c),hr=rig.head.r,plate=[.36,.42,.30],rim=[.62,.64,.68];// 2026-12-24 装甲: 胸当て・肩当て・兜(頭への1発で脱げる)
  ellipsoid(T[0],T[1]+.02*s,T[2]+.085*s,.21*s,.25*s,.075*s,plate,5,8);ellipsoid(T[0],T[1]+.02*s,T[2]-.085*s,.2*s,.24*s,.07*s,plate,5,8);
  ellipsoid(T[0],T[1]+.06*s,T[2]+.158*s,.13*s,.022*s,.018*s,rim,3,6);ellipsoid(T[0],T[1]-.1*s,T[2]+.152*s,.13*s,.022*s,.018*s,rim,3,6);
  for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.03*s,q[1]+.03*s,q[2],.12*s,.08*s,.12*s,plate,4,7);}
  if(t.zombie.helmet){ellipsoid(H[0],H[1]+.035*s,H[2]-.005*s,hr*1.2,hr*.95,hr*1.18,plate,5,10);ellipsoid(H[0],H[1]+.005*s,H[2],hr*1.34,hr*.17,hr*1.3,rim,3,10);}}
 else if(kind==='bomber'){const T=at(rig.torso.c),pulse=1+.09*Math.sin(t.zombie.idleT*7),sac=[.62,.95,.12],hot=[1,.55,.05];// 2026-12-24 爆発型: 脈打つ腹の瘤と背中の膿疱
  ellipsoid(T[0],T[1]-.1*s,T[2]+.12*s,.23*s*pulse,.22*s*pulse,.19*s*pulse,sac,7,11);
  for(const [dx,dy,dz,r] of [[-.13,.02,.26,.055],[.11,-.16,.27,.065],[.04,.1,.24,.045],[-.16,.16,-.08,.085],[.14,.08,-.12,.075],[0,-.08,-.14,.07]])ball(T[0]+dx*s,T[1]+dy*s,T[2]+dz*s,r*s*pulse,hot,5,8);}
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
   ellipsoid(T[0],T[1]-.02*s,T[2]+.1*s,.19*s,.23*s,.045*s,[.34,.38,.46],5,9);// 硬化した装甲板(防御上昇の目印)
   for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.03*s,q[1]+.02*s,q[2],.13*s,.09*s,.13*s,[.4,.45,.54],4,7);}
   for(const sd of [-1,1]){ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.032*s,[1,.7,.15],4,6);}
   for(const a of rig.arms){const q=at(a.sh);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.18*s,q[1]+.3*s,q[2]-.06*s],.04);}
   for(let i=0;i<3;i++)sp([T[0],T[1]+.18*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.3*s],.035);
   for(const [dx,dy,rx,ry] of [[0,.1,.015,.2],[-.1,0,.012,.14],[.1,-.05,.012,.16],[0,-.15,.02,.1]])ellipsoid(T[0]+dx*s,T[1]+dy*s,T[2]+.125*s,rx*s,ry*s,.01*s,glow,3,6);
   ellipsoid(H[0],H[1]-.05*s,H[2]+.1*s,.05*s,.012*s,.012*s,glow,3,6);}
  // 頭の角(全形態)。予告中は赤熱して伸び、撃った直後は折れた根元だけになって生え直す。
  const wind=t.zombie.drillWind>0,grow=wind?1.25:Math.max(.12,1-(t.zombie.hornT||0)/1.8),size=(bp===3?1.25:1)*hr*2.1;
  for(const sd of [-1,1]){const base=[H[0]+sd*hr*.6,H[1]+hr*.65,H[2]],c=wind?[1,.42,.12]:bone,at2=(x,y,z)=>[base[0]+sd*x*size*grow,base[1]+y*size*grow,base[2]+z*size*grow];
   const A=at2(.55,.3,0),B=at2(.75,.78,.15),C=at2(.6,1.2,.42);zSeg(base,A,.075*s,.055*s,[.34,.24,.18]);zSeg(A,B,.055*s,.032*s,c);zSeg(B,C,.032*s,.004*s,c);meta.horns+=grow>.9?1:0;}}
 targetFrame=null;}
// 飛んでいく角: 頭の角と同じ反った形のまま、進行方向に対して横向きに回転する(正面からでも角の形が見える)。
// pt(x,y,d): x,y は角の形の平面、d は進行方向のずれ。
function flyingHorn(g,time){const p=g.position,v=g.velocity,l=Math.hypot(...v),u=v.map(x=>x/l),sl=Math.hypot(u[0],u[2]),e=[-u[2]/sl,0,u[0]/sl],n=[u[1]*e[2]-u[2]*e[1],u[2]*e[0]-u[0]*e[2],u[0]*e[1]-u[1]*e[0]];
 const pt=(x,y,d,w)=>{const c=Math.cos(w),s=Math.sin(w),a=x*c-y*s,b=x*s+y*c;return[p[0]+u[0]*d+e[0]*a+n[0]*b,p[1]+u[1]*d+e[1]*a+n[1]*b,p[2]+u[2]*d+e[2]*a+n[2]*b];};
 const path=[[-.45,-.55,0,.15],[.08,-.27,.04,.125],[.34,.17,.1,.085],[.28,.55,.18,.045],[.04,.78,.28,.004]],spin=time*13;
 for(let i=0;i<path.length-1;i++){const[x0,y0,d0,r0]=path[i],[x1,y1,d1,r1]=path[i+1];
  zSeg(pt(x0,y0,d0,spin),pt(x1,y1,d1,spin),r0,r1,i?[1,.97,.82]:[.62,.34,.2]);}
 for(const[x,y,d,r]of path.slice(1,4)){const q=pt(x,y,d,spin);ball(q[0],q[1],q[2],r*1.1,[.62,.34,.18],3,7);}// 節
 for(let i=1;i<=6;i++){const q=pt(Math.sin(i*2.4)*.16,Math.cos(i*1.7)*.16,-i*.45,spin);ball(q[0],q[1],q[2],.05-i*.006,[1,.45,.08],3,5);}// 火花の尾
}
// 2026-12-21 ゾンビモードの陣地小物（夜のみ・見た目専用で判定/遮蔽なし）: 陣地外周の木柵と、周囲の墓石。AIM練習(昼)では描かない。
function yardProps(o){const q=o.boundary,zo=7,x0=q.x0-.6,x1=q.x1+.6,z0=zo+q.z0-.6,z1=zo+q.z1+.6,wood=[.20,.15,.11],wood2=[.15,.11,.08],stone=[.30,.32,.36],moss=[.17,.24,.16];let n=0;
 const post=(x,z)=>{const g=groundY(x,z);box(x,g+.45,z,.09,.9,.09,wood);n++;};
 const rail=(ax,az,bx,bz)=>{const g=groundY((ax+bx)/2,(az+bz)/2),w=Math.abs(bx-ax)||.05,d=Math.abs(bz-az)||.05;for(const h of [.38,.72])box((ax+bx)/2,g+h,(az+bz)/2,w,.06,d,wood2);};
 for(let x=x0;x<=x1+1e-6;x+=1){post(x,z0);post(x,z1);}for(let z=z0+1;z<z1-1e-6;z+=1){post(x0,z);post(x1,z);}
 rail(x0,z0,x1,z0);rail(x0,z1,x1,z1);rail(x0,z0,x0,z1);rail(x1,z0,x1,z1);
 const cx=(q.x0+q.x1)/2,cz=zo+(q.z0+q.z1)/2;
 for(let i=0;i<16;i++){const ang=i*2.399963,rad=9.5+(i%5)*1.1,x=cx+Math.sin(ang)*rad,z=cz+Math.cos(ang)*rad,g=groundY(x,z),h=.55+.18*(i%3),w=.38+.06*(i%2);
  if(o.map==='city'){box(x,g+.3,z,1.1,.6,.4,[.46,.46,.44]);n++;}// 市街地は墓石の代わりにコンクリートブロック
  else{box(x,g+h/2,z,w,h,.1,i%4===0?moss:stone);ellipsoid(x,g+h,z,w/2,.11,.05,i%4===0?moss:stone,3,8);box(x,g+.04,z,w+.2,.08,.32,[.11,.12,.1]);n+=3;}}
 meta.yardProps=n;}
// 2026-12-21 木の柵: 陣地境界(青枠)の上に支柱と2段の横木を並べる。ゾンビが取り付いて攻撃している付近は横木が外れて垂れ下がる。
function drawFence(o){const q=o.boundary;if(!q)return;const zoff=7,x0=q.x0,x1=q.x1,z0=zoff+q.z0,z1=zoff+q.z1,brk=(o.fence&&o.fence.breaks)||[],col=[.33,.22,.12],dark=[.22,.14,.08],first=a.length,N=8,segs=[];
 // 2026-12-24 耐久値: hp は辺ごとの割合(0=x0 1=x1 2=z0 3=z1)。0で倒壊、半分未満で傷んだ横木が垂れる。level(0〜4) は補強の段階で、高いほど鉄で覆う。鉄板は耐久が減るほど剥がれる。
 const hp=(o.fence&&o.fence.hp)||[1,1,1,1],SIDE=[2,1,3,0],level=(o.fence&&o.fence.level)|0,iron=[.45,.47,.52],plate=[.62,.67,.76],rivet=[.94,.96,1];meta.fenceIron=0;meta.fenceBroken=hp.filter(v=>v<=0).length;
 const hit=(x,z)=>{for(const p of brk){const dx=p[0]-x,dz=p[1]-z;if(dx*dx+dz*dz<2.6)return true;}return false;},gy=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);
 for(const [ax,az,bx,bz] of [[x0,z0,x1,z0],[x1,z0,x1,z1],[x1,z1,x0,z1],[x0,z1,x0,z0]])for(let i=0;i<N;i++)segs.push([ax+(bx-ax)*i/N,az+(bz-az)*i/N,ax+(bx-ax)*(i+1)/N,az+(bz-az)*(i+1)/N]);
 for(let i=0;i<segs.length;i++){const [px,pz,nx,nz]=segs[i],g=gy(px,pz),g2=gy(nx,nz),mx=(px+nx)/2,mz=(pz+nz)/2,left=hp[SIDE[Math.floor(i/N)]];
  if(left<=0){// 倒壊: 折れた支柱と地面に散らばる横木
   cyl(px,g+.14,pz,.07,.28,dark);if(i%2===0)branch(px,g+.07,pz,nx+(nz-pz)*.5,g2+.06,nz-(nx-px)*.5,.045,dark);continue;}
  cyl(px,g+.55,pz,.07,1.1,col);
  if(level>0){// 1:支柱の鉄帯と鉄の横棒 2:下半分の鉄板 3:上段まで(中ほどに覗き穴) 4:上端に鉄の杭
   cyl(px,g+1.12,pz,.085,.08,iron);cyl(px,g+.2,pz,.088,.09,iron);branch(px,g+.75,pz,nx,g2+.75,nz,.03,iron);
   if(level>1&&((i%N)*3%N)/N<left){const w=Math.abs(nx-px)*.94||.06,d=Math.abs(nz-pz)*.94||.06,mg=(g+g2)/2,dx=(nz-pz)*.07,dz=(px-nx)*.07;meta.fenceIron++;
    box(mx+dx,mg+.3,mz+dz,w,.44,d,plate);
    if(level>2)box(mx+dx,mg+.83,mz+dz,w,.24,d,plate);
    for(const u of[-.3,.3]){const rx=mx+dx*1.6+(nx-px)*u,rz=mz+dz*1.6+(nz-pz)*u;ball(rx,mg+.46,rz,.025,rivet,3,5);ball(rx,mg+.14,rz,.025,rivet,3,5);}
    if(level>3)for(const u of[-.25,.25]){const sx=mx+dx+(nx-px)*u,sz=mz+dz+(nz-pz)*u;branch(sx,mg+.92,sz,sx+dx*1.5,mg+1.2,sz+dz*1.5,.028,rivet);}}}
  if(hit(mx,mz)||(left<.5&&i%3===1)){branch(px,g+.95,pz,nx,g2+.22,nz,.045,dark);branch(px,g+.55,pz,mx,g+.08,mz,.045,dark);}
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
 let b=basis(o),eye=b.eye,center=eye.map((v,i)=>v+b.forward[i]*20),fov=2*Math.atan(Math.tan((o.fov||68)*Math.PI/360)/(w/h)),m=mult(persp(fov,w/h,.1,420),view(eye,center,b.right));gl.uniformMatrix4fv(L.m,false,m);gl.uniform3f(L.cameraPos,eye[0],eye[1],eye[2]);meta.nightSky=!!o.night;const map=o.map==='burnt'?'burnt':o.map==='city'?'city':'forest';meta.map=map;if(map!==curMap){blockers.length=0;blockers.push(...(map==='burnt'?burntBlockers:map==='city'?cityBlockers:forestBlockers));curMap=map;}gl.uniform1f(L.winGlow,map==="city"&&o.night?1:0);if(facadeOK)gl.uniform1f(L.facadeOn,1);if(o.night){const tint=STAGE_LIGHT[Math.max(1,Math.min(5,o.stage|0))-1],LT=(loc,x,y,z)=>gl.uniform3f(loc,x*tint[0],y*tint[1],z*tint[2]);// 2026-12-21 ゾンビモード専用の夜間ライティング。月明かりは弱い方向光、環境光は青暗く、フォグは暗い夜色。
 gl.uniform3f(L.sunDirection,...MOON_DIR);LT(L.skyAmbient,.17,.21,.34);LT(L.groundAmbient,.075,.085,.12);LT(L.sunColor,.42,.52,.78);gl.uniform3f(L.fog,.06,.085,.15);nightGain=.30;
  if(map==='burnt'){LT(L.skyAmbient,.36,.28,.30);LT(L.groundAmbient,.22,.145,.11);LT(L.sunColor,.66,.52,.62);gl.uniform3f(L.fog,.17,.085,.055);nightGain=.52;}if(map==='city'){LT(L.skyAmbient,.50,.51,.64);LT(L.groundAmbient,.32,.31,.35);LT(L.sunColor,.58,.64,.88);gl.uniform3f(L.fog,.14,.12,.15);nightGain=.85;}// 焼野原: 炎の照り返しで明るく暖色
  gl.uniform1f(L.lightGain,nightGain);}
 else{gl.uniform3f(L.sunDirection,-.42,.88,.24);gl.uniform3f(L.skyAmbient,.48,.58,.72);gl.uniform3f(L.groundAmbient,.22,.20,.15);gl.uniform3f(L.sunColor,1.0,.91,.76);gl.uniform3f(L.fog,.62,.72,.78);gl.uniform1f(L.lightGain,1.0);}
 const stage=o.night?Math.max(1,Math.min(5,o.stage|0)):1,mist=STAGE_MIST[stage-1];meta.stage=stage;gl.uniform3f(L.mist,mist[0],mist[1],mist[2]);
 if(stage>1)gl.uniform3f(L.fog,...STAGE_FOG[stage-1]);
 gl.uniform1f(L.weaponPass,0);gl.uniform3f(L.emissive,0,0,0);
 lastMVP=m;drawSky(o,b,Math.tan(fov/2),w/h);if(map==="city")drawSkyline(m,eye);gl.bindBuffer(gl.ARRAY_BUFFER,buf);if(map==='burnt'){for(const[s,e]of[[seg.g1,seg.g2],[seg.c0,seg.c1],[seg.b0,seg.y0]])gl.drawArrays(gl.TRIANGLES,s,e-s);}else if(map==="city")drawCityChunks(m,eye);else gl.drawArrays(gl.TRIANGLES,0,seg.b0);drawBoundary(o);if(o.fence)drawFence(o);if(o.night)drawNightSky(eye,stage);
 // 2026-12-15: 旧的平板標的・支柱・同心円描画は、人型3D標的への置換で不要。
 /*
 a.length=0;for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,k=projectPoint(p,o);if(!k.visible)continue;targetFrame={x:p[0],y:p[1],z:p[2],yaw:Math.atan2(basis(o).eye[0]-p[0],basis(o).eye[2]-p[2])};const ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),fade=Math.max(.015,Math.min(1,t.alpha??1)),hh=r*2.5*fade,ww=r*2.65*fade,by=p[1]-hh/2,shade=[.12,.13,.11],board=t.kind==='steel'?[.43,.46,.48]:[.48,.47,.39];quad(P(p[0]-r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]-r*.62*fade),P(p[0]+r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]+r*.62*fade),shade);box(p[0],ground+(by-ground)/2,p[2],.075*fade,Math.max(.01,by-ground),.075*fade,[.24,.25,.23]);box(p[0],by+hh/2,p[2],ww,hh,.10*fade,board);box(p[0],ground+.09*fade,p[2],r*1.5*fade,.16*fade,r*.75*fade,[.27,.28,.25]);box(p[0]-ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);box(p[0]+ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);
   for(const side of [-1,1]){let zz=p[2]+side*.056*fade;discXY(p[0],p[1],zz,r*.98*fade,[.18,.19,.17]);discXY(p[0],p[1],zz+side*.001*fade,r*.66*fade,[.69,.68,.59]);discXY(p[0],p[1],zz+side*.002*fade,r*.33*fade,[.16,.17,.15]);for(const hit of t.marks||[])discXY(p[0]+hit.dx*r*fade,p[1]+hit.dy*r*fade,zz+side*.004*fade,r*.055*fade,[.055,.06,.055]);}
   billboardHpBar(p[0],p[1]+r*1.55*fade,p[2],r,t.trackHp,t.trackHpMax,fade,b);
 targetFrame=null;}
 */
 // Heads and torsos are separate world-space meshes; local vertical dimensions are shared with humanRegions().
 meta.targetShadows=0;meta.frostShells=0;meta.yardProps=0;meta.zombieLod=0;meta.special=0;meta.grenades=0;meta.drills=0;meta.drillAims=0;meta.horns=0;
 a.length=0;if(o.night&&o.boundary)yardProps(o);for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,projection=projectPoint(p,o);if(!projection.visible)continue;if(t.targetType==='zombie'){drawZombie(t,p,projection.depth>ZLOD_DIST||o.quality==='low');if(t.zombie.type)meta.special++;if(t.frost){drawFrostShell(p);meta.frostShells++;}meta.zombieLod+=projection.depth>ZLOD_DIST||o.quality==='low'?1:0;continue;}const targetGround=groundY(p[0],p[2]);ellipsoid(p[0],targetGround+.024,p[2],r*.62,.012,r*.25,[.105,.12,.095],2,12);meta.targetShadows++;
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
 for(const g of o.grenades||[]){const[x,y,z]=g.position;ellipsoid(x,y,z,.09,.11,.09,[.16,.24,.10],6,9);ball(x,y+.12,z,.035,[.6,.62,.66],4,6);if(Math.floor(g.fuse*10)%2===0)ball(x,y+.16,z,.04,[1,.12,.06],4,6);meta.grenades++;}
 // ボスの角ドリル: 予告中は地面に赤い線と角の光。狙いが固定されると線が明るくなる。
 for(const m of o.drillAims||[]){const f=m.from,c=m.locked?[1,.12,.08]:[.62,.10,.10];ball(f[0],f[1]+2.2,f[2],m.locked?.24:.16,[1,.45,.1],6,8);
  for(const to of m.to){const dx=to[0]-f[0],dz=to[2]-f[2],l=Math.hypot(dx,dz)||1,ux=dx/l,uz=dz/l,w=m.locked?.13:.07,y=to[1]-1.14,ex=to[0]+ux*2.5,ez=to[2]+uz*2.5;
   quad(P(f[0]-uz*w,y,f[2]+ux*w),P(f[0]+uz*w,y,f[2]-ux*w),P(ex+uz*w,y,ez-ux*w),P(ex-uz*w,y,ez+ux*w),c);meta.drillAims++;}}
 if((o.drills||[]).length){// 夜でも見えるように、角だけ自己発光させて別に描く
  const first=a.length;targetFrame=null;for(const g of o.drills){flyingHorn(g,o.time||0);meta.drills++;}
  const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,.42,.34,.2);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}
 if(a.length){const td=new Float32Array(a);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,td);gl.drawArrays(gl.TRIANGLES,env,td.length/11);a.length=0;}if(map==="burnt"||map==="city")drawFires(o);drawHitExplosions(o);drawDeathFx(o);drawPowerFx(o);drawTracers(o,b);gl.clear(gl.DEPTH_BUFFER_BIT);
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
 // 2026-12-22 09:58 JST: 2026-12-21の武器モデル刷新で旧武器形状がコメントアウトされ、CZ()の呼び出しが無くなったためコメントアウト（GitHub Actionsエラー修正対応）。
 // const CZ=(px,py,pz,r,len,k)=>matCylZ(px,py,pz,r,len,mat[k].c,mat[k].r,mat[k].m);
 const CY=(px,py,pz,r,h,k)=>matCyl(px,py,pz,r,h,mat[k].c,12,mat[k].r,mat[k].m);
 const TB=(px,py,pz,w,h,d,k,tilt)=>{const c=Math.cos(tilt),s=Math.sin(tilt),pt=[];for(const sx of[-1,1])for(const sy of[-1,1])for(const sz of[-1,1]){const yy=sy*h/2,zz=sz*d/2;pt.push(P(px+sx*w/2,py+yy*c-zz*s,pz+yy*s+zz*c));}
  withMaterial(mat[k].r,mat[k].m,()=>{for(const f of[[1,5,7,3],[4,0,2,6],[0,1,3,2],[5,4,6,7],[3,7,6,2],[0,4,5,1]])quad(pt[f[0]],pt[f[1]],pt[f[2]],pt[f[3]],mat[k].c);});};// 傾き付き箱(X軸まわり)
 const CT=(px,py,pz,r0,r1,len,k,sg=12)=>withMaterial(mat[k].r,mat[k].m,()=>{for(let i=0;i<sg;i++){const t=i*Math.PI*2/sg,u=(i+1)*Math.PI*2/sg;quad(P(px+Math.cos(t)*r0,py+Math.sin(t)*r0,pz),P(px+Math.cos(u)*r0,py+Math.sin(u)*r0,pz),P(px+Math.cos(u)*r1,py+Math.sin(u)*r1,pz-len),P(px+Math.cos(t)*r1,py+Math.sin(t)*r1,pz-len),mat[k].c);}});// 先細り円柱(+Zから-Zへ)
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
 // 2026-12-21 武器の作り込み: 傾き箱(TB)・先細り円柱(CT)を追加し、レール歯・排莢口・トリガーガード・湾曲マガジン・ハンドガード等を再現。
 // 照準・銃口位置は従来どおり(銃身終端 handgun z-.72 / shotgun z-1.80 / sniper z-2.53 / assault z-1.78 / smg z-.70、照準器の高さも維持)。
 if(type==='handgun'){
   B(x,y+.075,z-.22,.17,.11,.54,'coated');B(x,y+.075,z-.50,.172,.112,.04,'steel');CT(x,y+.03,z-.49,.04,.036,.23,'steel',10);
   for(let i=0;i<5;i++){B(x-.087,y+.075,z+.02+i*.03,.008,.09,.012,'rubber');B(x+.087,y+.075,z+.02+i*.03,.008,.09,.012,'rubber');}
   B(x+.089,y+.085,z-.20,.01,.05,.13,'rubber');B(x-.03,y+.17,z+.0,.025,.045,.035,'steel');B(x+.03,y+.17,z+.0,.025,.045,.035,'steel');B(x,y+.17,z-.46,.02,.05,.03,'steel');
   B(x,y-.035,z-.14,.15,.075,.40,'polymer');B(x,y-.045,z-.33,.13,.02,.12,'steel');
   B(x,y-.095,z-.07,.035,.012,.20,'polymer');B(x,y-.125,z-.17,.035,.055,.012,'polymer');B(x,y-.10,z-.10,.014,.06,.016,'steel');
   TB(x,y-.22,z+.04,.13,.30,.18,'polymer',-.22);TB(x,y-.22,z+.135,.06,.30,.022,'rubber',-.22);TB(x,y-.375,z+.085,.145,.035,.19,'steel',-.22);
   B(x-.09,y+.0,z-.10,.012,.03,.05,'steel');B(x,y+.145,z+.12,.05,.02,.03,'coated');
 }else if(type==='shotgun'){
   B(x,y+.02,z-.42,.30,.19,.50,'coated');B(x+.155,y+.04,z-.40,.01,.06,.16,'rubber');B(x+.155,y-.03,z-.28,.01,.04,.10,'steel');
   CT(x,y+.04,z-.70,.045,.042,1.10,'steel',12);CT(x,y-.045,z-.70,.04,.04,1.0,'coated',10);CT(x,y-.045,z-1.70,.047,.047,.05,'steel',10);
   B(x,y+.088,z-1.25,.022,.012,1.1,'steel');CY(x,y+.105,z-1.74,.012,.035,'brass');B(x,y+.12,z-.30,.03,.04,.03,'steel');
   B(x,y-.04,z-.98,.15,.11,.42,'wood');for(let i=0;i<6;i++)B(x,y-.04,z-.82-i*.055,.158,.116,.014,'rubber');
   TB(x,y-.03,z+.22,.11,.22,.62,'wood',-.06);B(x,y-.04,z+.53,.09,.17,.03,'rubber');TB(x,y-.17,z-.14,.09,.24,.13,'wood',-.3);
   B(x,y-.10,z-.30,.035,.012,.18,'polymer');B(x,y-.115,z-.22,.014,.055,.016,'steel');B(x+.16,y+.03,z-.30,.05,.022,.07,'steel');
   for(let i=0;i<3;i++)CY(x-.16,y+.0,z-.2-i*.06,.016,.05,'brass');
 }else if(type==='sniper'){
   CT(x,y+.02,z-.05,.095,.095,.62,'coated',12);B(x,y-.15,z-.34,.12,.16,.22,'coated');B(x,y-.14,z-.34,.125,.03,.23,'steel');
   CT(x,y+.025,z-.62,.062,.036,1.91,'steel',12);CT(x,y+.025,z-2.30,.05,.05,.23,'steel',10);for(let i=0;i<3;i++){B(x,y+.07,z-2.12-i*.05,.07,.012,.02,'rubber');B(x,y-.02,z-2.12-i*.05,.07,.012,.02,'rubber');}
   TB(x,y-.03,z+.34,.14,.22,.78,'wood',-.07);B(x,y-.03,z-.88,.14,.10,.80,'wood');B(x,y-.04,z+.72,.12,.17,.03,'rubber');TB(x,y-.17,z+.0,.09,.22,.12,'wood',-.25);
   B(x,y-.10,z-.10,.035,.012,.18,'polymer');B(x,y-.115,z-.02,.014,.055,.016,'steel');
   B(x+.17,y+.03,z-.12,.20,.022,.024,'steel');B(x+.285,y+.03,z-.12,.06,.06,.06,'steel');
   B(x,y+.23,z-.46,.09,.12,.55,'rubber');CY(x,y+.24,z-.38,.125,.32,'rubber');CY(x,y+.24,z-.70,.105,.12,'steel');
   B(x,y-.26,z-.55,.045,.32,.06,'steel');B(x+.14,y-.26,z-.55,.045,.32,.06,'steel');
   CY(x,y+.24,z-.52,.115,.38,'coated');CY(x,y+.24,z-.86,.10,.055,'steel');CY(x,y+.24,z-.19,.11,.055,'steel');
   CY(x,y+.39,z-.55,.052,.12,'coated');CY(x,y+.24,z-.55,.074,.018,'glass');B(x,y+.12,z-.55,.24,.045,.36,'coated');
   B(x+.14,y+.27,z-.55,.06,.06,.06,'steel');B(x-.14,y+.27,z-.55,.06,.06,.06,'steel');
 }else if(type==='smg'){
   B(x,y,z-.08,.34,.19,.42,'coated');B(x,y+.10,z-.11,.29,.045,.34,'steel');B(x,y+.125,z-.15,.09,.015,.30,'steel');
   for(let i=0;i<8;i++)B(x,y+.136,z-.02-i*.04,.09,.01,.016,'rubber');
   CT(x,y+.0,z-.28,.095,.095,.36,'polymer',10);for(let i=0;i<4;i++){B(x-.098,y+.0,z-.33-i*.07,.008,.05,.04,'rubber');B(x+.098,y+.0,z-.33-i*.07,.008,.05,.04,'rubber');}
   CT(x,y+.02,z-.60,.03,.03,.10,'steel',10);B(x,y+.075,z-.62,.03,.06,.03,'steel');
   TB(x,y-.27,z-.34,.085,.34,.15,'coated',.18);B(x,y-.45,z-.28,.09,.02,.16,'polymer');
   TB(x,y-.2,z+.12,.10,.30,.15,'polymer',-.3);B(x,y-.115,z-.06,.03,.012,.2,'polymer');B(x,y-.12,z-.05,.014,.06,.016,'steel');
   B(x+.175,y+.04,z-.05,.01,.06,.14,'rubber');B(x-.1,y+.0,z+.4,.015,.015,.5,'steel');B(x+.1,y+.0,z+.4,.015,.015,.5,'steel');B(x,y-.04,z+.66,.2,.13,.016,'rubber');
   B(x,y+.19,z-.08,.13,.075,.17,'rubber');B(x,y+.30,z-.18,.18,.10,.16,'rubber');B(x,y+.30,z-.18,.12,.055,.12,'glass');B(x,y+.22,z-.12,.14,.035,.24,'coated');
   B(x+.18,y+.015,z-.05,.035,.05,.10,'brass');B(x,y+.06,z-.30,.04,.03,.06,'steel');
 }else{
   B(x,y-.01,z-.12,.30,.17,.46,'coated');B(x,y+.095,z-.16,.28,.10,.56,'coated');B(x+.145,y+.10,z-.14,.012,.05,.14,'rubber');
   B(x,y+.155,z-.22,.10,.018,.70,'steel');for(let i=0;i<14;i++)B(x,y+.168,z+.1-i*.05,.10,.012,.022,'rubber');
   B(x-.07,y+.20,z-.30,.04,.06,.16,'steel');B(x+.07,y+.20,z-.30,.04,.06,.16,'steel');B(x,y+.25,z-.30,.30,.035,.20,'rubber');
   B(x,y+.34,z-.30,.22,.12,.20,'coated');B(x,y+.35,z-.30,.15,.075,.12,'glass');B(x,y+.34,z-.18,.20,.10,.02,'rubber');
   CT(x,y+.02,z-.45,.09,.09,.62,'coated',8);for(let i=0;i<5;i++){B(x-.095,y+.02,z-.52-i*.1,.008,.05,.05,'rubber');B(x+.095,y+.02,z-.52-i*.1,.008,.05,.05,'rubber');}
   B(x,y-.055,z-.75,.05,.012,.35,'steel');
   CT(x,y+.02,z-1.07,.026,.026,.53,'steel',10);B(x,y+.075,z-1.42,.03,.09,.04,'steel');B(x,y+.04,z-1.12,.05,.05,.05,'coated');
   CT(x,y+.02,z-1.60,.036,.036,.18,'steel',10);for(let i=0;i<3;i++){B(x,y+.02,z-1.64-i*.045,.09,.012,.016,'rubber');B(x,y+.02,z-1.64-i*.045,.012,.09,.016,'rubber');}
   TB(x,y-.17,z+.06,.085,.26,.11,'polymer',-.35);B(x,y-.095,z-.08,.02,.012,.14,'polymer');B(x,y-.12,z-.14,.02,.05,.012,'polymer');B(x,y-.11,z-.03,.012,.06,.015,'steel');
   TB(x,y-.17,z-.32,.075,.2,.12,'coated',.12);TB(x,y-.35,z-.30,.075,.2,.125,'coated',.26);
   CT(x,y+.0,z+.55,.034,.034,.45,'coated',10);TB(x,y-.02,z+.36,.06,.13,.36,'polymer',-.1);B(x,y-.03,z+.55,.075,.15,.025,'polymer');
   B(x,y+.14,z+.1,.04,.03,.06,'steel');B(x+.16,y-.04,z-.2,.015,.04,.03,'steel');B(x-.16,y+.04,z-.05,.014,.05,.04,'steel');
   B(x+.20,y+.01,z-.22,.035,.05,.12,'brass');
 }
// if(type==='handgun'){
//   B(x,y,z-.18,.34,.18,.48,'coated');B(x,y+.11,z-.2,.30,.045,.42,'steel');B(x,y+.015,z-.55,.095,.09,.34,'steel');
//   B(x,y-.20,z+.02,.19,.32,.20,'polymer');B(x,y-.30,z+.03,.17,.07,.14,'rubber');
//   B(x+.19,y-.08,z-.29,.045,.035,.15,'rubber');B(x-.12,y+.15,z-.12,.035,.04,.08,'steel');B(x+.12,y+.16,z-.08,.045,.045,.16,'steel');
//   for(let i=0;i<5;i++)B(x-.105+i*.052,y+.135,z-.30,.012,.012,.11,'rubber');
//   B(x+.035,y+.142,z-.30,.075,.018,.11,'rubber');B(x,y-.105,z-.27,.12,.018,.16,'steel');
//   B(x-.085,y+.19,z-.10,.045,.055,.035,'coated');B(x+.085,y+.19,z-.10,.045,.055,.035,'coated');
// }else if(type==='shotgun'){
//   B(x,y,z+.03,.38,.23,.55,'wood');B(x,y+.02,z-.43,.31,.18,.35,'coated');B(x,y+.04,z-.95,.18,.15,.78,'steel');
//   CZ(x-.065,y+.015,z-.88,.052,.92,'steel');CZ(x+.065,y+.015,z-.88,.052,.92,'coated');
//   B(x,y-.12,z-.44,.30,.13,.35,'wood');B(x,y-.22,z+.20,.22,.28,.22,'rubber');B(x,y+.16,z-.20,.055,.045,.18,'steel');
//   for(let i=0;i<6;i++)B(x-.13+i*.052,y-.045,z-.48,.014,.105,.25,'rubber');
//   B(x,y+.04,z-.80,.22,.035,.07,'coated');CY(x,y+.135,z-1.30,.025,.055,'brass');
//   B(x,y+.18,z-.35,.11,.035,.10,'coated');
// }else if(type==='sniper'){
//   B(x,y,z+.20,.36,.22,.78,'wood');B(x,y+.02,z-.38,.28,.17,.50,'coated');CZ(x,y+.025,z-1.15,.052,1.38,'steel');
//   B(x,y+.23,z-.46,.09,.12,.55,'rubber');CY(x,y+.24,z-.38,.125,.32,'rubber');CY(x,y+.24,z-.70,.105,.12,'steel');
//   B(x,y-.26,z-.55,.045,.32,.06,'steel');B(x+.14,y-.26,z-.55,.045,.32,.06,'steel');B(x,y-.12,z-.24,.17,.28,.16,'polymer');
//   CY(x,y+.24,z-.52,.115,.38,'coated');CY(x,y+.24,z-.86,.10,.055,'steel');CY(x,y+.24,z-.19,.11,.055,'steel');
//   CY(x,y+.39,z-.55,.052,.12,'coated');CY(x,y+.24,z-.55,.074,.018,'glass');
//   B(x,y+.12,z-.55,.24,.045,.36,'coated');B(x+.20,y+.02,z-.31,.06,.06,.15,'steel');
//   B(x+.12,y-.10,z-.45,.045,.05,.16,'steel');
// }else if(type==='smg'){
//   B(x,y,z-.08,.34,.19,.42,'coated');B(x,y+.10,z-.11,.29,.045,.34,'steel');B(x,y+.015,z-.53,.105,.10,.34,'steel');
//   B(x,y-.20,z+.12,.20,.34,.18,'polymer');B(x,y-.24,z-.38,.15,.34,.15,'rubber');B(x,y+.19,z-.08,.13,.075,.17,'rubber');
//   B(x,y-.10,z-.27,.19,.12,.21,'coated');B(x-.19,y,z-.12,.045,.09,.30,'steel');B(x+.19,y,z-.12,.045,.09,.30,'steel');
//   for(let i=0;i<4;i++)B(x-.105+i*.07,y+.12,z-.16,.025,.018,.16,'rubber');
//   B(x,y-.31,z-.30,.10,.13,.10,'polymer');B(x,y+.22,z-.12,.14,.035,.24,'coated');
//   B(x,y+.30,z-.18,.18,.10,.16,'rubber');B(x,y+.30,z-.18,.12,.055,.12,'glass');
//   B(x+.18,y+.015,z-.05,.035,.05,.10,'brass'); // 独立セレクター部品
// }else{
//   B(x,y,z+.18,.36,.20,.68,'wood');B(x,y,z-.25,.34,.20,.45,'coated');B(x,y+.02,z-.68,.22,.15,.48,'steel');
//   CZ(x,y+.02,z-1.02,.052,.76,'steel');B(x,y-.28,z-.11,.19,.38,.19,'polymer');
//   B(x,y+.18,z-.27,.18,.09,.23,'rubber');B(x,y+.23,z-.29,.11,.06,.19,'steel');
//   B(x,y-.13,z-.48,.18,.25,.13,'rubber');B(x,y-.02,z-.68,.30,.12,.22,'wood');
//   B(x-.19,y+.10,z-.24,.045,.07,.38,'steel');B(x+.19,y+.10,z-.24,.045,.07,.38,'steel');
//   B(x,y+.24,z-.25,.08,.08,.34,'rubber');B(x,y+.29,z-.25,.045,.045,.26,'steel');
//   for(let i=0;i<7;i++)B(x-.15+i*.05,y+.18,z-.34,.018,.025,.16,'rubber');
//   B(x+.20,y+.01,z-.22,.035,.05,.12,'brass');B(x-.19,y+.04,z-.36,.045,.07,.12,'coated');
//   B(x,y+.34,z-.30,.22,.12,.20,'coated');B(x,y+.35,z-.30,.15,.075,.12,'glass');
//   B(x,y+.25,z-.30,.30,.035,.20,'rubber');
// }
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
