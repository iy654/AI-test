import math
def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, page, errs, reqs = new_page(
        b,
        cfg={
            'mode': 'flick', 'time': 20, 'diff': 'normal', 'move': 'none', 'freq': '1', 'droneEnabled': True,
            'droneMax': '2', 'droneMove': 'free', 'dronePattern': 'orbit'
        },
        settings={'lock': False, 'volume': 0}
    )
    page.evaluate("""() => {
      stopLoop();G.phase='running';G.paused=false;G.t=1;G.limit=999;
      C.mode='flick';C.freq='1';C.droneEnabled=true;C.droneMax='2';
      C.droneMove='free';C.dronePattern='orbit';G.targets=[];
      G.spawnQueued=1;G.stats=__aim.test.newStats();__aim.test.update(.016);
    }""")
    counts = page.evaluate("""() => ({ground:activeGroundTargets().length,drone:activeDroneTargets().length,
      speed:activeDroneTargets()[0]?.worldMove.speed,rangeX:activeDroneTargets()[0]?.worldMove.rangeX,
      baseRange:(MOVE_AREA[C.area]||MOVE_AREA.standard).width/2})""")
    check('ドローンと地面標的の出現上限が独立', counts['ground'] == 1 and counts['drone'] == 2, counts)
    check('ドローン速度は既存移動標的より速く移動範囲も広い', counts['speed'] > 1.8 and counts['rangeX'] > counts['baseRange'], counts)

    motion = page.evaluate("""() => {
      const t=activeDroneTargets()[0],before=t.world3d.position.slice();G.t+=.55;moveTarget(t,.55);
      const free=t.world3d.position.slice();
      C.droneMove='pattern';C.dronePattern='sweep';const q=spawnTarget({targetType:'drone'});
      const origin=q.world3d.position.slice();G.t+=.55;moveTarget(q,.55);
      return {free:free.map((v,i)=>v-before[i]),pattern:q.world3d.position.map((v,i)=>v-origin[i]),mode:q.worldMove.mode,patternName:q.worldMove.pattern};
    }""")
    check('自由形で三次元座標が時間経過に伴って変化する', all(math.isfinite(v) for v in motion['free']) and math.hypot(*motion['free']) > .001, motion)
    check('一定移動型で選択経路を使って三次元移動する', motion['mode'] == 'pattern' and motion['patternName'] == 'sweep' and all(math.isfinite(v) for v in motion['pattern']) and math.hypot(*motion['pattern']) > .001, motion)

    random_motion = page.evaluate("""() => {
      C.droneMove='random';const q=spawnTarget({targetType:'drone'}),before=q.world3d.position.slice(),started=q.worldMove.startedAt;
      const generatedPath=q.worldMove.path.map(point=>point.slice());
      // Use a deterministic first segment to test interpolation, while retaining the generated path for shape validation.
      q.worldMove.path[0]=before.slice();
      q.worldMove.path[1]=[before[0]+1.5,before[1]+.8,before[2]-1.2];
      G.t=started+.55;moveTarget(q,.55);const halfway=q.world3d.position.slice();
      G.t=started+1.10;moveTarget(q,.55);const later=q.world3d.position.slice();
      const oldRandom=Math.random,oldPick=pickWorldSpawn,oldOcclusion=Aim3D.isOccluded;
      Math.random=()=>.99;pickWorldSpawn=()=>({distance:20,point:[G.player.originX,1.38,7+G.player.originZ-20]});
      Aim3D.isOccluded=()=>false;C.move='hv';const ground=spawnTarget({});
      Math.random=oldRandom;pickWorldSpawn=oldPick;Aim3D.isOccluded=oldOcclusion;
      return {first:halfway.map((v,i)=>v-before[i]),progress:later.map((v,i)=>v-halfway[i]),
        mode:q.worldMove.mode,pathLength:generatedPath.length,pathFinite:generatedPath.every(p=>p.length===3&&p.every(Number.isFinite)),
        segmentDuration:2.4,elapsed:G.t-started,groundMove:ground&&ground.moveType,groundAxis:ground&&ground.worldMove.axis,groundAction:!!ground&&!!ground.humanMotion};
    }""")
    check('ドローンのランダム移動が生成経路に沿って時間進行する',
      random_motion['mode']=='random' and random_motion['pathLength']==7 and random_motion['pathFinite'] and
      all(math.isfinite(v) for v in random_motion['first']) and all(math.isfinite(v) for v in random_motion['progress']) and
      math.hypot(*random_motion['first'])>.001 and math.hypot(*random_motion['progress'])>.001, random_motion)
    check('通常標的の水平移動＋動作は水平軌道とジャンプ・しゃがみ制御を持つ',
      random_motion['groundMove']=='hv' and random_motion['groundAxis'][0]!=0 and random_motion['groundAxis'][1]==0 and random_motion['groundAction'], random_motion)

    score = page.evaluate("""() => {
      G.targets=[];C.mode='flick';G.phase='running';G.paused=false;G.cool=0;G.stats=__aim.test.newStats();
      const t=spawnTarget({targetType:'drone'});t.st='on';t.a=1;
      const projected=Aim3D.projectPoint(t.world3d.position,cameraOpts());__aim.lookAt(projected.x,projected.y);
      const w=__aim.test.weaponInfo(),spread=w.spread;w.spread=0;const result=fire();w.spread=spread;
      return {result,hits:G.stats.hits,score:G.stats.score};
    }""")
    check('ドローン撃破で標的スコアより高いボーナスを一度加算', score['result'] and score['hits'] == 1 and score['score'] == 200, score)

    page.evaluate("""() => {C.droneEnabled=false;G.targets=[];__aim.test.update(.016);}""")
    check('ドローンを無効にすると新規出現しない', page.evaluate('activeDroneTargets().length === 0'))
    check('ドローン機能テストで実行時エラーなし', not errs and not [u for u in reqs if not u.startswith(('http://127.0.0.1:', 'http://localhost:', 'data:', 'blob:'))], errs)
    close_ctx(ctx)
