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
    check('視点: 水平可動範囲はFOV90で左右各90度（合計180度）、上下は画面高さの半分未満',
          abs(L['x'] - 1280) < 1e-6 and 0 < L['up'] <= 720 * 0.4 and 0 < L['down'] <= 720 * 0.4, L)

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
    check('視点: FOV60/90/120でも水平上限は左右各90度、標的レーンは各45度', all(abs(v['camera'] - 90) < 1e-6 and v['lane'] == 45 for v in fov_check), fov_check)

    # ---- 視点の範囲 ----
    v = p.evaluate(MOVE_JS, [40, 0, 400])
    check('視点: 右へ連続して動かしても右端で止まる', abs(v['x'] - L['x']) < 1e-6, v)
    v = p.evaluate(MOVE_JS, [-40, 0, 800])
    check('視点: 左へ連続して動かしても左端で止まる', abs(v['x'] + L['x']) < 1e-6, v)
    v = p.evaluate(MOVE_JS, [0, -40, 400])
    check('視点: 上へ連続して動かしても上限で止まる', abs(v['y'] + L['up']) < 1e-6, v)
    v = p.evaluate(MOVE_JS, [0, 40, 800])
    check('視点: 下へ連続して動かしても下限で止まる', abs(v['y'] - L['down']) < 1e-6, v)
    check('視点: 上限と下限は非対称で、上方向のほうが広い（空を見上げる余地）', L['up'] > L['down'])
    s = st(p)
    check('視点: 限界に達しても照準は画面中央に固定', abs(s['aim']['x'] - 640) < 1e-6 and abs(s['aim']['y'] - 360) < 1e-6, s['aim'])

    p.evaluate('G.view.x = 0; G.view.y = 0')
    mid = p.evaluate(MOVE_JS, [10, 0, 1])['x']
    p.evaluate('G.view.x = %f' % (L['x'] - 20))
    near = p.evaluate(MOVE_JS, [10, 0, 1])['x'] - (L['x'] - 20)
    check('視点: 中央付近は入力どおりに動く', abs(mid - 10) < 1e-6, mid)
    check('視点: 限界付近では移動量が小さくなり、急停止せず滑らかに減速する', 0 < near < 10, near)
    check('視点: 限界の手前でも入力は無視されず、少しずつ端へ近づく', p.evaluate('([a,b]) => { G.view.x = a; for (let i = 0; i < 6; i++) { const e = new MouseEvent("mousemove"); Object.defineProperties(e, { movementX: { value: 10 }, movementY: { value: 0 } }); document.dispatchEvent(e); } return G.view.x > a; }', [L['x'] - 100, 0]))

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
    check('視点: 極端なプログラム入力でも右下の限界に収まる', abs(v['x'] - L['x']) < 1e-6 and abs(v['y'] - L['down']) < 1e-6, v)
    p.evaluate('__aim.lookAt(-1e9, -1e9)')
    v = st(p)['view']
    check('視点: 極端なプログラム入力でも左上の限界に収まる', abs(v['x'] + L['x']) < 1e-6 and abs(v['y'] + L['up']) < 1e-6, v)
    p.evaluate('G.view.x = 5; G.view.y = 6; __aim.test.lookBy(NaN, Infinity)')
    v = st(p)['view']
    check('視点: 数値以外の入力では視点が壊れない', v['x'] == 5 and v['y'] == 6, v)
    p.evaluate('G.view.x = 0; G.view.y = 0')

    # ---- 背景の継ぎ目・隙間 ----
    views = p.evaluate(LIMIT_VIEWS_JS)
    r = p.evaluate(SCAN_JS, views)
    check('背景: 視点の全限界(上下左右・角・範囲外の入力)で背景の端や隙間が露出しない', r['skipped'] >= len(views) and all(g == 0 for g in r['gaps']), r)

    def resized_scan(w, h):
        p.set_viewport_size({'width': w, 'height': h}); p.wait_for_timeout(250)
        views2 = p.evaluate(LIMIT_VIEWS_JS)
        return p.evaluate(SCAN_JS, views2)
    for (w, h) in [(900, 560), (1600, 500), (480, 800)]:
        r = resized_scan(w, h)
        check('背景: %dx%d へリサイズ後も、全限界で隙間・継ぎ目がない' % (w, h), all(g == 0 for g in r['gaps']), r)
    p.evaluate('G.view.x = __aim.test.lookLimits().x; G.view.y = __aim.test.lookLimits().down')
    p.set_viewport_size({'width': 700, 'height': 500}); p.wait_for_timeout(250)
    L2 = p.evaluate('__aim.test.lookLimits()'); v = st(p)['view']
    check('視点: 画面を小さくしても視点が新しい可動範囲に収まる', abs(v['x']) <= L2['x'] + 1e-6 and v['y'] <= L2['down'] + 1e-6 and v['y'] >= -L2['up'] - 1e-6, (v, L2))
    p.set_viewport_size({'width': 1280, 'height': 720}); p.wait_for_timeout(250)
    L = p.evaluate('__aim.test.lookLimits()')

    same = p.evaluate("""() => {
      const t = __aim.test, strip = s => JSON.stringify(s);
      const a = strip(t.buildScene()), b2 = strip(t.buildScene());
      const cv = document.getElementById('cv'), c = cv.getContext('2d'); G.shake = 0; G.view.x = 120; G.view.y = -50;
      const hash = () => { t.render(); const d = c.getImageData(0, 0, cv.width, cv.height).data; let h = 0; for (let i = 0; i < d.length; i += 7) h = (h * 31 + d[i]) | 0; return h; };
      const h1 = hash(), h2 = hash();
      return { scene: a === b2, frame: h1 === h2 };
    }""")
    check('背景: 景色は固定シードで毎回同じ形状（再生成してもちらつかない）', same['scene'], same)
    check('背景: 同じ視点なら描画結果が毎フレーム同一（ちらつきがない）', same['frame'], same)

    jump = p.evaluate("""() => {
      const t = __aim.test, L = t.lookLimits(), cv = document.getElementById('cv'), c = cv.getContext('2d'); G.shake = 0; G.targets = []; G.view.y = 0;
      let prev = null, worst = 0;
      for (let x = -L.x; x <= L.x; x += 10) {
        G.view.x = x; t.render(); const d = c.getImageData(0, 0, cv.width, cv.height).data;
        if (prev) { let s = 0, n = 0; for (let i = 0; i < d.length; i += 40) { s += Math.abs(d[i] - prev[i]) + Math.abs(d[i + 1] - prev[i + 1]) + Math.abs(d[i + 2] - prev[i + 2]); n += 3; } worst = Math.max(worst, s / n); }
        prev = d.slice();
      }
      return worst;
    }""")
    check('背景: 視点を横へ動かしても、フレーム間で瞬間移動・色の不連続が起きない', jump < 6, jump)

    # ---- 空・地面・奥行き ----
    px = p.evaluate("""() => {
      const t = __aim.test, cv = document.getElementById('cv'), c = cv.getContext('2d'); G.shake = 0; G.targets = []; G.view.x = 0; G.view.y = 0; t.render();
      const at = (x, y) => Array.from(c.getImageData(x, y, 1, 1).data);
      const rows = vy => { G.view.y = vy; t.render(); const d = c.getImageData(30, 0, 1, cv.height).data; let sky = 0; for (let y = 0; y < cv.height; y++) { const r = d[y * 4], b = d[y * 4 + 2]; if (b > r + 8) sky++; } return sky; };
      const L = t.lookLimits(); G.view.y = 0; t.render();
      const hz = t.getScene().hz;
      const out = { top: at(640, 8), ground: at(640, 700), hz, up: rows(-L.up), mid: rows(0), down: rows(L.down), hy: [hz + L.up, hz, hz - L.down] };
      G.view.y = 0; return out;
    }""")
    check('空と地面: 上部は青みのある空、下部は緑〜茶の地面で一目で区別できる', px['top'][2] > px['top'][0] + 12 and px['ground'][0] >= px['ground'][2], px)
    check('空と地面: 地平線が画面内に存在する', 0 < px['hz'] < 720, px['hz'])
    check('空と地面: 上を向くほど空が多く、下を向くほど地面が多く見える', px['up'] > px['mid'] > px['down'], (px['up'], px['mid'], px['down']))
    check('空と地面: 地平線の画面位置が視点の上下に一致して動く', px['hy'][0] > px['hy'][1] > px['hy'][2], px['hy'])

    par = p.evaluate('__aim.test.PAR')
    check('奥行き: 層ごとの移動比が 遠景<中景<近景<地面 の順（視差）', par['cloud'] < par['far'] < par['near'] < par['mid'] < par['ground'] == 1, par)
    scene = p.evaluate("""() => { const s = __aim.test.getScene(); return { k: s.K, sw: s.sw, trees: s.trees.length, marks: s.marks.map(m => m.t), pillars: s.pillars.length, clouds: s.clouds.length }; }""")
    check('奥行き: 左右の向きを見分ける目印（塔・旗・鉄塔・格納庫）と柱がある', set(scene['marks']) == {'tower', 'flag', 'mast', 'hangar'} and scene['pillars'] >= 3, scene)
    dens = p.evaluate("""() => { const s = __aim.test.getScene(); const ys = z => s.hz + s.K / z; return [ys(10) - ys(20), ys(100) - ys(110)]; }""")
    check('奥行き: 地面の横線は奥へ行くほど間隔が詰まる（遠近法）', dens[0] > dens[1] * 5, dens)

    # ---- ゲーム動作（標的の到達性・命中判定・照準） ----
    res = p.evaluate("""() => {
      const t = __aim.test, L = t.lookLimits(), out = [];
      G.phase = 'running'; G.paused = false; C.mode = 'flick'; C.move = 'none';
      let spawned = 0, reachable = 0, centered = 0, total = 0, badLane = 0, hits = 0;
      for (const yaw of [-40, -20, 0, 20, 40]) {
        G.view.x = yaw * t.pixelsPerDegree(); G.view.y = 0;
        for (let i = 0; i < 12; i++) {
          G.targets = []; G.lastSpawn = null; G.stats = t.newStats(); G.cool = 0;
          const tt = t.spawnTarget({}); if (!tt) continue; spawned++; tt.st = 'on'; tt.a = 1;
          const targetYaw = t.targetYawDegrees(tt);
          if (Math.abs(targetYaw) <= 45.01) reachable++; else badLane++;
          const q = __aim.targets()[0]; __aim.lookAt(q.x, q.y); const q2 = __aim.targets()[0]; total++;
          if (Math.hypot(q2.x - W / 2, q2.y - H / 2) < 1.5) centered++;
          t.fire(); hits += G.stats.hits;
        }
      }
      G.view.x = 0;
      return { spawned, reachable, centered, total, hits, badLane, lane: 45, cameraLimit: L.x / t.pixelsPerDegree() };
    }""")
    check('ゲーム: 正面±45度の射撃レーン内に標的が出現する', res['spawned'] >= 40 and res['reachable'] == res['spawned'] and res['badLane'] == 0, res)
    check('ゲーム: 標的レーンは左右各45度、カメラは左右各90度で独立する', res['lane'] == 45 and abs(res['cameraLimit'] - 90) < 1e-6, res)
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
      const right = t.spawnTarget({ pos: { x: W / 2, y } }); right.st = 'on'; right.a = 1; right.vx = 0.3;
      t.moveTarget(right, 10); const rightX = t.tx(right), rightV = right.vx;
      t.moveTarget(right, 0.05); const rightAfter = t.tx(right);
      const left = t.spawnTarget({ pos: { x: W / 2, y } }); left.st = 'on'; left.a = 1; left.vx = -0.3;
      t.moveTarget(left, 10); const leftX = t.tx(left), leftV = left.vx;
      t.moveTarget(left, 0.05); const leftAfter = t.tx(left);
      return { r, rightX, rightV, rightAfter, leftX, leftV, leftAfter, box };
    }""")
    check('横移動: 標的は画面右端(半径分の余白)まで進み、端で右方向へ進み続けず反転する', math.isfinite(edge['rightX']) and abs(edge['rightX'] - (p.evaluate('__aim.size().W') - edge['r'])) <= 0.1 and edge['rightV'] < 0 and edge['rightAfter'] < edge['rightX'], edge)
    check('横移動: 標的は画面左端(半径分の余白)まで進み、端で左方向へ進み続けず反転する', math.isfinite(edge['leftX']) and abs(edge['leftX'] - edge['r']) <= 0.1 and edge['leftV'] > 0 and edge['leftAfter'] > edge['leftX'], edge)
    scene_detail = p.evaluate("""() => { const s = __aim.test.getScene(); return { gravel: s.gravel.length, tufts: s.groundTufts.length, trees: s.trees.length, clouds: s.clouds.length }; }""")
    check('環境: 地面に砂利粒子と草の描画データが十分に生成される', scene_detail['gravel'] >= 2000 and scene_detail['tufts'] >= 2000, scene_detail)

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
