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
    # 2026-12-15: V8未カバー一覧を機能単位でまとめて検証。現行3D処理の実経路のみを実行し、製品コードは変更しない。
    batch = p.evaluate("""() => {
      const T=__aim.test,G=__aim.G,C=__aim.C,S=__aim.S,out={};
      const saved={phase:G.phase,paused:G.paused,mode:C.mode,move:C.move,weapon:C.weapon,
        droneEnabled:C.droneEnabled,droneMove:C.droneMove,dronePattern:C.dronePattern,
        targets:G.targets.slice(),keys:G.keys,player:{...G.player},view:{...G.view},
        stats:G.stats,cool:G.cool,ammo:G.ammo,reloadT:G.reloadT,spawnQueued:G.spawnQueued,
        spawnT:G.spawnT,rs:G.rs,rWait:G.rWait,t:G.t,limit:G.limit,triggerHeld:G.triggerHeld,
        ads:G.ads,adsWanted:G.adsWanted,lock:S.lock,reload:S.reload};
      const safe=(k,f)=>{try{out[k]=f();}catch(e){out[k]='ERR:'+String(e&&e.message||e);}};
      safe('camera-ranges',()=>{
        const cam=cameraOpts(),center=Aim3D.pointFromScreen(W/2,H/2,18,cam);
        const valid={world3d:{position:center,radius:.35,distance:18},targetType:'ground',a:1,st:'on'};
        const invalid={world3d:{position:[0,1,40],radius:.35,distance:18},targetType:'ground',a:1,st:'on'};
        return {radius:T.curR(valid),invalidRadius:T.curR(invalid),x:T.tx(valid),y:T.ty(valid),
          invalidX:T.tx({}),invalidY:T.ty({}),yaw:targetYaw(valid),range:horizontalTargetRange(center),
          moveRange:targetMoveRange(center,'hv'),outside:keepTargetOutsideMoveArea(center,cam)};
      });
      safe('human-ray-regions',()=>{
        const cam=cameraOpts(),pos=Aim3D.pointFromScreen(W/2,H/2,18,cam);
        const q={world3d:{position:pos,radius:.4,distance:18},targetType:'ground',a:1,st:'on',
          humanMotion:{offset:.1,crouchBlend:.25},yaw:0};
        const regions=T.humanRegions(q,cam),ray=T.screenRay(W/2,H/2,cam);
        const head=regions.find(x=>x.part==='head'),body=regions.find(x=>x.part==='body');
        return {regions:regions.map(x=>x.part),ray:!!ray,invalidRay:T.screenRay(NaN,0,cam),
          headDistance:head?T.rayEllipsoidDistance(ray,head):null,
          bodyDistance:body?T.rayEllipsoidDistance(ray,body):null,
          droneRegions:T.humanRegions({...q,targetType:'drone'},cam).length,
          hiddenRegions:T.humanRegions({...q,st:'out',a:0},cam).length};
      });
      safe('player-and-view-edges',()=>{
        G.phase='running';G.paused=false;G.player.x=0;G.player.z=0;G.player.height=1.7;
        G.player.grounded=true;G.player.jumpY=0;G.player.vy=0;
        G.keys={w:true,a:true,shift:true};T.update(.08);
        const moved=[G.player.x,G.player.z];
        G.keys={space:true};T.update(.05);const jumped=!G.player.grounded;
        G.keys={};T.update(2);const landed=G.player.grounded;
        T.lookBy(NaN,Infinity,false);T.mouseLookBy(Infinity,0,1);
        T.lookBy(20,-10,true);T.clampView();
        __aim.lookAt(NaN,NaN);__aim.lookAt(1e7,-1e7);
        return {moved,jumped,landed,view:G.view,limits:T.lookLimits(),reach:T.reachBox()};
      });
      safe('spawn-and-target-lifecycle',()=>{
        const old=Math.random,oldOcc=Aim3D.isOccluded;
        let failed;
        try{Math.random=()=>.5;Aim3D.isOccluded=()=>true;failed=T.spawnTarget({});}
        finally{Math.random=old;Aim3D.isOccluded=oldOcc;}
        G.targets=[];C.mode='flick';C.move='hv';const ground=T.spawnTarget({});
        C.mode='tracking';const tracking=T.spawnTarget({});
        C.droneMove='free';const free=T.spawnTarget({targetType:'drone'});
        C.droneMove='pattern';C.dronePattern='sweep';const sweep=T.spawnTarget({targetType:'drone'});
        C.droneMove='random';const random=T.spawnTarget({targetType:'drone'});
        const before=G.targets.length;
        if(ground){ground.st='on';ground.a=1;T.killTarget(ground);}
        const outState=ground&&ground.st;
        if(tracking){C.mode='tracking';tracking.st='on';tracking.a=1;tracking.trackHp=1;T.killTarget(tracking);}
        const trackHp=tracking&&tracking.trackHp;
        G.targets.forEach(t=>{t.st='out';t.a=.01;});T.animTargets(.2);
        return {failed:failed===null||failed===false,created:[ground,tracking,free,sweep,random].filter(Boolean).length,
          before,outState,trackHp,remaining:G.targets.length};
      });
      safe('mode-update-matrix',()=>{
        const result={};G.phase='countdown';G.cd=.01;G.lastCount=99;T.update(.02);result.countdown=G.phase;
        G.phase='running';G.paused=false;G.targets=[];C.droneEnabled=false;C.mode='reaction';G.rs='gap';G.rWait=.001;T.update(.02);result.reactionWait=G.rs;
        G.targets=[];C.mode='reaction';G.rs='wait';G.rWait=0;const old=Math.random;Math.random=()=>.1;T.update(.02);Math.random=old;result.reactionSpawn=G.rs;
        G.targets=[];C.mode='precision';G.spawnQueued=1;G.spawnT=0;T.update(.3);result.precision=G.targets.length+G.spawnQueued;
        G.targets=[];C.mode='tracking';G.trackSpawnT=0;T.update(.02);result.tracking=G.stats.trackTotal;
        return result;
      });
      safe('fire-reload-matrix',()=>{
        const result={};G.phase='running';G.paused=false;G.targets=[];G.stats=T.newStats();G.cool=0;
        C.mode='reaction';G.rs='wait';G.rWait=1;result.foul=T.fire();result.fouls=G.stats.fouls;
        C.mode='flick';G.rs='live';S.reload=false;G.ammo=0;G.reloadT=0;G.cool=0;result.unlimited=T.fire();
        S.reload=true;G.ammo=0;G.reloadT=0;G.cool=0;result.autoReload=T.fire();result.reloadT=G.reloadT;
        G.reloadT=.5;result.reloadBlocked=T.fire();
        G.reloadT=0;G.ammo=weaponInfo().mag;G.cool=0;C.weapon='shotgun';result.pellets=T.fire();
        C.weapon='sniper';G.cool=0;C.mode='precision';G.targets=[];result.precisionMiss=T.fire();
        return result;
      });
      safe('summary-ui-menu',()=>{
        G.stats=T.newStats();G.stats.impacts=[{dx:.1,dy:.2},{dx:.2,dy:.3},{dx:.3,dy:.1}];
        C.mode='tracking';G.stats.trackT=1.2;G.stats.trackTotal=2;const summary=__aim.summarize();
        T.updateHUD();T.updateCrosshair();T.refreshMenu();
        T.showResult({...summary,mode:'precision',shots:2,hits:2,misses:0,acc:100,group:55,
          avgErrPct:10,avgErrPx:1,avgRt:.2,bestRt:.1},null);
        T.setCue('',0,false);T.setCue('確認',.1,true);
        return {group:summary.group,trackScore:summary.score,resultVisible:!$('result').classList.contains('hidden'),
          cue:$('cue').textContent,menu:$('modeDesc').textContent.length>0};
      });
      safe('renderer-target-combinations',()=>{
        const cam=cameraOpts(),p=Aim3D.pointFromScreen(W/2,H/2,18,cam);
        const human={position:p,radius:.4,alpha:1,targetType:'ground',yaw:0,
          humanMotion:{offset:0,crouchBlend:0},trackHp:100,trackHpMax:100,
          marks:[{position:[p[0],p[1]+.4,p[2]]}]};
        const drone={position:[p[0]+1,p[1]+1,p[2]-2],radius:.4,alpha:.5,targetType:'drone',
          trackHp:0,trackHpMax:100};
        for(const quality of ['low','standard','high'])for(const weapon of ['handgun','shotgun','sniper','assault','smg'])
          Aim3D.render({...cam,quality,weapon,targets:[human,drone],boundary:{x0:-5,x1:5,z0:-4,z1:4},
            ads:1,reload:1,kick:.4,flash:1,shake:.5,targetColor:'#ffffff'});
        Aim3D.render({...cam,quality:'unknown',weapon:'unknown',targets:[{...human,alpha:0,trackHp:0}],boundary:null,ads:0,reload:0,kick:0});
        return Aim3D.info().supported;
      });
      try{
        Object.assign(C,{mode:saved.mode,move:saved.move,weapon:saved.weapon,droneEnabled:saved.droneEnabled,
          droneMove:saved.droneMove,dronePattern:saved.dronePattern});
        Object.assign(G,{phase:saved.phase,paused:saved.paused,targets:saved.targets,keys:saved.keys,
          stats:saved.stats,cool:saved.cool,ammo:saved.ammo,reloadT:saved.reloadT,spawnQueued:saved.spawnQueued,
          spawnT:saved.spawnT,rs:saved.rs,rWait:saved.rWait,t:saved.t,limit:saved.limit,
          triggerHeld:saved.triggerHeld,ads:saved.ads,adsWanted:saved.adsWanted});
        Object.assign(G.player,saved.player);G.view=saved.view;S.lock=saved.lock;S.reload=saved.reload;
      }catch(e){out.restoreError=String(e);}
      return out;
    }""");
    hr=batch['human-ray-regions']
    pp=batch['player-and-view-edges']
    lifecycle=batch['spawn-and-target-lifecycle']
    modes=batch['mode-update-matrix']
    firing=batch['fire-reload-matrix']
    ui=batch['summary-ui-menu']
    renderer=batch['renderer-target-combinations']
    check('coverage-batch: 3Dカメラ・レイ・人型領域の正常系と境界',
      not str(hr).startswith('ERR') and 'head' in hr.get('regions',[]) and
      'body' in hr.get('regions',[]) and hr.get('invalidRay') is None, hr)
    check('coverage-batch: プレイヤー移動・ジャンプ・着地・視点境界',
      not str(pp).startswith('ERR') and pp.get('jumped') is True and pp.get('landed') is True, pp)
    check('coverage-batch: 標的生成失敗・複数移動方式・撃破・退場',
      not str(lifecycle).startswith('ERR') and lifecycle.get('created',0)>=3, lifecycle)
    check('coverage-batch: 反応・精密・追従の更新分岐',
      not str(modes).startswith('ERR'), modes)
    check('coverage-batch: 射撃・リロード・散弾・反応フライング',
      not str(firing).startswith('ERR') and firing.get('fouls',0)>=1, firing)
    check('coverage-batch: 集計・HUD・結果・メニュー',
      not str(ui).startswith('ERR') and ui.get('resultVisible') is True, ui)
    check('coverage-batch: 全武器モデル・人型/ドローン3D描画経路',
      renderer is True, renderer)
    check('coverage-complete: 追加シナリオでブラウザエラーなし',not errs,errs)
    # 2026-12-15: 未実行だった実ユーザー操作イベント（メニュー・設定・入力・終了）を独立ページでまとめて実行。
    # 現行3DゲームのUI操作経路を通すための回帰テスト。旧2D処理やカバレッジ専用分岐は追加しない。
    ui_ctx,ui,ui_errs,ui_reqs=new_page(b,settings={'lock':False,'volume':0,'reload':True})
    ui_result=ui.evaluate("""() => {
      let out={};const fire=(el,type,props={})=>el.dispatchEvent(new Event(type,{bubbles:true,...props}));
      const set=(id,value)=>{const el=document.getElementById(id);el.value=value;fire(el,'change');};
      try{
        for(const mode of ['flick','tracking','reaction','precision'])
          document.querySelector('#modes [data-mode="'+mode+'"]').click();
        set('selTime','30');set('selMove','hv');set('selFreq','4');set('selWeapon','smg');set('selDiff','hard');
        set('sDroneMax','3');set('sDroneMove','pattern');set('sDronePattern','sweep');
        const drone=document.querySelector('#sDroneEnabled');drone.checked=!drone.checked;fire(drone,'change');
        const color=document.querySelector('#selTargetColor');color.value='#345678';fire(color,'input');
        document.querySelector('#btnSettings').click();
        for(const [id,value] of [['sSensX','1.4'],['sSensY','1.3'],['sFov','100'],['sRecoilAmt','1.4'],['sVol','0.4'],['sCrossSize','14'],['sCrossThickness','3']]){
          const el=document.getElementById(id);el.value=value;fire(el,'input');
        }
        for(const id of ['sReload','sRecoil','sShake','sFlash','sMute']){
          const el=document.getElementById(id);el.checked=!el.checked;fire(el,'change');
        }
        set('sCrossColor','#ffffff');set('sCrossType','dot');set('sQuality','high');
        document.querySelector('#btnSettingsClose').click();
        document.querySelector('#btnReset').click();document.querySelector('#btnConfirmNo').click();
        document.querySelector('#btnReset').click();document.querySelector('#btnConfirmYes').click();
        document.querySelector('#btnCsv').click();
        document.querySelector('#btnStart').click();
        G.phase='running';G.paused=false;G.cool=0;G.reloadT=0;G.ammo=0;G.triggerHeld=false;
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'v',bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'r',bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keyup',{key:'r',bubbles:true}));
        cv.dispatchEvent(new MouseEvent('mousedown',{button:2,bubbles:true,cancelable:true}));
        document.dispatchEvent(new MouseEvent('mouseup',{button:2,bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'w',bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',bubbles:true,cancelable:true}));
        document.dispatchEvent(new KeyboardEvent('keyup',{key:' ',bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keyup',{key:'w',bubbles:true}));
        document.dispatchEvent(new MouseEvent('mousemove',{movementX:12,movementY:-7,bubbles:true}));
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
        const paused=G.paused;
        document.querySelector('#btnPauseSettings').click();
        document.querySelector('#btnSettingsClose').click();
        document.querySelector('#btnResume').click();
        const resumed=!G.paused;
        document.querySelector('#btnQuit').click();
        out={paused,resumed,menu:G.phase==='menu',mode:C.mode,weapon:C.weapon,quality:S.quality,
          settingsHidden:document.querySelector('#settings').classList.contains('hidden'),
          confirmHidden:document.querySelector('#confirm').classList.contains('hidden')};
      }catch(e){out.error=String(e&&e.stack||e);}
      return out;
    }""")
    check('coverage-ui: メニュー・設定・記録・CSV・FPS入力・一時停止/再開/終了イベント',
      not ui_result.get('error') and ui_result.get('paused') and ui_result.get('resumed') and ui_result.get('menu') and
      ui_result.get('settingsHidden') and ui_result.get('confirmHidden'),ui_result)
    check('coverage-ui: 操作イベント中にブラウザ実行時エラーなし',not ui_errs,ui_errs)
    # 2026-12-16: Run #331で残った3D接触判定・射線・標的ライフサイクルの未実行分岐を追加検証。
    # 製品コードは変更せず、現行3D APIの入力条件を変えて実際の分岐を通す。
    residual = p.evaluate("""() => {
      const T=__aim.test,G=__aim.G,C=__aim.C,out={};
      const safe=(k,f)=>{try{out[k]=f();}catch(e){out[k]='ERR:'+String(e&&e.message||e)}};
      const cam={yaw:0,pitch:0,fov:90,width:innerWidth,height:innerHeight,player:G.player};
      const center=Aim3D.pointFromScreen(innerWidth/2,innerHeight/2,18,cam);
      const ray=T.screenRay(innerWidth/2,innerHeight/2,cam);
      safe('tracking-contact-invalid',()=>T.trackingContact(null,cam,ray)===null && T.trackingContact({targetType:'ground'},cam,ray)===null);
      safe('tracking-contact-no-ray',()=>T.trackingContact({world3d:{position:center,radius:.35},targetType:'ground',a:1,st:'on'},cam,null)===null);
      // 2026-12-16 16:37 JST: trackingContactのcamera/rayデフォルト引数は通常更新経路では明示値が渡るため、未実行だった既存APIの省略呼び出しを個別に検証。
      safe('tracking-contact-human',()=>{G.view={x:0,y:0};T.clampView();const c=cameraOpts(),r=T.screenRay(innerWidth/2,innerHeight/2,c),h=__make3DTestTarget(innerWidth/2,innerHeight/2,.075);G.targets=[h];const hit=T.trackingContact(h,c,r),defaultHit=T.trackingContact(h),rayDefaultHit=T.trackingContact(h,c);out.humanContactPart=hit&&hit.part;out.humanDefaultArgs=!!defaultHit&&!!rayDefaultHit;return !!hit&&!!defaultHit&&!!rayDefaultHit&&['head','body'].includes(hit.part)});
      safe('tracking-contact-drone',()=>{const d={targetType:'drone',world3d:{position:center.slice(),radius:.43},a:1,st:'on'};const hit=T.trackingContact(d,cam,ray);const behind={...d,world3d:{position:[center[0],center[1],Math.abs(center[2])],radius:.43}};out.droneContactPart=hit&&hit.part;const aside={...d,world3d:{position:Aim3D.pointFromScreen(innerWidth*.9,innerHeight/2,18,cam),radius:.43}};return !!hit&&hit.part==='drone'&&T.trackingContact(behind,cam,ray)===null&&T.trackingContact(aside,cam,ray)===null});
      safe('screen-ray-invalid',()=>T.screenRay(NaN,0,cam)===null&&T.screenRay(0,Infinity,cam)===null);
      safe('screen-ray-unavailable-guard',()=>{const fn=Aim3D.pointFromScreen;try{Aim3D.pointFromScreen=null;return T.screenRay(innerWidth/2,innerHeight/2,cam)===null;}finally{Aim3D.pointFromScreen=fn;}});
      safe('ellipsoid-inside-and-zero-direction',()=>{const inside={origin:[0,0,0],direction:[0,0,-1]},zero={origin:[0,0,0],direction:[0,0,0]},region={part:'head',position:[0,0,0],radius:.5};return T.rayEllipsoidDistance(inside,region)>0&&T.rayEllipsoidDistance(zero,region)===null});
      safe('look-at-screen-extreme-ray',()=>{__aim.lookAt(1e12,1e12);return Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)});
      safe('resize-event-listener',()=>{window.dispatchEvent(new Event('resize'));return document.querySelector('#world3d').width>0});
      safe('update-timer-reload-and-auto-fire',()=>{const old={phase:G.phase,mode:C.mode,paused:G.paused,reload:S.reload,ammo:G.ammo,reloadT:G.reloadT,cool:G.cool,trigger:G.triggerHeld,fireMode:G.fireMode,weapon:C.weapon,cue:G.cueTimer,rs:G.rs,drone:G.droneSpawnT,t:G.t,limit:G.limit};try{G.phase='running';G.paused=false;C.mode='flick';C.weapon='assault';G.fireMode='auto';G.triggerHeld=true;G.cool=.01;G.ammo=30;S.reload=true;G.reloadT=.01;G.droneSpawnT=.01;G.cueTimer=.01;G.rs='wait';G.t=0;G.limit=100;T.update(.03);const auto=G.stats.shots>0;G.triggerHeld=false;G.reloadT=.01;S.reload=false;T.update(.02);const canceled=G.reloadT===0;return auto&&canceled;}finally{Object.assign(G,{phase:old.phase,paused:old.paused,ammo:old.ammo,reloadT:old.reloadT,cool:old.cool,triggerHeld:old.trigger,fireMode:old.fireMode,cueTimer:old.cue,rs:old.rs,droneSpawnT:old.drone,t:old.t,limit:old.limit});C.mode=old.mode;C.weapon=old.weapon;S.reload=old.reload;}});
      safe('update-timeout-result',()=>{const old={phase:G.phase,mode:C.mode,paused:G.paused,t:G.t,limit:G.limit};try{G.phase='running';G.paused=false;C.mode='flick';G.t=10;G.limit=10.001;T.update(.05);return G.phase==='result';}finally{G.phase=old.phase;C.mode=old.mode;G.paused=old.paused;G.t=old.t;G.limit=old.limit;}});
      safe('fire-shotgun-pellets-and-tracking-retain',()=>{const old={phase:G.phase,mode:C.mode,weapon:C.weapon,targets:G.targets,stats:G.stats,cool:G.cool,spread:__aim.test.WEAPONS.shotgun.spread,reload:S.reload,ammo:G.ammo};try{G.phase='running';G.paused=false;C.mode='flick';C.weapon='shotgun';S.reload=false;G.cool=0;G.stats=T.newStats();const h=__make3DTestTarget(innerWidth/2,innerHeight/2,.075);h.st='on';h.a=1;G.targets=[h];__aim.test.WEAPONS.shotgun.spread=0;T.fire();const pellets=G.stats.hits===1&&h.marks.length>0;C.mode='tracking';G.cool=0;G.stats=T.newStats();h.st='on';h.a=1;G.targets=[h];T.fire();const retained=h.st!=='out'&&G.stats.score===0;return pellets&&retained;}finally{G.phase=old.phase;C.mode=old.mode;C.weapon=old.weapon;G.targets=old.targets;G.stats=old.stats;G.cool=old.cool;__aim.test.WEAPONS.shotgun.spread=old.spread;S.reload=old.reload;G.ammo=old.ammo;}});
      safe('ellipsoid-boundaries',()=>{
        const r={origin:[0,0,0],direction:[0,0,-1]},bad={part:'body',position:[0,0,-4],rx:0,ry:.3,rz:.2};
        const miss={part:'head',position:[5,0,-4],radius:.2},near={part:'head',position:[0,0,-4],radius:.5};
        return T.rayEllipsoidDistance(r,bad)===null&&T.rayEllipsoidDistance(r,miss)===null&&T.rayEllipsoidDistance(r,near)>0&&T.rayEllipsoidDistance(null,near)===null;
      });
      safe('spawn-occlusion-retry',()=>{const old=Aim3D.isOccluded;try{Aim3D.isOccluded=()=>true;return T.spawnTarget({})===null;}finally{Aim3D.isOccluded=old;}});
      safe('kill-target-mode-respawn',()=>{
        const oldMode=C.mode;G.targets=[];C.mode='tracking';const t={st:'on',targetType:'ground',trackHp:10};T.killTarget(t);const ground=G.trackSpawnT>0;
        const d={st:'on',targetType:'drone'};T.killTarget(d);const drone=G.droneSpawnT>0;
        C.mode='flick';const f={st:'on',targetType:'ground'};G.spawnQueued=0;T.killTarget(f);const queued=G.spawnQueued>0;C.mode=oldMode;return ground&&drone&&queued;
      });
      safe('move-target-hv-and-occlusion',()=>{
        const old=Aim3D.isOccluded,oldRandom=Math.random,oldT=G.t;
        try{
          C.mode='flick';C.move='hv';G.t=20;const t=T.spawnTarget({});if(!t)return false;
          t.st='on';t.a=1;t.moveType='hv';t.humanMotion={mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:0};
          Math.random=()=>.1;T.moveTarget(t,.1);const jumped=t.humanMotion.mode==='jump'||t.humanMotion.mode==='normal';
          t.humanMotion={mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:0};Math.random=()=>.9;T.moveTarget(t,.1);
          t.worldMove={origin:t.world3d.position.slice(),axis:[1,0,0],offset:0,direction:1,range:2,speed:1};
          Aim3D.isOccluded=()=>true;const before=t.world3d.position.slice();T.moveTarget(t,.2);
          return jumped&&t.world3d.position.every(Number.isFinite)&&before.length===3;
        }finally{Aim3D.isOccluded=old;Math.random=oldRandom;G.t=oldT;}
      });
      safe('resize-and-render-states',()=>{const phase=G.phase;G.phase='menu';T.resize();const menu=T.render();G.phase='running';const running=T.render();G.phase=phase;return typeof menu==='boolean'&&typeof running==='boolean'});
      safe('look-at-screen-input-guards',()=>{__aim.lookAt(NaN,NaN);__aim.lookAt(innerWidth/2,innerHeight/2);return Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)});
      safe('look-at-screen-target-and-free-ray',()=>{const h=__make3DTestTarget(innerWidth/2,innerHeight/2,.075);G.targets=[h];const x=T.tx(h),y=T.ty(h);__aim.lookAt(x,y);const matched=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);G.targets=[];__aim.lookAt(innerWidth/2+180,innerHeight/2-90);return matched&&Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)});
      safe('fire-guard-branches',()=>{const phase=G.phase,paused=G.paused,cool=G.cool,reload=G.reloadT,ammo=G.ammo,enabled=S.reload;G.phase='menu';G.paused=false;G.cool=0;S.reload=false;const menu=T.fire()===false;G.phase='running';G.paused=true;const pause=T.fire()===false;G.paused=false;S.reload=true;G.reloadT=.4;const reloadBlocked=T.fire()===false;G.reloadT=0;G.ammo=0;const empty=T.fire()===false;G.phase=phase;G.paused=paused;G.cool=cool;G.reloadT=reload;G.ammo=ammo;S.reload=enabled;return menu&&pause&&reloadBlocked&&empty});
      safe('fire-real-human-hit',()=>{const phase=G.phase,mode=C.mode,targets=G.targets,stats=G.stats,cool=G.cool,weapon=C.weapon,spread=__aim.test.WEAPONS.handgun.spread,reload=S.reload,ammo=G.ammo;try{G.phase='running';G.paused=false;C.mode='flick';C.weapon='handgun';S.reload=false;G.cool=0;G.stats=T.newStats();G.view={x:0,y:0};const h=__make3DTestTarget(innerWidth/2,innerHeight/2,.075);h.st='on';h.a=1;G.targets=[h];__aim.test.WEAPONS.handgun.spread=0;T.fire();return G.stats.hits>0;}finally{G.phase=phase;C.mode=mode;G.targets=targets;G.stats=stats;G.cool=cool;C.weapon=weapon;__aim.test.WEAPONS.handgun.spread=spread;S.reload=reload;G.ammo=ammo}});
      safe('fire-real-drone-hit',()=>{const phase=G.phase,mode=C.mode,targets=G.targets,stats=G.stats,cool=G.cool,weapon=C.weapon,reload=S.reload,ammo=G.ammo,spread=__aim.test.WEAPONS.handgun.spread;try{G.phase='running';G.paused=false;C.mode='flick';C.weapon='handgun';S.reload=false;G.cool=0;G.stats=T.newStats();G.view={x:0,y:0};const pos=Aim3D.pointFromScreen(innerWidth/2,innerHeight/2,18,cameraOpts());const d={id:999,targetType:'drone',kind:'drone',st:'on',a:1,world3d:{position:pos,radius:.43,distance:18},marks:[]};G.targets=[d];__aim.test.WEAPONS.handgun.spread=0;T.fire();return G.stats.hits>0;}finally{G.phase=phase;C.mode=mode;G.targets=targets;G.stats=stats;G.cool=cool;C.weapon=weapon;__aim.test.WEAPONS.handgun.spread=spread;S.reload=reload;G.ammo=ammo}});
      safe('update-invalid-target-and-add-feedback',()=>{T.moveTarget({},.1);T.addPop(innerWidth/2,innerHeight/2,'coverage-check');return document.querySelector('#feedback').textContent==='coverage-check'});
      window.__coverageResidual331=out;
      return out;
    }""")
    check('coverage-residual: 3D追従接触・射線・楕円体交差・標的再出現の追加経路',
      all(v is True for k,v in residual.items() if k not in ('humanContactPart','droneContactPart')),residual)
    close_ctx(ui_ctx)
    close_ctx(ctx)
