"""Deterministic tests for residual branches identified by V8 precise coverage."""
def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # Exercise init-time migrations using a legacy persisted configuration.
    # 2026-12-15: add_init_script の複数スクリプト実行順は保証されないため、旧設定は new_page の cfg 引数で最初から保存する。
    legacy_cfg = {
        'mode':'unknown-mode', 'area':'unknown-area', 'move':'v', 'freq':'invalid',
        'droneEnabled':False, 'droneMax':'99', 'droneMove':'invalid', 'dronePattern':'invalid',
        'targetColor':'not-a-color', 'size':'L'
    }
    ctx, page, errs, reqs = new_page(b, cfg=legacy_cfg, settings={'lock':False,'volume':0})
    try:
        init = page.evaluate("""() => ({
          mode:C.mode, area:C.area, move:C.move, freq:C.freq,
          droneEnabled:C.droneEnabled, droneMax:C.droneMax, droneMove:C.droneMove,
          dronePattern:C.dronePattern, targetColor:C.targetColor,
          hasSize:Object.prototype.hasOwnProperty.call(C,'size')
        })""")
        check('coverage-residual: 起動時に旧設定・不正値・廃止サイズを安全に移行',
              init == {'mode':'flick','area':'standard','move':'hv','freq':'2',
                       'droneEnabled':False,'droneMax':'1','droneMove':'free',
                       'dronePattern':'orbit','targetColor':'#687568','hasSize':False}, init)
        close_ctx(ctx)

        # Fullscreen is bypassed by test mode; stub browser APIs to exercise real branches.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        fullscreen = page.evaluate("""async () => {
          const root=document.documentElement, cv=document.getElementById('cv');
          const descriptors={
            enabled:Object.getOwnPropertyDescriptor(document,'fullscreenEnabled'),
            element:Object.getOwnPropertyDescriptor(document,'fullscreenElement'),
            request:Object.getOwnPropertyDescriptor(root,'requestFullscreen'),
            pointer:Object.getOwnPropertyDescriptor(cv,'requestPointerLock')
          };
          let calls=0, pointerCalls=0;
          try {
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:true});
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:null});
            Object.defineProperty(root,'requestFullscreen',{configurable:true,value:()=>{calls++;return Promise.resolve();}});
            Object.defineProperty(cv,'requestPointerLock',{configurable:true,value:()=>{pointerCalls++;return Promise.resolve();}});
            window.__aimTestMode=false; S.lock=true;
            __aim.startSession(); stopLoop(); await Promise.resolve();
            const success=calls===1&&pointerCalls===1;
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:root});
            __aim.startSession(); stopLoop();
            const alreadyActive=calls===1;
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:null});
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:false});
            __aim.startSession(); stopLoop();
            const disabled=calls===1;
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:true});
            Object.defineProperty(root,'requestFullscreen',{configurable:true,value:()=>{calls++;throw new Error('fullscreen denied');}});
            __aim.startSession(); stopLoop();
            const thrown=calls===2;
            return {success,alreadyActive,disabled,thrown};
          } finally {
            window.__aimTestMode=true; __aim.test.quitToMenu();
            for(const [key,descriptor] of Object.entries(descriptors)){
              const target=key==='request'?root:key==='pointer'?cv:document;
              const prop=key==='enabled'?'fullscreenEnabled':key==='element'?'fullscreenElement':key==='request'?'requestFullscreen':'requestPointerLock';
              if(descriptor)Object.defineProperty(target,prop,descriptor);else delete target[prop];
            }
          }
        }""")
        check('coverage-residual: 全画面APIの成功・既存全画面・未対応・例外経路',
              fullscreen == {'success':True,'alreadyActive':True,'disabled':True,'thrown':True}, fullscreen)
        close_ctx(ctx)

        # Result-advice branches, including no-advice fallback.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        advice = page.evaluate("""() => {
          const t=__aim.test, base={mode:'flick',diff:'normal',move:'none',area:'standard',
            freq:'1',time:8,score:0,hits:0,shots:0,misses:0,acc:0,avgRt:null,bestRt:null,
            // 2026-12-15: showResult は avgErrPct が数値なら avgErrPx.toFixed() も使うため、通常結果fixtureに対応する数値を設定する。
            avgErrPct:null,avgErrPx:0,fouls:0,expired:0,headshots:0,bodyHits:0,
            trackT:0,trackPct:null,trackingKills:0,group:null};
          const read=(r)=>{t.showResult(r,null);return document.getElementById('rAdvice').textContent;};
          return {
            noShots:read({...base}),
            poor:read({...base,shots:3,misses:3,acc:0,avgRt:1.1,avgErrPct:70,avgErrPx:5}),
            trackingLow:read({...base,mode:'tracking',shots:0,trackPct:40}),
            trackingHigh:read({...base,mode:'tracking',shots:0,trackPct:80}),
            reaction:read({...base,mode:'reaction',shots:1,hits:1,acc:100,fouls:2}),
            precision:read({...base,mode:'precision',shots:2,hits:2,acc:100,group:55}),
            defaultAdvice:read({...base,shots:1,hits:1,acc:100,avgRt:.2,avgErrPct:10})
          };
        }""")
        checks={'noShots':'射撃がありませんでした','poor':'命中率が',
                'trackingLow':'追従率は','trackingHigh':'安定して標的を追えています',
                'reaction':'フライングが','precision':'散布が',
                'defaultAdvice':'大きな弱点は見当たりません'}
        check('coverage-residual: 結果画面の全アドバイス分岐と既定アドバイス',
              all(fragment in advice[key] for key,fragment in checks.items()), advice)
        close_ctx(ctx)

        # Both diagonal collision slide branches with deterministic blocker behavior.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        collision = page.evaluate("""() => {
          const original=Aim3D.isPlayerBlocked, saved={...G.player}, oldView={...G.view};
          const run=(yaw) => {
            G.player.x=0;G.player.z=0;G.player.originX=0;G.player.originZ=0;
            G.view.x=yaw*__aim.test.pixelsPerDegree();G.view.y=0;
            G.phase='running';G.keys={w:true,d:true};
            Aim3D.isPlayerBlocked=(x,z)=>Math.abs(x)>1e-8&&Math.abs(z-7)>1e-8;
            __aim.test.update(.1);
            return {x:G.player.x,z:G.player.z};
          };
          let xDominant,zDominant;
          try { xDominant=run(30);zDominant=run(-30); }
          finally { Aim3D.isPlayerBlocked=original;G.keys=Object.create(null);Object.assign(G.player,saved);G.view=oldView;G.phase='menu'; }
          return {xDominant,zDominant};
        }""")
        check('coverage-residual: 斜め移動が遮られた場合にX優先・Z優先の軸滑りを実行',
              abs(collision['xDominant']['x'])>0.001 and abs(collision['xDominant']['z'])<1e-8 and
              abs(collision['zDominant']['z'])>0.001 and abs(collision['zDominant']['x'])<1e-8, collision)
        check('coverage-residual: 残余分岐テスト中にブラウザ実行時エラーなし', not errs, errs)

        # 2026-12-16: Run #338で残った3D視点・標的生成・更新・射撃・入力イベントの未実行範囲を追加検証。
        # 現行3Dの公開テストAPIと実イベントを使用し、製品コードやカバレッジ計測条件は変更しない。
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0,'reload':True})
        residual = page.evaluate("""() => {
          const T=__aim.test, out={};
          const saved={mode:C.mode,move:C.move,weapon:C.weapon,droneEnabled:C.droneEnabled,
            droneMove:C.droneMove,dronePattern:C.dronePattern,phase:G.phase,paused:G.paused,
            targets:G.targets,stats:G.stats,view:{...G.view},player:{...G.player},keys:G.keys,
            t:G.t,limit:G.limit,trackSpawnT:G.trackSpawnT,droneSpawnT:G.droneSpawnT,
            spawnQueued:G.spawnQueued,spawnT:G.spawnT,rs:G.rs,rWait:G.rWait,cool:G.cool,
            ammo:G.ammo,reloadT:G.reloadT,triggerHeld:G.triggerHeld,fireMode:G.fireMode};
          const oldRandom=Math.random, oldOcc=Aim3D.isOccluded, oldProject=Aim3D.projectPoint,
            oldPoint=Aim3D.pointFromScreen;
          const safe=(k,f)=>{try{out[k]=f();}catch(e){out[k]='ERR:'+String(e&&e.message||e)}};
          try {
            G.phase='running';G.paused=false;G.view={x:0,y:0};G.targets=[];G.stats=T.newStats();
            // lookAtScreen: target hitbox match, ignored retired target, extreme ray and normal ray.
            safe('tracking-contact-nearer-region',()=>{
              const oldProject=Aim3D.projectPoint,oldRay=rayEllipsoidDistance;
              try{
                Aim3D.projectPoint=()=>({visible:true,x:W/2,y:H/2,depth:10});
                rayEllipsoidDistance=(ray,region)=>region.part==='head'?2:1;
                const t={world3d:{position:[0,0,-10],radius:.35},targetType:'ground',a:1,st:'on'};
                const ray={origin:[0,-1,-10],direction:[0,1,0],forward:[0,1,0]};
                const hit=T.trackingContact(t,{yaw:0,pitch:0,fov:90,width:W,height:H,player:G.player},ray);
                return hit&&hit.part==='body'&&hit.depth===1;
              }finally{Aim3D.projectPoint=oldProject;rayEllipsoidDistance=oldRay;}
            });
            safe('look-at-matched-and-extreme',()=>{
              const h=__make3DTestTarget(W/2,H/2,.075);G.targets=[h];
              __aim.lookAt(tx(h),ty(h));const matched=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
              h.st='out';__aim.lookAt(1e12,1e12);const extreme=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
              __aim.lookAt(W*.75,H*.3);const free=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
              __aim.lookAt(NaN,NaN);return matched&&extreme&&free;
            });
            safe('tracking-contact-depth-priority',()=>{
              G.view={x:0,y:0};const c=cameraOpts(),ray=T.screenRay(W/2,H/2,c);
              const near=__make3DTestTarget(W/2,H/2,.075),far=__make3DTestTarget(W/2,H/2,.075);
              near.world3d.position[2]+=2;far.world3d.position[2]-=3;
              near.st=far.st='on';near.a=far.a=1;G.targets=[near,far];
              const hit=T.trackingContact(near,c,ray),behind=T.trackingContact(far,c,ray);
              return !!hit&&!!behind&&hit.depth!==behind.depth;
            });
            safe('ellipsoid-no-forward-root',()=>{
              const ray={origin:[0,0,0],direction:[0,0,1]};
              return T.rayEllipsoidDistance(ray,{part:'head',position:[0,0,-2],radius:.5})===null;
            });
            // Spawn retry exhaustion, drone random path fallback and zero horizontal range.
            safe('spawn-occlusion-exhaustion-and-drone-fallback',()=>{
              C.mode='flick';C.move='none';let calls=0;Aim3D.isOccluded=()=>{calls++;return true;};
              const failed=T.spawnTarget({});
              Aim3D.isOccluded=oldOcc;
              C.droneMove='invalid';const d=T.spawnTarget({targetType:'drone'});
              return failed===null&&calls===12&&!!d&&d.worldMove.mode==='free'&&d.worldMove.path===null;
            });
            safe('spawn-drone-random-path-and-ground-range-edge',()=>{
              C.droneMove='random';C.dronePattern='unknown';const d=T.spawnTarget({targetType:'drone'});
              const edge=horizontalTargetRange([G.player.originX+1000,0,0]);
              return !!d&&d.worldMove.path.length===7&&d.worldMove.pattern==='orbit'&&edge===0;
            });
            // update: failed ground respawn, drone cap and reaction cue/spawn retry.
            safe('update-spawn-failure-and-drone-cap',()=>{
              const phase=G.phase,mode=C.mode,enabled=C.droneEnabled,oldMax=C.droneMax;
              try{
                G.phase='running';G.paused=false;G.targets=[];C.mode='tracking';G.trackSpawnT=0;
                Aim3D.isOccluded=()=>true;T.update(.02);const trackingRetry=G.trackSpawnT>0;
                C.mode='flick';G.targets=[];G.spawnQueued=1;T.update(.02);
                const queued=G.spawnQueued===1;Aim3D.isOccluded=oldOcc;
                C.mode='flick';C.droneEnabled=true;C.droneMax='1';G.droneSpawnT=0;
                const drone=T.spawnTarget({targetType:'drone'});G.targets=drone?[drone]:[];
                T.update(.02);const capped=G.targets.filter(x=>x.targetType==='drone').length===1;
                return trackingRetry&&queued&&capped;
              }finally{Aim3D.isOccluded=oldOcc;G.phase=phase;C.mode=mode;C.droneEnabled=enabled;C.droneMax=oldMax;}
            });
            safe('update-reaction-cue-and-failed-spawn',()=>{
              const mode=C.mode,enabled=C.droneEnabled,phase=G.phase;
              try{
                G.phase='running';G.paused=false;G.targets=[];C.mode='reaction';C.droneEnabled=false;
                G.rs='gap';G.rWait=.001;T.update(.02);const cue=G.rs==='wait'&&G.rWait>0;
                G.targets=[];G.rs='wait';G.rWait=.001;Aim3D.isOccluded=()=>true;T.update(.02);
                const retry=G.rs==='wait'&&G.rWait===.25;
                return cue&&retry;
              }finally{Aim3D.isOccluded=oldOcc;C.mode=mode;C.droneEnabled=enabled;G.phase=phase;}
            });
            // Fire: multiple candidates, nearest target, precision impact with a miss and zero-radius guard.
            safe('fire-nearest-candidate-and-precision-impact',()=>{
              const phase=G.phase,mode=C.mode,weapon=C.weapon,targets=G.targets,stats=G.stats,cool=G.cool,ammo=G.ammo,reload=S.reload;
              try{
                G.phase='running';G.paused=false;C.mode='precision';C.weapon='handgun';S.reload=false;G.cool=0;
                G.view={x:0,y:0};G.stats=T.newStats();
                const h=__make3DTestTarget(W/2,H/2,.075),far=__make3DTestTarget(W/2,H/2,.075);
                h.id=10001;far.id=10002;h.st=far.st='on';h.a=far.a=1;
                far.world3d.position[2]-=4;G.targets=[far,h];T.fire();
                const impact=G.stats.impacts.length===1;
                G.cool=0;const offCenter=__make3DTestTarget(W/2+220,H/2,.075);
                offCenter.id=10003;offCenter.st='on';offCenter.a=1;G.targets=[offCenter];
                const beforeMiss=G.stats.impacts.length;T.fire();
                const missImpact=G.stats.impacts.length===beforeMiss+1&&G.stats.impacts.at(-1).dx<0;
                return impact&&missImpact;
              }finally{G.phase=phase;C.mode=mode;C.weapon=weapon;G.targets=targets;G.stats=stats;G.cool=cool;G.ammo=ammo;S.reload=reload;}
            });
            // Real keyboard/mouse event branches: non-automatic V, repeated key, unrelated button, blur and keyup.
            safe('input-event-guards-and-drone-settings',()=>{
              const cv=document.querySelector('#cv'),phase=G.phase,weapon=C.weapon,mode=C.mode,targets=G.targets;
              try{
                G.phase='running';G.paused=false;C.weapon='handgun';G.fireMode='auto';
                document.dispatchEvent(new KeyboardEvent('keydown',{key:'v',repeat:false,bubbles:true}));
                const nonAuto=G.fireMode==='auto';
                C.weapon='assault';document.dispatchEvent(new KeyboardEvent('keydown',{key:'v',repeat:true,bubbles:true}));
                const repeat=G.fireMode==='auto';
                cv.dispatchEvent(new MouseEvent('mousedown',{button:1,bubbles:true,cancelable:true}));
                document.dispatchEvent(new KeyboardEvent('keydown',{key:'r',repeat:true,bubbles:true}));
                document.dispatchEvent(new KeyboardEvent('keyup',{key:'w',bubbles:true}));
                window.dispatchEvent(new Event('blur'));
                C.mode='flick';C.droneEnabled=true;G.targets=[0,1,2].map(i=>({id:20000+i,targetType:'drone',st:'on',a:1,world3d:{position:[i,4,-20],radius:.4}}));
                const en=document.querySelector('#sDroneEnabled');en.checked=false;en.dispatchEvent(new Event('change',{bubbles:true}));
                const disabled=G.targets.every(t=>t.st==='out');
                return nonAuto&&repeat&&disabled;
              }finally{G.phase=phase;C.weapon=weapon;C.mode=mode;G.targets=targets;}
            });
          } finally {
            Math.random=oldRandom;Aim3D.isOccluded=oldOcc;Aim3D.projectPoint=oldProject;Aim3D.pointFromScreen=oldPoint;
            Object.assign(C,{mode:saved.mode,move:saved.move,weapon:saved.weapon,droneEnabled:saved.droneEnabled,
              droneMove:saved.droneMove,dronePattern:saved.dronePattern});
            Object.assign(G,{phase:saved.phase,paused:saved.paused,targets:saved.targets,stats:saved.stats,
              keys:saved.keys,t:saved.t,limit:saved.limit,trackSpawnT:saved.trackSpawnT,droneSpawnT:saved.droneSpawnT,
              spawnQueued:saved.spawnQueued,spawnT:saved.spawnT,rs:saved.rs,rWait:saved.rWait,cool:saved.cool,
              ammo:saved.ammo,reloadT:saved.reloadT,triggerHeld:saved.triggerHeld,fireMode:saved.fireMode});
            Object.assign(G.player,saved.player);G.view=saved.view;
          }
          return out;
        }""")
        check('coverage-residual: 3D視点・追従深度・レイ後方交差の残余経路', 
              residual.get('look-at-matched-and-extreme') is True and
              residual.get('tracking-contact-depth-priority') is True and
              residual.get('ellipsoid-no-forward-root') is True, residual)
        check('coverage-residual: 標的生成リトライ・ドローン経路・移動範囲端', 
              residual.get('spawn-occlusion-exhaustion-and-drone-fallback') is True and
              residual.get('spawn-drone-random-path-and-ground-range-edge') is True, residual)
        check('coverage-residual: updateの再生成・反応待機・ドローン上限', 
              residual.get('update-spawn-failure-and-drone-cap') is True and
              residual.get('update-reaction-cue-and-failed-spawn') is True, residual)
        check('coverage-residual: 複数標的射撃・精密着弾・入力イベント', 
              residual.get('fire-nearest-candidate-and-precision-impact') is True and
              residual.get('input-event-guards-and-drone-settings') is True, residual)
        check('coverage-residual: Run #338残余シナリオ中にブラウザ実行時エラーなし', not errs, errs)
        close_ctx(ctx)

        # renderer3d.js: deliberately fail only the first shader compile check so
        # the supported 3D compatibility shader path is exercised without changing production code.
        fallback_script = """(() => {
          const proto=WebGLRenderingContext.prototype, original=proto.getShaderParameter;
          let first=true;
          proto.getShaderParameter=function(shader,param){
            if(first && param===this.COMPILE_STATUS){first=false;return false;}
            return original.call(this,shader,param);
          };
        })();"""
        ctx, page, errs, reqs = new_page(b, init_script=fallback_script, settings={'lock':False,'volume':0})
        renderer_info = page.evaluate("Aim3D.info()")
        page.evaluate("Aim3D.render({quality:'standard',targets:[]})")
        check('coverage-residual: PBRシェーダ失敗時に互換3Dシェーダへフォールバック', 
              renderer_info.get('supported') is True and not errs, {'info':renderer_info,'errors':errs})
        close_ctx(ctx)


        # 2026-12-16: Run #340の未カバー30ブロックから、到達可能な防御・入力・射撃経路を追加検証。
        # 実際の3Dワールド座標とUIイベントを使い、旧2D処理や閾値変更は行わない。
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0,'reload':False})
        extra = page.evaluate("""() => {
          const T=__aim.test,out={},oldOcc=Aim3D.isOccluded,oldPoint=Aim3D.pointFromScreen,
            oldProject=Aim3D.projectPoint,oldShot=window.shotAim;
          const saved={phase:G.phase,paused:G.paused,targets:G.targets,stats:G.stats,mode:C.mode,
            move:C.move,area:C.area,droneEnabled:C.droneEnabled,droneMax:C.droneMax,weapon:C.weapon,
            trackSpawnT:G.trackSpawnT,droneSpawnT:G.droneSpawnT,spawnQueued:G.spawnQueued,
            spawnT:G.spawnT,t:G.t,limit:G.limit,view:{...G.view},player:G.player};
          const safe=(k,f)=>{try{out[k]=f();}catch(e){out[k]='ERR:'+String(e&&e.message||e)}};
          try{
            G.phase='running';G.paused=false;G.view={x:0,y:0};G.targets=[];G.stats=T.newStats();
            safe('look-at-rejected-target-and-player-defaults',()=>{
              const oldPlayer=G.player;
              const target={targetType:'drone',st:'on',a:1,world3d:{position:[2,4,-18],distance:18,radius:.4}};
              G.targets=[{}, {...target,st:'out'},target];
              Aim3D.projectPoint=()=>({visible:true,x:W/2+5,y:H/2+5,depth:18});
              G.player=null;lookAtScreen(W/2+5,H/2+5);
              const defaultPlayer=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
              G.player=oldPlayer;Aim3D.projectPoint=oldProject;
              G.targets=[];G.view.x=0;G.view.y=0;
              // Exercise both extreme-coordinate directions through the actual screen-ray guard.
              lookAtScreen(1e300,1e300);
              const lim=lookLimits(),extremeDown=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)&&Math.abs(G.view.x)<=lim.x&&Math.abs(G.view.y-lim.down)<1e-6;
              lookAtScreen(-1e300,-1e300);
              const extremeUp=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y)&&Math.abs(G.view.x)<=lim.x&&Math.abs(G.view.y+lim.up)<1e-6;
              return {defaultPlayer,extreme:extremeDown&&extremeUp,extremeDown,extremeUp,x:G.view.x,y:G.view.y,limitX:lim.x,limitDown:lim.down,fov:cameraOpts().fov};
            });
            safe('world-spawn-and-area-fallbacks',()=>{
              const width=MOVE_AREA.standard.width,area=C.area;
              try{
                MOVE_AREA.standard.width=0;const p=pickWorldSpawn(cameraOpts(),weaponInfo(),.075);
                C.area='unknown-area';const range=horizontalTargetRange([G.player.originX,0,7]);
                return Number.isFinite(p.distance)&&range>0;
              }finally{MOVE_AREA.standard.width=width;C.area=area;}
            });
            safe('spawn-unsupported-and-addpop-class',()=>{
              const supported=Aim3D.supported;
              try{Aim3D.supported=false;const no3d=T.spawnTarget({});Aim3D.supported=supported;
                T.addPop(W/2,H/2,'classed-feedback','warning');
                return no3d===null&&document.querySelector('#feedback').classList.contains('warning');
              }finally{Aim3D.supported=supported;}
            });
            safe('update-reaction-drone-and-drone-cap-fallback',()=>{
              const mode=C.mode,enabled=C.droneEnabled,max=C.droneMax,phase=G.phase;
              const oldRandom=Math.random;
              try{
                G.phase='running';G.paused=false;G.targets=[];C.mode='reaction';C.droneEnabled=true;
                G.rs='wait';G.rWait=0;Math.random=()=>.1;T.update(.02);
                const reactionDrone=G.targets.some(t=>t.targetType==='drone')&&G.rs==='live';
                G.targets=[];C.mode='flick';C.droneEnabled=true;C.droneMax='invalid';
                G.droneSpawnT=0;Aim3D.supported=false;T.update(.02);
                const unsupportedBreak=G.targets.length===0;
                return reactionDrone&&unsupportedBreak;
              }finally{Math.random=oldRandom;Aim3D.supported=true;C.mode=mode;C.droneEnabled=enabled;C.droneMax=max;G.phase=phase;}
            });
            safe('tracking-update-depth-sort',()=>{
              G.phase='running';G.paused=false;C.mode='tracking';G.targets=[];G.view={x:0,y:0};
              const near=__make3DTestTarget(W/2,H/2,.075),far=__make3DTestTarget(W/2,H/2,.075);
              near.st=far.st='on';near.a=far.a=1;near.trackHp=far.trackHp=100;
              far.world3d.position[2]-=4;G.targets=[far,near];G.trackSpawnT=1;
              T.update(.01);
              return G.stats.trackTotal>0&&G.stats.trackT>0&&near.trackHp<100&&far.trackHp===100;
            });
            safe('fire-null-ray-offscreen-and-precision-drone-skip',()=>{
              const phase=G.phase,mode=C.mode,weapon=C.weapon,targets=G.targets,stats=G.stats,cool=G.cool;
              try{
                G.phase='running';G.paused=false;C.weapon='handgun';S.reload=false;G.cool=0;C.mode='flick';
                const h=__make3DTestTarget(W/2,H/2,.075);h.st='on';h.a=1;G.targets=[h];
                Aim3D.pointFromScreen=()=>[NaN,NaN,NaN];T.fire();const nullRay=G.stats.shots===1;
                Aim3D.pointFromScreen=oldPoint;G.cool=0;G.stats=T.newStats();
                const off=__make3DTestTarget(W/2,H/2,.075);off.st='on';off.a=1;G.targets=[off];
                Aim3D.projectPoint=()=>({visible:true,x:W/2+100,y:H/2,depth:20});T.fire();Aim3D.projectPoint=oldProject;
                const offscreenMiss=G.stats.misses===1;
                G.cool=0;G.stats=T.newStats();const miss=__make3DTestTarget(W/2,H/2,.075);miss.st='on';miss.a=1;miss.world3d.position[0]+=1000;G.targets=[miss];
                Aim3D.projectPoint=()=>({visible:true,x:W/2,y:H/2,depth:20});
                const ray=screenRay(W/2,H/2,cameraOpts()),region=humanRegions(miss)[0],geometryMiss=rayEllipsoidDistance(ray,region)===null;
                const oldShot=window.shotAim;window.shotAim=()=>({x:W/2,y:H/2});T.fire();window.shotAim=oldShot;Aim3D.projectPoint=oldProject;
                const ellipsoidMiss=geometryMiss&&G.stats.misses===1;
                G.cool=0;G.stats=T.newStats();C.mode='precision';
                const d=T.spawnTarget({targetType:'drone'});if(d){d.st='on';d.a=1;}
                const dronePos=Aim3D.pointFromScreen(W/2,H/2,18,cameraOpts());
                const drone={id:991,targetType:'drone',kind:'drone',st:'on',a:1,world3d:{position:dronePos,radius:.43,distance:18},marks:[]};
                G.targets=[drone];T.fire();const droneSkipped=G.stats.impacts.length===0;
                return {nullRay,offscreenMiss,ellipsoidMiss,droneSkipped,shots:G.stats.shots,misses:G.stats.misses,impacts:G.stats.impacts.length};
              }finally{Aim3D.pointFromScreen=oldPoint;G.phase=phase;C.mode=mode;C.weapon=weapon;G.targets=targets;G.stats=stats;G.cool=cool;}
            });
            safe('fire-drone-score-zones-and-depth-tie',()=>{
              const phase=G.phase,mode=C.mode,weapon=C.weapon,targets=G.targets,stats=G.stats,cool=G.cool;
              try{
                G.phase='running';G.paused=false;C.mode='flick';C.weapon='handgun';G.view={x:0,y:0};
                let d=T.spawnTarget({targetType:'drone'});if(!d)return false;d.st='on';d.a=1;G.targets=[d];
                let r=T.curR(d),base=G.stats.score,cx=tx(d),cy=ty(d);
                window.shotAim=()=>({x:cx+r*.5,y:cy});G.cool=0;T.fire();const middle=G.stats.score-base===150;
                d=T.spawnTarget({targetType:'drone'});if(!d)return false;d.st='on';d.a=1;G.targets=[d];
                r=T.curR(d);cx=tx(d);cy=ty(d);const beforeOuter=G.stats.score;
                window.shotAim=()=>({x:cx+r*.8,y:cy});G.cool=0;T.fire();const outer=G.stats.score-beforeOuter===100;
                window.shotAim=()=>({x:W/2,y:H/2});G.cool=0;G.stats=T.newStats();
                d=T.spawnTarget({targetType:'drone'});if(!d)return false;d.st='in';d.a=.6;
                const e=T.spawnTarget({targetType:'drone'});if(!e)return false;e.st='on';e.a=1;
                d.world3d.position=e.world3d.position.slice();G.targets=[d,e];
                const rd=T.curR(d),xd=tx(d),yd=ty(d);window.shotAim=()=>({x:xd+rd*.5,y:yd});
                G.cool=0;G.stats=T.newStats();T.fire();
                return middle&&outer&&G.stats.hits===1;
              }finally{window.shotAim=oldShot;G.phase=phase;C.mode=mode;C.weapon=weapon;G.targets=targets;G.stats=stats;G.cool=cool;}
            });
            // Exercise real pointer/click/key listeners in their eligible session states.
            safe('canvas-click-and-keyup-listeners',()=>{
              const cv=document.querySelector('#cv'),phase=G.phase,weapon=C.weapon;
              try{
                G.phase='countdown';G.paused=false;C.weapon='assault';G.fireMode='semi';G.keys.w=false;
                const pointer=Object.getOwnPropertyDescriptor(cv,'requestPointerLock');
                const oldTestMode=window.__aimTestMode,nowDesc=Object.getOwnPropertyDescriptor(performance,'now');
                let pointerCalls=0;
                try{
                  // Native pointerLockElement is read-only in Chromium; leave it untouched and stub only the request method.
                  Object.defineProperty(cv,'requestPointerLock',{configurable:true,value:()=>{pointerCalls++;return Promise.resolve();}});
                  window.__aimTestMode=false;G.lockWanted=false;
                  cv.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));
                  const clicked=pointerCalls>0;
                  document.dispatchEvent(new KeyboardEvent('keydown',{key:'w',repeat:false,bubbles:true}));
                  const countdownMove=G.keys.w===true;
                  G.phase='running';document.dispatchEvent(new KeyboardEvent('keydown',{key:'v',repeat:false,bubbles:true}));
                  const toggled=G.fireMode==='auto';
                  Object.defineProperty(performance,'now',{configurable:true,value:()=>1000});
                  G.paused=true;G.pausedAt=0;
                  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',repeat:false,bubbles:true}));
                  const resumed=!G.paused;
                  return {clicked,countdownMove,toggled,resumed,phase:G.phase,paused:G.paused,fireMode:G.fireMode,keys:G.keys.w};
                }finally{
                  window.__aimTestMode=oldTestMode;
                  if(pointer)Object.defineProperty(cv,'requestPointerLock',pointer);else delete cv.requestPointerLock;
                  if(nowDesc)Object.defineProperty(performance,'now',nowDesc);else delete performance.now;
                }
              }finally{G.phase=phase;C.weapon=weapon;}
            });
            safe('settings-drone-max-and-invalid-color',()=>{
              C.mode='flick';C.droneEnabled=true;C.droneMax='3';
              G.targets=[0,1,2].map(i=>({id:31000+i,targetType:'drone',st:'on',a:1,world3d:{position:[i,4,-20],distance:20,radius:.4}}));
              const max=document.querySelector('#sDroneMax');max.value='3';max.dispatchEvent(new Event('change',{bubbles:true}));
              max.value='1';max.dispatchEvent(new Event('change',{bubbles:true}));
              const removed=G.targets.filter(t=>t.st==='out').length>=2&&C.droneMax==='1';
              const color=document.querySelector('#selTargetColor'),colorDesc=Object.getOwnPropertyDescriptor(color,'value');
              let colorValue='invalid-color';
              try{Object.defineProperty(color,'value',{configurable:true,get:()=>colorValue,set:v=>{colorValue=v;}});color.dispatchEvent(new Event('input',{bubbles:true}));}
              finally{if(colorDesc)Object.defineProperty(color,'value',colorDesc);else delete color.value;}
              return {removed,droneMax:C.droneMax,states:G.targets.map(t=>t.st),color:C.targetColor,defaultColor:DEF_CFG.targetColor};
            });
            safe('quit-fullscreen-exit-promise',()=>{
              const desc=Object.getOwnPropertyDescriptor(document,'fullscreenElement'),exit=document.exitFullscreen;
              let called=0;
              try{
                Object.defineProperty(document,'fullscreenElement',{configurable:true,value:document.documentElement});
                document.exitFullscreen=()=>{called++;return Promise.reject(new Error('exit denied'));};
                quitToMenu();return called===1;
              }finally{
                document.exitFullscreen=exit;
                if(desc)Object.defineProperty(document,'fullscreenElement',desc);else delete document.fullscreenElement;
              }
            });
          }finally{
            Aim3D.isOccluded=oldOcc;Aim3D.pointFromScreen=oldPoint;Aim3D.projectPoint=oldProject;window.shotAim=oldShot;
            Object.assign(C,{mode:saved.mode,move:saved.move,area:saved.area,droneEnabled:saved.droneEnabled,
              droneMax:saved.droneMax,weapon:saved.weapon});
            Object.assign(G,{phase:saved.phase,paused:saved.paused,targets:saved.targets,stats:saved.stats,
              trackSpawnT:saved.trackSpawnT,droneSpawnT:saved.droneSpawnT,spawnQueued:saved.spawnQueued,
              spawnT:saved.spawnT,t:saved.t,limit:saved.limit});
            G.view=saved.view;G.player=saved.player;
          }
          return out;
        }""")
        check('coverage-residual: 視点・ワールド生成・追従更新・ドローン反応経路',
              extra.get('look-at-rejected-target-and-player-defaults',{}).get('defaultPlayer') is True and
              extra.get('look-at-rejected-target-and-player-defaults',{}).get('extreme') is True and
              extra.get('world-spawn-and-area-fallbacks') is True and
              extra.get('spawn-unsupported-and-addpop-class') is True and
              extra.get('update-reaction-drone-and-drone-cap-fallback') is True and
              extra.get('tracking-update-depth-sort') is True, extra)
        check('coverage-residual: 射撃レイ・命中領域・ドローン得点・入力/設定イベント',
              all(extra.get('fire-null-ray-offscreen-and-precision-drone-skip',{}).get(k) is True for k in ['nullRay','offscreenMiss','ellipsoidMiss','droneSkipped']) and
              extra.get('fire-drone-score-zones-and-depth-tie') is True and
              all(extra.get('canvas-click-and-keyup-listeners',{}).get(k) is True for k in ['clicked','countdownMove','toggled','resumed']) and
              extra.get('settings-drone-max-and-invalid-color',{}).get('removed') is True and
              extra.get('settings-drone-max-and-invalid-color',{}).get('color')==extra.get('settings-drone-max-and-invalid-color',{}).get('defaultColor') and
              extra.get('quit-fullscreen-exit-promise') is True, extra)
        check('coverage-residual: Run #340追加経路でブラウザエラーなし', not errs, errs)
        close_ctx(ctx)

        # 2026-12-16: Run #417で残ったtrackingContactの画面投影シルエット外(q > 1)除外ブロックを実際に通す。
        # 既存テストは投影中心を画面中央に固定しており、標的が照準から外れた場合のnull経路を検証していなかった。
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        silhouette_miss = page.evaluate("""() => {
          const oldProject=Aim3D.projectPoint;
          try {
            Aim3D.projectPoint=()=>({visible:true,x:W/2+5000,y:H/2+5000,depth:10});
            const target={world3d:{position:[0,0,-10],radius:.35},targetType:'ground',a:1,st:'on'};
            const camera={yaw:0,pitch:0,fov:90,width:W,height:H,player:G.player};
            const ray={origin:[0,0,0],direction:[0,0,-1],forward:[0,0,-1]};
            return T.trackingContact(target,camera,ray)===null;
          } finally {
            Aim3D.projectPoint=oldProject;
          }
        }""".replace("const oldProject=Aim3D.projectPoint;","const T=__aim.test,oldProject=Aim3D.projectPoint;"))
        check('coverage-residual: trackingContactが投影シルエット外の標的を非接触として除外',
              silhouette_miss is True and not errs, {'silhouetteMiss':silhouette_miss,'errors':errs})
        close_ctx(ctx)

        # 2026-12-16: Run #419で未カバーだったtrackingContactの投影部位内候補生成(return object)を明示的に通す。
        # 画面外(q > 1)の除外だけでは候補オブジェクト生成経路を検証できないため、可視の胴体領域とレイ交差を固定する。
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        visible_region_hit = page.evaluate("""() => {
          const T=__aim.test,oldProject=Aim3D.projectPoint,oldRegions=humanRegions,oldRay=rayEllipsoidDistance;
          try {
            Aim3D.projectPoint=()=>({visible:true,x:W/2,y:H/2,depth:10});
            humanRegions=()=>[{part:'body',position:[0,0,-10],x:W/2,y:H/2,sx:100,sy:100,rx:.3,ry:.5,rz:.2,yaw:0}];
            rayEllipsoidDistance=()=>2;
            const target={world3d:{position:[0,0,-10],radius:.35},targetType:'ground',a:1,st:'on'};
            const camera={yaw:0,pitch:0,fov:90,width:W,height:H,player:G.player};
            const ray={origin:[0,0,0],direction:[0,0,-1],forward:[0,0,-1]};
            const hit=T.trackingContact(target,camera,ray);
            // 可視シルエット内でもレイが楕円体と交差しない場合は、候補を除外する。
            rayEllipsoidDistance=()=>null;
            const noIntersection=T.trackingContact(target,camera,ray);
            return {
              visibleHit:!!hit&&hit.part==='body'&&hit.depth===2,
              nullIntersectionIsMiss:noIntersection===null
            };
          } finally {
            Aim3D.projectPoint=oldProject;humanRegions=oldRegions;rayEllipsoidDistance=oldRay;
          }
        }""")
        check('coverage-residual: trackingContactが照準内の可視部位を候補化して返す',
              isinstance(visible_region_hit, dict) and visible_region_hit.get('visibleHit') is True and not errs,
              {'visibleRegionHit':visible_region_hit,'errors':errs})
        check('coverage-residual: 可視シルエット内でもレイ非交差なら追従接触を除外する',
              isinstance(visible_region_hit, dict) and visible_region_hit.get('nullIntersectionIsMiss') is True and not errs,
              {'visibleRegionHit':visible_region_hit,'errors':errs})
        close_ctx(ctx)

        # 2026-12-21 無効化: main側のPBRテクスチャ圧縮(WebP再圧縮・読込失敗カウンター)はゾンビモード時点のグラフィックを正とするマージ方針で採用しないため、対象コード(compressed.onerror / img.onerror)が存在しない。代替: 該当なし(機能ごと不採用)。
        # # 2026-12-21: WebP Blobのデコード失敗時に元Canvasへフォールバックするcompressed.onerrorを実際に発火させる。
        # # 通常の正常画像ロードだけでは到達しないため、Blob URLのImage読込だけをブラウザ内で失敗させる。
        # compressed_error_script = """(() => {
        #   const descriptor=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
        #   Object.defineProperty(HTMLImageElement.prototype,'src',{
        #     configurable:true,
        #     get(){return descriptor.get.call(this);},
        #     set(value){
        #       if(String(value).startsWith('blob:')){
        #         queueMicrotask(()=>this.dispatchEvent(new Event('error')));
        #         return;
        #       }
        #       descriptor.set.call(this,value);
        #     }
        #   });
        # })();"""
        # ctx, page, errs, reqs = new_page(b, init_script=compressed_error_script, settings={'lock':False,'volume':0})
        # page.wait_for_timeout(1400)
        # compressed_fallback = page.evaluate("Aim3D.info().textures")
        # check('coverage-residual: WebPデコード失敗時にCanvasテクスチャへフォールバック',
        #       compressed_fallback.get('requested')==7 and compressed_fallback.get('loaded')==7 and
        #       compressed_fallback.get('failed')==0 and compressed_fallback.get('fallback')==7 and
        #       compressed_fallback.get('compressedBytes',0)>0,
        #       compressed_fallback)
        # check('coverage-residual: WebPデコード失敗フォールバックでブラウザエラーなし', not errs, errs)
        # close_ctx(ctx)

        # # 2026-12-21: 元JPGの読込失敗時にfailedカウンターを増やすimg.onerrorを実際に発火させる。
        # # テスト専用コンテキスト内でPBR画像のsrcだけ失敗させ、7枚すべての失敗診断を確認する。
        # source_error_script = """(() => {
        #   const descriptor=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
        #   Object.defineProperty(HTMLImageElement.prototype,'src',{
        #     configurable:true,
        #     get(){return descriptor.get.call(this);},
        #     set(value){
        #       if(String(value).includes('/assets/polyhaven/') && String(value).endsWith('.jpg')){
        #         queueMicrotask(()=>this.dispatchEvent(new Event('error')));
        #         return;
        #       }
        #       descriptor.set.call(this,value);
        #     }
        #   });
        # })();"""
        # ctx, page, errs, reqs = new_page(b, init_script=source_error_script, settings={'lock':False,'volume':0})
        # page.wait_for_timeout(200)
        # source_failures = page.evaluate("Aim3D.info().textures")
        # check('coverage-residual: 元PBR画像の読込失敗をfailedカウンターへ反映',
        #       source_failures.get('requested')==7 and source_failures.get('loaded')==0 and
        #       source_failures.get('failed')==7 and source_failures.get('fallback')==0,
        #       source_failures)
        # check('coverage-residual: 元PBR画像の読込失敗でブラウザ実行時エラーなし', not errs, errs)
        # close_ctx(ctx)

        # Renderer fallback injection: patch the actual WebGL context returned to renderer3d.js.
        # Fail the first shader compilation only; the compatibility 3D shader must then initialize.
        fallback_script = """(() => {
          const original=HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext=function(type,...args){
            const gl=original.call(this,type,...args);
            if(type==='webgl'&&gl&&!window.__shaderFallbackPatched){
              window.__shaderFallbackPatched=true;window.__shaderFallbackCalls=0;
              const proto=Object.getPrototypeOf(gl),base=proto.getShaderParameter;
              proto.getShaderParameter=function(shader,param){
                if(param===this.COMPILE_STATUS&&window.__shaderFallbackCalls++===0)return false;
                return base.call(this,shader,param);
              };
            }
            return gl;
          };
        })();"""
        ctx, page, errs, reqs = new_page(b, init_script=fallback_script, settings={'lock':False,'volume':0})
        renderer_info = page.evaluate("Aim3D.info()")
        fallback_calls = page.evaluate("window.__shaderFallbackCalls||0")
        page.evaluate("Aim3D.render({quality:'standard',targets:[]})")
        check('coverage-residual: PBRシェーダ失敗時に互換3Dシェーダへフォールバック',
              renderer_info.get('supported') is True and fallback_calls >= 1 and not errs,
              {'info':renderer_info,'shaderChecks':fallback_calls,'errors':errs})

        close_ctx(ctx)

        # requestFullscreen() handles a rejected browser permission promise asynchronously.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        fullscreen_reject = page.evaluate("""async () => {
          const old=Object.getOwnPropertyDescriptor(document.documentElement,'requestFullscreen');
          const testMode=window.__aimTestMode;
          try{
            window.__aimTestMode=false;
            Object.defineProperty(document.documentElement,'requestFullscreen',{configurable:true,value:()=>Promise.reject(new Error('fullscreen denied'))});
            requestFullscreen();await Promise.resolve();await Promise.resolve();
            return true;
          }finally{
            window.__aimTestMode=testMode;
            if(old)Object.defineProperty(document.documentElement,'requestFullscreen',old);
            else delete document.documentElement.requestFullscreen;
          }
        }""")
        check('coverage-residual: 全画面許可Promise拒否時の非同期catch', fullscreen_reject is True and not errs, errs)
        close_ctx(ctx)

        # Fail both primary and compatibility shader compilation to exercise the final unsupported guard.
        unsupported_script = """(() => {
          const original=HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext=function(type,...args){
            const gl=original.call(this,type,...args);
            if(type==='webgl'&&gl&&!window.__shaderFailAllPatched){
              window.__shaderFailAllPatched=true;window.__shaderFailAllCalls=0;
              const proto=Object.getPrototypeOf(gl),base=proto.getShaderParameter;
              proto.getShaderParameter=function(shader,param){
                if(param===this.COMPILE_STATUS&&window.__shaderFailAllCalls++<2)return false;
                return base.call(this,shader,param);
              };
            }
            return gl;
          };
        })();"""
        ctx, page, errs, reqs = new_page(b, init_script=unsupported_script, settings={'lock':False,'volume':0})
        unsupported_info = page.evaluate("Aim3D.info()")
        page.evaluate("Aim3D.render({})")
        fail_calls = page.evaluate("window.__shaderFailAllCalls||0")
        unexpected_errors = [e for e in errs if 'WebGL 3D shader initialization failed' not in e]
        check('coverage-residual: PBR/互換シェーダ両方失敗時の3D未対応ガード',
              unsupported_info.get('supported') is False and fail_calls >= 2 and not unexpected_errors,
              {'info':unsupported_info,'shaderChecks':fail_calls,'errors':errs})
        close_ctx(ctx)

    finally:
        try: close_ctx(ctx)
        except Exception: pass
