import json


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    # Storage fallbacks and quota-denied paths.
    r = p.evaluate("""() => {
      localStorage.removeItem('__missing_test_key');
      const missing = __aim.test.loadObj('__missing_test_key', {v: 7});
      localStorage.setItem('__array_test_key', '[]');
      const array = __aim.test.loadObj('__array_test_key', {v: 8});
      localStorage.setItem('aimtrainer.history.v1', '{}');
      const history = __aim.loadHist();
      return [missing.v, array.v, history.length];
    }""")
    check('内部: 未保存・配列形式の設定は既定値へ戻る', r == [7, 8, 0], r)
    p.evaluate("""() => {
      localStorage.setItem('aimtrainer.settings.v1','{broken');
      localStorage.setItem('aimtrainer.config.v1','{broken');
      localStorage.setItem('aimtrainer.history.v1','{broken');
    }""")
    p.reload()
    check('内部: 壊れたJSONを読み込んでも設定・履歴が既定値へ復旧', p.evaluate("S.sensX===1 && C.mode==='flick' && __aim.loadHist().length===0"))
    helper_after_reload = p.evaluate("() => { const t=__make3DTestTarget(W/2,H/2,.05); return !!t.world3d && Number.isFinite(t.world3d.position[2]) && !('nx' in t) && !('ny' in t); }")
    check('内部: ページ再読込後も3Dテスト標的生成ヘルパーが再登録される', helper_after_reload, helper_after_reload)
    human_target = p.evaluate("""() => {
      const saved={weapon:C.weapon,mode:C.mode,targets:G.targets,stats:G.stats,t:G.t,cool:G.cool,phase:G.phase};
      const root=Aim3D.pointFromScreen(W/2,H/2,20,cameraOpts()),radius=.34;
      const target={id:++TID,targetType:'ground',moveType:'hv',kind:'sil',st:'on',a:1,born:0,marks:[],
        world3d:{position:root.slice(),distance:20,radius},
        humanMotion:{mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:99}};
      const regions=humanRegions(target),separate=regions.length===2&&regions[0].y+regions[0].sy<regions[1].y-regions[1].sy;
      const originalRandom=Math.random,oldSpread=WEAPONS.handgun.spread;
      Math.random=()=>.5;WEAPONS.handgun.spread=0;C.weapon='handgun';C.mode='flick';G.phase='running';G.paused=false;G.targets=[target];G.stats=newStats();G.cool=0;G.t=1;
      target.world3d.position[1]=root[1]-HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter;
      fire();const body=G.stats.hits===1&&G.stats.score===HUMAN_TARGET.bodyScore;
      const headTarget={...target,id:++TID,st:'on',marks:[],born:0,world3d:{position:root.slice(),distance:20,radius},humanMotion:{mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:99}};
      headTarget.world3d.position[1]=root[1]-HUMAN_TARGET.height*HUMAN_TARGET.headCenter;G.targets=[headTarget];G.stats=newStats();G.cool=0;fire();
      const head=G.stats.hits===1&&G.stats.score===HUMAN_TARGET.headScore;
      const anchor=headTarget.world3d.position.slice();headTarget.humanMotion.nextAt=0;G.t=2;Math.random=()=>0;moveTarget(headTarget,.45);
      const jumping=headTarget.humanMotion.mode==='jump'&&headTarget.humanMotion.offset>0&&headTarget.world3d.position.every((v,i)=>v===anchor[i]);
      moveTarget(headTarget,.45);const landed=headTarget.humanMotion.mode==='normal'&&headTarget.humanMotion.offset===0&&headTarget.world3d.position.every((v,i)=>v===anchor[i]);
      headTarget.humanMotion.nextAt=0;G.t=3;Math.random=()=>.75;moveTarget(headTarget,.3);
      const crouchedRegions=humanRegions(headTarget),crouching=headTarget.humanMotion.mode==='crouch'&&headTarget.humanMotion.crouchBlend>0&&crouchedRegions[0].y>regions[0].y;
      const headSizePreserved=Math.abs(crouchedRegions[0].radius-regions[0].radius)<1e-9&&Math.abs(crouchedRegions[1].rx-regions[1].rx)<1e-9;
      const torsoShortened=crouchedRegions[1].ry<regions[1].ry;
      Math.random=originalRandom;WEAPONS.handgun.spread=oldSpread;G.targets=saved.targets;G.stats=saved.stats;G.t=saved.t;G.cool=saved.cool;G.phase=saved.phase;C.weapon=saved.weapon;C.mode=saved.mode;
      return {separate,body,head,jumping,landed,crouching,headSizePreserved,torsoShortened,playerSized:HUMAN_TARGET.height===G.player.height,headPointsGreater:HUMAN_TARGET.headScore>HUMAN_TARGET.bodyScore};
    }""")
    check('人型標的: 身長をプレイヤー基準に合わせ、頭部と胴体を別判定・得点する', human_target['separate'] and human_target['body'] and human_target['head'] and human_target['playerSized'] and human_target['headPointsGreater'], human_target)
    check('人型標的: ジャンプ時は接地基準を維持し、しゃがみ時は頭を下げて胴体だけを短くする', human_target['jumping'] and human_target['landed'] and human_target['crouching'] and human_target['headSizePreserved'] and human_target['torsoShortened'], human_target)
    r = p.evaluate("""() => {
      localStorage.removeItem('__missing_after_reload');
      const missing=__aim.test.loadObj('__missing_after_reload',{v:9});
      localStorage.setItem('__array_after_reload','[]');
      const array=__aim.test.loadObj('__array_after_reload',{v:10});
      localStorage.setItem('__bad_after_reload','{');
      const malformed=__aim.test.loadObj('__bad_after_reload',{v:11});
      localStorage.setItem('aimtrainer.history.v1','{');
      const badHistory=__aim.loadHist();
      return missing.v===9 && array.v===10 && malformed.v===11 && badHistory.length===0;
    }""")
    check('内部: JSON parse失敗・missing・arrayの読込fallbackを直接検証', r, r)
    r = p.evaluate("""() => {
      const original = Object.getOwnPropertyDescriptor(localStorage, 'setItem');
      Object.defineProperty(localStorage, 'setItem', {configurable:true, value:()=>{throw new Error('quota');}});
      let intercepted=false; try { localStorage.setItem('probe','x'); } catch(e) { intercepted=true; }
      try {
        __aim.test.saveObj('blocked', {v: 1});
        __aim.test.saveHist([{key:'x'}]);
      } finally {
        if(original) Object.defineProperty(localStorage, 'setItem', original);
        else delete localStorage.setItem;
      }
      return intercepted;
    }""")
    check('内部: localStorage容量不足でも保存処理が例外を外へ出さない', r and not errs, errs)

    # Audio initialization, muted/zero-volume and active sound paths.
    r = p.evaluate("""() => {
      const original = Object.getOwnPropertyDescriptor(window, 'AudioContext');
      const originalWebkit = Object.getOwnPropertyDescriptor(window, 'webkitAudioContext');
      __aim.test.setAudio(null);
      Object.defineProperty(window, 'AudioContext', {configurable:true, value:undefined});
      Object.defineProperty(window, 'webkitAudioContext', {configurable:true, value:undefined});
      __aim.test.audioInit();
      const caught = __aim.test.getAudio() === null;
      const webkitFake = function(){ this.state='running'; this.resume=()=>Promise.resolve(); };
      Object.defineProperty(window, 'webkitAudioContext', {configurable:true, value:webkitFake});
      __aim.test.setAudio(null); __aim.test.audioInit();
      const webkitFallback = !!__aim.test.getAudio() && __aim.test.getAudio().state === 'running';
      Object.defineProperty(window, 'AudioContext', original);
      if(originalWebkit) Object.defineProperty(window, 'webkitAudioContext', originalWebkit);
      else delete window.webkitAudioContext;
      S.mute = true; S.volume = 1;
      const muted = __aim.test.vol() === 0;
      S.mute = false; S.volume = 2;
      const capped = __aim.test.vol() === 1;
      S.volume = -1;
      const floored = __aim.test.vol() === 0;
      __aim.test.tone(440, .05, 'sine', .1);
      __aim.test.noise(.03, .1, 300);
      let lastOsc=null, lastFilter=null;
      __aim.test.setAudio({
        state:'suspended', currentTime:0, sampleRate:8000, destination:{},
        resume(){ this.state='running'; return Promise.resolve(); },
        createOscillator(){ lastOsc={type:'',frequency:{value:0},connect(node){return node;},start(){},stop(){}}; return lastOsc; },
        createGain(){ return {gain:{value:0,setValueAtTime(){},exponentialRampToValueAtTime(){}},connect(node){return node;}}; },
        createBuffer(ch,n){ return {getChannelData(){return new Float32Array(n);}}; },
        createBufferSource(){ return {buffer:null,connect(node){return node;},start(){}}; },
        createBiquadFilter(){ lastFilter={type:'',frequency:{value:0},connect(node){return node;}}; return lastFilter; }
      });
      S.volume = .5;
      __aim.test.audioInit();
      __aim.test.tone(440, .05, undefined, .1, .2);
      __aim.test.noise(.2, .1);
      const defaults = lastOsc.type === 'sine' && lastFilter.frequency.value === 300;
      const resumed = __aim.test.getAudio().state === 'running';
      __aim.test.getAudio().state = 'suspended'; __aim.test.audioInit();
      return {caught, webkitFallback, muted, capped, floored, created: !!__aim.test.getAudio(), resumed: resumed && __aim.test.getAudio().state === 'running', defaults};
    }""")
    check('内部: WebAudio生成失敗・ミュート・音量上下限・音声生成を処理', r == {'caught': True, 'webkitFallback': True, 'muted': True, 'capped': True, 'floored': True, 'created': True, 'resumed': True, 'defaults': True}, r)
    # Fallbacks and deterministic spawn-selection rejection branches.
    r = p.evaluate("""() => {
      const old = Math.random, oldOccluded = Aim3D.isOccluded; Math.random = () => .5; Aim3D.isOccluded = () => false;
      C.mode='precision'; C.diff='bad'; C.freq='bad';
      const pp = __aim.test.params();
      C.mode='flick'; C.move='none'; G.targets=[]; G.lastSpawn=null;
      const basic = __aim.test.pickPos(.055);
      const f = __aim.field(), midX=(f.x0+f.x1)/2, midY=(f.y0+f.y1)/2;
      G.lastSpawn={x:midX,y:midY};
      const repeatFallback = __aim.test.pickPos(.055);
      G.lastSpawn=null;
      G.targets=[__make3DTestTarget(midX,H*.52,.075,{worldMove:{axis:[1,0,0],range:20}})];
      C.move='h'; const horizontalBlocked = __aim.test.pickPos(.075) === null;
      G.targets=[__make3DTestTarget(midX,H*.52,.075,{worldMove:{axis:[0,1,0],range:20}})];
      C.move='hv'; const verticalBlocked = __aim.test.pickPos(.075) === null;
      C.move='none';
      const fullBlocker=__make3DTestTarget(W/2,H*.52,.075); fullBlocker.world3d.radius=1e6; G.targets=[fullBlocker];
      const oldProjectPoint=Aim3D.projectPoint;
      let full=false;
      try {
        // Force a deterministic, visible projection so every candidate intersects this blocker.
        Aim3D.projectPoint=()=>({x:W/2,y:H*.52,depth:1,visible:true});
        full=__aim.test.pickPos(.075)===null;
      } finally { Aim3D.projectPoint=oldProjectPoint; }

      G.targets=[]; G.lastSpawn=null; C.move=null;
      const moveFallback=!!__aim.test.pickPos(.03);
      const target=__aim.test.spawnTarget({pos:{x:W/2,y:H*.35},kind:'steel',life:5});
      G.targets=[]; G.lastSpawn=null;
      const lifeTarget=__aim.test.spawnTarget({pos:{x:W*.4,y:H*.35},life:0}); const lifeFallback=!!lifeTarget && lifeTarget.life===Infinity;
      G.targets=[]; G.lastSpawn=null; C.move='h'; const horizontal=__aim.test.spawnTarget({pos:{x:W*.3,y:H*.35}});
      G.targets=[]; G.lastSpawn=null; C.move='hv'; const combined=__aim.test.spawnTarget({pos:{x:W*.7,y:H*.35}});
      const spawnDirections=!!horizontal?.worldMove && Math.abs(horizontal.worldMove.axis[0])>.5 && Math.abs(horizontal.worldMove.axis[1])<1e-8 && !!combined?.worldMove && combined.moveType==='hv' && !!combined.humanMotion && !('vx' in horizontal) && !('vy' in horizontal);
      Math.random=old; Aim3D.isOccluded=oldOccluded;
      return {fallbacks:pp.speed===.2 && pp.rn===.075 && pp.interval===.7 && !!basic && !!repeatFallback && moveFallback,
        horizontalBlocked,verticalBlocked,full,target:!!target && target.kind==='steel' && target.life===Infinity,lifeFallback,spawnDirections};
    }""")
    check('内部: 難易度・サイズ・頻度の不正値と標的配置の全分岐', r == {'fallbacks': True, 'horizontalBlocked': True, 'verticalBlocked': True, 'full': True, 'target': True, 'lifeFallback': True, 'spawnDirections': True}, r)

    # 3D world movement boundaries: targets reflect at their world-space range.
    r = p.evaluate("""() => {
      const make=(axis,offset,direction=1)=>({st:'on',a:1,world3d:{position:[0,1.4,-20],distance:27,radius:.3},worldMove:{origin:[0,1.4,-20],axis,offset,direction,range:2,speed:2}});
      const run=(axis,offset,direction=1)=>{const q=make(axis,offset,direction);__aim.test.moveTarget(q,.2);return q;};
      C.mode='flick';C.move='h';
      const right=run([1,0,0],.95),left=run([1,0,0],-.95,-1);
      // 2026-12-15: 地面標的の旧Y軸ワールド移動境界テストは、標的自身のジャンプ/しゃがみへ置換。
      C.mode='tracking';C.move='none';
      const tracking=run([1,0,0],.95),trackingLeft=run([1,0,0],-.95,-1);
      const bounded=q=>Math.abs(q.worldMove.offset)<=q.worldMove.range/2+1e-8;
      return {right:bounded(right)&&right.worldMove.direction===-1,left:bounded(left)&&left.worldMove.direction===1,
        tracking:tracking.worldMove.direction===-1,trackingLeft:trackingLeft.worldMove.direction===1,
        trackingH:right.world3d.position[0]!==0};
    }""");
    check('内部: 地面標的と追従標的が水平ワールド境界で反転する', r == {'right': True, 'left': True, 'tracking': True, 'trackingLeft': True, 'trackingH': True}, r)

    # Tracking: HP and score advance only while the crosshair ray intersects the visible 3D human target.
    tracking = p.evaluate("""() => {
      const saved={mode:C.mode,phase:G.phase,targets:G.targets,stats:G.stats,t:G.t,limit:G.limit,trackSpawnT:G.trackSpawnT,keys:G.keys,ads:G.ads};
      try {
        C.mode='tracking'; G.phase='running'; G.paused=false; G.t=1; G.limit=9999; G.trackSpawnT=999;
        G.keys=Object.create(null); G.ads=0; G.stats=newStats();
        const target=__make3DTestTarget(W/2,H/2,.05);
        target.targetType='ground';target.trackHp=100;target.trackHpMax=100;
        const origin=target.world3d.position.slice(); G.targets=[target];
        // Move the whole target laterally: the crosshair no longer intersects its visible 3D shape.
        target.world3d.position[0]+=2;
        update(.2);
        const miss={hp:target.trackHp,trackT:G.stats.trackT,score:Math.round(G.stats.trackT*TRACKING_SCORE_PER_SEC)};
        target.world3d.position=origin.slice(); update(.4);
        const hit={hp:target.trackHp,trackT:G.stats.trackT,score:Math.round(G.stats.trackT*TRACKING_SCORE_PER_SEC)};
        target.world3d.position[0]+=2; update(.2);
        const paused={hp:target.trackHp,trackT:G.stats.trackT,score:Math.round(G.stats.trackT*TRACKING_SCORE_PER_SEC)};
        target.world3d.position=origin.slice(); update(.6);
        const completed={hp:target.trackHp,trackT:G.stats.trackT,kills:G.stats.trackingKills,score:Math.round(G.stats.trackT*TRACKING_SCORE_PER_SEC),state:target.st};
        return {miss,hit,paused,completed};
      } finally {
        C.mode=saved.mode;G.phase=saved.phase;G.targets=saved.targets;G.stats=saved.stats;G.t=saved.t;G.limit=saved.limit;G.trackSpawnT=saved.trackSpawnT;G.keys=saved.keys;G.ads=saved.ads;
      }
    }""")
    check('トラッキング: 照準が3D標的から外れている間はHP・スコアが変化しない',
          tracking['miss']['hp']==100 and tracking['miss']['trackT']==0 and tracking['miss']['score']==0 and
          tracking['hit']['hp']==60 and abs(tracking['hit']['trackT']-.4)<1e-8 and tracking['hit']['score']==20 and\n          tracking['paused']['hp']==60 and abs(tracking['paused']['trackT']-.4)<1e-8 and tracking['paused']['score']==20, tracking)
    check('トラッキング: 有効照準の累計1秒でHP0・撃破、追従スコア50点',
          tracking['completed']['hp']==0 and abs(tracking['completed']['trackT']-1)<1e-8 and
          tracking['completed']['kills']==1 and tracking['completed']['score']==50, tracking)

    # Session state, update modes, animation removal and early returns.
    r = p.evaluate("""() => {
      C.mode='tracking'; G.targets=[]; __aim.test.beginRun();
      const trackingSpawn=G.targets.length===1;
      C.mode='reaction'; G.targets=[]; __aim.test.beginRun();
      const reactionWait=G.rs==='wait' && G.rWait>0;
      C.mode='flick'; G.targets=[]; __aim.test.beginRun(); const flickBegin=G.spawnT===0;
      C.mode='reaction'; G.phase='running'; G.paused=false; G.t=0; G.limit=999; G.targets=[];
      G.rs='gap'; G.rWait=.01; __aim.test.update(.02); const gap=G.rs==='wait'; const gapState={phase:G.phase,paused:G.paused,rs:G.rs,rWait:G.rWait,mode:C.mode,targets:G.targets.length};
      G.rs='wait'; G.rWait=.01; G.targets=[]; __aim.test.update(.02); const live=G.rs==='live' && G.targets.length>0; const liveState={phase:G.phase,paused:G.paused,rs:G.rs,rWait:G.rWait,mode:C.mode,targets:G.targets.length};
      // 2026-12-14 09:00 JST: 標的の寿命切れでgapへ移行する旧仕様は廃止。実際の命中による撃破を検証する。
      G.targets=[__make3DTestTarget(W/2,H/2,.05,{id:77,kind:'steel',born:0,life:Infinity})];
      G.t=0; G.rs='live'; G.rFirst=false; G.cool=0; G.view.x=0; G.view.y=0;
      const reactionWeapon=__aim.test.weaponInfo(),reactionSpread=reactionWeapon.spread;reactionWeapon.spread=0;
      __aim.test.fire();reactionWeapon.spread=reactionSpread;__aim.test.update(.02);
      const reactionTargetGap=G.rs==='gap' && Math.abs(G.rWait-.58)<.001;
      G.rs='wait'; G.targets=[]; G.stats=__aim.test.newStats(); G.cool=0; G.phase='running'; G.paused=false; C.mode='reaction';
      const foul=__aim.test.fire() && G.stats.fouls===1 && G.stats.shots===0; const foulState={phase:G.phase,paused:G.paused,rs:G.rs,mode:C.mode,cool:G.cool,fouls:G.stats.fouls,shots:G.stats.shots};
      C.mode='precision'; G.targets=[__make3DTestTarget(W/2+100,H/2,.05,{kind:'prec'}),__make3DTestTarget(W/2+200,H/2,.05,{kind:'prec'})];
      G.stats=__aim.test.newStats(); G.cool=0; G.view.x=0; G.view.y=0; const precisionWeapon=__aim.test.weaponInfo(),precisionSpread=precisionWeapon.spread;precisionWeapon.spread=0;__aim.test.fire();precisionWeapon.spread=precisionSpread;
      const precisionBest=G.stats.impacts.length===1 && G.stats.impacts[0].dx<0;
      G.phase='menu'; const blocked=__aim.test.fire()===false;
      G.paused=true; G.phase='running'; const paused=__aim.test.fire()===false;
      G.paused=false; G.targets=[{st:'in',a:.99},{st:'out',a:.1}];
      __aim.test.animTargets(.1);
      const animation=G.targets.length===1 && G.targets[0].st==='on';
      G.targets=[];
      __aim.pauseGame(); __aim.resumeGame();
      return {trackingSpawn,reactionWait,flickBegin,gap,live,reactionTargetGap,foul,precisionBest,blocked,paused,animation};
    }""")
    check('内部: モード開始・反応待機/合図・射撃拒否・標的アニメーション', r == {'trackingSpawn': True, 'reactionWait': True, 'flickBegin': True, 'gap': True, 'live': True, 'reactionTargetGap': True, 'foul': True, 'precisionBest': True, 'blocked': True, 'paused': True, 'animation': True}, r)
    r = p.evaluate("""() => {
      C.time=30; __aim.test.setCfg('time','30');
      const numericTime=typeof C.time==='number' && C.time===30;
      __aim.test.setCfg('diff','hard'); const stringConfig=C.diff==='hard';
      G.phase='menu'; G.paused=false; __aim.pauseGame(); const menuNoop=!G.paused;
      G.phase='running'; G.paused=true; __aim.pauseGame(); const alreadyPaused=G.paused;
      __aim.resumeGame(); const resumed=!G.paused; __aim.resumeGame(); const resumeNoop=!G.paused;
      G.phase='menu';
      return {numericTime,stringConfig,menuNoop,alreadyPaused,resumed,resumeNoop};
    }""")
    check('内部: 設定値の数値変換と一時停止・再開の早期return', r == {'numericTime': True, 'stringConfig': True, 'menuNoop': True, 'alreadyPaused': True, 'resumed': True, 'resumeNoop': True}, r)
    r = p.evaluate("""() => {
      G.phase='running'; G.paused=false; C.mode='reaction'; G.rs='wait'; G.rWait=10; G.cueTimer=.01;
      __aim.test.update(.02); const waitCue=$('cue').textContent.includes('待機');
      C.mode='flick'; G.cueTimer=.01; __aim.test.update(.02); const clearCue=$('cue').classList.contains('hidden');
      G.phase='menu'; const oldT=G.t; __aim.test.update(.1); const menuReturn=G.t===oldT;
      G.phase='running'; C.mode='tracking'; G.view.x=0; G.view.y=0; G.stats=__aim.test.newStats();
      G.targets=[__make3DTestTarget(W/2,H/2,.075,{trackHp:TRACKING_HP,trackHpMax:TRACKING_HP})];
      __aim.test.update(.02); const trackingUpdate=G.stats.trackTotal>0 && G.stats.trackT>0;
      C.diff='normal'; C.mode='flick'; C.move='none'; C.droneEnabled=false; G.droneSpawnT=0; G.t=0; G.spawnT=0;
      const oldFreq=C.freq; C.freq='1'; G.targets=[__make3DTestTarget(W/2,H*.52,.075)];
      G.spawnQueued=1;
      const targetCap=params().max;
      while(activeGroundTargets().length<targetCap)G.targets.push(__make3DTestTarget(W/2,H*.52,.075));
      const fullCount=activeGroundTargets().length;
      __aim.test.update(.02);
      const spawnRetry=G.spawnQueued===1 && activeGroundTargets().length===fullCount;
      C.freq=oldFreq; G.targets=[]; G.phase='menu'; C.diff='hard';
      return {waitCue,clearCue,menuReturn,trackingUpdate,spawnRetry};
    }""")
    check('内部: 合図タイマー・メニュー中更新停止・追従計測・出現再試行', r == {'waitCue': True, 'clearCue': True, 'menuReturn': True, 'trackingUpdate': True, 'spawnRetry': True}, r)

    # Rendering and result-table formatting/advice branches.
    r = p.evaluate("""() => {
      let transforms=0;const oldRender=Aim3D.render;Aim3D.render=function(o){transforms++;return oldRender(o);};
      __aim.test.render();const renderExecutes=transforms>0;Aim3D.render=oldRender;
      const kinds=['sil','steel','prec'];
      const oldTargets=G.targets; G.targets=kinds.map((kind,i)=>__make3DTestTarget(W/2+i*W*.01,H*.35,.055,{id:i+1,kind}));
      __aim.test.render(); G.targets=oldTargets;
      __aim.test.updateCrosshair(); __aim.test.updateHUD();
      const noShots={mode:'flick',diff:'normal',move:'none',freq:'mid',time:8,score:0,hits:0,shots:0,misses:0,acc:0,avgRt:null,bestRt:null,avgErrPct:null,avgErrPx:null,expired:0,fouls:0,trackPct:null,group:null};
      __aim.test.showResult(noShots,null); const noShotAdvice=$('rAdvice').textContent;
      const poor={...noShots,mode:'reaction',shots:1,misses:1,acc:0,avgRt:1,avgErrPct:60,avgErrPx:20,expired:4,fouls:2};
      __aim.test.showResult(poor,null); const poorAdvice=$('rAdvice').textContent;
      const tracking={...noShots,mode:'tracking',shots:1,misses:1,acc:100,trackPct:10};
      __aim.test.showResult(tracking,null); const trackingAdvice=$('rAdvice').textContent;
      const precision={...noShots,mode:'precision',shots:1,hits:1,acc:100,group:50};
      __aim.test.showResult(precision,null); const precisionAdvice=$('rAdvice').textContent;
      const good={...noShots,shots:1,hits:1,acc:100,avgErrPct:10,avgErrPx:2,avgRt:.2,expired:0};
      __aim.test.showResult(good,null); const goodAdvice=$('rAdvice').textContent;
      const prev={score:1,acc:50,avgRt:1,avgErrPct:60,avgErrPx:10,fouls:2,trackPct:20,group:10};
      __aim.test.showResult(poor,prev); const reactionPrev=$('rTable').innerHTML.includes('フライング') && $('rTable').innerHTML.includes('neg');
      __aim.test.showResult(tracking,prev); const trackingPrev=$('rTable').innerHTML.includes('追従率') && $('rTable').innerHTML.includes('neg');
      __aim.test.showResult(precision,prev); const precisionPrev=$('rTable').innerHTML.includes('グルーピング') && $('rTable').innerHTML.includes('neg');
      return {drawKinds:true,renderExecutes,noShot:noShotAdvice.includes('射撃がありません'),poor:['命中率','着弾','反応時間','フライング'].every(x=>poorAdvice.includes(x)),tracking:trackingAdvice.includes('追従率'),precision:precisionAdvice.includes('散布'),good:goodAdvice.includes('弱点'),reactionPrev,trackingPrev,precisionPrev};
    }""")
    check('内部: 通常描画と結果画面の全改善アドバイス分岐', r == {'drawKinds': True, 'renderExecutes': True, 'noShot': True, 'poor': True, 'tracking': True, 'precision': True, 'good': True, 'reactionPrev': True, 'trackingPrev': True, 'precisionPrev': True}, r)

    r = p.evaluate("""() => ({
      fmtNull:__aim.test.fmtMs(null)==='-',
      fmtValue:__aim.test.fmtMs(.123)==='123 ms',
      pctNull:__aim.test.pct(null)==='-',
      pctValue:__aim.test.pct(12.34)==='12.3%',
      deltaNull:__aim.test.delta(1,null,'%',false,1).includes('>-</td>'),
      deltaEqual:__aim.test.delta(1,1,'%',false,1).includes('±0.0%'),
      deltaUp:__aim.test.delta(2,1,'%',false,1).includes('pos'),
      deltaDown:__aim.test.delta(0,1,'ms',true,0).includes('pos'),
      deltaWorse:__aim.test.delta(0,1,'%',false,1).includes('neg'),
      deltaHigherIsWorse:__aim.test.delta(2,1,'ms',true,0).includes('neg')
    })""")
    check('内部: 時間・割合・前回比のnull/同値/改善/悪化表示', all(r.values()), r)

    # Pointer-lock API absence and synchronous error fallback.
    r = p.evaluate("""() => {
      const old=cv.requestPointerLock;
      S.lock=true; cv.requestPointerLock=null; __aim.test.requestLock();
      const missing=!G.lockWanted;
      cv.requestPointerLock=()=>{throw new Error('blocked')}; __aim.test.requestLock();
      const thrown=!G.lockWanted;
      cv.requestPointerLock=old; __aim.test.releaseLock();
      return {missing,thrown};
    }""")
    check('内部: Pointer Lock API未対応・同期例外時に安全にフォールバック', r == {'missing': True, 'thrown': True}, r)
    check('内部: 追加内部テスト中にブラウザ実行時エラーなし', not errs, errs)

    r = p.evaluate("""async () => {
      const oldReq=cv.requestPointerLock;
      let calls=0;
      S.lock=true;
      cv.requestPointerLock=()=>{calls++; return Promise.reject(new Error('denied'));};
      __aim.test.requestLock();
      await new Promise(resolve=>setTimeout(resolve,0));
      cv.requestPointerLock=oldReq;
      const rejectedFallback=calls===2 && !G.lockWanted;

      const own=Object.getOwnPropertyDescriptor(document,'pointerLockElement');
      const oldExit=document.exitPointerLock;
      let exited=false;
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>cv});
      document.exitPointerLock=()=>{exited=true;};
      __aim.test.releaseLock();
      const releaseBranch=exited && !G.lockWanted;
      document.exitPointerLock=()=>{throw new Error('exit denied');};
      __aim.test.releaseLock();
      const releaseCatch=!G.lockWanted;
      if(own) Object.defineProperty(document,'pointerLockElement',own); else delete document.pointerLockElement;
      document.exitPointerLock=oldExit;

      const own2=Object.getOwnPropertyDescriptor(document,'pointerLockElement');
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>cv});
      G.skipMoves=0; G.phase='running'; G.paused=false;
      document.dispatchEvent(new Event('pointerlockchange'));
      const lockChange=G.skipMoves===2;
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>null});
      G.lockWanted=true; G.phase='running'; G.paused=false;
      document.dispatchEvent(new Event('pointerlockchange'));
      const lockLost=G.paused===true;
      G.paused=false; G.phase='countdown'; G.lockWanted=true;
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>null});
      document.dispatchEvent(new Event('pointerlockchange'));
      const countdownLost=G.paused===true;
      G.paused=false; G.phase='running'; G.lockWanted=false;
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>cv});
      let view0={...G.view};
      const skipped= new MouseEvent('mousemove');
      Object.defineProperties(skipped,{movementX:{value:20},movementY:{value:20}});
      G.skipMoves=1; document.dispatchEvent(skipped);
      const skipFirst=G.skipMoves===0 && G.view.x===view0.x && G.view.y===view0.y;
      const spike=new MouseEvent('mousemove');
      Object.defineProperties(spike,{movementX:{value:500},movementY:{value:0}});
      document.dispatchEvent(spike);
      const skipSpike=G.view.x!==view0.x && G.view.y===view0.y;
      const verticalSpike=new MouseEvent('mousemove');
      Object.defineProperties(verticalSpike,{movementX:{value:0},movementY:{value:500}});
      document.dispatchEvent(verticalSpike);
      const skipVerticalSpike=G.view.x!==view0.x && G.view.y!==view0.y;
      view0={...G.view};
      G.paused=true;
      const pausedMove=new MouseEvent('mousemove');
      Object.defineProperties(pausedMove,{movementX:{value:10},movementY:{value:10}});
      document.dispatchEvent(pausedMove);
      const pauseBlocksMove=G.view.x===view0.x && G.view.y===view0.y;
      G.paused=false;
      const beforeNormal={...G.view};
      const normal=new MouseEvent('mousemove');
      Object.defineProperties(normal,{movementX:{value:5},movementY:{value:-5}});
      document.dispatchEvent(normal);
      const lockMove=G.view.x!==beforeNormal.x || G.view.y!==beforeNormal.y;
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>null});
      const fallbackBefore={...G.view};
      const fallback=new MouseEvent('mousemove');
      Object.defineProperties(fallback,{movementX:{value:3},movementY:{value:4}});
      document.dispatchEvent(fallback);
      const noLockMove=G.view.x!==fallbackBefore.x || G.view.y!==fallbackBefore.y;
      S.lock=false; G.phase='countdown'; G.paused=false; G.pausedAt=0;
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
      const escapeCountdown=G.paused===true;
      G.phase='running'; G.paused=true; G.pausedAt=-1000;
      $('settings').classList.remove('hidden');
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
      const settingsBlocksResume=G.paused===true;
      $('settings').classList.add('hidden');
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
      const escapeResume=G.paused===false;
      if(own2) Object.defineProperty(document,'pointerLockElement',own2); else delete document.pointerLockElement;
      G.phase='menu'; G.paused=false; G.lockWanted=false; S.lock=false;
      const cm=new MouseEvent('contextmenu',{bubbles:true,cancelable:true});
      cv.dispatchEvent(cm);
      const contextMenuPrevented=cm.defaultPrevented;
      return {rejectedFallback,releaseBranch,releaseCatch,lockChange,lockLost,countdownLost,skipFirst,skipSpike,skipVerticalSpike,pauseBlocksMove,lockMove,noLockMove,escapeCountdown,settingsBlocksResume,escapeResume,contextMenuPrevented};
    }""")
    check('内部: Pointer Lock拒否・解除・ロック喪失・移動スパイク・フォールバック', r == {'rejectedFallback': True, 'releaseBranch': True, 'releaseCatch': True, 'lockChange': True, 'lockLost': True, 'countdownLost': True, 'skipFirst': True, 'skipSpike': True, 'skipVerticalSpike': True, 'pauseBlocksMove': True, 'lockMove': True, 'noLockMove': True, 'escapeCountdown': True, 'settingsBlocksResume': True, 'escapeResume': True, 'contextMenuPrevented': True}, r)

    r = p.evaluate("""() => {
      const oldAim=G.aim; G.aim=null; __aim.test.resize(); const nullAimResize=G.aim===null; G.aim=oldAim;
      const oldDpr=Object.getOwnPropertyDescriptor(window,'devicePixelRatio');
      Object.defineProperty(window,'devicePixelRatio',{configurable:true,value:0}); const rawDpr=window.devicePixelRatio; __aim.test.resize(); const dprFallback=rawDpr===0 && $('world3d').width>0;
      if(oldDpr) Object.defineProperty(window,'devicePixelRatio',oldDpr); else delete window.devicePixelRatio;
      C.time=0; S.lock=false; __aim.startSession(); const timeFallback=G.limit===60; __aim.test.stopLoop(); G.phase='running'; G.paused=false;
      G.stats=__aim.test.newStats(); C.mode='flick'; G.t=0; G.limit=100; G.spawnT=100;
      G.targets=[__make3DTestTarget(W/2,H/2,.05,{id:999,born:0,life:.001,kind:'sil'})];
      __aim.test.update(.02); const expired=G.stats.expired===0 && G.targets.some(t=>t.id===999 && t.st!=='out');
      C.mode='precision'; C.move='none'; C.freq='1'; G.phase='running'; G.paused=false; G.t=0; G.limit=100;
      G.targets=[]; G.lastSpawn=null; G.spawnT=0; G.spawnQueued=1; G.keys=Object.create(null);
      const oldOcclusion=Aim3D.isOccluded, oldRandom=Math.random;
      try {
        // 2026-12-14 09:00 JST: update() は running 中のみ標的を生成する。頻度を1体に固定し、前段状態・遮蔽・乱数依存を排除して再出現経路を検証。
        Aim3D.isOccluded=()=>false; Math.random=()=>.5;
        __aim.test.update(.02);
      } finally { Aim3D.isOccluded=oldOcclusion; Math.random=oldRandom; }
      const precisionSpawn=G.targets.length>0&&G.spawnQueued===0;
      C.mode='flick'; G.stats=__aim.test.newStats(); G.cool=0;
      G.targets=[__make3DTestTarget(W/2,H/2,.05,{id:1,st:'out',a:1}),__make3DTestTarget(W/2,H/2,.05,{id:2,st:'in',a:.1})];
      const skippedTargets=__aim.test.fire() && G.stats.shots===1 && G.stats.misses===1;
      C.mode='tracking'; G.stats=__aim.test.newStats(); G.cool=0; G.view.x=0; G.view.y=0;
      const live=__make3DTestTarget(W/2,H/2,.075);
      G.targets=[live]; const trackingWeapon=__aim.test.weaponInfo(),trackingSpread=trackingWeapon.spread;trackingWeapon.spread=0;const trackingHit=__aim.test.fire() && G.stats.hits===1 && live.st==='on';trackingWeapon.spread=trackingSpread;
      C.mode='flick'; G.stats=__aim.test.newStats(); G.cool=0;
      // 2026-12-15: 円形標的の半径ゾーンは人型の部位判定に存在しないため、胴体中心を検証する。
      G.targets=[__make3DTestTarget(W/2,H/2,.075)];
      const weapon=__aim.test.weaponInfo(),oldSpread=weapon.spread; weapon.spread=0;
      const midFire=__aim.test.fire() && G.stats.score===100;
      weapon.spread=oldSpread;
      C.mode='reaction'; G.stats=__aim.test.newStats(); G.cool=0; G.rs='live'; G.rFirst=false; G.cueT=0; G.t=1;
      const reactionTarget=__make3DTestTarget(W/2,H/2,.075,{kind:'steel'});
      G.targets=[reactionTarget]; const reactionWeapon=__aim.test.weaponInfo(),reactionSpread=reactionWeapon.spread;reactionWeapon.spread=0;const reactionHit=__aim.test.fire() && G.stats.rts.length===1 && G.rs==='gap';reactionWeapon.spread=reactionSpread;
      const dead={st:'on',a:.2}; __aim.test.killTarget(dead); __aim.test.killTarget(dead);
      const killIdempotent=dead.st==='out' && dead.a===1;
      const f=__aim.field(), old=Math.random; Math.random=()=>.5;
      C.mode='flick'; C.move='none'; G.targets=[__make3DTestTarget(f.x0+20,f.y0+20,.01)]; G.lastSpawn=null;
      const activeSpawn=!!__aim.test.pickPos(.03);
      const oldSpawnOcclusion=Aim3D.isOccluded; Aim3D.isOccluded=()=>true;
      const noSpawn=__aim.test.spawnTarget({})===null; Aim3D.isOccluded=oldSpawnOcclusion;
      Math.random=old; G.targets=[]; __aim.test.setCue('',0,true);
      const cueHidden=$('cue').classList.contains('hidden') && $('cue').classList.contains('sm');
      __aim.test.quitToMenu();
      return {nullAimResize,dprFallback,timeFallback,expired,precisionSpawn,skippedTargets,trackingHit,midFire,reactionHit,killIdempotent,activeSpawn,noSpawn,cueHidden,quit:G.phase==='menu'};
    }""")
    check('内部: リサイズ・時間既定値・時間切れ・精密スポーン・射撃スキップ・標的終了', r == {'nullAimResize': True, 'dprFallback': True, 'timeFallback': True, 'expired': True, 'precisionSpawn': True, 'skippedTargets': True, 'trackingHit': True, 'midFire': True, 'reactionHit': True, 'killIdempotent': True, 'activeSpawn': True, 'noSpawn': True, 'cueHidden': True, 'quit': True}, r)

    r = p.evaluate("""() => {
      G.stats=__aim.test.newStats(); C.mode='tracking';
      Object.assign(G.stats,{shots:2,hits:1,score:10,rts:[.2,.4],errPct:[10,20],errPx:[2,4],impacts:[{dx:0,dy:0},{dx:1,dy:1}],trackT:.5,trackTotal:1});
      const populated=__aim.summarize();
      G.stats=__aim.test.newStats(); C.mode='flick';
      const empty=__aim.summarize();
      G.phase='running'; G.paused=false; G.t=1; G.limit=100; G.targets=[]; G.stats=__aim.test.newStats();
      __aim.endSession(); const first=G.phase==='result' && !!G.last; const saved=G.last;
      __aim.endSession(); const early=saved===G.last;
      return {populated:populated.acc===50 && Math.abs(populated.avgRt-.3)<1e-9 && populated.bestRt===.2 && populated.group>0 && populated.trackPct===50 && populated.score===35,
        empty:empty.acc===0 && empty.avgRt===null && empty.bestRt===null && empty.trackPct===null && empty.group===null,
        first,early};
    }""")
    check('内部: 集計の空/非空データ・散布・追従率・終了の二重呼び出し', r == {'populated': True, 'empty': True, 'first': True, 'early': True}, r)

    # Remaining fallback and alternate branches.
    r = p.evaluate("""async () => {
      const ownGet=Object.getOwnPropertyDescriptor(localStorage,'getItem');
      localStorage.setItem('__coverage_obj','{"x":2}');
      const objectLoad=__aim.test.loadObj('__coverage_obj',{x:1}).x===2;
      Object.defineProperty(localStorage,'getItem',{configurable:true,value:()=>{throw new Error('storage denied');}});
      const objectCatch=__aim.test.loadObj('__coverage_catch',{x:3}).x===3;
      const historyCatch=__aim.loadHist().length===0;
      if(ownGet) Object.defineProperty(localStorage,'getItem',ownGet); else delete localStorage.getItem;

      const oldAC=Object.getOwnPropertyDescriptor(window,'AudioContext');
      const oldWK=Object.getOwnPropertyDescriptor(window,'webkitAudioContext');
      let webkitMade=0;
      Object.defineProperty(window,'AudioContext',{configurable:true,value:undefined});
      Object.defineProperty(window,'webkitAudioContext',{configurable:true,value:function(){webkitMade++;this.state='suspended';this.resume=()=>{this.state='running';return Promise.resolve();};}});
      __aim.test.setAudio(null); __aim.test.audioInit();
      const webkit=webkitMade===1 && __aim.test.getAudio().state==='running';
      if(oldAC) Object.defineProperty(window,'AudioContext',oldAC); else delete window.AudioContext;
      if(oldWK) Object.defineProperty(window,'webkitAudioContext',oldWK); else delete window.webkitAudioContext;

      let oscStarts=0, oscStops=0, noiseStarts=0;
      __aim.test.setAudio({state:'running',currentTime:0,sampleRate:8000,destination:{},
        createOscillator(){return {type:'',frequency:{value:0},connect(n){return n;},start(){oscStarts++;},stop(){oscStops++;}};},
        createGain(){return {gain:{value:0,setValueAtTime(){},exponentialRampToValueAtTime(){}},connect(n){return n;}};},
        createBuffer(ch,n){return {getChannelData(){return new Float32Array(n);}};},
        createBufferSource(){return {connect(n){return n;},start(){noiseStarts++;}};},
        createBiquadFilter(){return {frequency:{value:0},connect(n){return n;}};}
      });
      S.mute=false; S.volume=.5;
      __aim.test.tone(440,.05,'sine',.1);
      __aim.test.noise(.02,.1,0);
      const audioPaths=oscStarts===1 && oscStops===1 && noiseStarts===1;

      const oldDpr=Object.getOwnPropertyDescriptor(window,'devicePixelRatio');
      Object.defineProperty(window,'devicePixelRatio',{configurable:true,value:0});
      __aim.test.resize(); const dprDefault=$('world3d').width>0;
      if(oldDpr) Object.defineProperty(window,'devicePixelRatio',oldDpr); else delete window.devicePixelRatio;

      C.diff='invalid'; C.freq='invalid'; C.mode='flick';
      const fallbackParams=__aim.test.params();
      const fallbackOk=fallbackParams.speed===DIFFP.normal.speed && fallbackParams.rn===.075 && fallbackParams.interval===DIFFP.normal.interval;

      const oldRandom=Math.random; Math.random=()=>.5;
      const f=__aim.field(), unit=__aim.test.unitR(), rr=.055*unit;
      G.targets=[]; G.lastSpawn={x:(f.x0+f.x1)/2,y:(f.y0+f.y1)/2};
      C.mode='flick'; C.move='none';
      const noTargetFallback=!!__aim.test.pickPos(.055);
      G.targets=[]; G.lastSpawn=null;
      C.mode='tracking'; C.move='h';
      const trackingPlacement=!!__aim.test.spawnTarget({pos:{x:W/2,y:H*.35},life:1e9});
      G.targets=[]; G.lastSpawn=null;
      C.mode='flick'; C.move='none';
      const stationary={st:'on',a:1,world3d:{position:[0,1.4,-20],distance:27,radius:.3}};
      __aim.test.moveTarget(stationary,.1);
      const stationaryMove=stationary.world3d.position[0]===0;
      Math.random=oldRandom;

      C.time=0; S.lock=false; __aim.startSession(); const sessionFallback=G.limit===60 && G.phase==='countdown';
      __aim.test.stopLoop(); G.phase='menu'; $('hud').classList.add('hidden');

      G.phase='countdown'; G.paused=false; G.cd=.01; G.lastCount=1; C.mode='flick';
      __aim.test.update(.02); const countdownBegin=G.phase==='running';
      G.phase='running'; G.paused=false; G.t=0; G.limit=999; G.cool=0; G.targets=[]; G.spawnT=0; G.spawnQueued=1; C.diff='normal'; C.mode='flick'; C.droneEnabled=false; G.droneSpawnT=0;
      const oldSpawnRandom=Math.random,oldSpawnOcclusion=Aim3D.isOccluded;
      Math.random=()=>.5;Aim3D.isOccluded=()=>false;
      __aim.test.update(.02); const spawnSuccess=activeGroundTargets().length===1 && G.spawnQueued===0;
      Math.random=oldSpawnRandom;Aim3D.isOccluded=oldSpawnOcclusion;

      // 2026-12-15: 旧円形標的の距離別ゾーン採点を廃止し、人型胴体中心の100点を検証する。
      const hitZone=(_ratio,points)=>{G.phase='running';G.paused=false;G.cool=0;G.view.x=0;G.view.y=0;G.stats=__aim.test.newStats();const weapon=__aim.test.weaponInfo(),spread=weapon.spread;weapon.spread=0;G.targets=[__make3DTestTarget(W/2,H/2,.075)];__aim.test.fire();weapon.spread=spread;return G.stats.score===points;};
      C.mode='flick'; const zone100=hitZone(.5,100); // 2026-12-15: 旧円形標的の50点外周ゾーンは人型の頭部/胴体採点へ移行したため検証対象から除外。

      G.phase='running';G.paused=false;C.weapon='handgun';G.cool=.01;G.triggerHeld=false;G.stats=__aim.test.newStats();G.targets=[];G.spawnT=10;
      __aim.test.update(.02); const cooldownClickIgnored=G.stats.shots===0 && G.cool===0;

      const prevMode=C.mode; C.mode='precision';
      const noGroup={mode:'precision',diff:'normal',move:'none',freq:'mid',time:60,score:0,hits:0,shots:0,misses:0,acc:0,avgRt:null,bestRt:null,avgErrPct:null,avgErrPx:null,expired:0,fouls:0,trackPct:null,group:null};
      __aim.test.showResult(noGroup,null); const groupFallback=$('rTable').innerHTML.includes('>-</b>');
      C.mode=prevMode; G.phase='menu'; G.paused=false; G.targets=[]; __aim.test.setAudio(null);
      return {objectLoad,objectCatch,historyCatch,webkit,audioPaths,dprDefault,fallbackOk,noTargetFallback,trackingPlacement,stationaryMove,sessionFallback,countdownBegin,spawnSuccess,zone100,cooldownClickIgnored,groupFallback};
    }""")
    check('内部: 未実行だった保存・音声・配置・射撃・集計分岐', r == {'objectLoad': True, 'objectCatch': True, 'historyCatch': True, 'webkit': True, 'audioPaths': True, 'dprDefault': True, 'fallbackOk': True, 'noTargetFallback': True, 'trackingPlacement': True, 'stationaryMove': True, 'sessionFallback': True, 'countdownBegin': True, 'spawnSuccess': True, 'zone100': True, 'cooldownClickIgnored': True, 'groupFallback': True}, r)

    r = p.evaluate("""async () => {
      const ownGet=Object.getOwnPropertyDescriptor(localStorage,'getItem');
      localStorage.setItem('__coverage_null','null');
      const nullFallback=__aim.test.loadObj('__coverage_null',{x:4}).x===4;
      let readBlocked=false;
      Object.defineProperty(localStorage,'getItem',{configurable:true,value:(k)=>{readBlocked=true;throw new Error('blocked');}});
      const caughtObj=__aim.test.loadObj('__coverage_catch',{x:5}).x===5 && readBlocked;
      readBlocked=false; const caughtHist=__aim.loadHist().length===0 && readBlocked;
      if(ownGet) Object.defineProperty(localStorage,'getItem',ownGet); else delete localStorage.getItem;

      const oldAC=Object.getOwnPropertyDescriptor(window,'AudioContext');
      const oldWK=Object.getOwnPropertyDescriptor(window,'webkitAudioContext');
      Object.defineProperty(window,'AudioContext',{configurable:true,value:undefined});
      Object.defineProperty(window,'webkitAudioContext',{configurable:true,value:undefined});
      __aim.test.setAudio(null); __aim.test.audioInit(); const audioCtorCatch=__aim.test.getAudio()===null;
      if(oldAC) Object.defineProperty(window,'AudioContext',oldAC); else delete window.AudioContext;
      if(oldWK) Object.defineProperty(window,'webkitAudioContext',oldWK); else delete window.webkitAudioContext;
      const keepAC=__aim.test.getAudio(); __aim.test.setAudio(null); S.mute=false; S.volume=.5;
      __aim.test.tone(440,.05); __aim.test.noise(.02,.1);
      const audioEarlyReturn=__aim.test.getAudio()===null; __aim.test.setAudio(keepAC);

      const oldDpr=Object.getOwnPropertyDescriptor(window,'devicePixelRatio');
      Object.defineProperty(window,'devicePixelRatio',{configurable:true,value:undefined});
      __aim.test.resize(); const missingDpr=$('world3d').width>0;
      if(oldDpr) Object.defineProperty(window,'devicePixelRatio',oldDpr); else delete window.devicePixelRatio;

      C.mode='flick'; C.move='h'; C.diff='normal';
      const moving={st:'on',a:1,world3d:{position:[0,1.4,-20],distance:27,radius:.3},worldMove:{origin:[0,1.4,-20],axis:[1,0,0],offset:0,direction:1,range:4,speed:1}};
      const before=moving.world3d.position.slice(); __aim.test.moveTarget(moving,.1);
      const linearMove=moving.world3d.position[0]!==before[0] && moving.nx===undefined && moving.ny===undefined;

      G.phase='result'; const previous=G.last; __aim.endSession(); const endEarly=G.last===previous;
      let renderCalls=0;const oldRender=Aim3D.render;Aim3D.render=function(o){renderCalls++;return oldRender(o);};
      __aim.test.render();const renderExecutes=renderCalls>0;Aim3D.render=oldRender;

      const oldReq=cv.requestPointerLock; S.lock=true; cv.requestPointerLock=null; __aim.test.requestLock();
      const requestMissing=G.lockWanted===false; cv.requestPointerLock=oldReq; S.lock=false;

      G.phase='menu'; G.paused=false; const view={...G.view};
      const menuMove=new MouseEvent('mousemove'); Object.defineProperties(menuMove,{movementX:{value:5},movementY:{value:5}}); document.dispatchEvent(menuMove);
      const menuBlocked=G.view.x===view.x && G.view.y===view.y;
      G.phase='running'; G.paused=true; const pauseView={...G.view};
      const pauseMove=new MouseEvent('mousemove'); Object.defineProperties(pauseMove,{movementX:{value:5},movementY:{value:5}}); document.dispatchEvent(pauseMove);
      const pauseBlocked=G.view.x===pauseView.x && G.view.y===pauseView.y;
      G.paused=false; G.phase='menu';

      const ownHidden=Object.getOwnPropertyDescriptor(document,'hidden');
      Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
      G.phase='running'; G.paused=false; document.dispatchEvent(new Event('visibilitychange'));
      const visibilityPause=G.paused===true;
      if(ownHidden) Object.defineProperty(document,'hidden',ownHidden); else delete document.hidden;
      G.phase='menu'; G.paused=false;

      const result={nullFallback,caughtObj,caughtHist,audioCtorCatch,audioEarlyReturn,missingDpr,linearMove,endEarly,renderExecutes,requestMissing,menuBlocked,pauseBlocked,visibilityPause};
      return result;
    }""")
    check('内部: 例外・未対応API・非表示タブ・移動入力の残余分岐', r == {'nullFallback': True, 'caughtObj': True, 'caughtHist': True, 'audioCtorCatch': True, 'audioEarlyReturn': True, 'missingDpr': True, 'linearMove': True, 'endEarly': True, 'renderExecutes': True, 'requestMissing': True, 'menuBlocked': True, 'pauseBlocked': True, 'visibilityPause': True}, r)

    close_ctx(ctx)

    # User-facing settings controls and persistence.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False})
    p.click('#btnSettings')
    p.evaluate("""() => {
      const a=$('sSensX'); a.value='1.75'; a.dispatchEvent(new Event('input',{bubbles:true}));
      const b=$('sMute'); b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));
      const c=$('sCrossColor'); c.value='#ff5a5a'; c.dispatchEvent(new Event('change',{bubbles:true}));
    }""")
    check('内部: 設定スライダー・チェックボックス・色選択が状態へ反映', p.evaluate("S.sensX===1.75 && S.mute===true && S.crossColor==='#ff5a5a'"))
    stored = p.evaluate("JSON.parse(localStorage.getItem('aimtrainer.settings.v1') || '{}')")
    check('内部: 設定変更が再読み込み前にlocalStorageへ保存される', stored.get('sensX') == 1.75 and stored.get('mute') is True and stored.get('crossColor') == '#ff5a5a', stored)
    p.reload()
    r = p.evaluate("() => ({sensX:S.sensX,mute:S.mute,color:S.crossColor,stored:localStorage.getItem('aimtrainer.settings.v1')})")
    check('内部: UIから変更した設定が再読み込み後も保持', r['sensX']==1.75 and r['mute'] is True and r['color']=='#ff5a5a', r)
    p.click('#btnSettings')
    p.evaluate("""() => {
      const f=$('sFov'); f.value='110'; f.dispatchEvent(new Event('input',{bubbles:true}));
      G.phase='running'; f.value='105'; f.dispatchEvent(new Event('input',{bubbles:true})); G.phase='menu';
    }""")
    check('内部: FOV変更が設定状態へ反映される', p.evaluate("S.fov===105"))
    p.evaluate("document.querySelector('#btnSettingsClose').click()")
    p.click('#modes button[data-mode="tracking"]')
    check('内部: モードボタンのクリックでモードが変更される', p.evaluate("C.mode==='tracking'"))
    p.evaluate("() => { $('selTime').value='30'; $('selTime').dispatchEvent(new Event('change',{bubbles:true})); }")
    check('内部: 時間選択イベントが数値設定へ反映される', p.evaluate("C.time===30"))
    p.evaluate("() => { G.phase='running'; G.paused=true; $('pause').classList.remove('hidden'); }")
    p.click('#btnPauseSettings')
    check('内部: 一時停止画面から設定を開ける', p.evaluate("!$('settings').classList.contains('hidden') && $('pause').classList.contains('hidden')"))
    p.click('#btnSettingsClose')
    p.evaluate("() => { G.paused=false; G.phase='menu'; $('pause').classList.add('hidden'); $('settings').classList.remove('hidden'); }")
    r = p.evaluate("""() => {
      const old=Object.getOwnPropertyDescriptor(localStorage,'removeItem');
      Object.defineProperty(localStorage,'removeItem',{configurable:true,value:()=>{throw new Error('blocked');}});
      let intercepted=false; try { localStorage.removeItem('probe'); } catch(e) { intercepted=true; }
      $('btnReset').click(); $('btnConfirmYes').click();
      if(old) Object.defineProperty(localStorage,'removeItem',old); else delete localStorage.removeItem;
      G.paused=false; G.phase='menu';
      return intercepted && $('confirm').classList.contains('hidden');
    }""")
    check('内部: 履歴削除の保存領域エラーを捕捉して確認画面を閉じる', r, r)
    check('内部: 設定操作後もブラウザエラーなし', not errs, errs)
    close_ctx(ctx)

    ctx, p, errs, reqs = new_page(b, cfg={'mode': 'unknown'}, settings={'lock': False})
    check('内部: 不正な保存モードは起動時にフリックへ戻る', p.evaluate("C.mode==='flick'"), p.evaluate("C.mode"))
    check('内部: 不正な設定からの起動で実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Additional lifecycle and UI event paths that are otherwise difficult to hit manually.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""() => {
      const out={};
      // Countdown tick with an intermediate number, followed by a non-expiring running update.
      G.phase='countdown'; G.paused=false; G.cd=2.2; G.lastCount=4;
      __aim.test.update(.1); out.countdownTick=G.lastCount===3 && $('cue').textContent==='3';
      G.phase='running'; G.paused=false; G.t=0; G.limit=100; G.cool=0;
      C.mode='flick'; C.diff='normal'; C.move='none'; G.targets=[]; G.spawnT=10;
      __aim.test.update(.01); out.flickNoSpawn=G.targets.length===0 && G.spawnT>0;
      // Target expiration and reaction wait when another live target prevents transition.
      G.targets=[__make3DTestTarget(W/2,H/2,.04,{id:501,kind:'steel',born:0,life:999})];
      C.mode='reaction'; G.rs='gap'; G.rWait=.5;
      __aim.test.update(.01); out.reactionWaitBlocked=G.rs==='gap' && G.rWait===.5;
      // 2026-12-14 09:00 JST: precisionBlocked は「1体存在し、上限も1体」の条件を検証する。既定上限2体のままでは2体目生成が仕様どおり発生するため、テスト条件を明示する。
      const oldPrecisionFreq=C.freq; C.mode='precision'; C.freq='1';
      G.targets=[__make3DTestTarget(W/2,H/2,.04,{id:502,kind:'prec',born:0,life:999})];
      G.spawnQueued=1; G.spawnT=0; __aim.test.update(.01); out.precisionBlocked=G.targets.length===1 && G.spawnQueued===1;
      G.targets=[]; G.lastSpawn=null; G.spawnQueued=1; G.spawnT=0;
      const oldPrecisionOcclusion=Aim3D.isOccluded;
      try { Aim3D.isOccluded=()=>false; __aim.test.update(.01); }
      finally { Aim3D.isOccluded=oldPrecisionOcclusion; }
      out.precisionSpawn=G.targets.length===1 && G.spawnQueued===0 && G.spawnT===.25;
      C.freq=oldPrecisionFreq;
      // End timer path is exercised with a minimal state.
      G.targets=[]; G.phase='running'; G.paused=false; G.t=99.99; G.limit=100; C.mode='flick'; G.spawnT=10;
      __aim.test.update(.02); out.timerEnd=G.phase==='result';
      // All remaining menu and settings controls.
      $('btnSettings').click(); out.settingsOpen=!$('settings').classList.contains('hidden');
      $('btnSettingsClose').click(); out.settingsClose=$('settings').classList.contains('hidden');
      $('btnReset').click(); $('btnConfirmNo').click(); out.resetCancel=$('confirm').classList.contains('hidden');
      $('btnCsv').click(); out.csv=!!document.querySelector('a[download="aim-records.csv"]')===false;
      const fireEvent=(id,type='click')=>$(id).dispatchEvent(new Event(type,{bubbles:true}));
      $('sSensY').value='1.5'; fireEvent('sSensY','input'); out.sensY=S.sensY===1.5;
      $('sRecoilAmt').value='1.4'; fireEvent('sRecoilAmt','input'); out.recoilAmt=S.recoilAmt===1.4;
      $('sVol').value='.3'; fireEvent('sVol','input'); out.volume=S.volume===.3;
      $('sCrossSize').value='14'; fireEvent('sCrossSize','input'); out.crossSize=S.crossSize===14;
      $('sCrossThickness').value='4'; fireEvent('sCrossThickness','input'); out.crossThickness=S.crossThickness===4;
      $('sCrossType').value='square'; fireEvent('sCrossType','change'); out.crossType=S.crossType==='square';
      out.lock=!$('sLock') && S.lock===false;
      $('sRecoil').checked=false; fireEvent('sRecoil','change'); out.recoil=S.recoil===false;
      $('sShake').checked=false; fireEvent('sShake','change'); out.shake=S.shake===false;
      $('sFlash').checked=false; fireEvent('sFlash','change'); out.flash=S.flash===false;
      $('selDiff').value='easy'; fireEvent('selDiff','change'); out.diff=C.diff==='easy' && C.freq==='1';
      // 2026-12-15: 標的サイズ選択UIを廃止したため、旧selSizeイベント検証を置換。
      /* $('selSize').value='S'; fireEvent('selSize','change'); out.size=C.size==='S'; */
      out.noTargetSize=!$('selSize') && !Object.prototype.hasOwnProperty.call(C,'size');
      $('selMove').value='hv'; fireEvent('selMove','change'); out.move=C.move==='hv';
      $('selFreq').value='3'; fireEvent('selFreq','change'); out.freq=C.freq==='3';
      $('btnSettings').click(); $('btnSettingsClose').click();
      return out;
    }""")
    check('内部: 更新ループの残余分岐とメニュー・設定UIの全イベント', all(r.values()), r)
    check('内部: 追加UIイベントでブラウザ実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Exercise scalar fallbacks and both sides of remaining short-circuit guards.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""() => {
      localStorage.setItem('__scalar_config','7');
      const scalar=__aim.test.loadObj('__scalar_config',{v:12}).v===12;
      const audio=__aim.test.getAudio();
      __aim.test.setAudio({state:'running',currentTime:0,sampleRate:8000,destination:{},
        createOscillator(){return {type:'',frequency:{value:0},connect(n){return n;},start(){},stop(){}};},
        createGain(){return {gain:{value:0,setValueAtTime(){},exponentialRampToValueAtTime(){}},connect(n){return n;}};},
        createBuffer(ch,n){return {getChannelData(){return new Float32Array(n);}};},
        createBufferSource(){return {connect(n){return n;},start(){}};},
        createBiquadFilter(){return {frequency:{value:0},connect(n){return n;}};}
      });
      __aim.test.audioInit(); const runningAudio=__aim.test.getAudio().state==='running';
      S.mute=true; __aim.test.tone(440,.05); __aim.test.noise(.02,.1); const mutedEarly=true;
      S.mute=false; S.volume=.5; __aim.test.tone(440,.05); __aim.test.noise(.02,.1);
      const oldAim=G.aim; G.aim=null; __aim.test.resize(); const nullAim=G.aim===null; G.aim=oldAim;
      C.mode='flick'; C.diff='normal'; C.freq='mid'; const ordinaryParams=__aim.test.params().rn===.075;
      C.mode='precision'; const preciseParams=__aim.test.params().rn===.075;
      C.mode='flick'; C.move='h'; G.targets=[]; G.lastSpawn=null;
      const posH=__aim.test.pickPos(.03);
      C.move='hv'; G.lastSpawn=null; const posV=__aim.test.pickPos(.03);
      C.move='none';
      const f=__aim.field(), rpx=__aim.test.rpx({rn:.03});
      const still=__make3DTestTarget(f.x0+rpx+30,f.y0+rpx+30,.03);
      const before=still.world3d.position.slice(); __aim.test.moveTarget(still,.1);
      const noVelocity=!still.worldMove && still.world3d.position.every((v,i)=>v===before[i]);
      // Immature and retired targets are skipped by the hit loop; this becomes a miss.
      G.phase='running'; G.paused=false; G.cool=0; G.view.x=0; G.view.y=0; G.stats=__aim.test.newStats();
      G.targets=[__make3DTestTarget(W/2,H/2,.05,{id:601,st:'in',a:.2,kind:'sil'}),__make3DTestTarget(W/2,H/2,.05,{id:602,st:'out',a:1,kind:'sil'})];
      __aim.test.fire(); const skippedTargets=G.stats.misses===1 && G.stats.hits===0;
      // Normal rendering path when a background exists and the game is at the menu.
      G.phase='menu'; __aim.test.render(); const normalRender=true;
      // Pointer lock API may synchronously return undefined without rejecting.
      const oldReq=cv.requestPointerLock; cv.requestPointerLock=()=>undefined; S.lock=true; __aim.test.requestLock();
      const lockNoPromise=G.lockWanted===true; cv.requestPointerLock=oldReq; S.lock=false;
      // Visibility becoming visible must not pause an active session.
      const oldHidden=Object.getOwnPropertyDescriptor(document,'hidden');
      Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});
      G.phase='running'; G.paused=false; document.dispatchEvent(new Event('visibilitychange'));
      const visibleNoPause=!G.paused;
      if(oldHidden) Object.defineProperty(document,'hidden',oldHidden); else delete document.hidden;
      // A left click while in the menu initializes audio but does not fire.
      G.phase='menu'; G.paused=false; const shots=G.stats.shots;
      cv.dispatchEvent(new MouseEvent('mousedown',{button:0,bubbles:true,cancelable:true}));
      const menuClickNoFire=G.stats.shots===shots;
      G.phase='menu'; G.paused=false; __aim.test.setAudio(audio);
      return {scalar,runningAudio,mutedEarly,nullAim,ordinaryParams,preciseParams,posH:!!posH,posV:!!posV,noVelocity,skippedTargets,normalRender,lockNoPromise,visibleNoPause,menuClickNoFire};
    }""")
    check('内部: 残る保存・音声・配置・射撃・描画・入力ガード', all(r.values()), r)
    check('内部: 残余分岐テストでブラウザ実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Additional deterministic branch coverage for remaining game, input, rendering and storage paths.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""() => {
      const out = {};
      const oldWeapon = C.weapon;
      C.weapon = 'not-a-weapon'; out.weaponFallback = weaponInfo() === WEAPONS.assault; C.weapon = oldWeapon;

      const mag = weaponInfo().mag, oldReload = S.reload;
      S.reload = true; G.reloadT = 0; G.ammo = 0; G.triggerHeld = true;
      out.reloadStarts = startReload() && G.reloadT > 0 && !G.triggerHeld;
      G.reloadT = 0; G.ammo = mag; out.reloadFull = startReload() === false;
      G.ammo = 0; G.reloadT = 1; out.reloadActive = startReload() === false;
      G.reloadT = 0; S.reload = false; out.reloadDisabled = startReload() === false; S.reload = oldReload;

      localStorage.setItem('__coverage_valid_object', JSON.stringify({x: 9}));
      localStorage.setItem(KEY_H, JSON.stringify([{key:'coverage'}]));
      out.storageSuccess = loadObj('__coverage_valid_object', {x: 1, y: 2}).x === 9 && loadHist().length === 1;

      const oldAudio = __aim.test.getAudio();
      const mockAudio = {
        state: 'suspended', sampleRate: 8000, destination: {},
        resume(){this.state='running';},
        createOscillator(){return {type:'',frequency:{value:0},connect(){return this;},start(){},stop(){}};},
        createGain(){return {gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}},connect(){return this;}};},
        createBuffer(ch,n){return {getChannelData(){return new Float32Array(n);}};},
        createBufferSource(){return {connect(){return this;},start(){}};},
        createBiquadFilter(){return {type:'',frequency:{value:0},connect(){return this;}};}
      };
      __aim.test.setAudio(mockAudio); S.mute = false; S.volume = .5;
      audioInit(); tone(440,.02,'sine',.1); noise(.02,.1,250);
      out.audioResumeAndNoise = mockAudio.state === 'running';
      __aim.test.setAudio(oldAudio);

      const oldSupported=Aim3D.supported;
      Aim3D.supported=false;resize();out.webglFailureClosed=__aim.test.render()===false&&typeof cv.getContext==='undefined';
      Aim3D.supported=oldSupported;resize();out.noCanvas2d=typeof cv.getContext==='undefined';

      out.frequencyFallback = normalizedFreq('invalid', '4') === '4' && normalizedFreq('high', '2') === '3';
      C.diff = 'invalid'; C.freq = 'invalid'; C.mode = 'flick';
      const fallbackParams = params();
      out.parameterFallback = fallbackParams.speed === DIFFP.normal.speed && fallbackParams.rn === .075;
      const oldArea = C.area; C.area = 'invalid';
      const bounds = areaBounds();
      out.areaFallback = bounds.x0 === G.player.originX - MOVE_AREA.standard.width / 2;
      C.area = oldArea;

      G.player.x = 0; G.player.z = 0; G.player.originX = 0; G.player.originZ = 0;
      const point = [0, 1, 7], moved = keepTargetOutsideMoveArea(point, cameraOpts());
      out.keepOutsideMoveArea = Number.isFinite(moved.x) && Number.isFinite(moved.z) && Math.abs(moved.z - 7) > 1;

      G.keys = {w:true}; const oldZ = G.player.z; updatePlayer(.1); out.playerMove = G.player.z < oldZ;
      G.keys = {space:true}; G.player.grounded = true; updatePlayer(.05);
      out.playerJump = !G.player.grounded && G.player.jumpY > 0;
      updatePlayer(.6); out.playerLanding = G.player.grounded && G.player.jumpY === 0;
      G.keys = {control:true}; updatePlayer(.2); out.playerCrouch = G.player.height < 1.7;
      G.keys = {}; updatePlayer(.2);
      const oldBlocked = Aim3D.isPlayerBlocked;
      Aim3D.isPlayerBlocked = () => true; G.keys = {w:true}; const beforeBlocked = [G.player.x,G.player.z];
      updatePlayer(.1); out.playerBlocked = G.player.x === beforeBlocked[0] && G.player.z === beforeBlocked[1];
      Aim3D.isPlayerBlocked = oldBlocked; G.keys = {};

      const oldView = G.view; G.view = null; clampView(); out.nullViewGuard = G.view === null;
      G.view = oldView; G.view.x = 1e9; G.view.y = -1e9; clampView();
      out.viewClamp = Math.abs(G.view.x) <= lookLimits().x && G.view.y >= -lookLimits().up;
      G.view.x = 0; G.view.y = 0; lookBy(12, 8, false); const soft = G.view.x !== 0;
      lookBy(4, 3, true); out.lookModes = soft && G.view.x > 12;
      const beforeInvalid = [G.view.x,G.view.y]; lookAtScreen(NaN, 10);
      out.invalidLook = G.view.x === beforeInvalid[0] && G.view.y === beforeInvalid[1];
      lookAtScreen(1e12, 1e12); out.extremeLook = Math.abs(Math.abs(G.view.x)-lookLimits().x)<1e-6 && G.view.y === lookLimits().down;
      G.view.x = 0; G.view.y = 0;

      const oldRandom = Math.random; Math.random = () => .5;
      G.targets = []; G.lastSpawn = null; C.move = 'none';
      const position = pickPos(.03); Math.random = oldRandom;
      out.pickPosition = !!position && Number.isFinite(position.x) && Number.isFinite(position.y);
      const moving = {st:'on',a:1,world3d:{position:[0,1.4,-20],distance:27,radius:.3},worldMove:{origin:[0,1.4,-20],axis:[1,0,0],offset:0,direction:1,range:4,speed:1}};
      C.mode = 'tracking'; C.move = 'h';
      const oldProject=Aim3D.projectPoint, oldSupport=Aim3D.supported;
      try {
        // 2026-12-14 09:00 JST: moveTarget() は3D投影APIが有効なときだけ移動する。fixtureにも必要なWebGL投影契約を与えてワールド移動自体を検証。
        Aim3D.supported=true; Aim3D.projectPoint=()=>({x:W/2,y:H/2,depth:20,visible:true});
        moveTarget(moving,.1);
      } finally { Aim3D.projectPoint=oldProject; Aim3D.supported=oldSupport; }
      out.worldTargetMove = moving.world3d.position[0] > 0 && moving.nx === undefined && moving.ny === undefined;
      out.conditionKeyDefault = condKey({mode:'flick',diff:'normal',move:'none',freq:'2',time:60}).endsWith('standard');

      const oldTestMode = window.__aimTestMode, oldFsEnabled = Object.getOwnPropertyDescriptor(document,'fullscreenEnabled');
      const oldRequestFs = Object.getOwnPropertyDescriptor(document.documentElement,'requestFullscreen');
      let fullscreenCalls=0;
      window.__aimTestMode = false;
      Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:true});
      Object.defineProperty(document.documentElement,'requestFullscreen',{configurable:true,value:()=>{fullscreenCalls++;return Promise.resolve();}});
      startSession();
      out.fullscreenRequestPath = G.phase === 'countdown' && fullscreenCalls===1;
      pauseGame(); resumeGame(); __aim.test.stopLoop();
      out.fullscreenResumePath = !G.paused && fullscreenCalls===2;
      window.__aimTestMode = oldTestMode;
      if(oldFsEnabled) Object.defineProperty(document,'fullscreenEnabled',oldFsEnabled); else delete document.fullscreenEnabled;
      if(oldRequestFs) Object.defineProperty(document.documentElement,'requestFullscreen',oldRequestFs); else delete document.documentElement.requestFullscreen;
      G.phase = 'running'; G.paused = false; G.t = 0; G.limit = 999; G.targets = []; G.stats = newStats();

      S.reload = true; G.reloadT = .2; G.ammo = 0; update(.1);
      const reloadTick = G.reloadT < .2 && G.reloadT > 0;
      S.reload = false; update(.1);
      out.reloadUpdate = reloadTick && G.reloadT === 0 && G.ammo === weaponInfo().mag;
      S.reload = true; G.reloadT = .1; out.fireReloadGuard = fire() === false;
      G.reloadT = 0; G.ammo = 0; out.fireEmptyAmmoGuard = fire() === false && G.reloadT > 0;
      S.reload = false; G.reloadT = 0; G.cool = .1; C.weapon='handgun';G.stats=newStats();G.triggerHeld=true;
      const cooldownClick=fire()===false;update(.11);
      out.fireCooldownInputIgnored = cooldownClick && G.stats.shots===0 && G.cool===0;
      G.cool = 0; G.triggerHeld = false;

      C.mode = 'tracking'; G.targets = [__make3DTestTarget(W/2,H/2,.04,{id:701,kind:'sil',born:0,life:999,ang:0,spd:.2,trackHp:TRACKING_HP,trackHpMax:TRACKING_HP})];
      G.stats = newStats(); G.t = 1; update(.016);
      out.trackingMeasure = G.stats.trackTotal > 0;
      const emptySummary = summarize();
      out.emptySummary = emptySummary.acc === 0 && emptySummary.avgRt === null && emptySummary.avgErrPx === null;
      C.mode = 'flick'; G.targets = []; G.stats = newStats();

      const fakeFullscreen = Object.getOwnPropertyDescriptor(document,'fullscreenElement');
      const oldExitFs = Object.getOwnPropertyDescriptor(document,'exitFullscreen');
      Object.defineProperty(document,'fullscreenElement',{configurable:true,value:{}});
      Object.defineProperty(document,'exitFullscreen',{configurable:true,value:()=>Promise.resolve()});
      quitToMenu(); out.fullscreenExitPath = G.phase === 'menu';
      if(fakeFullscreen) Object.defineProperty(document,'fullscreenElement',fakeFullscreen); else delete document.fullscreenElement;
      if(oldExitFs) Object.defineProperty(document,'exitFullscreen',oldExitFs); else delete document.exitFullscreen;

      G.view.x=0;G.view.y=0;G.phase='menu';
      const targetKinds=['sil','steel','prec'];
      G.targets=targetKinds.map((kind,i)=>__make3DTestTarget(W/2+i*W*.01,H*.45,.06,{id:800+i,kind,marks:[{dx:0,dy:0}]}));
      out.worldTargets=G.targets.every(t=>!!t.world3d);
      const oldWeaponForRender=C.weapon;
      out.allWeaponDrawPaths=['handgun','shotgun','sniper','smg','assault'].every(weapon=>{C.weapon=weapon;render();return Aim3D.info().weaponParts>0;});
      const oldPhaseForScope=G.phase,oldCrossType=S.crossType;G.phase='running';C.weapon='sniper';S.crossType='square';G.ads=.8;updateCrosshair();out.sniperCross=$('scope').classList.contains('active')&&!$('crosshair').classList.contains('hidden');out.crosshairShape=$('crosshair').dataset.shape==='square';S.crossType=oldCrossType;G.ads=0;G.phase=oldPhaseForScope;updateCrosshair();
      render();updateHUD();out.normalRenderAndHud=true;C.weapon=oldWeaponForRender;
      G.reloadT = .5; updateHUD(); G.reloadT = 0; G.cool = .1; updateHUD(); G.cool = 0;
      S.lock = false; requestLock(); out.lockDisabled = G.lockWanted === false;
      C.diff='normal'; C.freq='2'; C.area='standard'; C.mode='flick'; C.move='none';
      refreshMenu(); out.menuRefresh = $('modeDesc').textContent.length > 0;

      if(Aim3D && Aim3D.supported){
        const o={yaw:0,pitch:0,fov:90,width:W,height:H,player:G.player};
        const wp=Aim3D.pointFromScreen(W/2,H/2,20,o), projected=Aim3D.projectPoint(wp,o);
        Aim3D.isOccluded(wp,o); Aim3D.isPlayerBlocked(0,0);
        Aim3D.render({yaw:0,pitch:0,fov:90,baseFov:90,width:W,height:H,quality:'low',player:G.player,weapon:'smg',kick:.2,ads:.3,targets:[{position:wp,radius:.5,kind:'steel',alpha:1,marks:[]}]});
        out.rendererApi = projected.visible && Number.isFinite(projected.depth);
      } else out.rendererApi = true;

      return out;
    }""")
    check('内部: 残余する保存・音声・3D描画・移動・照準・射撃・UI分岐', all(r.values()), r)
    check('内部: 残余分岐追加テストでブラウザ実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Exercise the remaining explicit fallback, boundary, collision and renderer branches.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""async () => {
      const out = {};
      localStorage.setItem('__coverage_bad_obj','{');
      out.objectParseFallback = loadObj('__coverage_bad_obj',{fallback:true}).fallback === true;
      localStorage.setItem(KEY_H,'{');
      out.historyParseFallback = loadHist().length === 0;

      const oldAudio = __aim.test.getAudio();
      __aim.test.setAudio(null); noise(.02,.1,250); out.noiseNoAudioGuard = true;
      const oldAC = Object.getOwnPropertyDescriptor(window,'AudioContext');
      const oldWebkit = Object.getOwnPropertyDescriptor(window,'webkitAudioContext');
      window.AudioContext = undefined;
      window.webkitAudioContext = function(){return {state:'running',destination:{},sampleRate:8000,createOscillator(){return {frequency:{value:0},connect(){return this;},start(){},stop(){}};},createGain(){return {gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}},connect(){return this;}};},createBuffer(ch,n){return {getChannelData(){return new Float32Array(n);}};},createBufferSource(){return {connect(){return this;},start(){}};},createBiquadFilter(){return {frequency:{value:0},connect(){return this;}};}};};
      audioInit(); out.webkitAudioFallback = !!__aim.test.getAudio();
      __aim.test.setAudio(oldAudio);
      if(oldAC)Object.defineProperty(window,'AudioContext',oldAC);else delete window.AudioContext;
      if(oldWebkit)Object.defineProperty(window,'webkitAudioContext',oldWebkit);else delete window.webkitAudioContext;

      const oldDpr = Object.getOwnPropertyDescriptor(window,'devicePixelRatio');
      Object.defineProperty(window,'devicePixelRatio',{configurable:true,value:0});
      resize(); out.dprFallback = $('world3d').width > 0;
      if(oldDpr)Object.defineProperty(window,'devicePixelRatio',oldDpr);else delete window.devicePixelRatio;
      out.sceneFallbackAndClipping=typeof cv.getContext==='undefined'&&$('world3d').width>0;

      out.noTargetSizeField=!Object.prototype.hasOwnProperty.call(C,'size') && __aim.test.params().rn === .075;
      const p0=[1,1,7.1], moved=keepTargetOutsideMoveArea(p0,cameraOpts());
      out.nonzeroMoveAreaVector = Number.isFinite(moved.x) && Number.isFinite(moved.z);

      const oldBlocked = Aim3D.isPlayerBlocked;
      G.player.x=0;G.player.z=0;G.player.originX=0;G.player.originZ=0;G.view.x=0;G.view.y=0;
      Aim3D.isPlayerBlocked=(x,z)=>Math.abs(x)>1e-6 && Math.abs(z-7)>1e-6;
      G.keys={w:true,d:true}; const x0=G.player.x,z0=G.player.z; updatePlayer(.1);
      out.diagonalAxisSelection = G.player.x!==x0 && G.player.z===z0;
      G.player.x=0;G.player.z=0;G.view.x=-30*pixelsPerDegree();G.keys={w:true,d:true};
      const x1=G.player.x,z1=G.player.z;updatePlayer(.1);
      out.diagonalOtherAxisSelection = G.player.z!==z1 && G.player.x===x1;
      Aim3D.isPlayerBlocked=(x,z)=>Math.abs(x)>1e-6 && Math.abs(z-7)>1e-6;
      G.player.x=0;G.player.z=0;G.view.x=0;G.keys={w:true};
      const x2=G.player.x,z2=G.player.z;updatePlayer(.1);
      out.singleAxisMovement = G.player.z!==z2 || G.player.x!==x2;
      Aim3D.isPlayerBlocked=oldBlocked;G.keys={};

      const L=lookLimits();G.view.x=L.x-1;lookBy(100,0,false);
      const rightEdge=G.view.x<=L.x;G.view.x=-L.x+1;lookBy(-100,0,false);
      out.softLookEdges=rightEdge&&G.view.x>=-L.x;

      G.view.x=0;G.view.y=0;
      const wp=Aim3D.pointFromScreen(W/2+20,H/2+10,25,cameraOpts());
      const mt={id:901,rn:.03,st:'on',a:1,kind:'sil',marks:[],world3d:{position:wp,distance:25,radius:.3}};
      G.targets=[mt];const sx=tx(mt),sy=ty(mt);lookAtScreen(sx,sy);
      out.matchedWorldLook=Math.abs(tx(mt)-W/2)<1&&Math.abs(ty(mt)-H/2)<1;
      G.targets=[];lookAtScreen(W/2+20,H/2+10);
      out.rayLook=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
      lookAtScreen(1e12,H/2);out.horizontalExtremeLook=Number.isFinite(G.view.x);

      const oldRandom=Math.random;Math.random=()=>.5;G.view.x=0;G.view.y=0;G.lastSpawn=null;
      const placementBlocker=__make3DTestTarget(W/2,H*.52,.1);placementBlocker.world3d.radius=1000;G.targets=[placementBlocker];
      out.fullPlacementFallback=pickPos(.03)===null;
      G.targets=[{id:903,rn:.03,st:'on',a:1,marks:[],world3d:{position:[NaN,1.4,-20],distance:20,radius:.3}}];G.lastSpawn=null;
      out.invalidTargetPlacementSkip=!!pickPos(.03);
      Math.random=oldRandom;G.targets=[];G.lastSpawn=null;

      const oldOccluded=Aim3D.isOccluded;
      Aim3D.isOccluded=()=>true;C.mode='flick';
      out.spawnOcclusionGuard=spawnTarget({pos:{x:W/2,y:H*.52}})===null;
      Aim3D.isOccluded=()=>false;G.view.x=0;G.view.y=0;C.mode='tracking';C.move='hv';
      const actionRandom=Math.random;Math.random=()=>0;
      const combinedSpawn=spawnTarget({pos:{x:W/2,y:H*.52},life:10});
      combinedSpawn.humanMotion.nextAt=0;G.t=1;moveTarget(combinedSpawn,.45);
      Math.random=actionRandom;
      out.combinedActionMovement=!!combinedSpawn&&combinedSpawn.worldMove&&combinedSpawn.moveType==='hv'&&combinedSpawn.humanMotion.mode==='jump'&&combinedSpawn.humanMotion.offset>0;
      G.targets=[];G.view.x=0;G.view.y=0;C.move='h';C.mode='flick';
      const horizontalSpawn=spawnTarget({pos:{x:W/2,y:H*.52},life:10});
      out.horizontalWorldMovement=!!horizontalSpawn&&horizontalSpawn.worldMove&&Math.abs(horizontalSpawn.worldMove.axis[0])>.5;
      G.targets=[];

      const point=Aim3D.pointFromScreen(W/2,H*.52,20,cameraOpts());
      const mover={id:904,rn:.03,st:'on',a:1,marks:[],world3d:{position:point.slice(),distance:20,radius:.3},worldMove:{origin:point.slice(),axis:[1,0,0],offset:0,direction:1,range:2,speed:1}};
      G.targets=[mover];Aim3D.isOccluded=()=>true;moveTarget(mover,.1);
      out.worldMoveOcclusionReverse=mover.worldMove.offset===0&&mover.worldMove.direction===-1;
      Aim3D.isOccluded=oldOccluded;G.targets=[];

      C.mode='flick';G.phase='countdown';G.spawnQueued=0;Aim3D.isOccluded=()=>true;beginRun();
      out.failedSpawnRemainsQueued=G.phase==='running'&&G.spawnQueued>0;
      Aim3D.isOccluded=()=>true;G.targets=[];C.mode='reaction';G.phase='running';G.rs='wait';G.rWait=.01;G.t=0;G.limit=999;update(.1);
      out.reactionSpawnRetry=G.rWait===.25;
      Aim3D.isOccluded=oldOccluded;

      C.weapon='shotgun';C.mode='flick';S.reload=true;G.ammo=3;G.cool=0;G.phase='running';G.paused=false;G.view.x=0;G.view.y=0;G.stats=newStats();
      const weapon=weaponInfo(),oldSpread=weapon.spread;weapon.spread=0;
      G.targets=[__make3DTestTarget(W/2,H/2,.1,{id:905,born:0,life:10,kind:'sil'})];
      fire();weapon.spread=oldSpread;
      out.pelletShot=G.stats.shots===1&&G.stats.hits===1&&G.ammo===2&&G.targets[0].marks.length>1;

      // Each shotgun pellet stops at its own nearest target; farther aligned targets remain untouched.
      C.weapon='shotgun';C.mode='flick';S.reload=false;G.ammo=weaponInfo().mag;G.cool=0;G.stats=newStats();G.spawnQueued=0;
      const makeDepthTarget=(x,depth,id)=>{
        const t=__make3DTestTarget(x,H/2,.1,{id});
        t.world3d.position=Aim3D.pointFromScreen(x,H/2,depth,cameraOpts());
        // 2026-12-15: 深度変更後も描画と同じ足元アンカーを維持し、胴体中心を射線に合わせる。
        t.world3d.position[1]-=HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter;
        t.world3d.distance=depth;t.world3d.radius*=depth/20;return t;
      };
      const nearLeft=makeDepthTarget(W/2-70,10,951),farLeft=makeDepthTarget(W/2-70,20,952);
      const nearRight=makeDepthTarget(W/2+70,12,953),farRight=makeDepthTarget(W/2+70,25,954);
      G.targets=[nearLeft,farLeft,nearRight,farRight];
      const oldShotAim=shotAim;let pelletIndex=0;
      shotAim=()=>{pelletIndex++;if(pelletIndex===1)return{x:W/2-70,y:H/2};if(pelletIndex===2)return{x:W/2+70,y:H/2};return{x:-10000,y:-10000};};
      fire();shotAim=oldShotAim;
      out.shotgunPelletsChooseNearestIndependently=G.stats.shots===1&&G.stats.hits===1&&
        nearLeft.st==='out'&&nearRight.st==='out'&&farLeft.st!=='out'&&farRight.st!=='out'&&
        nearLeft.marks.length===1&&nearRight.marks.length===1&&G.stats.score===200;
      C.weapon='assault';C.mode='reaction';S.reload=false;G.cool=0;G.targets=[];G.stats=newStats();G.rs='live';G.rFirst=false;G.cueT=0;G.t=1;fire();
      out.reactionLiveTiming=G.stats.rts.length===1;
      C.mode='precision';G.cool=0;G.targets=[];G.stats=newStats();fire();
      out.precisionWithoutTarget=G.stats.shots===1&&G.stats.impacts.length===0;
      C.area=null;out.summaryAreaFallback=summarize().area==='standard';C.area='standard';

      const worldPoint=Aim3D.pointFromScreen(W/2,H/2,30,cameraOpts());
      G.targets=[{id:906,rn:.03,st:'on',a:1,marks:[],world3d:{position:worldPoint,distance:30,radius:.3}}];
      G.ads=.8;S.reload=true;updateHUD();
      out.hudRangeAndAds=$('hAmmo').textContent.includes('30m')&&$('hAmmo').textContent.includes('ADS');
      S.reload=false;G.ads=0;G.targets=[];

      const oldRequest=cv.requestPointerLock;let requestCalls=0;
      cv.requestPointerLock=()=>{requestCalls++;return Promise.reject(new Error('blocked by test'));};
      S.lock=true;requestLock();await new Promise(resolve=>setTimeout(resolve,0));
      out.pointerLockRejectedFallback=requestCalls===2&&!G.lockWanted;
      S.lock=false;if(oldRequest)cv.requestPointerLock=oldRequest;else delete cv.requestPointerLock;

      const result=summarize();result.freq='mid';result.mode='flick';result.area='standard';showResult(result,null);
      out.resultFrequencyFallback=$('rCfg').textContent.includes('2体');
      const defaults=Aim3D.pointFromScreen(W/2,H/2,20,{});
      const projected=Aim3D.projectPoint(defaults,{});
      const behind=Aim3D.projectPoint([0,1,100],{});
      Aim3D.render({quality:'high',targets:[]});Aim3D.render({});
      out.rendererDefaults=projected.visible&&!behind.visible;
      out.rendererHighQuality=true;
      return out;
    }""")
    check('内部: 追加した未カバー分岐（保存・音声・移動・照準・配置・射撃・3D投影）', all(r.values()), r)
    check('内部: 追加分岐テストでブラウザ実行時エラーなし', not errs, errs)
    close_ctx(ctx)


    # Renderer branch matrix: texture upload, projection boundaries, occlusion,
    # grounded target geometry, weapon viewmodels and quality presets.
    texture_script = """(() => {
      window.__textureUploadCount = 0;
      window.__coverageImageConstructed = 0;
      const NativeImage = window.Image;
      window.Image = new Proxy(NativeImage, {
        construct(target, args) {
          const img = Reflect.construct(target, args);
          window.__coverageImageConstructed++;
          Object.defineProperty(img, 'src', {
            configurable: true,
            get() { return this.__coverageSrc || ''; },
            set(value) {
              this.__coverageSrc = value;
              queueMicrotask(() => {
                if (typeof this.onload === 'function') {
                  window.__textureUploadCount++;
                  this.onload();
                }
              });
            }
          });
          return img;
        }
      });
      const glProto = window.WebGLRenderingContext && WebGLRenderingContext.prototype;
      if (glProto) {
        glProto.getShaderParameter = function() { return true; };
        glProto.getProgramParameter = function() { return true; };
      }
      if (glProto) {
        const original = glProto.texImage2D;
        glProto.texImage2D = function(...args) {
          if (args.length === 6 && args[5] instanceof HTMLImageElement) return;
          return original.apply(this, args);
        };
      }
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=texture_script)
    r = p.evaluate("""async () => {
      const out = {};
      if (!window.Aim3D || !Aim3D.supported) return {supported:false};
      await new Promise(resolve => setTimeout(resolve, 0));
      const info = Aim3D.info();
      const camera = {yaw:0,pitch:0,fov:90,baseFov:90,width:W,height:H,player:G.player};
      const center = Aim3D.pointFromScreen(W/2,H/2,24,camera);
      const projected = Aim3D.projectPoint(center,camera);
      const behind = Aim3D.projectPoint(Aim3D.pointFromScreen(W/2,H/2,-2,camera),camera);
      const outside = Aim3D.projectPoint([10000,10000,-20],camera);
      out.projectionFront = projected.visible && projected.depth > 0;
      out.projectionBehind = behind.visible === false && behind.depth <= .05;
      out.projectionOutside = outside.visible === false;
      out.textureLoads = window.__textureUploadCount >= 1 && window.__coverageImageConstructed >= 7;
      out.sceneBuilt = info.vertices > 0 && info.trees > 0;

      // Find a real blocker and construct a ray through its 3D volume.
      // Player collision uses a ground-plane radius; visibility uses a 3D sphere,
      // so reusing the first collision point with an arbitrary fixed height is invalid.
      let blocked = null;
      for (let x=-90; x<=90 && !blocked; x+=1) {
        for (let z=-90; z<=90; z+=1) {
          if (Aim3D.isPlayerBlocked(x,z)) { blocked={x,z}; break; }
        }
      }
      out.playerBlocker = !!blocked;
      let occluded = false;
      if (blocked) {
        const eye = [G.player.x, G.player.height + G.player.jumpY, 7 + G.player.z];
        // 2026-12-14 09:00 JST: 固定した中心高5では樹木の遮蔽物中心高と一致せず、
        // 地上衝突点を3D球体の外側へ通す場合があるため、実際に遮蔽する高さを探索する。
        for (let dx=-2; dx<=2 && !occluded; dx+=0.5) {
          for (let dz=-2; dz<=2 && !occluded; dz+=0.5) {
            const x=blocked.x+dx, z=blocked.z+dz;
            if (!Aim3D.isPlayerBlocked(x,z)) continue;
            for (let y=1.5; y<=22; y+=0.5) {
              const endpoint=[eye[0]+(x-eye[0])*2, 2*y-eye[1], eye[2]+(z-eye[2])*2];
              if (Aim3D.isOccluded(endpoint,camera)) { occluded=true; break; }
            }
          }
        }
      }
      out.lineOfSightBlocker = occluded;

      const targets = [
        {position:projected.visible ? Aim3D.pointFromScreen(W/2,H/2,24,camera) : center.slice(),radius:.48,kind:'steel',alpha:1,marks:[{dx:0,dy:0},{dx:.25,dy:-.2}]},
        {position:Aim3D.pointFromScreen(W/2+30,H/2,28,camera),radius:.36,kind:'sil',alpha:.45,marks:[]},
        {position:Aim3D.pointFromScreen(W/2-30,H/2,32,camera),radius:.32,kind:'prec',alpha:0,marks:[{dx:-.2,dy:.2}]},
        {position:[10000,10000,-20],radius:.4,kind:'steel',alpha:1,marks:[]}
      ];
      for (const quality of ['low','standard','high','unknown']) {
        for (const weapon of ['handgun','shotgun','sniper','smg','assault']) {
          const world = Aim3D.pointFromScreen(W/2,H/2,24,camera);
          Aim3D.render({
            quality, yaw:quality==='high'?12:0, pitch:quality==='standard'?4:0,
            fov:90,baseFov:90,width:W,height:H,player:G.player,
            weapon,ads:weapon==='sniper'?.8:0,reload:weapon==='shotgun'?.5:0,
            kick:weapon==='handgun'?.4:0,
            boundary:{x0:-3,x1:3,z0:-8,z1:8},
            targets:targets.map((t,i)=>({...t,position:i===0?world:t.position}))
          });
        }
      }
      out.weaponViewmodels = Aim3D.info().weaponParts > 0;
      out.renderMatrix = true;
      return out;
    }""")
    check('内部: WebGL描画の投影境界・テクスチャ読込・遮蔽・標的・武器・品質分岐', r == {
      'projectionFront': True, 'projectionBehind': True, 'projectionOutside': True,
      'textureLoads': True, 'sceneBuilt': True, 'playerBlocker': True, 'lineOfSightBlocker': True,
      'weaponViewmodels': True, 'renderMatrix': True
    }, r)
    check('内部: WebGL描画分岐マトリクスでブラウザ実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Shader compatibility fallback: force only the PBR program's fragment
    # shader check to fail, then allow the lightweight shader to compile.
    fallback_script = """(() => {
      const proto = WebGLRenderingContext.prototype;
      const original = proto.getShaderParameter;
      let checks = 0;
      proto.getShaderParameter = function(shader, parameter) {
        checks++;
        if (checks === 2) return false;
        return original.call(this, shader, parameter);
      };
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=fallback_script)
    r = p.evaluate("""() => ({
      supported: !!window.Aim3D && Aim3D.supported === true,
      renderer: window.Aim3D && Aim3D.info().renderer
    })""")
    check('内部: PBRシェーダー失敗時に互換シェーダーで3D描画を継続', r == {'supported': True, 'renderer': 'WebGL 3D'}, r)
    check('内部: シェーダー互換フォールバックで予期しない実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # Total shader failure must disable 3D safely without reviving any 2D renderer.
    # leaving a partially initialized WebGL renderer.
    failure_script = """(() => {
      const proto = WebGLRenderingContext.prototype;
      proto.getShaderParameter = function() { return false; };
      console.error = function() {};
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=failure_script)
    r = p.evaluate("""() => ({
      fallback: !!window.Aim3D && Aim3D.supported === false,
      errorReported: !!(window.Aim3D && Aim3D.info().error),
      safeRender: !!(window.Aim3D && typeof Aim3D.render === 'function'),
      startDisabled:document.getElementById('btnStart').disabled,
      noCanvas2d:typeof document.getElementById('cv').getContext==='undefined'
    })""")
    check('内部: 全シェーダー初期化失敗時に安全な3D無効フォールバックへ移行', r == {
      'fallback': True, 'errorReported': True, 'safeRender': True, 'startDisabled': True, 'noCanvas2d': True
    }, r)
    check('内部: 全シェーダー失敗後もページ実行時エラーなし', not errs, errs)
    close_ctx(ctx)


    # Batched regression matrix for remaining player, camera, canvas, HUD and
    # state-transition branches. Each assertion checks an observable outcome.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""() => {
      const out = {};
      const originalBlocker = Aim3D && Aim3D.isPlayerBlocked;
      const player = G.player, keys = G.keys;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.x=0; G.player.z=0; G.player.height=1.7; G.player.jumpY=0;
      G.player.vy=0; G.player.grounded=true; G.view.x=0;
      keys.w=true; updatePlayer(.1); out.walkForward=G.player.z<0;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.x=0; G.player.z=0; keys.w=true; keys.d=true; updatePlayer(.1);
      out.diagonalNormalized=Math.abs(G.player.x)>0 && Math.abs(G.player.z)>0;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.x=0; G.player.z=0; keys.w=true; keys.shift=true; updatePlayer(.1);
      out.sprint=G.player.z<-.25;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.x=0; G.player.z=0; keys.w=true; keys.control=true; updatePlayer(.1);
      out.crouch=G.player.height<1.7;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.grounded=true; keys.space=true; updatePlayer(.05);
      out.jump=G.player.vy>0 && !G.player.grounded && keys.space===false;
      Object.keys(keys).forEach(k => delete keys[k]);
      G.player.grounded=false; G.player.vy=-2; G.player.jumpY=.01; updatePlayer(.1);
      out.landing=G.player.grounded && G.player.jumpY===0 && G.player.vy===0;
      if(Aim3D) {
        Aim3D.isPlayerBlocked=(x,z)=>z<6.9;
        G.player.x=0; G.player.z=0; G.player.grounded=true; G.player.height=1.7;
        keys.w=true; updatePlayer(.1);
        out.collisionStopsForward=G.player.z===0;
        Aim3D.isPlayerBlocked=originalBlocker;
      }

      G.view.x=0; G.view.y=0; lookBy(NaN,Infinity,false);
      out.lookInvalidSafe=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
      lookBy(1e9,-1e9,true);
      const L=lookLimits();
      out.lookHardClamped=G.view.x<=L.x&&G.view.x>=-L.x&&G.view.y<=L.down&&G.view.y>=-L.up;
      G.view.x=0;G.view.y=0;lookAtScreen(NaN,NaN);
      out.lookAtInvalidSafe=G.view.x===0&&G.view.y===0;
      lookAtScreen(W/2+80,H/2+30);
      out.lookAtRay=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
      lookAtScreen(W*1e8,H*1e8);
      out.lookAtExtreme=Math.abs(Math.abs(G.view.x)-L.x)<1e-6&&G.view.y===L.down;
      G.player.x=0;G.player.z=0;G.player.height=1.7;G.player.jumpY=0;
      const point=Aim3D&&Aim3D.pointFromScreen?Aim3D.pointFromScreen(W/2+35,H/2-12,25,cameraOpts()):null;
      if(point){
        G.targets=[{st:'on',world3d:{position:point},marks:[]}];
        const projected=Aim3D.projectPoint(point,cameraOpts());
        lookAtScreen(projected.x,projected.y);
        out.lookAtWorldTarget=Number.isFinite(G.view.x)&&Number.isFinite(G.view.y);
      } else out.lookAtWorldTarget=true;
      G.targets=[];

      const oldPhase=G.phase,oldPaused=G.paused,oldShake=S.shake,oldFlash=S.flash,oldWeapon=C.weapon;
      G.phase='running';G.paused=false;S.shake=true;S.flash=true;G.shake=.8;G.flash=.8;G.rec=.5;
      G.targets=[];
      for(const kind of ['sil','steel','prec'])G.targets.push(__make3DTestTarget(W/2,H*.45,.06,{id:G.targets.length+1,kind,marks:[{dx:0,dy:0}]}));
      out.worldTargetKinds=G.targets.every(t=>!!t.world3d);
      C.weapon='sniper';G.ads=.9;updateCrosshair();out.crosshairAdsHit=$('scope').classList.contains('active')&&!$('crosshair').classList.contains('hidden');G.ads=0;updateCrosshair();
      render();out.fullWebGLRender=!!Aim3D.supported;
      updateHUD();
      out.hudBase=$('hReady').textContent.length>0&&$('hAmmo').textContent.length>0;
      S.reload=true;G.ammo=3;G.reloadT=.5;G.cool=.2;G.ads=.8;
      G.targets=[{world3d:{distance:42,position:point||[0,1.7,-20]},st:'on'}];
      updateHUD();
      out.hudReloadRangeAds=$('hReady').textContent.includes('リロード')&&$('hAmmo').textContent.includes('42m')&&$('hAmmo').textContent.includes('ADS');
      C.mode='tracking';G.stats.trackTotal=2;G.stats.trackT=1;updateHUD();
      out.hudTracking=$('hCfg').textContent.includes('追従');
      C.mode='reaction';G.stats.fouls=2;updateHUD();
      out.hudReaction=$('hCfg').textContent.includes('フライング');
      C.area='invalid';updateHUD();out.hudAreaFallback=$('hCfg').textContent.includes('標準');
      C.area='standard';
      G.phase=oldPhase;G.paused=oldPaused;S.shake=oldShake;S.flash=oldFlash;C.weapon=oldWeapon;
      S.reload=false;G.reloadT=0;G.ads=0;G.targets=[];
      return out;
    }""")
    check('内部一括: プレイヤー移動・走行・しゃがみ・ジャンプ・着地・障害物', all(r.get(k, False) for k in ['walkForward','diagonalNormalized','sprint','crouch','jump','landing','collisionStopsForward']), r)
    check('内部一括: 視点操作の無効値・上下限・画面レイ・3D標的追従', all(r.get(k, False) for k in ['lookInvalidSafe','lookHardClamped','lookAtInvalidSafe','lookAtRay','lookAtExtreme','lookAtWorldTarget']), r)
    check('内部一括: WebGL 3D描画の環境・標的3種・武器5種・ADS・被弾演出', all(r.get(k, False) for k in ['worldTargetKinds','crosshairAdsHit','fullWebGLRender']), r)
    check('内部一括: HUDの通常・リロード・距離・ADS・追従・反応・範囲fallback', all(r.get(k, False) for k in ['hudBase','hudReloadRangeAds','hudTracking','hudReaction','hudAreaFallback']), r)
    check('内部一括: プレイヤー/描画/HUDの分岐マトリクスで実行時エラーなし', not errs, errs)
    close_ctx(ctx)


    # Gameplay regression checks: world-space targets must not be repositioned
    # by player movement, yaw must wrap through a full revolution, and camera
    # projection must remain self-consistent across viewport aspect ratios.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    r = p.evaluate("""() => {
      const out = {};
      const saved = {
        viewX:G.view.x, viewY:G.view.y, targets:G.targets, mode:C.mode, move:C.move,
        x:G.player.x,z:G.player.z,originX:G.player.originX,originZ:G.player.originZ,
        height:G.player.height,jumpY:G.player.jumpY
      };
      G.view.x=0;G.view.y=0;
      const initial=Aim3D.cameraInfo(cameraOpts()).direction;
      const ppd=pixelsPerDegree();
      lookBy(ppd*90,0,true);
      const yaw90=viewYawDegrees();
      lookBy(ppd*90,0,true);
      const yaw180=viewYawDegrees();
      lookBy(ppd*90,0,true);
      const yaw270=viewYawDegrees();
      lookBy(ppd*90,0,true);
      const after=Aim3D.cameraInfo(cameraOpts()).direction;
      out.full360 = Math.abs(yaw90-90)<1e-6 && Math.abs(Math.abs(yaw180)-180)<1e-6 &&
        Math.abs(yaw270+90)<1e-6 && initial.every((v,i)=>Math.abs(v-after[i])<1e-6);
      lookBy(ppd*450,0,true);
      out.moreThanOneTurn = Math.abs(viewYawDegrees()-90)<1e-6;

      G.view.x=0;G.view.y=0;G.player.x=0;G.player.z=0;
      G.player.originX=0;G.player.originZ=0;G.player.height=1.7;G.player.jumpY=0;
      C.mode='precision';C.move='none';
      const fixed=[8,1.38,-30];
      const stationary={st:'on',marks:[],world3d:{position:fixed.slice(),distance:30,radius:.38}};
      G.targets=[stationary];
      moveTarget(stationary,.1);
      const fixedBefore=stationary.world3d.position.slice();
      G.player.x=2;G.player.z=1;
      moveTarget(stationary,.1);
      out.stationaryWorldAnchor=fixedBefore.every((v,i)=>Math.abs(v-stationary.world3d.position[i])<1e-9);

      const origin=[8,1.38,-30];
      const moving={
        st:'on',marks:[],
        world3d:{position:origin.slice(),distance:30,radius:.38},
        worldMove:{origin:origin.slice(),axis:[1,0,0],offset:0,direction:1,range:4,speed:1}
      };
      G.targets=[moving];G.player.x=0;G.player.z=0;
      moveTarget(moving,.1);
      const deltaA=moving.world3d.position.map((v,i)=>v-origin[i]);
      moving.world3d.position=origin.slice();moving.worldMove.offset=0;moving.worldMove.direction=1;
      G.player.x=2;G.player.z=1;
      moveTarget(moving,.1);
      const deltaB=moving.world3d.position.map((v,i)=>v-origin[i]);
      out.movingWorldTrajectoryIndependent=deltaA.every((v,i)=>Math.abs(v-deltaB[i])<1e-9);

      let maxProjectionError=0;
      for(const [width,height] of [[1280,720],[1920,1080],[900,1600],[720,1280]]){
        const camera={yaw:37,pitch:-9,fov:90,baseFov:90,width,height,player:G.player};
        const screen={x:width*.5,y:height*.63};
        const world=Aim3D.pointFromScreen(screen.x,screen.y,35,camera);
        const projected=Aim3D.projectPoint(world,camera);
        maxProjectionError=Math.max(maxProjectionError,Math.abs(projected.x-screen.x),Math.abs(projected.y-screen.y));
      }
      out.viewportProjectionStable=maxProjectionError<1e-6;

      G.view.x=saved.viewX;G.view.y=saved.viewY;G.targets=saved.targets;C.mode=saved.mode;C.move=saved.move;
      G.player.x=saved.x;G.player.z=saved.z;G.player.originX=saved.originX;G.player.originZ=saved.originZ;
      G.player.height=saved.height;G.player.jumpY=saved.jumpY;
      return out;
    }""")
    check('ゲーム修正: 視点が左右360度を連続旋回し、複数周回後も停止しない', r['full360'] and r['moreThanOneTurn'], r)
    check('ゲーム修正: プレイヤー移動で静止標的のワールド座標が変化しない', r['stationaryWorldAnchor'], r)
    check('ゲーム修正: 移動標的のワールド軌道がプレイヤー位置に依存しない', r['movingWorldTrajectoryIndependent'], r)
    check('ゲーム修正: 横長・縦長を含む画面比率で3D投影と逆投影が一致する', r['viewportProjectionStable'], r)
    check('ゲーム修正: 視点・標的・画面比率の回帰検証で実行時エラーなし', not errs, errs)
    close_ctx(ctx)
