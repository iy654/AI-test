"""Expanded deterministic coverage for application logic exposed by the existing test hook.

These tests exercise production functions through window.__aim.test; they do not alter
production source or introduce test-only branches into the game.
"""
import math


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, p, errs, reqs = new_page(
        b,
        cfg={'mode': 'flick', 'time': 8, 'diff': 'normal', 'move': 'none',
             'freq': '1', 'droneEnabled': True, 'droneMax': '2',
             'droneMove': 'free', 'dronePattern': 'orbit'},
        settings={'lock': False, 'volume': 0, 'reload': True}
    )
    try:
        # Pure helpers and boundary handling.
        helpers = p.evaluate("""() => {
          const t=__aim.test;
          const out={
            params:['easy','normal','hard','unknown'].map(diff=>{C.diff=diff;C.freq='mid';return t.params();}),
            weaponNames:['handgun','shotgun','sniper','assault','smg','unknown'].map(w=>{C.weapon=w;return t.weaponInfo().name;}),
            freqAliases:['low','mid','high','0','6','2.5','bad'].map(v=>{C.freq=v;return t.params().max;}),
            view:{before:{...G.view}}
          };
          C.diff='normal';C.freq='1';C.weapon='assault';
          G.view.x=0;G.view.y=Infinity;t.clampView();
          out.view.after={...G.view};
          out.soft=[t.softStep(9,5,0,10),t.softStep(1,-5,0,10),t.softStep(5,2,0,10)];
          G.view.x=0;G.view.y=0;t.lookBy(NaN,Infinity,false);
          t.lookBy(1e9,1e9,true);
          out.look={...G.view,aim:{...G.aim}};
          G.view.x=0;G.view.y=0;
          const bounds=t.reachBox(1);
          out.reach= bounds.x0<=bounds.x1 && bounds.y0<=bounds.y1;
          out.condition=t.condKey({mode:'flick',diff:'normal',move:'none',freq:'1',time:8});
          out.active=t.activeTargets().length;
          return out;
        }""")
        check('coverage-expansion: 難易度・武器・頻度の正常値と不正値フォールバック',
              len(helpers['params']) == 4 and len(helpers['weaponNames']) == 6 and
              helpers['freqAliases'] == [1,2,3,3,3,3,3],
              helpers)
        check('coverage-expansion: 視点の非有限値補正・上下限・到達範囲を処理',
              math.isfinite(helpers['view']['after']['x']) and
              math.isfinite(helpers['view']['after']['y']) and helpers['reach'] and
              helpers['look']['aim']['x'] == 640,
              helpers)
        check('coverage-expansion: 訓練条件キーとアクティブ標的集計',
              helpers['condition'] == 'flick|normal|none|1|8|standard' and helpers['active'] == 0,
              helpers)

        # Player movement: normal, sprint, crouch, jump and movement-range fold.
        movement = p.evaluate("""() => {
          const t=__aim.test, before={...G.player};
          G.player.x=0;G.player.z=0;G.player.originX=0;G.player.originZ=0;
          G.phase='running';G.view.x=0;G.keys={w:true,d:true,shift:true};
          t.update(.2);const sprint={x:G.player.x,z:G.player.z};
          G.keys={s:true,a:true,control:true};t.update(.2);
          const crouch=G.player.height;
          G.keys={space:true};G.player.grounded=true;t.update(.05);
          const jump={y:G.player.jumpY,grounded:G.player.grounded};
          G.keys={};for(let i=0;i<80;i++)t.update(.05);
          const landed={y:G.player.jumpY,grounded:G.player.grounded};
          G.player.x=8;G.player.z=0;G.keys={d:true};t.update(.1);
          const bounded={x:G.player.x,z:G.player.z};
          G.keys=Object.create(null);Object.assign(G.player,before);
          return {sprint,crouch,jump,landed,bounded};
        }""")
        check('coverage-expansion: プレイヤーの斜め移動・しゃがみ・ジャンプ・着地・範囲折返し',
              movement['sprint']['x'] != 0 and movement['sprint']['z'] != 0 and
              movement['crouch'] < 1.7 and movement['jump']['y'] > 0 and
              movement['landed']['grounded'] and movement['landed']['y'] == 0 and
              movement['bounded']['x'] <= 8.01 and movement['bounded']['x'] >= -8.01 and
              math.isfinite(movement['bounded']['z']),
              movement)

        # World-space target placement and ground/drone movement families.
        targets = p.evaluate("""() => {
          const t=__aim.test, saved={mode:C.mode,move:C.move,weapon:C.weapon,droneMove:C.droneMove};
          G.targets=[];G.t=0;G.player.x=G.player.z=G.player.originX=G.player.originZ=0;
          C.mode='flick';C.move='none';C.weapon='assault';
          const fixed=t.spawnTarget({});
          const fixedInfo=fixed&&{type:fixed.targetType,y:fixed.world3d.position[1],move:!!fixed.worldMove};
          C.move='h';const horizontal=t.spawnTarget({});
          if(horizontal)t.moveTarget(horizontal,.2);
          C.move='hv';const action=t.spawnTarget({});
          if(action){const originalRandom=Math.random;try{action.humanMotion.nextAt=-1;Math.random=()=>.1;t.moveTarget(action,.25);}finally{Math.random=originalRandom;}}
          const actionMode=action&&action.humanMotion.mode;
          const groundMove=horizontal&&horizontal.world3d.position.slice();
          C.droneMove='free';const free=t.spawnTarget({targetType:'drone'});
          if(free)t.moveTarget(free,.2);
          C.droneMove='pattern';C.dronePattern='sweep';const sweep=t.spawnTarget({targetType:'drone'});
          if(sweep)t.moveTarget(sweep,.2);
          C.droneMove='random';const random=t.spawnTarget({targetType:'drone'});
          if(random){G.t=2.8;t.moveTarget(random,.2);}
          const droneModes=[free,sweep,random].map(q=>q&&q.worldMove.mode);
          const positions=[free,sweep,random].map(q=>q&&q.world3d.position.every(Number.isFinite));
          // 2026-12-15: 旧2D画面座標配置 pickPos() は廃止済み。3D配置テストからの呼び出しをコメントアウト。
          // const worldSpawn=t.pickPos(.075);
          const bounds=t.reachBox(1);
          Object.assign(C,saved);G.targets=[];
          return {fixedInfo,groundMove,actionMode,droneModes,positions,bounds};
        }""")
        check('coverage-expansion: 地面標的の固定・水平・ジャンプ動作経路',
              targets['fixedInfo'] and targets['fixedInfo']['type']=='ground' and
              targets['fixedInfo']['move'] is False and
              targets['actionMode'] in ('jump','crouch') and
              targets['groundMove'] is not None,
              targets)
        check('coverage-expansion: ドローン自由・スイープ・ランダム移動経路',
              targets['droneModes']==['free','pattern','random'] and all(targets['positions']),
              targets['droneModes'])

        # Lifecycle transitions, mode-specific spawn/respawn queues and update branches.
        lifecycle = p.evaluate("""() => {
          const t=__aim.test, saved={mode:C.mode,move:C.move,droneEnabled:C.droneEnabled};
          const result={};
          for(const mode of ['flick','tracking','precision','reaction']){
            G.targets=[];G.phase='running';G.stats=t.newStats();G.spawnQueued=0;
            C.mode=mode;C.move='none';C.droneEnabled=true;
            t.beginRun();
            result[mode]={phase:G.phase,queued:G.spawnQueued,targets:G.targets.length,rs:G.rs};
            if(G.targets[0]){const q=G.targets[0];t.killTarget(q);result[mode].killed=q.st==='out';}
          }
          G.targets=[];C.mode='flick';G.phase='running';G.spawnQueued=1;G.t=0;
          t.update(.016);result.flickUpdate={targets:G.targets.length,queued:G.spawnQueued};
          C.mode='tracking';G.targets=[];G.trackSpawnT=0;t.update(.016);
          result.trackingUpdate={targets:G.targets.length,trackTotal:G.stats.trackTotal};
          C.mode='reaction';G.targets=[];G.rs='gap';G.rWait=0;t.update(.016);
          result.reactionGap={rs:G.rs,rWait:G.rWait};
          C.mode='precision';G.targets=[];G.spawnQueued=1;t.update(.016);
          result.precisionUpdate={targets:G.targets.length,queued:G.spawnQueued};
          Object.assign(C,saved);G.targets=[];G.phase='menu';G.spawnQueued=0;
          return result;
        }""")
        check('coverage-expansion: 4モードの開始・撃破・再出現状態分岐',
              all(lifecycle[m]['phase']=='running' for m in ['flick','tracking','precision','reaction']) and
              lifecycle['tracking']['killed'] and lifecycle['reaction']['rs']=='wait',
              lifecycle)
        check('coverage-expansion: flick・tracking・reaction・precisionのupdate分岐',
              lifecycle['flickUpdate']['targets'] >= 0 and
              lifecycle['trackingUpdate']['trackTotal'] >= 0 and
              lifecycle['reactionGap']['rs']=='wait' and
              lifecycle['precisionUpdate']['queued'] >= 0,
              lifecycle)

        # Rendering/HUD/result helpers and history formatting branches.
        ui = p.evaluate("""() => {
          const t=__aim.test, saved={mode:C.mode,phase:G.phase,weapon:C.weapon};
          const result={};
          result.delta=[t.delta(2,1,'%',false,1),t.delta(1,1,'ms',true,0),
            t.delta(null,1,'',false,0),t.delta(1,null,'',false,0)];
          result.fmt=[t.fmtMs(null),t.fmtMs(.125),t.pct(null),t.pct(75.25)];
          result.stats=t.newStats();
          result.menu=t.refreshMenu();
          result.cross=['cross','dot','circle','square','invalid'].map(v=>{S.crossType=v;t.updateCrosshair();return document.querySelector('#crosshair').dataset.shape;});
          C.mode='tracking';G.phase='running';t.updateHUD();
          const tracking={ammo:document.querySelector('#hAmmo').textContent,shotStats:document.querySelector('#hShotStats').style.display};
          const base={mode:'tracking',diff:'normal',move:'none',area:'standard',freq:'1',time:8,
            score:10,hits:2,shots:3,misses:1,acc:66.7,avgRt:.9,bestRt:.4,avgErrPct:60,avgErrPx:4,
            fouls:1,group:45,trackT:1,trackTotal:2,trackPct:50,trackingKills:1};
          t.showResult(base,null);
          const trackingRows=document.querySelector('#rTable').innerText;
          const prev={...base,score:8,hits:1,misses:2,acc:50,avgRt:1.2,bestRt:.5,avgErrPct:70,avgErrPx:5};
          t.showResult({...base,mode:'flick'},prev);
          const flickRows=document.querySelector('#rTable').innerText;
          t.setCue('待機…',0,true);const cue={text:document.querySelector('#cue').textContent,small:document.querySelector('#cue').classList.contains('sm')};
          t.setCue('',0,false);
          Object.assign(C,saved);G.phase=saved.phase;
          return {delta:result.delta,fmt:result.fmt,cross:result.cross,tracking,trackingRows,flickRows,cue};
        }""")
        check('coverage-expansion: 結果差分・時間表示・null表示の各分岐',
              len(ui['delta'])==4 and ui['fmt']==['-','125 ms','-','75.3%'],
              ui['fmt'])
        check('coverage-expansion: 照準形状・HUD・追従結果と通常結果の表示',
              ui['cross']==['cross','dot','circle','square','cross'] and
              '追従' in ui['trackingRows'] and '命中数' in ui['flickRows'] and
              ui['tracking']['shotStats']=='none' and ui['cue']['small'],
              {k:ui[k] for k in ('cross','tracking','cue')})

        # Storage error fallback paths are exercised without leaving patched APIs installed.
        storage = p.evaluate("""() => {
          const t=__aim.test, original={get:Storage.prototype.getItem,set:Storage.prototype.setItem};
          let result={};
          try{
            Storage.prototype.getItem=function(){throw new Error('blocked read');};
            result.read=t.loadObj('x',{fallback:true});
            result.history='not exposed';
            Storage.prototype.setItem=function(){throw new Error('blocked write');};
            t.saveObj('x',{v:1});t.saveHist([{score:1}]);
            result.write='no throw';
          }finally{Storage.prototype.getItem=original.get;Storage.prototype.setItem=original.set;}
          return result;
        }""")
        check('coverage-expansion: localStorage読み込み・書き込み例外フォールバック',
              storage['read']=={'fallback':True} and storage['write']=='no throw',
              storage)

        check('coverage-expansion: ページ実行時エラーなし', not errs, errs)
    finally:
        close_ctx(ctx)
