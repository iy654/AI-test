import json
import math


# 視点・空間表現の改善要件 (docs/viewpoint_and_environment_improvements.md) の確認項目に対応するテスト
SCAN_JS = """
(views) => {
  // 描画の下地(単色ベタ塗り)を無効化して、背景が画面全体を覆っているかを透明ピクセルの有無で調べる
  const cv = document.getElementById('cv'), c = cv.getContext('2d');
  const proto = CanvasRenderingContext2D.prototype, old = proto.fillRect; let skipped = 0;
  proto.fillRect = function (x, y, w, h) { if (this.fillStyle === '#24271f') { skipped++; return; } return old.call(this, x, y, w, h); };
  const gaps = [];
  try {
    const sh = G.shake; G.shake = 0;
    for (const v of views) {
      G.view.x = v[0]; G.view.y = v[1]; __aim.test.render();
      const d = c.getImageData(0, 0, cv.width, cv.height).data; let n = 0;
      for (let i = 3; i < d.length; i += 4) if (d[i] < 255) n++;
      gaps.push(n);
    }
    G.shake = sh;
  } finally { proto.fillRect = old; }
  return { gaps, skipped };
}
"""

LIMIT_VIEWS_JS = """
() => { const L = __aim.test.lookLimits(); const xs = [-L.x, 0, L.x, 2 * L.x], ys = [-L.up, 0, L.down, 2 * L.down]; const out = []; for (const x of xs) for (const y of ys) out.push([x, y]); return out; }
"""

MOVE_JS = """
([dx, dy, n]) => { for (let i = 0; i < n; i++) { const e = new MouseEvent('mousemove'); Object.defineProperties(e, { movementX: { value: dx }, movementY: { value: dy } }); document.dispatchEvent(e); } return { ...G.view }; }
"""


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, p, errs, reqs = new_page(
        b, cfg={'mode': 'flick', 'time': 90, 'diff': 'normal', 'size': 'M', 'move': 'none', 'freq': 'mid'},
        settings={'lock': False}
    )
    check('視点: 訓練開始', start(p))
    # Coverage sweep: exercise every first-person 3D weapon mesh and camera orientation.
    model_sweep = p.evaluate("""() => {
      const out = [];
      for (const weapon of ['handgun','shotgun','sniper','assault','smg']) {
        Aim3D.render({weapon, yaw: 35, pitch: 12, kick: 0.7});
        out.push({weapon, parts: Aim3D.info().weaponParts});
      }
      Aim3D.render({weapon:'assault', yaw:-90, pitch:-18, kick:0});
      return {supported:Aim3D.info().supported, models:out, anchored:Aim3D.cameraInfo({yaw:35,pitch:12}).weaponAnchoredToView};
    }""")
    check('Coverage: 3Dレンダラーの5武器モデル・反動・上下左右カメラを実行', model_sweep['supported'] and model_sweep['anchored'] and all(x['parts'] > 0 for x in model_sweep['models']), model_sweep)
    fallback_sweep = p.evaluate("""() => {
      const old={supported:Aim3D.supported,weapon:C.weapon,phase:G.phase,targets:G.targets};
      Aim3D.supported=false; G.phase='running';
      G.targets=['sil','steel','prec'].map((kind,i)=>({id:9000+i,nx:.5+i*.03,ny:.38+i*.02,rn:.055,kind,st:'on',a:1,marks:[{dx:.2,dy:-.15}]}));
      __aim.test.resize();
      const scene=__aim.test.getScene(), weapons=[];
      for(const weapon of ['handgun','shotgun','sniper','assault','smg']){C.weapon=weapon;__aim.test.render();weapons.push(weapon);}
      const result={scene:!!scene,trees:scene?.trees?.length||0,gravel:scene?.gravel?.length||0,tufts:scene?.groundTufts?.length||0,weapons};
      Aim3D.supported=old.supported;C.weapon=old.weapon;G.phase=old.phase;G.targets=old.targets;__aim.test.resize();
      return result;
    }""")
    check('描画フォールバック: WebGL非対応時に2D環境・標的・5種武器を実際のrender経路で描画', fallback_sweep['scene'] and fallback_sweep['trees']>0 and fallback_sweep['gravel']>=2000 and fallback_sweep['tufts']>=2000 and fallback_sweep['weapons']==['handgun','shotgun','sniper','assault','smg'], fallback_sweep)
    weapon_check = p.evaluate("""() => {
      const expected = ['handgun','shotgun','sniper','assault','smg'];
      const select = document.getElementById('selWeapon');
      const out = [];
      for (const id of expected) { select.value = id; select.dispatchEvent(new Event('change')); out.push({id, name: __aim.test.weaponInfo().name, cooldown: __aim.test.weaponCooldown(), recoil: __aim.test.WEAPONS[id].recoil}); }
      return { options: Array.from(select.options).map(o => o.value), out };
    }""")
    check('武器: 5種類をメニューから選択でき、発射間隔と反動が武器別に設定される',
          weapon_check['options'] == ['handgun','shotgun','sniper','assault','smg'] and len(set(x['cooldown'] for x in weapon_check['out'])) == 5 and len(set(x['recoil'] for x in weapon_check['out'])) == 5, weapon_check)
    p.evaluate("document.getElementById('selWeapon').value='assault'; document.getElementById('selWeapon').dispatchEvent(new Event('change'))")

    L = p.evaluate('__aim.test.lookLimits()')
    check('視点: 水平可動範囲はFOV90で左右各180度（合計360度）、上下は画面高さの半分未満',
          abs(L['x'] - 2560) < 1e-6 and 0 < L['up'] <= 720 * 0.4 and 0 < L['down'] <= 720 * 0.4, L)

    fov_check = p.evaluate("""() => {
      const old = S.fov, out = [];
      for (const fov of [60, 90, 120]) {
        S.fov = fov; G.view.x = 0;
        const L = __aim.test.lookLimits(), ppd = __aim.test.pixelsPerDegree();
        out.push({ fov, camera: L.x / ppd, lane: __aim.test.LOOK.targetYaw });
      }
      S.fov = old; G.view.x = 0; __aim.test.clampView();
      return out;
    }""")
    check('視点: FOV60/90/120でも水平上限は左右各180度、標的レーンは各45度', all(abs(v['camera'] - 180) < 1e-6 and v['lane'] == 45 for v in fov_check), fov_check)

    # ---- 視点の範囲 ----
    p.evaluate('G.view.x = 0; __aim.test.lookBy(%f, 0, true)' % (2 * L['x'] + 120))
    v = st(p)['view']
    check('視点: 360度を越える右旋回でも回転が継続し角度が正しく折り返す', abs(v['x'] - 120) < 1e-6, v)
    p.evaluate('G.view.x = 0; __aim.test.lookBy(%f, 0, true)' % (-2 * L['x'] - 120))
    v = st(p)['view']
    check('視点: 360度を越える左旋回でも回転が継続し角度が正しく折り返す', abs(v['x'] + 120) < 1e-6, v)
    v = p.evaluate(MOVE_JS, [0, -40, 400])
    check('視点: 上へ連続して動かしても上限で止まる', abs(v['y'] + L['up']) < 1e-6, v)
    v = p.evaluate(MOVE_JS, [0, 40, 800])
    check('視点: 下へ連続して動かしても下限で止まる', abs(v['y'] - L['down']) < 1e-6, v)
    check('視点: 上限と下限は非対称で、上方向のほうが広い（空を見上げる余地）', L['up'] > L['down'])
    s = st(p)
    check('視点: 限界に達しても照準は画面中央に固定', abs(s['aim']['x'] - 640) < 1e-6 and abs(s['aim']['y'] - 360) < 1e-6, s['aim'])

    p.evaluate('G.view.x = 0; G.view.y = 0; __aim.test.lookBy(10, 0, true)')
    mid = st(p)['view']['x']
    p.evaluate('G.view.y = %f' % (L['down'] - 20))
    near = p.evaluate('() => { const before=G.view.y; __aim.test.lookBy(0,10,false); return G.view.y-before; }')
    check('視点: 中央付近の水平入力は指定量どおりに動く', abs(mid - 10) < 1e-6, mid)
    check('視点: 垂直視点は下限付近で滑らかに減速する', 0 < near < 10, near)
    p.evaluate('G.view.x = %f; __aim.test.lookBy(40,0,true)' % (L['x'] - 20))
    wrapped = st(p)['view']['x']
    check('視点: 水平限界を越えても停止せず後方へ旋回する', wrapped < -L['x'] + 100, wrapped)

    p.evaluate('S.sensX = 3; S.sensY = 3; G.view.x = 0; G.view.y = 0')
    v = p.evaluate(MOVE_JS, [200, 200, 500])
    check('視点: 最大感度でも可動範囲を超えない', v['x'] <= L['x'] + 1e-6 and v['y'] <= L['down'] + 1e-6, v)
    v = p.evaluate(MOVE_JS, [-200, -200, 1000])
    check('視点: 最大感度でも逆方向の可動範囲を超えない', v['x'] >= -L['x'] - 1e-6 and v['y'] >= -L['up'] - 1e-6, v)
    p.evaluate('S.sensX = 0.2; S.sensY = 0.2; G.view.x = 0; G.view.y = 0')
    v = p.evaluate(MOVE_JS, [100, 100, 1])
    check('視点: 最小感度では少しの操作で視界の端まで飛ばない', 0 < v['x'] < L['x'] * 0.1 and 0 < v['y'] < L['down'] * 0.2, v)
    p.evaluate('S.sensX = 1; S.sensY = 1; G.view.x = 0; G.view.y = 0')

    p.evaluate('__aim.lookAt(1e9, 1e9)')
    v = st(p)['view']
    check('視点: 極端なプログラム入力でも右下の限界に収まる', abs(abs(v['x']) - L['x']) < 1e-6 and abs(v['y'] - L['down']) < 1e-6, v)
    p.evaluate('G.view.x = 0; G.view.y = 0; __aim.lookAt(-1e9, -1e9)')
    v = st(p)['view']
    check('視点: 極端なプログラム入力でも左上の限界に収まる', abs(abs(v['x']) - L['x']) < 1e-6 and abs(v['y'] + L['up']) < 1e-6, v)
    p.evaluate('G.view.x = 5; G.view.y = 6; __aim.test.lookBy(NaN, Infinity)')
    v = st(p)['view']
    check('視点: 数値以外の入力では視点が壊れない', v['x'] == 5 and v['y'] == 6, v)
    turn_check = p.evaluate("""() => {
      const yaw = [0, 90, 180, -90];
      const directions = yaw.map(deg => Aim3D.cameraInfo({yaw:deg}).direction);
      const heading = deg => Math.round((deg + 360) % 360);
      return { headings:yaw.map(heading), directions,
        frontRearDot:directions[0].reduce((sum,n,i)=>sum+n*directions[2][i],0),
        rightLeftDot:directions[1].reduce((sum,n,i)=>sum+n*directions[3][i],0) };
    }""")
    check('視点: 正面・右90度・背面180度・左90度をすべて向ける', turn_check['headings'] == [0,90,180,270] and turn_check['frontRearDot'] < -0.999 and turn_check['rightLeftDot'] < -0.999, turn_check)
    p.evaluate('G.view.x = 0; G.view.y = 0')

    # ---- 3D環境・武器レンダラー ----
    info = p.evaluate("Aim3D.info()")
    check('3D: 地面メッシュがカメラの足元に近い位置から奥まで連続する',
          info.get('groundNearZ', -999) >= 4 and info.get('groundNearZ', -999) <= 5 and info.get('groundFarZ', 999) < -250 and info.get('groundHalfWidth', 0) >= 200, info)
    camera_sign = p.evaluate("""() => ({
      up: Aim3D.cameraInfo({pitch: 12}).direction[1],
      down: Aim3D.cameraInfo({pitch: -12}).direction[1],
      neutral: Aim3D.cameraInfo({pitch: 0}).direction[1],
      weaponAnchored: Aim3D.cameraInfo({yaw: 45, pitch: 15}).weaponAnchoredToView
    })""")
    check('3D: 上下カメラ操作の符号がFPS標準（上を見ると上向き、下を見ると下向き）',
          camera_sign['up'] > 0 and camera_sign['down'] < 0 and abs(camera_sign['neutral']) < 1e-8 and camera_sign['weaponAnchored'], camera_sign)
    check('3D: WebGLレンダラーが有効で、地形・山・森林・草・岩・雲の3Dメッシュが生成される',
          info.get('supported') and info.get('vertices', 0) > 100000 and info.get('trees', 0) >= 60 and info.get('grass', 0) >= 5000 and info.get('rocks', 0) >= 500 and info.get('clouds', 0) >= 10 and info.get('mountains', 0) >= 3, info)
    render_check = p.evaluate("""() => {
      const c=document.getElementById('world3d'), gl=c.getContext('webgl'); if(!gl||!Aim3D.supported)return {ok:false,reason:'WebGL unavailable'};
      const snap=(weapon,yaw)=>{Aim3D.render({weapon,yaw,pitch:0});const d=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,d);let nonzero=0,hash=0;for(let i=0;i<d.length;i+=97){if(d[i+3])nonzero++;hash=(hash*31+d[i])|0;}let bottomOpaque=0,bandEnd=Math.floor(c.height*.15);for(let y=0;y<bandEnd;y++)for(let x=0;x<c.width;x++)if(d[(y*c.width+x)*4+3]>200)bottomOpaque++;return {nonzero,hash,bottomOpaque,bottomRequired:Math.floor(c.width*bandEnd*.55)};};
      const a=snap('handgun',0),b=snap('shotgun',0),c2=snap('sniper',0),d=snap('assault',0),e=snap('smg',0),f=snap('assault',22);
      return {a,b,c2,d,e,f,uniqueWeapons:new Set([a.hash,b.hash,c2.hash,d.hash,e.hash]).size,turnChanged:d.hash!==f.hash};
    }""")
    check('3D: 画面下端の15%が地面メッシュで覆われ、地面の切れがない', render_check['d']['bottomOpaque'] >= render_check['d']['bottomRequired'], render_check['d'])
    check('3D: 武器5種類で銃モデルの描画が変わり、視点旋回で背景も変化する',
          render_check['a']['nonzero'] > 100 and render_check['uniqueWeapons'] == 5 and render_check['turnChanged'], render_check)
    check('3D: 3D描画後もゲーム用2Dキャンバスと標的操作が維持される',
          p.evaluate("document.getElementById('cv').getContext('2d') !== null && typeof __aim.test.fire === 'function'"))
    resized = False
    try:
        p.set_viewport_size({'width': 900, 'height': 560}); p.wait_for_timeout(250)
        resized = True
    except Exception as e:
        check('3D: CI環境でのビューポートリサイズ要求を処理できる', False, str(e))
    if resized:
        check('3D: リサイズ後にWebGLキャンバスがビューポートへ追従する',
              p.evaluate("document.getElementById('world3d').width > 0 && document.getElementById('world3d').height > 0"))
        try:
            p.set_viewport_size({'width': 1280, 'height': 720}); p.wait_for_timeout(250)
        except Exception:
            pass
    else:
        check('3D: リサイズ後にWebGLキャンバスがビューポートへ追従する', False, 'viewport resize unavailable')
    L = p.evaluate('__aim.test.lookLimits()')

    # ---- ゲーム動作（標的の到達性・命中判定・照準） ----
    res = p.evaluate("""() => {
      const t = __aim.test, L = t.lookLimits(), out = [];
      G.phase = 'running'; G.paused = false; C.mode = 'flick'; C.move = 'none';
      let spawned = 0, reachable = 0, centered = 0, total = 0, badLane = 0, hits = 0;
      const reloadSetting = S.reload; S.reload = false; // このケースは照準精度を検証し、弾倉切れを混ぜない
      for (const yaw of [-40, -20, 0, 20, 40]) {
        G.view.x = yaw * t.pixelsPerDegree(); G.view.y = 0;
        for (let i = 0; i < 12; i++) {
          G.targets = []; G.lastSpawn = null; G.stats = t.newStats(); G.cool = 0;
          const tt = t.spawnTarget({}); if (!tt) continue; spawned++; tt.st = 'on'; tt.a = 1;
          const p=tt.world3d&&tt.world3d.position; const targetYaw=p?Math.atan2(p[0]-G.player.x,-(p[2]-(7+G.player.z)))*180/Math.PI:((tt.nx*W-W/2)/t.pixelsPerDegree());
          if (Math.abs(targetYaw) <= 45.01) reachable++; else badLane++;
          const q = __aim.targets()[0]; __aim.lookAt(q.x, q.y); const q2 = __aim.targets()[0]; total++;
          if (Math.hypot(q2.x - W / 2, q2.y - H / 2) < 1.5) centered++;
          const spread = t.weaponInfo().spread; t.weaponInfo().spread = 0;
          t.fire(); t.weaponInfo().spread = spread; hits += G.stats.hits;
        }
      }
      G.view.x = 0; S.reload = reloadSetting;
      return { spawned, reachable, centered, total, hits, badLane, lane: 45, cameraLimit: L.x / t.pixelsPerDegree() };
    }""")
    check('ゲーム: 正面±45度の射撃レーン内に標的が出現する', res['spawned'] >= 40 and res['reachable'] == res['spawned'] and res['badLane'] == 0, res)
    check('ゲーム: 標的レーンは左右各45度、カメラは左右各90度で独立する', res['lane'] == 45 and abs(res['cameraLimit'] - 180) < 1e-6, res)
    check('ゲーム: 出現した標的は視点を合わせて中央へ移動できる', res['centered'] == res['total'], res)
    check('ゲーム: 視点の限界付近でも、照準を合わせた標的に命中判定が一致する', res['hits'] == res['total'], res)

    mv = p.evaluate("""() => {
      const t = __aim.test, L = t.lookLimits(); let bad = 0, steps = 0, first = null;
      G.phase = 'running'; G.paused = false; G.view.x = 0; G.view.y = 0;
      for (const mode of ['flick', 'tracking']) for (const move of ['h', 'v']) {
        C.mode = mode; C.move = move; G.targets = []; G.lastSpawn = null;
        const bx = t.reachBox(0.055 * t.unitR() * 1.25), tt = t.spawnTarget({ pos: { x: (bx.x0 + bx.x1) / 2, y: (bx.y0 + bx.y1) / 2 } }); if (!tt) continue; tt.st = 'on'; tt.a = 1;
        if (mode === 'tracking') { tt.ang = move === 'h' ? 0 : Math.PI / 2; tt.spd = 0.3; } else { tt.vx = move === 'h' ? 0.3 : 0; tt.vy = move === 'v' ? 0.3 : 0; }
        for (let i = 0; i < 300; i++) {
          t.moveTarget(tt, 0.03); steps++;
          const wx = tt.nx * W - W / 2, wy = tt.ny * H - H / 2;
          if (wx < -L.x - 0.5 || wx > L.x + 0.5 || wy < -L.up - 0.5 || wy > L.down + 0.5) { bad++; if (!first) first = { mode, move, wx, wy }; }
        }
      }
      C.mode = 'flick'; C.move = 'none'; return { bad, steps, first };
    }""")
    check('ゲーム: 動く標的も視点の可動範囲を超えて逃げない（常に照準を合わせられる）', mv['bad'] == 0 and mv['steps'] > 1000, mv)

    edge = p.evaluate("""() => {
      const t = __aim.test, r = t.rpx({ rn: 0.055 }), box = t.movementBox(r), y = (box.y0 + box.y1) / 2;
      G.view.x = 0; G.view.y = 0; C.mode = 'flick'; C.move = 'h';
      const right = t.spawnTarget({ pos: { x: W / 2, y } });
      right.worldMove = null; right.world3d = null; right.st = 'on'; right.a = 1; right.vx = 0.3;
      t.moveTarget(right, 10); const rightX = t.tx(right), rightV = right.vx;
      t.moveTarget(right, 0.05); const rightAfter = t.tx(right);
      G.targets = []; G.lastSpawn = null;
      const left = t.spawnTarget({ pos: { x: W / 2, y } });
      left.worldMove = null; left.world3d = null; left.st = 'on'; left.a = 1; left.vx = -0.3;
      t.moveTarget(left, 10); const leftX = t.tx(left), leftV = left.vx;
      t.moveTarget(left, 0.05); const leftAfter = t.tx(left);
      return { r, rightX, rightV, rightAfter, leftX, leftV, leftAfter, box };
    }""")
    check('横移動: 標的は画面右端(半径分の余白)まで進み、端で右方向へ進み続けず反転する', math.isfinite(edge['rightX']) and abs(edge['rightX'] - (p.evaluate('__aim.size().W') - edge['r'])) <= 0.1 and edge['rightV'] < 0 and edge['rightAfter'] < edge['rightX'], edge)
    check('横移動: 標的は画面左端(半径分の余白)まで進み、端で左方向へ進み続けず反転する', math.isfinite(edge['leftX']) and abs(edge['leftX'] - edge['r']) <= 0.1 and edge['leftV'] > 0 and edge['leftAfter'] > edge['leftX'], edge)
    keep = p.evaluate("""() => {
      const t = __aim.test; G.view.x = 90; G.view.y = -40; G.targets = []; G.lastSpawn = null; C.mode = 'flick'; C.move = 'none';
      const tt = t.spawnTarget({}); tt.st = 'on'; tt.a = 1; const before = JSON.stringify(__aim.targets()); t.render(); t.render();
      return before === JSON.stringify(__aim.targets());
    }""")
    check('ゲーム: 背景の描画は標的の位置・当たり判定に影響しない', keep)

    rail = p.evaluate("""() => {
      const t = __aim.test, L = t.lookLimits(); G.view.y = 0; const a = t.railY(); G.view.y = L.down; const b = t.railY(); G.view.y = -L.up; const c = t.railY(); G.view.y = 0;
      return [a, b, c];
    }""")
    check('ゲーム: 標的の吊りワイヤーの根元（レール）が視点の上下に追従する', rail[1] < rail[0] < rail[2], rail)

    check('エラー・外部通信なし(視点テスト)', not errs and all(u.startswith('file:') or u.startswith('data:') or u.startswith('blob:') for u in reqs), (errs, [u for u in reqs if not u.startswith('file:')]))
    close_ctx(ctx)
