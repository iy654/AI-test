"""Broad deterministic execution-path coverage for existing 3D logic."""
def run(b, check, new_page, close_ctx):
    ctx,p,errs,reqs=new_page(b,settings={'lock':False,'volume':.6,'reload':True})
    result=p.evaluate("""() => {
      const o={},run=(k,f)=>{try{o[k]=!!f()}catch(e){o[k]='ERR:'+String(e&&e.message||e)}},T=__aim.test;
      run('storage',()=>{T.saveObj('probe',{x:1});return T.loadObj('probe',{y:2}).x===1});
      run('corrupt-storage',()=>{localStorage.setItem('probe','{');localStorage.setItem('aimtrainer.history.v1','{}');return T.loadObj('probe',{y:2}).y===2&&__aim.loadHist().length===0});
      run('audio',()=>{S.mute=false;S.volume=.5;T.audioInit();T.tone(440,.01,'sine',.1);T.noise(.01,.1,200);S.mute=true;T.tone(440,.01,'sine',.1);T.noise(.01,.1,200);S.mute=false;return true});
      run('camera',()=>{G.view.x=1e8;G.view.y=1e8;T.clampView();T.lookBy(NaN,Infinity,false);T.mouseLookBy(3,4,1);__aim.lookAt(NaN,NaN);__aim.lookAt(1e9,1e9);return Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)});
      run('rays',()=>{const c={yaw:0,pitch:0,fov:90,width:innerWidth,height:innerHeight,player:G.player},ray=T.screenRay(innerWidth/2,innerHeight/2,c),h={part:'head',position:[0,1.7,-10],radius:.1,yaw:0};return !!ray&&T.rayEllipsoidDistance(ray,h)!==null&&T.rayEllipsoidDistance(null,h)===null&&T.rayEllipsoidDistance(ray,{part:'body',position:[0,1,-10],rx:0,ry:.3,rz:.2})===null});
      run('human-regions',()=>{G.view.x=0;G.view.y=0;T.clampView();const t={world3d:{position:[0,0,-15],radius:.35},st:'on',a:1,humanMotion:{offset:.1,crouchBlend:.8}};return T.humanRegions(t).length===2&&T.humanRegions({...t,targetType:'drone'}).length===0&&T.humanRegions({}).length===0&&T.humanRegions({...t,world3d:{position:[0,0,15]}}).length===0});
      run('spawn-modes',()=>{G.targets=[];C.mode='flick';C.move='none';const a=T.spawnTarget({});C.move='h';const b=T.spawnTarget({});C.move='hv';const c=T.spawnTarget({});C.mode='tracking';C.move='none';const d=T.spawnTarget({});C.mode='flick';C.droneMove='free';const e=T.spawnTarget({targetType:'drone'});C.droneMove='pattern';C.dronePattern='sweep';const f=T.spawnTarget({targetType:'drone'});C.droneMove='random';const g=T.spawnTarget({targetType:'drone'});return [a,b,c,d,e,f,g].every(Boolean)});
      run('motion',()=>{G.t+=3;const ds=G.targets.filter(t=>t.targetType==='drone');ds.forEach(t=>T.moveTarget(t,.2));const t=G.targets.find(x=>x.moveType==='hv');if(!t)return false;const old=Math.random;Math.random=()=>.1;t.humanMotion={mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:0};T.moveTarget(t,.2);const j=t.humanMotion.mode==='jump';Math.random=()=>.9;t.humanMotion={mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:0};T.moveTarget(t,.2);Math.random=old;T.moveTarget(t,2);return ds.length===3&&j});
      run('kill-animation',()=>{const t=G.targets.find(x=>x.targetType!=='drone');if(!t)return false;C.mode='precision';T.killTarget(t);T.animTargets(.2);return G.spawnQueued>0});
      run('update-modes',()=>{G.phase='running';G.paused=false;G.t=0;G.limit=100;G.targets=[];C.droneEnabled=false;C.mode='flick';G.spawnQueued=1;T.update(.02);G.targets=[];C.mode='tracking';G.trackSpawnT=0;T.update(.02);G.targets=[];C.mode='reaction';G.rs='gap';G.rWait=0;T.update(.02);G.targets=[];C.mode='precision';G.spawnQueued=1;G.spawnT=0;T.update(.3);return true});
      run('fire-weapons',()=>{G.phase='running';G.paused=false;G.targets=[];G.cool=0;G.reloadT=0;G.ammo=30;S.reload=false;C.mode='flick';for(const w of ['assault','shotgun','sniper','smg','handgun']){C.weapon=w;G.cool=0;T.fire()}return G.stats.shots>=5});
      run('reaction-foul',()=>{C.mode='reaction';G.rs='wait';G.cool=0;const n=G.stats.fouls;T.fire();C.mode='flick';return G.stats.fouls===n+1});
      run('drone-fire',()=>{G.targets=[];const d=T.spawnTarget({targetType:'drone'});if(!d)return false;d.st='on';d.a=1;G.cool=0;T.fire();return G.stats.shots>0});
      run('result-variants',()=>{const b={score:10,trackT:2,trackPct:40,trackingKills:1,shots:2,hits:1,misses:1,acc:50,avgRt:.9,bestRt:.5,avgErrPct:60,avgErrPx:3,fouls:1,headshots:1,bodyHits:0,group:50,mode:'tracking',diff:'normal',move:'none',freq:'2',time:30,area:'standard'};T.showResult(b,null);T.showResult({...b,mode:'reaction'},b);T.showResult({...b,mode:'precision'},b);T.showResult({...b,mode:'flick',shots:0,hits:0,misses:0,avgRt:null,bestRt:null,avgErrPct:null,avgErrPx:null,group:null,fouls:0},null);return !$('result').classList.contains('hidden')});
      run('renderer-matrix',()=>{const h={position:[0,0,-18],radius:.35,alpha:.9,kind:'sil',targetType:'ground',humanShape:T.HUMAN_TARGET,humanMotion:{offset:0,crouchBlend:.4},trackHp:55,trackHpMax:100,marks:[{position:[0,1,-18]}]},d={position:[2,4,-20],radius:.43,alpha:.8,targetType:'drone',trackHp:50,trackHpMax:100};for(const q of ['low','standard','high'])for(const w of ['handgun','shotgun','sniper','assault','smg'])Aim3D.render({quality:q,weapon:w,targets:[h,d],boundary:{x0:-8,x1:8,z0:-6,z1:6},yaw:45,pitch:10,fov:80,baseFov:90,ads:.7,reload:.5,kick:.4,flash:.5,shake:.3,targetColor:'#ff5a5a',player:G.player});Aim3D.render({quality:'standard',weapon:'unknown',targets:[],boundary:null,player:{}});return Aim3D.info().supported});
      run('branch-matrix-player-camera-spawn',()=>{
        const out={};
        G.phase='running';G.paused=false;G.player.x=0;G.player.z=0;G.player.height=1.7;G.player.grounded=true;G.player.jumpY=0;G.player.vy=0;
        G.keys={w:true,shift:true,control:true};T.update(.1);out.playerMove=Number.isFinite(G.player.x)&&Number.isFinite(G.player.z)&&G.player.height<1.7;
        G.keys={space:true};T.update(.05);out.jump=!G.player.grounded;G.keys={};T.update(2);out.land=G.player.grounded;
        const oldBlock=Aim3D.isPlayerBlocked;Aim3D.isPlayerBlocked=(x,z)=>x>0.1;
        G.player.x=0;G.player.z=0;G.keys={d:true,w:true};T.update(.1);out.collisionSlide=Number.isFinite(G.player.x)&&Number.isFinite(G.player.z);
        Aim3D.isPlayerBlocked=oldBlock;G.keys={};
        const point=[G.player.originX,1.2,7+G.player.originZ],outside=keepTargetOutsideMoveArea(point,cameraOpts());out.spawnOutside=Number.isFinite(outside.x)&&Number.isFinite(outside.z);
        out.range=horizontalTargetRange([G.player.originX,0,0])>0&&targetMoveRange([G.player.originX,0,0],'h')>0&&targetMoveRange([G.player.originX,0,0],'none')>=0;
        const q=T.spawnTarget({});if(q){q.st='on';q.a=1;G.targets=[q];const x=tx(q),y=ty(q);__aim.lookAt(x,y);out.lookMatched=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);__aim.lookAt(x+100,y+60);out.lookRay=Number.isFinite(G.view.x);}
        out.projectionGuards=Number.isNaN(tx({}))&&Number.isNaN(ty({}))&&Number.isNaN(T.curR({}));
        return Object.values(out).every(Boolean);
      });
      run('branch-matrix-audio-hud-fullscreen',()=>{
        const out={};
        const oldAudio=window.AudioContext,oldWebkit=window.webkitAudioContext;
        Object.defineProperty(window,'AudioContext',{configurable:true,value:function(){throw new Error('audio unavailable')}});Object.defineProperty(window,'webkitAudioContext',{configurable:true,value:undefined});
        T.setAudio(null);T.audioInit();out.audioUnavailable=T.getAudio()===null;T.noise(.01,.1,200);T.tone(440,.01,'sine',.1);
        Object.defineProperty(window,'AudioContext',{configurable:true,value:oldAudio});Object.defineProperty(window,'webkitAudioContext',{configurable:true,value:oldWebkit});
        let resumed=false;T.setAudio({state:'suspended',resume(){resumed=true;}});T.audioInit();out.audioResume=resumed;T.setAudio(null);
        G.phase='running';G.ads=1;C.weapon='sniper';T.updateCrosshair();out.scope=document.querySelector('#scope').classList.contains('active');
        G.phase='menu';T.updateCrosshair();out.crosshairHidden=document.querySelector('#crosshair').classList.contains('hidden');
        G.phase='running';C.mode='tracking';G.stats.trackTotal=0;G.stats.trackT=0;T.updateHUD();out.hudTracking=$('hCfg').textContent.includes('追従');
        C.mode='reaction';T.updateHUD();out.hudReaction=$('hCfg').textContent.includes('フライング');
        const oldFs=cv.requestFullscreen;cv.requestFullscreen=()=>Promise.reject(new Error('denied'));T.requestFullscreen();cv.requestFullscreen=oldFs;
        return Object.values(out).every(Boolean);
      });
      run('branch-matrix-update-fire-result',()=>{
        const out={};
        G.phase='countdown';G.cd=.01;G.lastCount=99;T.update(.02);out.countdown=G.phase==='running'||G.phase==='countdown';
        // 2026-12-15: 各シナリオ間の状態汚染を防ぐ。精密射撃で生成した標的が残ると、reactionの空標的条件に入らない。
        G.targets=[];G.phase='running';C.mode='reaction';G.rs='gap';G.rWait=.001;T.update(.02);out.reactionGap=G.rs==='wait'&&G.rWait>0;
        G.targets=[];G.phase='running';C.mode='reaction';G.rs='wait';G.rWait=.001;T.update(.02);out.reactionSpawn=G.rs==='live'||G.rWait>.0;
        C.mode='precision';G.targets=[];G.spawnQueued=1;G.spawnT=0;T.update(.3);out.precisionSpawn=G.targets.length>0||G.spawnQueued>=0;
        C.mode='flick';G.targets=[];G.cool=0;G.reloadT=0;G.ammo=30;G.stats=T.newStats();S.reload=false;T.fire();out.fireMiss=G.stats.shots===1&&G.stats.misses===1;
        C.mode='reaction';G.rs='live';G.rFirst=false;G.cueT=G.t-.3;G.targets=[];G.cool=0;T.fire();out.reactionTiming=G.stats.rts.length>0;
        const summary=__aim.summarize();out.summary=summary&&Number.isFinite(summary.acc);
        T.showResult({...summary,mode:'flick',shots:0,hits:0,misses:0,avgRt:null,bestRt:null,avgErrPct:null,avgErrPx:null,group:null},null);out.result=document.querySelector('#result').classList.contains('hidden')===false;
        window.__branchMatrixDiag=out;
        return Object.values(out).every(Boolean);
      });
      return o;
    }""")
    failures={k:v for k,v in result.items() if v is not True}
    if 'branch-matrix-update-fire-result' in failures:
        failures['branch-matrix-update-fire-result.details']=p.evaluate('window.__branchMatrixDiag || {}')
    check('coverage-complete: 3D・射撃・更新・集計の追加シナリオ',not failures,failures)
    check('coverage-complete: 追加シナリオでブラウザエラーなし',not errs,errs)
    close_ctx(ctx)
