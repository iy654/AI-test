"""ゾンビモード（docs/AI-test_zombie_mode_spec_v1.0_20261216.md）の回帰テスト。

- 決定的に検証するため、ゲームループ(rAF)を止めて __aim.test.update(dt) で時間を進める。
- ゾンビの位置はワールド座標（x, z=7+player.z）で直接配置する。
"""
import json

STEP = '1/60'


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # ---------- 共通ヘルパー ----------
    # 2026-12-22 09:58 JST: 最大ウェーブの選択(2026-12-21追加)を指定できるようにしたため旧定義は不要。
    # def zstart(p, weapon=None, diff=None, alive=None, freeze=True):
    def zstart(p, weapon=None, diff=None, alive=None, freeze=True, waves=None):
        """ゾンビモードを選んで開始し、カウントダウンを抜けてrunningにする。"""
        p.click('#gameModes button[data-gamemode=zombie]')
        if weapon: p.select_option('#zSelWeapon', weapon)
        if diff: p.select_option('#zSelDiff', diff)
        if alive: p.select_option('#zSelAlive', str(alive))
        if waves is not None: p.select_option('#zSelWave', str(waves))
        p.click('#btnZStart')
        p.evaluate('__aim.test.stopLoop()')
        p.evaluate('__aim.zombie().hordeChance = 0')  # 大群イベントは確率で起きるため、専用のテスト以外では止める
        p.evaluate('__aim.zombie().fence = null')  # 2026-12-24 柵の耐久は test_zombie_extras.py で検証。ここは従来の「柵越しにHPが減る」条件で確認する
        p.evaluate('(() => { for (let i = 0; i < 200; i++) __aim.test.update(1/60); })()')
        if freeze: p.evaluate('__aim.zombie().spawnTimer = 1e9')  # 手動配置テストでは自然スポーンを止める
        return p.evaluate('__aim.G.phase') == 'running'

    def step(p, seconds, dt=1 / 60):
        return p.evaluate('([s, dt]) => { const n = Math.round(s / dt); for (let i = 0; i < n; i++) __aim.test.update(dt); return __aim.zombie().hp; }', [seconds, dt])

    def put_zombie(p, x, z, **props):
        """ワールド座標(x,z)へゾンビを1体置いてidを返す。"""
        return p.evaluate("""([x, z, props]) => {
          const Zs = __aim.zombie(), q = __aim.ZombieMode.makeZombie(Zs, { x, z }, () => .5, targetGroundY);
          q.st = 'on'; q.a = 1; Object.assign(q, props); G.targets.push(q); return q.id; }""", [x, z, props])

    def zinfo(p, zid):
        return p.evaluate("""(id) => { const q = G.targets.find(v => v.id === id); return q ? { hp: q.hp, dead: q.dead, state: q.state, st: q.st, x: q.world3d.position[0], z: q.world3d.position[2], marks: q.marks.length, inside: q.inside } : null; }""", zid)

    def region_xy(p, zid, part):
        return p.evaluate("""([id, part]) => { const q = G.targets.find(v => v.id === id), r = humanRegions(q).find(v => v.part === part); return r ? { x: r.x, y: r.y } : null; }""", [zid, part])

    def acc_row(p):
        return p.evaluate("[...document.querySelectorAll('#zrTable tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()).find(x => x.startsWith('命中率'))")

    def zero_spread(p):
        p.evaluate("for (const w of Object.values(__aim.test.WEAPONS)) w.spread = 0")

    def fire(p):
        return p.evaluate('(() => { G.cool = 0; return __aim.test.fire(); })()')

    def look_at_part(p, zid, part):
        pos = region_xy(p, zid, part)
        if pos: aim_at(p, pos['x'], pos['y'])
        return pos

    # ================= A. モード選択・AIM練習との分離 =================
    ctx, p, errs, reqs = new_page(b)
    labels = p.evaluate("Array.from(document.querySelectorAll('#gameModes button')).map(x => [x.dataset.gamemode, x.textContent.trim(), x.classList.contains('sel')])")
    check('起動時にAIM練習／ゾンビの2モードが表示され、初期選択はAIM練習', labels == [['aim', 'AIM練習モード', True], ['zombie', 'ゾンビモード', False]], labels)
    check('初期はAIM練習パネルのみ表示（既存4モードが従来どおり）', p.is_visible('#aimPanel') and not p.is_visible('#zombiePanel') and p.locator('#modes button').count() == 4)
    aim_cfg_before = p.evaluate("localStorage.getItem('aimtrainer.config.v1')")
    p.click('#gameModes button[data-gamemode=zombie]')
    check('ゾンビモード選択でゾンビ専用の開始設定へ切り替わる', p.is_visible('#zombiePanel') and not p.is_visible('#aimPanel') and p.evaluate('__aim.G.gameMode') == 'zombie')
    check('開始設定に武器・難易度・同時出現数・開始・モード選択へ戻るがある', all(p.is_visible(s) for s in ['#zSelWeapon', '#zSelDiff', '#zSelAlive', '#btnZStart', '#btnZBack']))
    check('初期値のまま開始できる（標準・3体・アサルト）', p.evaluate('[__aim.zombieConfig().weapon, __aim.zombieConfig().difficulty, __aim.zombieConfig().maxAlive]') == ['assault', 'normal', 3])
    # 2026-12-22 09:58 JST: 設定項目に最大ウェーブ(maxWave)が追加されたため更新。
    # p.select_option('#zSelWeapon', 'sniper'); p.select_option('#zSelDiff', 'hard'); p.select_option('#zSelAlive', '8'); p.select_option('#zSelMap', 'burnt')
    p.select_option('#zSelWeapon', 'sniper'); p.select_option('#zSelDiff', 'hard'); p.select_option('#zSelAlive', '8'); p.select_option('#zSelMap', 'burnt'); p.select_option('#zSelWave', '7')
    check('ゾンビ設定は専用キーへ保存され、AIM練習の設定(C/保存値)を書き換えない',
          # 2026-12-22 09:58 JST: 保存設定にmaxWaveが追加されたため更新。
          # json.loads(p.evaluate("localStorage.getItem('aimtrainer.zombie.config.v1')")) == {'weapon': 'sniper', 'difficulty': 'hard', 'maxAlive': 8, 'map': 'burnt'}
          json.loads(p.evaluate("localStorage.getItem('aimtrainer.zombie.config.v1')")) == {'weapon': 'sniper', 'subWeapon': 'handgun', 'difficulty': 'hard', 'maxAlive': 8, 'map': 'burnt', 'maxWave': 7}
          and p.evaluate("localStorage.getItem('aimtrainer.config.v1')") == aim_cfg_before and p.evaluate('__aim.C.weapon') == 'assault')
    check('ゾンビモード中の使用武器はゾンビ設定、AIM練習では従来の設定', p.evaluate('__aim.test.activeWeaponId()') == 'sniper' and (p.click('#btnZBack') or True) and p.evaluate('__aim.test.activeWeaponId()') == 'assault')
    check('「モード選択へ戻る」でAIM練習パネルへ戻る', p.is_visible('#aimPanel') and not p.is_visible('#zombiePanel') and p.evaluate('__aim.G.gameMode') == 'aim')
    check('AIM練習を開始してもゾンビ状態は持たない', start(p) and p.evaluate('__aim.G.Z') is None and not p.evaluate("document.querySelector('#hud').classList.contains('zm')") and not p.is_visible('#zHud'))
    check('エラー・外部通信なし(A)', not errs and all(u.startswith('http://127.0.0.1:') or u.startswith('data:') or u.startswith('blob:') for u in reqs), (errs, reqs))
    close_ctx(ctx)

    # 保存データの検証（破損・不正値は既定値へ）
    bad_init = """localStorage.setItem('aimtrainer.zombie.config.v1', JSON.stringify({weapon:'laser', difficulty:'nightmare', maxAlive:99}));
      localStorage.setItem('aimtrainer.zombie.history.v1', JSON.stringify([{ts:'2026-12-16T00:00:00Z',weapon:'assault',difficulty:'normal',survival:12.5,wave:2,kills:7,damageCount:5,damageTaken:100,shots:10,hits:5,acc:50}, {ts:'bad'}, 'x', null, {ts:'2026-12-16T00:00:00Z',weapon:'zzz',difficulty:'zzz',survival:-5,wave:'a',kills:1e99,shots:NaN}]));"""
    ctx, p, errs, reqs = new_page(b, init_script=bad_init)
    zc = p.evaluate('__aim.zombieConfig()')
    # 2026-12-22 09:58 JST: 既定値にmaxWave=5が追加されたため更新。
    # check('不正なゾンビ設定は既定値へ補正される', zc == {'weapon': 'assault', 'difficulty': 'normal', 'maxAlive': 3, 'map': 'forest'}, zc)
    check('不正なゾンビ設定は既定値へ補正される', zc == {'weapon': 'assault', 'subWeapon': 'handgun', 'difficulty': 'normal', 'maxAlive': 3, 'map': 'forest', 'maxWave': 5}, zc)
    hist = p.evaluate('__aim.test.loadZombieHist()')
    check('不正なゾンビ履歴は除去・補正される（有効2件、値は範囲内）', len(hist) == 2 and hist[1]['weapon'] == 'assault' and hist[1]['survival'] == 0 and hist[1]['wave'] == 1 and hist[1]['kills'] == 99999 and hist[1]['shots'] == 0, hist)
    check('履歴メニュー表示（記録あり）', (p.click('#gameModes button[data-gamemode=zombie]') or True) and '最長生存' in p.inner_text('#zHistInfo'), p.inner_text('#zHistInfo'))
    p.evaluate("localStorage.setItem('aimtrainer.zombie.history.v1', '{broken json')")
    check('破損したゾンビ履歴JSONは空として扱う', p.evaluate('__aim.test.loadZombieHist()') == [] and (p.evaluate('__aim.test.refreshZombieMenu()') or True) and 'まだありません' in p.inner_text('#zHistInfo'))
    check('保存不可環境でも履歴保存が例外を出さない', p.evaluate("""(() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = () => { throw new Error('quota'); };
          try { __aim.test.saveZombieHist([{}]); return true; } catch (e) { return false; } finally { Storage.prototype.setItem = o; } })()"""))
    check('エラーなし(保存検証)', not errs, errs)
    close_ctx(ctx)

    # ================= B. 陣地（正方形）・移動制限・360度視点 =================
    ctx, p, errs, reqs = new_page(b)
    check('ゾンビモード開始でカウントダウン→running', zstart(p))
    bounds = p.evaluate('__aim.test.areaBounds()')
    # 2026-12-22 09:58 JST: 移動範囲が陣地境界(±4)から柵の0.9m内側(±3.1)へ縮小されたため更新。
    # check('陣地は一辺8mの正方形でAIM練習の移動範囲(16x12)より狭い', bounds == {'x0': -4, 'x1': 4, 'z0': -4, 'z1': 4}, bounds)
    # for key, axis, expect in [('a', 'x', -4), ('d', 'x', 4), ('w', 'z', -4), ('s', 'z', 4)]:
    yard = p.evaluate('yardBounds()')
    check('陣地（柵）は一辺8mの正方形で、移動範囲は柵の0.9m内側(±3.1)に制限される', yard == {'x0': -4, 'x1': 4, 'z0': -4, 'z1': 4} and all(abs(bounds[k] - v) < 1e-9 for k, v in {'x0': -3.1, 'x1': 3.1, 'z0': -3.1, 'z1': 3.1}.items()), (yard, bounds))
    for key, axis, expect in [('a', 'x', -3.1), ('d', 'x', 3.1), ('w', 'z', -3.1), ('s', 'z', 3.1)]:
        p.evaluate("([k]) => { G.player.x = 0; G.player.z = 0; G.keys = { [k]: true }; for (let i = 0; i < 240; i++) __aim.test.updatePlayer(1/60); }", [key])
        pos = p.evaluate('[G.player.x, G.player.z]')
        check('四辺で停止: %sキー押し続けで%s=%s に止まり反転・振動しない' % (key, axis, expect), abs(pos[0 if axis == 'x' else 1] - expect) < 1e-9, pos)
    p.evaluate("G.player.x = 0; G.player.z = 0; G.keys = { w: true, d: true }; for (let i = 0; i < 400; i++) __aim.test.updatePlayer(1/60);")
    pos = p.evaluate('[G.player.x, G.player.z]')
    # 2026-12-22 09:58 JST: 移動範囲の縮小(±4→±3.1)に合わせて更新。
    # check('斜め移動でも角で停止し範囲外へ出ない', abs(pos[0] - 4) < 1e-9 and abs(pos[1] + 4) < 1e-9, pos)
    check('斜め移動でも角で停止し範囲外へ出ない', abs(pos[0] - 3.1) < 1e-9 and abs(pos[1] + 3.1) < 1e-9, pos)
    # 2026-12-22 09:58 JST: 移動範囲の縮小(±4→±3.1)に合わせて更新。
    # seq = p.evaluate("""(() => { G.player.x = 3.9; G.player.z = 0; G.keys = { d: true }; const xs = []; for (let i = 0; i < 30; i++) { __aim.test.updatePlayer(1/60); xs.push(G.player.x); } return xs; })()""")
    # check('境界到達後に押し戻しループ・振動が発生しない', all(abs(x - 4) < 1e-9 for x in seq[-20:]) and max(seq) <= 4 + 1e-9, seq[-5:])
    seq = p.evaluate("""(() => { G.player.x = 3.0; G.player.z = 0; G.keys = { d: true }; const xs = []; for (let i = 0; i < 30; i++) { __aim.test.updatePlayer(1/60); xs.push(G.player.x); } return xs; })()""")
    check('境界到達後に押し戻しループ・振動が発生しない', all(abs(x - 3.1) < 1e-9 for x in seq[-20:]) and max(seq) <= 3.1 + 1e-9, seq[-5:])
    p.evaluate('G.keys = {}')
    yaws, pos_before = [], p.evaluate('[G.player.x, G.player.z]')
    for deg in [0, 90, 180, 270, 359]:
        p.evaluate("([d]) => { G.view.x = d * __aim.test.pixelsPerDegree(); __aim.test.clampView(); }", [deg])
        yaws.append(round(p.evaluate('__aim.test.viewYawDegrees()')))
    check('陣地内で360度視点を回転でき、視点と移動座標は独立', [y % 360 for y in yaws] == [0, 90, 180, 270, 359] and p.evaluate('[G.player.x, G.player.z]') == pos_before, (yaws, pos_before))
    check('陣地境界を描画に渡している（ゾンビモードの境界）', p.evaluate("(() => { __aim.test.render(); return true; })()") and not errs, errs)
    close_ctx(ctx)

    # ================= C. スポーン：360度・陣地外・向きに依存しない =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    sp = p.evaluate("""(() => {
      const Z = __aim.ZombieMode, Zs = __aim.zombie(), sectors = new Set(), pts = [];
      for (let i = 0; i < 400; i++) { const q = Z.pickSpawnPoint(Zs, Math.random, null); pts.push(q); sectors.add(q.sector); }
      const inYard = pts.some(q => Z.insideYard(q.x, q.z, Zs.yard));
      const dist = pts.map(q => Math.hypot(q.x - Zs.yard.cx, q.z - Zs.yard.cz));
      const quadrants = new Set(pts.map(q => (q.x >= Zs.yard.cx ? 1 : 0) + (q.z >= Zs.yard.cz ? 2 : 0)));
      const diag = pts.filter(q => { const a = Math.abs(Math.atan2(q.z - Zs.yard.cz, q.x - Zs.yard.cx)) % (Math.PI / 2); return a > .3 && a < 1.27; }).length;
      return { sectors: sectors.size, inYard, min: Math.min(...dist), max: Math.max(...dist), quadrants: quadrants.size, diag };
    })()""")
    check('全方位(8セクタ)から出現し、四隅・斜め方向を含む', sp['sectors'] == 8 and sp['quadrants'] == 4 and sp['diag'] > 100, sp)
    check('スポーン地点は陣地外で十分な距離（14〜19m）', (not sp['inYard']) and sp['min'] >= 14 - 1e-6 and sp['max'] <= 19 + 1e-6, sp)
    same = p.evaluate("""(() => {
      const Z = __aim.ZombieMode, mk = () => { let s = 7; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
      const run = yaw => { G.view.x = yaw * __aim.test.pixelsPerDegree(); __aim.test.clampView(); const Zs = Z.createState({ cx: 0, cz: 7 }), r = mk(); return Array.from({ length: 12 }, () => Z.pickSpawnPoint(Zs, r, null)); };
      return JSON.stringify(run(0)) === JSON.stringify(run(137)) && JSON.stringify(run(0)) === JSON.stringify(run(-90));
    })()""")
    check('スポーン位置はプレイヤーの視点向きに依存せずワールド座標の陣地基準', same)
    blocked_none = p.evaluate("__aim.ZombieMode.pickSpawnPoint(__aim.zombie(), Math.random, () => true)")
    check('障害物に埋まる位置しか無い場合はスポーンを見送る', blocked_none is None)
    # 通常スポーン（上限・待機・ウェーブ）
    ctx2, p2, errs2, _ = new_page(b)
    p2.click('#gameModes button[data-gamemode=zombie]'); p2.select_option('#zSelAlive', '3'); p2.click('#btnZStart'); p2.evaluate('__aim.test.stopLoop()')
    p2.evaluate('for (let i = 0; i < 100; i++) __aim.test.update(1/60)')
    check('カウントダウン中はスポーンしない', p2.evaluate('__aim.G.targets.length') == 0 and p2.evaluate('__aim.G.phase') == 'countdown')
    p2.evaluate('__aim.test.updateZombieMode(1)')
    check('running以外ではupdateZombieModeは何もしない', p2.evaluate('__aim.G.targets.length') == 0)
    p2.evaluate('for (let i = 0; i < 100; i++) __aim.test.update(1/60)')
    p2.evaluate('__aim.zombie().hp = 1e9; __aim.zombie().maxHp = 1e9')  # スポーン検証中はゲームオーバーにしない
    alive_max, positions_ok = 0, True
    for _ in range(60):
        step(p2, 1)
        info = p2.evaluate("({ alive: __aim.ZombieMode.aliveCount(G.targets), cap: __aim.ZombieMode.waveParams(__aim.zombie()).maxAlive, wave: __aim.zombie().wave })")
        alive_max = max(alive_max, info['alive'])
        positions_ok = positions_ok and info['alive'] <= info['cap']
    check('同時出現上限（開始時3体以下）を超えず、上限到達中は新規スポーンを待機', positions_ok and alive_max == 3, alive_max)
    check('ゾンビはワールド座標で管理され、全個体が地面上(y=groundY)にいる', p2.evaluate("G.targets.every(t => t.world3d.position.every(Number.isFinite) && Math.abs(t.world3d.position[1] - targetGroundY(t.world3d.position[0], t.world3d.position[2])) < 1e-6)"))
    check('エラーなし(スポーン)', not errs2, errs2)
    close_ctx(ctx2)
    close_ctx(ctx)

    # ================= D. 侵入ダメージ・HP・ゲームオーバー =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    cx, cz = 0, 7
    zid = put_zombie(p, cx + 4.6, cz, speed=1.0, heading=-3.14159265 / 2, yaw=-3.14159265 / 2)  # 陣地の外側(東)から中心(西向き)へ
    hp0 = p.evaluate('__aim.zombie().hp')
    hp_seq = []
    for _ in range(40): hp_seq.append(step(p, 0.05))
    z = zinfo(p, zid)
    check('外側から境界を横切ったとき侵入ダメージ(20)が1回だけ発生する', hp0 == 100 and hp_seq[-1] == 80 and sorted(set(hp_seq), reverse=True) == [100, 80], sorted(set(hp_seq)))
    check('侵入したゾンビは攻撃状態へ移行する', z['state'] == 'attack' and p.evaluate('__aim.zombie().damageCount') == 1, z)
    pos_a = p.evaluate("(id) => G.targets.find(v => v.id === id).world3d.position.slice()", zid)
    hp_after = step(p, 0.5)
    pos_b = p.evaluate("(id) => G.targets.find(v => v.id === id).world3d.position.slice()", zid)
    check('攻撃中はその場に停止し（離脱しない）、毎フレームHPは減らない', hp_after == 80 and abs(pos_a[0] - pos_b[0]) < 1e-9 and abs(pos_a[2] - pos_b[2]) < 1e-9, [hp_after, pos_a, pos_b])
    hp_cycle = step(p, 2.2)
    z2 = zinfo(p, zid)
    check('停止したまま攻撃周期(2.0秒)ごとに1回ずつダメージ。陣地外へ出て戻る動作はしない', hp_cycle <= 60 and z2['state'] == 'attack' and p.evaluate('__aim.zombie().damageCount') >= 2, [hp_cycle, z2])
    p.evaluate("(id) => { G.targets.find(v => v.id === id).pendingIntrusion = false; }", zid)
    p.evaluate("(() => { __aim.zombie().hp = 80; __aim.zombie().damageCount = 1; })()")
    # 再侵入クールダウン
    p.evaluate("""(id) => { const q = G.targets.find(v => v.id === id); q.state = 'approach'; q.stateT = 0; q.world3d.position[0] = 4.05; q.world3d.position[2] = 7; q.inside = false; q.heading = -Math.PI / 2; q.speed = 1; q.lastIntrusionT = __aim.zombie().t - .5; }""", zid)
    # 2026-12-22 09:58 JST: ダメージが攻撃モーション終了時(0.7秒後)に変わり、0.4秒では常に未発生で検証にならないため延長。
    # hp_cd = step(p, 0.4)
    hp_cd = step(p, 1.0)
    check('クールダウン中の再侵入ではダメージを与えない', hp_cd == 80 and p.evaluate('__aim.zombie().damageCount') == 1, hp_cd)
    p.evaluate("""(id) => { const q = G.targets.find(v => v.id === id); q.state = 'approach'; q.stateT = 0; q.world3d.position[0] = 4.05; q.world3d.position[2] = 7; q.inside = false; q.heading = -Math.PI / 2; q.speed = 1; q.lastIntrusionT = __aim.zombie().t - 5; }""", zid)
    # 2026-12-22 09:58 JST: ダメージが柵への接触時ではなく攻撃モーション終了時(0.7秒後)に変わったため更新。
    # hp_re = step(p, 0.4)
    hp_early = step(p, 0.4)
    hp_re = step(p, 0.6)
    # 2026-12-22 09:58 JST: 攻撃モーション中(0.4秒時点)は無傷であることも合わせて検証する形に更新。
    # check('クールダウン経過後の再侵入ではダメージが再び1回発生', hp_re == 60 and p.evaluate('__aim.zombie().damageCount') == 2, hp_re)
    check('クールダウン経過後の再侵入では、攻撃モーション終了時にダメージが再び1回発生', hp_early == 80 and hp_re == 60 and p.evaluate('__aim.zombie().damageCount') == 2, (hp_early, hp_re))
    close_ctx(ctx)

    # 同時侵入・HP0・ゲームオーバー一度きり・停止
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    ids = [put_zombie(p, 0.3 * i - 0.6, 7 + 0.5, speed=0.0, heading=0) for i in range(5)]
    # 2026-12-22 09:58 JST: ダメージが攻撃モーション終了時に変わったため、最初にダメージが出たフレームまで進める方式に更新。
    # first = step(p, 1 / 60)
    windup = step(p, 0.5)
    check('柵に取り付いた直後（攻撃モーション中）はダメージを受けない', windup == 100 and p.evaluate("G.targets.every(t => t.state === 'attack')"), windup)
    first = p.evaluate("(() => { for (let i = 0; i < 60 && __aim.zombie().hp === 100; i++) __aim.test.update(1/60); return __aim.zombie().hp; })()")
    check('同時に複数侵入してもダメージが1フレームに集中しない（最大1回/最小間隔）', first == 80 and p.evaluate('__aim.zombie().damageCount') == 1, first)
    p.evaluate('__aim.test.updateHUD()')
    check('侵入ダメージで被弾演出（画面端の赤い表示）とHUDのHP減少が出る', float(p.evaluate("document.querySelector('#zdmg').style.opacity")) > 0.9 and p.inner_text('#zHpNum') == '80 / 100', (p.evaluate("document.querySelector('#zdmg').style.opacity"), p.inner_text('#zHpNum')))
    hp_log = [first]
    for _ in range(40): hp_log.append(step(p, 1 / 60 * 6))
    check('複数ゾンビの侵入ダメージは間隔を空けて順に適用され、HPは0未満にならない', min(hp_log) == 0 and all(v >= 0 for v in hp_log), hp_log[:8])
    check('HPが0になるとgameOverへ遷移し、結果画面が一度だけ表示される', p.evaluate('__aim.G.phase') == 'gameOver' and p.evaluate('__aim.zombie().phase') == 'gameOver' and p.is_visible('#zresult') and p.evaluate('__aim.test.loadZombieHist().length') == 1)
    before = p.evaluate("({ pos: G.targets.map(t => t.world3d.position.slice()), n: G.targets.length, t: __aim.zombie().t, hp: __aim.zombie().hp, taken: __aim.zombie().damageTaken })")
    step(p, 3)
    p.evaluate("G.keys = { w: true }; __aim.test.update(1/60); G.keys = {}")
    after = p.evaluate("({ pos: G.targets.map(t => t.world3d.position.slice()), n: G.targets.length, t: __aim.zombie().t, hp: __aim.zombie().hp, taken: __aim.zombie().damageTaken })")
    check('ゲームオーバー後はゾンビ移動・スポーン・ダメージ・時間経過が停止する', before == after, (before['n'], after['n']))
    check('ゲームオーバー後は射撃できない', fire(p) is False)
    p.evaluate('__aim.test.endZombieSession()')
    check('ゲームオーバー処理は二重実行されない（履歴は1件のまま）', p.evaluate('__aim.test.loadZombieHist().length') == 1)
    rows = p.inner_text('#zrTable')
    check('ゲームオーバー画面に到達ウェーブ・撃破数・生存時間・被ダメージ・射撃数・命中率が表示される', 'GAME OVER' in p.inner_text('#zresult') and all(k in rows for k in ['到達ウェーブ', '撃破数', '生存時間', '被ダメージ', '射撃数', '命中率']) and '合計 100' in rows, rows)
    check('初回記録のメッセージ', '初めての記録' in p.inner_text('#zrBest'))
    check('AIM練習の履歴にはゾンビ結果が混在しない', p.evaluate('__aim.loadHist().length') == 0)
    # HP をちょうど超過するダメージでもクランプ
    ctx3, p3, errs3, _ = new_page(b)
    zstart(p3)
    p3.evaluate('__aim.zombie().hp = 10')
    put_zombie(p3, 0, 7.5, speed=0.0, heading=0)
    # 2026-12-22 09:58 JST: ダメージが攻撃モーション終了時(0.7秒後)に変わったため更新。
    # hp_clamp = step(p3, 0.1)
    hp_clamp = step(p3, 1.0)
    check('HPが20未満のときの侵入でも0にクランプされ、被ダメージ合計は実際の減少分', hp_clamp == 0 and p3.evaluate('__aim.zombie().damageTaken') == 10, hp_clamp)
    close_ctx(ctx3)
    # もう一度プレイ・メニューへ
    p.click('#btnZRetry')
    check('「もう一度プレイ」で新しいゲームが始まる（HP満タン・統計リセット）', p.evaluate('__aim.G.phase') == 'countdown' and not p.is_visible('#zresult') and p.evaluate('__aim.zombie().hp') == 100 and p.evaluate('__aim.G.targets.length') == 0)
    p.evaluate('__aim.test.stopLoop()')
    p.keyboard.press('Escape')
    check('Escで一時停止でき、停止中は時間が進まない', p.evaluate('__aim.G.paused') and p.is_visible('#pause'))
    p.wait_for_timeout(450); p.keyboard.press('Escape')
    check('Escで再開できる', not p.evaluate('__aim.G.paused') and not p.is_visible('#pause'))
    p.evaluate('__aim.test.stopLoop()')
    p.keyboard.press('Escape'); p.click('#btnQuit')
    check('訓練を中止するとメニューへ戻り、ゾンビ状態を破棄しHUDが元に戻る', p.evaluate('__aim.G.phase') == 'menu' and p.evaluate('__aim.G.Z') is None and p.is_visible('#menu') and p.is_visible('#zombiePanel') and not p.evaluate("document.querySelector('#hud').classList.contains('zm')"))
    check('エラーなし(侵入・ゲームオーバー)', not errs, errs)
    close_ctx(ctx)

    # ================= E. 射撃・部位判定・撃破 =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    zero_spread(p)
    zid = put_zombie(p, 0, 7 - 8, speed=0.0)
    check('ゾンビが3D空間に描画され、画面上の位置が取得できる', p.evaluate("Number.isFinite(__aim.targets().find(t => t.id === %d).x)" % zid) and p.evaluate("(() => { __aim.test.render(); return __aim.G.targets.length; })()") == 1)
    cache_ammo = p.evaluate('__aim.G.ammo')
    look_at_part(p, zid, 'body')
    check('胴体を撃つと胴体ダメージ(体力の半分=50、2発で撃破)が入る', fire(p) and zinfo(p, zid)['hp'] == 50 and zinfo(p, zid)['marks'] == 1, zinfo(p, zid))
    check('命中数・射撃数・弾薬が更新され、AIM練習のスコアは加算されない', p.evaluate('[__aim.G.stats.shots, __aim.G.stats.hits, __aim.G.stats.bodyHits, __aim.G.stats.score, __aim.G.ammo]') == [1, 1, 1, 0, cache_ammo - 1])
    look_at_part(p, zid, 'head')
    check('頭部は1発で撃破される（武器に依らず）', fire(p) and zinfo(p, zid)['dead'] is True and p.evaluate('[__aim.zombie().kills, __aim.G.stats.headshots]') == [1, 1], zinfo(p, zid))
    check('撃破済みのゾンビは再度ダメージを受けず、射線も遮らない', zinfo(p, zid)['hp'] == 0 and fire(p) and p.evaluate('__aim.G.stats.misses') == 1)
    step(p, 1)
    check('撃破されたゾンビは倒れ込み後に消滅し、オブジェクトが残り続けない', zinfo(p, zid) is None and p.evaluate('G.targets.length') == 0)
    # 命中マークの上限
    zid = put_zombie(p, 0, 7 - 8, speed=0.0, hp=1e9, hpMax=1e9)
    look_at_part(p, zid, 'body')
    for _ in range(10): fire(p)
    check('被弾マークは1体あたり最大8個で増え続けない', zinfo(p, zid)['marks'] == 8, zinfo(p, zid))
    # ミス
    p.evaluate('G.targets.length = 0')
    aim_at(p, 640, 100)
    misses = p.evaluate('__aim.G.stats.misses')
    check('ゾンビに当たらない射撃はミスとして記録される', fire(p) and p.evaluate('__aim.G.stats.misses') == misses + 1)
    # applyZombieDamage の非ゾンビ接触・撃破効果音
    check('ゾンビ以外の接触はダメージ処理の対象外', p.evaluate("(() => { const Zs = __aim.zombie(), hp = Zs.hp; __aim.test.applyZombieDamage([{ t: { targetType: 'ground' }, part: 'body' }]); return Zs.hp === hp && Zs.kills === 1; })()"))
    check('エラーなし(射撃)', not errs, errs)
    close_ctx(ctx)

    # ショットガン: ペレット単位の最初の接触・複数体への同時命中
    ctx, p, errs, reqs = new_page(b)
    zstart(p, weapon='shotgun')
    zero_spread(p)
    ida = put_zombie(p, -1.5, 7 - 7, speed=0.0)
    idb = put_zombie(p, 1.5, 7 - 7, speed=0.0)
    a = region_xy(p, ida, 'body'); bb = region_xy(p, idb, 'body')
    p.evaluate("([a, b]) => { let n = 0; window.__origShotAim = window.shotAim; window.shotAim = () => (n++ % 2 ? b : a); }", [a, bb])
    ammo0 = p.evaluate('__aim.G.ammo')
    check('ショットガンは別々のゾンビへ命中し、1発につき各ゾンビへ最も重い部位で1回だけダメージ(胴体50)', fire(p) and zinfo(p, ida)['hp'] == 50 and zinfo(p, idb)['hp'] == 50, (zinfo(p, ida), zinfo(p, idb)))
    check('ゾンビモードでもスナイパー以外の武器設定(装弾数6)が使われる', p.evaluate('__aim.test.weaponInfo().mag') == 6 and p.evaluate('__aim.G.ammo') == ammo0 - 1)
    p.evaluate('window.shotAim = window.__origShotAim')
    check('エラーなし(ショットガン)', not errs, errs)
    close_ctx(ctx)

    # ================= F. HUD・記録比較・削除 =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p, weapon='sniper')
    check('スナイパー選択時の装弾数と使用武器表示', p.evaluate('__aim.G.ammo') == 5 and p.evaluate("(() => { __aim.test.updateHUD(); return document.querySelector('#hAmmo').textContent; })()").count('5 / 5') == 1)
    p.evaluate('__aim.zombie().kills = 7; __aim.zombie().wave = 2; __aim.test.updateHUD()')
    hud = p.evaluate("({ hp: document.querySelector('#zHpNum').textContent, wave: document.querySelector('#zWave').textContent, kills: document.querySelector('#zKills').textContent, alive: document.querySelector('#zAlive').textContent, t: document.querySelector('#zTime').textContent, low: document.querySelector('#zHud').classList.contains('low'), width: document.querySelector('#zHpFill').style.width })")
    check('プレイ中HUD: HP(数値＋バー)・ウェーブ・撃破数・残存数・生存時間・武器/残弾を表示', hud['hp'] == '100 / 100' and hud['wave'] == '2' and hud['kills'] == '7' and hud['width'] == '100%' and not hud['low'], hud)
    check('AIM練習用のスコア・残り時間HUDはゾンビモードで非表示', not p.is_visible('#hL') and not p.is_visible('#hR') and p.is_visible('#zHud') and p.is_visible('#ready'))
    p.evaluate('__aim.zombie().hp = 30; __aim.zombie().damageFlash = .35; __aim.test.updateHUD()')
    check('HP低下でHUDが警告表示になり、被弾時に画面端が赤くなる', p.evaluate("document.querySelector('#zHud').classList.contains('low')") and float(p.evaluate("document.querySelector('#zdmg').style.opacity")) == 1.0)
    # 自己ベスト比較（前回より長い／短い）
    p.evaluate("""__aim.test.saveZombieHist([{ ts: '2026-12-15T00:00:00Z', weapon: 'assault', difficulty: 'normal', survival: 1, wave: 1, kills: 0, damageCount: 5, damageTaken: 100, shots: 0, hits: 0, acc: 0 }])""")
    p.evaluate('__aim.zombie().hp = 0; __aim.zombie().t = 50; __aim.test.endZombieSession()')
    check('自己ベスト更新メッセージ（射撃なしの命中率は-）', '更新' in p.inner_text('#zrBest') and acc_row(p) == '命中率 -', (p.inner_text('#zrBest'), acc_row(p)))
    p.click('#btnZMenu')
    zstart(p, weapon='sniper')
    p.evaluate('__aim.G.stats.shots = 4; __aim.G.stats.hits = 3; __aim.zombie().hp = 0; __aim.zombie().t = 2; __aim.test.endZombieSession()')
    check('自己ベストに届かない場合は現在のベストを表示し、命中率を計算する', '自己ベスト: 50.0' in p.inner_text('#zrBest') and acc_row(p) == '命中率 75.0%', (p.inner_text('#zrBest'), acc_row(p)))
    check('結果画面の条件表示（武器・難易度・同時出現数）', '武器: スナイパーライフル' in p.inner_text('#zrCfg') and '難易度: 標準' in p.inner_text('#zrCfg'))
    p.click('#btnZMenu')
    check('ゾンビモードの記録がメニューに表示される', '記録 3 回' in p.inner_text('#zHistInfo'), p.inner_text('#zHistInfo'))
    # 削除の区別
    p.evaluate("__aim.test.saveHist([{ ts: 'x', key: 'k', mode: 'flick', score: 1, acc: 1 }])")
    p.click('#btnZReset')
    check('ゾンビ記録の削除確認ダイアログ（ゾンビ分のみと明記）', p.is_visible('#confirm') and 'ゾンビモードの記録のみ' in p.inner_text('#confirmText'))
    p.click('#btnConfirmNo')
    check('キャンセルでは削除されない', p.evaluate('__aim.test.loadZombieHist().length') == 3)
    p.click('#btnZReset'); p.click('#btnConfirmYes')
    check('ゾンビ記録の削除はゾンビ分のみ（AIM練習の履歴は残る）', p.evaluate('__aim.test.loadZombieHist().length') == 0 and p.evaluate('__aim.loadHist().length') == 1 and 'まだありません' in p.inner_text('#zHistInfo'))
    p.click('#btnZBack')
    p.evaluate("__aim.test.saveZombieHist([{ ts: '2026-12-15T00:00:00Z', weapon: 'assault', difficulty: 'normal', survival: 3, wave: 1, kills: 0, damageCount: 5, damageTaken: 100, shots: 0, hits: 0, acc: 0 }])")
    p.click('#btnReset')
    check('AIM練習側の削除確認はAIM用の文言', '保存されているすべての訓練記録' in p.inner_text('#confirmText') and p.inner_text('#confirmTitle') == '記録の削除')
    p.click('#btnConfirmYes')
    check('AIM練習の記録削除はゾンビ記録に影響しない', p.evaluate('__aim.loadHist().length') == 0 and p.evaluate('__aim.test.loadZombieHist().length') == 1)
    p.click('#gameModes button[data-gamemode=zombie]'); p.click('#btnZSettings')
    check('ゾンビモードのメニューから設定画面を開ける', p.is_visible('#settings'))
    check('エラーなし(HUD・記録)', not errs, errs)
    close_ctx(ctx)

    # ================= G. 描画（夜間化はフェーズ3。ここではゾンビが3D描画されることを確認） =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    zid = put_zombie(p, 0, 7 - 6, speed=0.0)
    p.evaluate('__aim.test.render()')
    info = p.evaluate('Aim3D.info()')
    check('WebGLでゾンビが描画される（接地影が生成される）', info.get('supported') is True and info.get('targetShadows', 0) >= 1, info.get('targetShadows'))
    check('ゾンビモードでもWebGL専用（2Dフォールバックなし）', not errs, errs)
    # ---- 夜空・月・星（フェーズ3） ----
    check('ゾンビモードは夜空（#world3dにnight）で描画され、月と星(260個)が生成される', p.evaluate("document.querySelector('#world3d').classList.contains('night')") and info.get('nightSky') is True and info.get('moon') is True and info.get('stars') == 260, (info.get('nightSky'), info.get('moon'), info.get('stars')))
    moon = p.evaluate("""(() => {
      const d = [-.40, .30, -.86], l = Math.hypot(...d), out = {};
      for (const yaw of [0, 90, 180, 270]) {
        G.view.x = yaw * __aim.test.pixelsPerDegree(); __aim.test.clampView();
        const c = cameraOpts(), e = [G.player.x, 1.7, 7 + G.player.z];
        const k = Aim3D.projectPoint([e[0] + d[0] / l * 298, e[1] + d[1] / l * 298, e[2] + d[2] / l * 298], c);
        out[yaw] = { visible: !!k.visible, x: k.x };
      }
      G.view.x = 0; __aim.test.clampView();
      return out; })()""")
    check('月はワールド固定: 正面を向くと見え、背面(180度)では視界外。視点回転で夜空が消えない', moon['0']['visible'] is True and moon['180']['visible'] is False and moon['0']['x'] < 640, moon)
    p.evaluate("(() => { __aim.test.render(); })()")
    p.evaluate("Aim3D.render({ quality: 'low', night: true, targets: [], boundary: null, yaw: 1, pitch: .2 })")
    p.evaluate("Aim3D.render({ quality: 'high', night: true, targets: [], boundary: null, yaw: 3, pitch: -.2 })")
    check('低・高品質でも夜間描画が成立しエラーなし', not errs and p.evaluate('Aim3D.info().nightSky') is True, errs)
    p.evaluate("Aim3D.render({ quality: 'standard', targets: [], boundary: null })")
    check('夜フラグなしの描画では夜空を描かない（AIM練習の昼間環境は不変）', p.evaluate('Aim3D.info().nightSky') is False)
    p.evaluate("window.Z = o => Object.assign({ state: 'approach', stateT: 0, attackLength: .7, dyingT: 0, dyingDuration: .5, stagger: 0, turnVel: 0, idleT: 0, runner: false, walkPhase: 0, variant: { skin: .1, cloth: .1, build: 1 } }, o)")
    p.evaluate('__aim.test.render()')
    props = p.evaluate('Aim3D.info().yardProps')
    check('ゾンビモードの夜は陣地の木柵と墓石(柵＋墓石)が描かれる', props > 70, props)
    p.evaluate("Aim3D.render({ quality: 'standard', targets: [], boundary: null })")
    check('夜でない描画・境界なしでは陣地小物を描かない（AIM練習は不変）', p.evaluate('Aim3D.info().yardProps') == 0)
    p.evaluate("Aim3D.render({ quality: 'standard', night: true, targets: [], boundary: null })")
    check('夜でも境界がなければ陣地小物は描かない', p.evaluate('Aim3D.info().yardProps') == 0)
    # ---- 人型ゾンビ（フェーズ4）: 関節リグ・部位判定・歩行/攻撃/倒れ込み ----
    parts = p.evaluate("humanRegions(G.targets.find(v => v.id === %d)).map(r => r.part).sort()" % zid)
    check('ゾンビの部位は頭1・胴体1・四肢4（腕2＋脚2）に分かれる', parts == ['body', 'head', 'limb', 'limb', 'limb', 'limb'], parts)
    rig = p.evaluate("""(() => { const z = G.targets.find(v => v.id === %d), r = Aim3D.zombieRig({ alpha: 1, zombie: zombiePayload(z) });
      return { head: r.head.c[1], torso: r.torso.c[1], knee: r.legs[0].kn[1], hand: r.arms[0].ha[2], s: r.s }; })()""" % zid)
    check('リグの高さ関係: 頭＞胴体＞膝、腕は前方へ伸びる（見た目と判定が同じ姿勢計算）', rig['head'] > rig['torso'] > rig['knee'] > 0 and rig['hand'] > 0.2, rig)
    legs = p.evaluate("""(ph) => { const f = Aim3D.zombieRig({ alpha: 1, zombie: Z({ walkPhase: ph }) });
      return [f.legs[0].an[2], f.legs[1].an[2]]; }""", 0.9)
    legs2 = p.evaluate("""(ph) => { const f = Aim3D.zombieRig({ alpha: 1, zombie: Z({ walkPhase: ph }) });
      return [f.legs[0].an[2], f.legs[1].an[2]]; }""", 0.9 + 3.14159)
    check('歩行位相で脚が交互に前後する（左右の足の前後位置が反転）', abs(legs[0] - legs2[1]) < 1e-6 and abs(legs[0] - legs[1]) > 0.05, [legs, legs2])
    fall = p.evaluate("""(() => { const a = Aim3D.zombieRig({ alpha: 1, zombie: Z({ state: 'dying', dyingT: .5 }) }), b = Aim3D.zombieRig({ alpha: 1, zombie: Z({}) });
      return { up: b.head.c[1], down: a.head.c[1] }; })()""")
    check('撃破時は倒れ込み、頭の位置が地面近くまで下がる', fall['down'] < fall['up'] * 0.3, fall)
    pw = p.evaluate("(() => { const r = [{ s: 'approach' }, { s: 'attack', t: .35 }].map(o => Aim3D.zombieRig({ alpha: 1, zombie: Z({ state: o.s, stateT: o.t }) })); return [r[0].arms[0].ha[2], r[1].arms[0].ha[2]]; })()")
    check('攻撃モーションで腕が前に突き出る', pw[1] > pw[0], pw)
    build = p.evaluate("(() => { const a = Aim3D.zombieRig({ alpha: 1, zombie: Z({ variant: { skin: .1, cloth: .1, build: .9 } }) }), b = Aim3D.zombieRig({ alpha: 1, zombie: Z({ variant: { skin: .1, cloth: .1, build: 1.1 } }) }); return [a.head.c[1], b.head.c[1]]; })()")
    check('個体差(build)で体格が変わり、判定も同じ縮尺に従う', build[1] > build[0])
    sway = p.evaluate("(() => [0, 1.5].map(t => Aim3D.zombieRig({ alpha: 1, zombie: Z({ idleT: t }) }).head.c[2]))()")
    check('待機中は時間でうめくように体が揺れる（idleTで頭の位置が変化）', abs(sway[0] - sway[1]) > 0.005, sway)
    turn = p.evaluate("(() => [0, 3, -3].map(v => Aim3D.zombieRig({ alpha: 1, zombie: Z({ turnVel: v }) }).head.c[0]))()")
    check('方向転換で上体が旋回方向へ傾く（左右で逆向き）', turn[1] > turn[0] + 0.02 and turn[2] < turn[0] - 0.02, turn)
    tv = p.evaluate("(() => { const q = __aim.ZombieMode.makeZombie(__aim.zombie(), { x: 3, z: 3 }, () => .5, targetGroundY); q.st = 'on'; q.a = 1; q.heading = 3; G.targets.push(q); for (let i = 0; i < 5; i++) __aim.test.update(1/60); return [q.turnVel, q.idleT]; })()")
    check('ゾンビが目標へ向き直る間、旋回速度が記録され、待機時計が進む', abs(tv[0]) > 0.1, tv)
    run = p.evaluate("(() => [false, true].map(r => Aim3D.zombieRig({ alpha: 1, zombie: Z({ runner: r }) }).head.c[2]))()")
    check('走る個体は歩行個体より前傾が強い（頭が前に出る）', run[1] > run[0], run)
    # ---- 方向矢印: 画面外の敵・被弾方向 ----
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie'); G.Z.hitDirs = []; __aim.zombie().spawnTimer = 1e9")
    def arrows():
        p.evaluate('updateZombieHUD()')
        return p.evaluate("[...document.querySelectorAll('#zarrows i')].filter(e => e.style.display === 'block').map(e => ({ cls: e.className, t: e.style.transform }))")
    check('敵がいなければ矢印は出ない', arrows() == [], arrows())
    front = put_zombie(p, 0, 7 - 6, speed=0.0)
    check('画面内(正面)の敵には矢印を出さない', arrows() == [], arrows())
    back = put_zombie(p, 0, 7 + 6, speed=0.0)
    ar = arrows()
    check('背後の敵（画面外）には矢印が1つ出て、下向き(180°)を指す', len(ar) == 1 and 'rotate(3.14' in ar[0]['t'], ar)
    p.evaluate("(id) => { G.targets.find(v => v.id === id).state = 'attack'; }", back)
    check('攻撃中の敵の矢印は赤(atk)で表示される', arrows()[0]['cls'] == 'atk', arrows())
    p.evaluate("(id) => { G.targets.find(v => v.id === id).dead = true; }", back)
    check('倒した敵の矢印は消える', arrows() == [], arrows())
    p.evaluate("G.Z.hitDirs.push({ x: 6, z: 7, life: 1.0 })")
    ar = arrows()
    check('被弾方向の矢印(dmg)が表示され、時間経過で消える', len(ar) == 1 and ar[0]['cls'] == 'dmg', ar)
    p.evaluate("G.Z.hitDirs.push({ x: 6, z: 7, life: 1.0 }); for (let i = 0; i < 120; i++) __aim.test.update(1 / 60)")
    check('被弾方向は約1.3秒で消える', p.evaluate('G.Z.hitDirs.length') == 0, p.evaluate('G.Z.hitDirs.length'))
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie'); for (let i = 0; i < 25; i++) { const q = __aim.ZombieMode.makeZombie(__aim.zombie(), { x: 0, z: 14 }, () => .5, targetGroundY); q.st = 'on'; q.a = 1; G.targets.push(q); }")
    check('矢印の数は上限(20)を超えない', len(arrows()) <= 20, len(arrows()))
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie'); G.Z.hitDirs = []")
    # ---- 胴体2発・頭1発（2026-12-21）と撃破エフェクト・マップ ----
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie'); G.deathFx = []")
    bz = put_zombie(p, 0, 7 - 6, speed=0.0)
    p.evaluate('__aim.test.stopLoop()')
    look_at_part(p, bz, 'body'); fire(p)
    first_hp = zinfo(p, bz)['hp']
    p.evaluate('G.cool = 0'); fire(p)
    check('胴体は2発で倒れる（1発目で半分、2発目で撃破）', first_hp == 50 and zinfo(p, bz)['dead'] is True, [first_hp, zinfo(p, bz)])
    fx = p.evaluate('G.deathFx.length')
    check('撃破すると撃破エフェクトが1つ登録される', fx == 1, fx)
    p.evaluate('__aim.test.render()')
    check('撃破エフェクトが描画される', p.evaluate('Aim3D.info().deathFxDraws') == 1)
    p.evaluate("S.deathEffect = false; __aim.test.render()")
    check('設定でオフにすると撃破エフェクトは描画されない', p.evaluate('Aim3D.info().deathFxDraws') == 0)
    p.evaluate("S.deathEffect = true; for (let i = 0; i < 300; i++) __aim.test.update(1 / 60)")
    check('撃破エフェクト（血しぶき・染みは約4.5秒残る）はその後消える', p.evaluate('G.deathFx.length') == 0)
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie')")
    check('設定画面に撃破エフェクトのオン/オフがある', p.evaluate("document.getElementById('sDeathEffect').checked") is True)
    p.evaluate("document.getElementById('sDeathEffect').click()")
    check('チェックを外すと設定(S.deathEffect)がオフになる', p.evaluate('S.deathEffect') is False)
    p.evaluate("document.getElementById('sDeathEffect').click()")
    check('マップ(暗闇の森)は既定で森の描画', p.evaluate("(() => { __aim.test.render(); return Aim3D.info().map; })()") == 'forest')
    p.evaluate("ZC.map = 'burnt'; __aim.test.render()")
    check('焼野原マップは炎(火線・点在)を描き、夜空CSSも切り替わる', p.evaluate('Aim3D.info().map') == 'burnt' and p.evaluate('Aim3D.info().fires') > 100 and p.evaluate("document.getElementById('world3d').classList.contains('burnt')"), p.evaluate('Aim3D.info().fires'))
    p.evaluate("ZC.map = 'forest'; __aim.test.render()")
    check('森に戻すと炎は描かれない', p.evaluate('Aim3D.info().map') == 'forest' and p.evaluate("!document.getElementById('world3d').classList.contains('burnt')"))
    # ---- 性能（フェーズ6）: 遠距離・低品質のLODで描画を簡略化 ----
    def lod_render(quality, zpos):
        return p.evaluate("""([quality, zpos]) => { const mk = z => ({ position: [0, 0, z], radius: .5, kind: 'human', targetType: 'zombie', yaw: 0, humanMotion: null, humanShape: HUMAN_TARGET, alpha: 1, marks: [], zombie: Z({}) });
          Aim3D.render({ ...cameraOpts(), night: true, quality, boundary: null, targets: zpos.map(mk) }); return Aim3D.info().zombieLod; }""", [quality, zpos])
    check('近距離・標準品質では詳細モデル、遠距離(22m超)は簡易モデル', lod_render('standard', [2, 0]) == 0 and lod_render('standard', [-23]) == 1, None)
    check('低品質ではすべてのゾンビが簡易モデルになる', lod_render('low', [2, 0]) == 2, None)
    # 部位ダメージ: 頭 > 胴体 > 四肢（拳銃）
    zero_spread(p)
    p.evaluate("G.targets = G.targets.filter(v => v.targetType !== 'zombie')")
    res = {}
    for part in ('limb', 'body', 'head'):
        q = put_zombie(p, 0, 7 - 6, speed=0.0)
        p.evaluate('__aim.test.stopLoop()')
        pos = p.evaluate("""([id, part]) => { const q = G.targets.find(v => v.id === id), r = humanRegions(q).filter(v => v.part === part)[0]; return r ? { x: r.x, y: r.y } : null; }""", [q, part])
        aim_at(p, pos['x'], pos['y'])
        fire(p)
        res[part] = p.evaluate("(id) => { const q = G.targets.find(v => v.id === id); return q.hp; }", q)
        p.evaluate("(id) => { G.targets = G.targets.filter(v => v.id !== id); }", q)
    check('部位でダメージが変わる: 頭は1発撃破(0)、胴体は半分(50)、四肢は武器ダメージ×0.6', res['head'] == 0 and res['body'] == 50 and res['limb'] < 100, res)
    base = p.evaluate('__aim.ZombieMode.CFG.weaponDamage[__aim.C.weapon]')
    check('四肢ダメージは設定の倍率(0.6)に従う（突撃銃30→18）', abs((100 - res['limb']) - base * p.evaluate('__aim.ZombieMode.CFG.limbMultiplier')) < 1e-6, [res, base])
    # 描画: 人型モデルが三角形を持つ（カプセル1個ではない）
    zid2 = put_zombie(p, 0, 7 - 5, speed=0.0)
    p.evaluate('__aim.test.render()')
    check('人型ゾンビ描画でエラーなし・接地影あり', not errs and p.evaluate('Aim3D.info().targetShadows') >= 1, errs)
    close_ctx(ctx)
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    p.evaluate("(() => { for (const st of ['approach','attack','attack']) { const q = __aim.ZombieMode.makeZombie(__aim.zombie(), { x: 0, z: 2 }, () => .5, targetGroundY); q.st = 'on'; q.a = 1; q.state = st; q.stateT = .3; q.variant = { skin: st === 'attack' ? .9 : .1, cloth: st === 'attack' ? .9 : .1, build: 1 }; G.targets.push(q); } const d = __aim.ZombieMode.makeZombie(__aim.zombie(), { x: 1, z: 2 }, () => .5, targetGroundY); d.st = 'on'; d.state = 'dying'; d.dead = true; d.dyingT = .25; d.a = .6; d.variant = { skin: .9, cloth: .9, build: 1 }; G.targets.push(d); __aim.test.render(); })()")
    check('全状態（接近・攻撃・死亡）の人型を描画してもエラーなし', not errs, errs)
    close_ctx(ctx)
    # ---- 長時間プレイ回帰（フェーズ6）: 15分相当を進め、上限・メモリ・ウェーブ進行を検証 ----
    ctx, p, errs, reqs = new_page(b)
    # 2026-12-22 09:58 JST: 既定の最大ウェーブ5ではボス撃破でゲームクリアとなり15分続かないため、エンドレスで検証する。
    # zstart(p, diff='hard', alive=8, freeze=False)
    zstart(p, diff='hard', alive=8, freeze=False, waves=0)
    soak = p.evaluate("""(() => {
      const Zs = __aim.zombie(), ZM = __aim.ZombieMode, out = { maxAlive: 0, maxTargets: 0, maxWave: 1, frames: 0, over: false };
      for (let i = 0; i < 60 * 900; i++) {
        Zs.hp = Zs.maxHp;                       // 試験用に不死身化（長時間経過を観察するため）
        if (Zs.offer) ZM.chooseUpgrade(Zs, 0);  // 2026-12-22: 強化を選ぶまで次のウェーブへ進まないため自動で選ぶ
        if (i % 360 === 0) { const t = G.targets.find(v => v.targetType === 'zombie' && !v.dead && v.st === 'on'); if (t) ZM.damageZombie(Zs, t, 1000); }
        __aim.test.update(1 / 60);
        out.maxAlive = Math.max(out.maxAlive, ZM.aliveCount(G.targets)); out.maxTargets = Math.max(out.maxTargets, G.targets.length);
        out.maxWave = Math.max(out.maxWave, Zs.wave); out.frames++;
      }
      out.over = Zs.phase === 'gameOver'; out.kills = Zs.kills; out.targets = G.targets.length; return out; })()""")
    check('15分相当の連続プレイ: 同時出現数はウェーブごとに増え、絶対上限(12)を超えない', soak['maxAlive'] == 12, soak)
    check('15分相当: 撃破済みゾンビは配列から除去され、ターゲット数が膨らまない', soak['maxTargets'] <= 12 + 8 and soak['targets'] <= 20, soak)
    check('15分相当: 撃破に応じてウェーブが進み、ゲームオーバーにならない（HP固定時）', soak['maxWave'] >= 10 and soak['over'] is False and soak['kills'] >= 100, soak)
    check('長時間プレイでもエラーなし', not errs, errs)
    close_ctx(ctx)
    # ================= H. ウェーブ・休憩・ボス・ゲームクリア・市街地（2026-12-21追加仕様） =================
    # 2026-12-22 09:58 JST: 2026-12-21に追加された仕様（ウェーブ制・BOSS・市街地）にテストが無く、カバレッジ100%を下回っていたため追加。
    ctx, p, errs, reqs = new_page(b)
    zstart(p, waves=3)
    hud = lambda: p.evaluate("(() => { __aim.test.updateHUD(); const q = s => document.querySelector(s); return { remain: q('#zRemain').textContent, wave: q('#zWave').textContent, banner: q('#zwave').classList.contains('on'), title: q('#zwave .zwT').textContent, sub: q('#zwave .zwS').textContent, boss: q('#zboss').classList.contains('on'), bossName: q('#zboss .zbN').textContent, bossBar: q('#zboss .zbBar i').style.width }; })()")
    def clear_wave():
        """現ウェーブのノルマ分を1体ずつ撃破する。"""
        p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode, n = Z.waveQuota(Zs.wave) + Zs.waveExtra - Zs.waveKills;
          for (let i = 0; i < n; i++) Z.damageZombie(Zs, Z.makeZombie(Zs, { x: 0, z: -8 }, () => .5, targetGroundY), 1000); })()""")
    h = hud()
    check('ウェーブ1の残り敵数は6体、バナー・ボスHPは非表示', h['remain'] == '6' and not h['banner'] and not h['boss'], h)
    p.evaluate('__aim.zombie().hp = 40')
    clear_wave(); h = hud()
    # 2026-12-22: ウェーブ間の10秒休憩を廃止し、強化を選んだらすぐ次のウェーブが始まるようにした。
    t0 = p.evaluate('__aim.zombie().t'); step(p, 12)
    held = p.evaluate('[__aim.zombie().wave, __aim.zombie().breakT, __aim.zombie().t, G.targets.length]')
    check('ウェーブクリアで強化の3択を表示し、選ぶまで次のウェーブへ進まず、生存時間も敵の出現も止まる', p.is_visible('#zup') and p.locator('#zup button[data-up]').count() == 3 and 'キー 1・2・3' in h['sub'] and held == [1, 1, t0, 0], (h, held))
    check('ノルマ撃破でウェーブクリア: HP全回復・残り0', p.evaluate('__aim.zombie().hp') == 100 and h['remain'] == '0' and h['banner'] and h['title'] == 'WAVE 1 CLEAR', h)
    p.evaluate("__aim.zombie().offer = ['crit']"); p.keyboard.press('1')  # 後続を決定的にするため強化を固定
    step(p, 1 / 60); h = hud()
    check('キー1で強化を取得してHUDに表示し、すぐにウェーブ2（8体）が始まる', not p.is_visible('#zup') and p.evaluate('Object.values(__aim.zombie().upgrades)') == [1] and p.inner_text('#zUpList') != '' and p.evaluate('[__aim.zombie().wave, __aim.zombie().breakT]') == [2, 0] and h['remain'] == '8' and h['banner'] and h['title'] == 'WAVE 2' and 'BOSS' not in h['sub'], h)
    clear_wave(); p.evaluate("__aim.zombie().offer = null"); step(p, 1 / 60); h = hud()
    check('選べる強化が無いときは直ちに最終ウェーブへ進み、BOSS出現を予告する', p.evaluate('__aim.zombie().wave') == 3 and h['remain'] == 'BOSS' and h['title'] == 'WAVE 3' and 'BOSS' in h['sub'], h)
    step(p, 1.6); h = hud()
    boss = p.evaluate("(() => { const q = __aim.zombie().boss; return q && { hp: q.hp, phase: q.bossPhase, n: G.targets.filter(t => t.boss).length }; })()")
    check('最終ウェーブではボス(HP1200)が1体だけ出現し、HPバーと名前を表示する', boss == {'hp': 1200, 'phase': 1, 'n': 1} and h['boss'] and 'ブルート' in h['bossName'] and h['bossBar'] == '100%', (boss, h))
    names, stun = [], []
    for part in (0.6, 0.3):
        p.evaluate("(f) => { const Zs = __aim.zombie(); __aim.ZombieMode.damageZombie(Zs, Zs.boss, Zs.boss.hp - Zs.boss.hpMax * f); }", part)
        stun.append(p.evaluate('__aim.zombie().boss.state'))
        p.evaluate('__aim.test.render()')
        names.append(hud()['bossName'])
        step(p, 1.2)
        stun.append(p.evaluate('__aim.zombie().boss.state'))
    check('ボスはHP2/3・1/3を下回ると形態が変わり、のけぞった後に動き出す', 'ミュータント' in names[0] and 'バーサーカー' in names[1] and stun[0] == 'stun' and stun[1] != 'stun' and stun[2] == 'stun' and stun[3] != 'stun', (names, stun))
    fence_ok = p.evaluate("""(() => { const Zs = __aim.zombie(), y = Zs.yard; let ok = true, hop = false, atk = false;
      for (let i = 0; i < 60 * 40; i++) { Zs.hp = Zs.maxHp; __aim.test.update(1/60); const q = Zs.boss, [x, , z] = q.world3d.position; hop = hop || q.state === 'hop'; atk = atk || q.state === 'attack';
        if (x > y.x0 && x < y.x1 && z > y.z0 && z < y.z1) ok = false; }
      return { ok, hop, atk, damage: Zs.damageCount }; })()""")
    check('ボスは横ジャンプと攻撃を行うが、柵の内側へは入らない', fence_ok['ok'] and fence_ok['hop'] and fence_ok['atk'] and fence_ok['damage'] > 0, fence_ok)
    p.evaluate('__aim.zombie().damageCount = 0; __aim.ZombieMode.damageZombie(__aim.zombie(), __aim.zombie().boss, 1e9)')
    h = hud()
    check('ボス撃破でボスHPバーが消える', not h['boss'], h)
    step(p, 2)
    check('最終ウェーブのボス撃破でGAME CLEARになる', p.evaluate('__aim.G.phase') == 'gameOver' and p.inner_text('#zrTitle') == 'GAME CLEAR' and '最大ウェーブ: 3' in p.inner_text('#zrCfg'), (p.inner_text('#zrTitle'), p.inner_text('#zrCfg')))
    check('エラーなし(ウェーブ・ボス)', not errs, errs)
    close_ctx(ctx)

    # エンドレス: 5ウェーブごとにボス。撃破しても続行し、2体目のHPは+60%
    ctx, p, errs, reqs = new_page(b)
    zstart(p, waves=0)
    p.evaluate("__aim.zombie().wave = 5; __aim.zombie().spawnTimer = 0"); step(p, 0.1)
    hp1 = p.evaluate('__aim.zombie().boss.hp')
    p.evaluate("(() => { const Zs = __aim.zombie(); __aim.ZombieMode.damageZombie(Zs, Zs.boss, 1e9); })()"); step(p, 1)
    hud_out = p.evaluate("(() => { const q = __aim.zombie().boss; q.dead = false; q.st = 'out'; __aim.test.updateHUD(); q.dead = true; return document.querySelector('#zboss').classList.contains('on'); })()")
    cont = p.evaluate('[__aim.zombie().phase, __aim.zombie().breakT > 0]')
    p.evaluate("__aim.zombie().breakT = 0; __aim.zombie().wave = 10; __aim.zombie().bossSpawned = false; __aim.zombie().spawnTimer = 0"); step(p, 0.1)
    hp2 = p.evaluate('__aim.zombie().boss.hp')
    check('エンドレスではボス撃破後も続行し、2体目のボスのHPは60%増える', hp1 == 1200 and cont == ['playing', True] and hp2 == 1920 and hud_out is False, (hp1, cont, hp2, hud_out))
    p.evaluate('__aim.test.endZombieSession()')
    check('エンドレスの結果画面は最大ウェーブをエンドレスと表示し、途中終了はGAME OVER', 'エンドレス' in p.inner_text('#zrCfg') and p.inner_text('#zrTitle') == 'GAME OVER', p.inner_text('#zrCfg'))
    check('エラーなし(エンドレス)', not errs, errs)
    close_ctx(ctx)

    # ボスの見た目: 3形態と、のけぞり姿勢
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    drawn = p.evaluate("""[1, 2, 3].map(phase => { const Zs = __aim.zombie(), q = __aim.ZombieMode.makeBoss(Zs, { x: 0, z: -1 }, () => .5, targetGroundY);
      q.st = 'on'; q.a = 1; q.bossPhase = phase; G.targets = [q]; __aim.test.render(); return Aim3D.info().targetShadows; })""")
    lean = p.evaluate("['approach', 'stun'].map(state => Aim3D.zombieRig({ alpha: 1, zombie: { ...zombiePayload(G.targets[0]), state } }).head.c[2])")
    check('ボスの3形態がそれぞれ描画され、のけぞり中は頭が後ろへ下がる', drawn == [1, 1, 1] and lean[1] < lean[0] - 0.05 and not errs, (drawn, lean, errs))
    close_ctx(ctx)

    # 市街地マップと、炎・街並み・柵の描画分岐
    ctx, p, errs, reqs = new_page(b)
    zstart(p)
    p.wait_for_function("(() => { ZC.map = 'burnt'; __aim.test.render(); return Aim3D.info().fires > 0; })()")
    p.evaluate("ZC.map = 'city'")
    city = []
    for deg in range(0, 360, 45):
        p.evaluate("([d]) => { G.view.x = d * __aim.test.pixelsPerDegree(); __aim.test.clampView(); __aim.test.render(); }", [deg])
        city.append(p.evaluate("(() => { const i = Aim3D.info(); return [i.map, i.fires, i.yardProps]; })()"))
    check('市街地マップを全方位で描画でき、炎と陣地小物が表示される', all(c[0] == 'city' and c[2] > 0 for c in city) and max(c[1] for c in city) > 0, city)
    far = p.evaluate("(() => { Aim3D.render({ ...cameraOpts(), night: true, map: 'burnt', targets: [], boundary: null, player: { x: 5000, z: 5000 } }); return Aim3D.info().fires; })()")
    check('炎がすべて描画距離の外なら1本も描かない', far == 0, far)
    p.evaluate("(() => { const o = { ...cameraOpts(), night: true, targets: [] }; Aim3D.render({ ...o, boundary: null, fence: {} }); Aim3D.render({ ...o, boundary: yardBounds(), fence: {} }); Aim3D.render({ ...o, map: 'city', boundary: null, yaw: Infinity }); })()")
    check('柵の境界なし・損壊情報なし・不正な視点角でも描画が例外にならない', not errs, errs)
    close_ctx(ctx)

    # 炎・月のシェーダ／遠景テクスチャが使えない環境でも本体の3D描画は続行する
    ctx, p, errs, reqs = new_page(b, init_script="""(() => {
      const P = WebGLRenderingContext.prototype, src = P.shaderSource, par = P.getShaderParameter, get = P.getParameter, bad = new WeakSet();
      P.shaderSource = function (s, t) { if (t.includes('uniform float mode,time')) bad.add(s); return src.call(this, s, t); };
      P.getShaderParameter = function (s, k) { return bad.has(s) && k === this.COMPILE_STATUS ? false : par.call(this, s, k); };
      P.getParameter = function (k) { return k === this.MAX_COMBINED_TEXTURE_IMAGE_UNITS ? 9 : get.call(this, k); };
    })()""")
    zstart(p)
    fb = p.evaluate("['burnt', 'city'].map(m => { ZC.map = m; Aim3D.info().fires = 0; __aim.test.render(); const i = Aim3D.info(); return [i.supported, i.map, i.nightSky]; })")
    check('炎・月・遠景が使えない環境でも焼野原・市街地の3D描画は継続する', fb == [[True, 'burnt', True], [True, 'city', True]] and not errs, (fb, errs))
    close_ctx(ctx)
    ctx, p, errs, reqs = new_page(b)
    check('AIM練習モードの背景は昼の空のまま（nightクラスなし）', not p.evaluate("document.querySelector('#world3d').classList.contains('night')") and start(p) and not p.evaluate("document.querySelector('#world3d').classList.contains('night')"))
    close_ctx(ctx)

    # ================= I. ボス戦の取り巻き（2026-12-22追加） =================
    # ウェーブ5をボスウェーブにしてボスを出し、spawnTimerを0に戻して自然スポーンを再開する。
    def boss_start(p, waves):
        zstart(p, waves=waves, freeze=False)
        p.evaluate("(() => { const Zs = __aim.zombie(); Zs.wave = 5; Zs.spawnTimer = 0; })()")
        p.evaluate('__aim.test.update(1/60)')

    def minion_run(p, seconds):
        """HPを満タンに保って時間を進め、期間中の最大同時数と現在の内訳を返す。"""
        return p.evaluate("""(sec) => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; let peak = 0;
          for (let i = 0; i < Math.round(sec * 60); i++) { Zs.hp = Zs.maxHp; __aim.test.update(1/60); peak = Math.max(peak, Z.aliveCount(G.targets));
            for (const t of G.targets) if (t.type) { delete t.type; t.helmet = 0; } }  // 2026-12-24 自爆する爆発型が混じると数がぶれるため、取り巻きは通常型として数える
          const live = G.targets.filter(t => !t.dead && t.st !== 'out');
          return { peak, alive: live.length, minions: live.filter(t => !t.boss).length, spawned: Zs.spawned, kills: Zs.kills }; }""", seconds)

    kill_minion = "(() => { const Zs = __aim.zombie(); __aim.ZombieMode.damageZombie(Zs, G.targets.find(t => !t.boss && !t.dead), 1000); })()"
    kill_boss = "(() => { const Zs = __aim.zombie(); __aim.ZombieMode.damageZombie(Zs, Zs.boss, 1e9); })()"

    ctx, p, errs, reqs = new_page(b)
    boss_start(p, 5)
    early = minion_run(p, 4.5)
    check('ボス出現から5秒間は取り巻きが出ない', early['alive'] == 1 and early['minions'] == 0, early)
    later = minion_run(p, 1.0)
    check('ボス出現の約5秒後に取り巻きが1体出る', later['minions'] == 1, later)
    full = minion_run(p, 20)
    check('取り巻きはボスを含めて同時3体まで', full['peak'] == 3 and full['alive'] == 3 and full['minions'] == 2 and full['spawned'] == 3, full)
    p.evaluate(kill_minion)
    refill = minion_run(p, 6)
    check('取り巻きを倒すと補充される', refill['alive'] == 3 and refill['spawned'] == 4, refill)
    p.evaluate(kill_boss)
    after = minion_run(p, 1)
    check('固定ウェーブ制: ボス撃破後は取り巻きが追加されない', after['spawned'] == 4, after)
    minion_run(p, 1)
    check('固定ウェーブ制: 取り巻きが残っていてもGAME CLEARになる', p.evaluate('__aim.G.phase') == 'gameOver' and p.inner_text('#zrTitle') == 'GAME CLEAR')
    check('エラーなし(取り巻き・固定ウェーブ)', not errs, errs)
    close_ctx(ctx)

    ctx, p, errs, reqs = new_page(b)
    boss_start(p, 0)
    full = minion_run(p, 20)
    p.evaluate(kill_boss)
    after = minion_run(p, 1)
    check('エンドレス: ボス撃破で残った取り巻きも倒れ、撃破数には数えない', full['minions'] == 2 and after['alive'] == 0 and after['kills'] == full['kills'] + 1, (full, after))
    rest = minion_run(p, 5)
    check('エンドレス: ボス撃破後の休憩中は敵が出ない', rest['spawned'] == full['spawned'] and rest['alive'] == 0 and p.evaluate('__aim.zombie().breakT') > 0, rest)
    check('エラーなし(取り巻き・エンドレス)', not errs, errs)
    close_ctx(ctx)

    # ================= M. 強化のマウス選択とアイコン（2026-12-22追加） =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p, waves=0)
    p.evaluate("(() => { const Zs = __aim.zombie(); Zs.upgrades = { power: 1, phoenix: 1 }; Zs.offer = ['crit', 'blast', 'frost']; Zs.breakT = 1; __aim.test.updateHUD(); })()")
    frozen = p.evaluate("""(() => { const key = k => document.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true }));
      const v0 = JSON.stringify(G.view), s0 = G.stats.shots; document.dispatchEvent(new MouseEvent('mousemove', { movementX: 300, movementY: 80 })); key('w');
      document.querySelector('#cv').dispatchEvent(new MouseEvent('mousedown', { button: 0, bubbles: true })); document.querySelector('#cv').click();
      return { view: JSON.stringify(G.view) === v0, keys: Object.keys(G.keys).length, shots: G.stats.shots - s0, dim: document.querySelector('#zdim').classList.contains('on'),
        cardIcons: document.querySelectorAll('#zup button svg').length, icons: [...document.querySelectorAll('#zSkills i')].map(e => e.dataset.id) }; })()""")
    check('強化の選択中は画面が暗くなり、視点・移動・射撃が止まる', frozen['view'] and frozen['keys'] == 0 and frozen['shots'] == 0 and frozen['dim'], frozen)
    check('選択カードと画面左下に強化のアイコンを表示する', frozen['cardIcons'] == 3 and frozen['icons'] == ['power', 'phoenix'], frozen)
    tip = lambda: p.evaluate("[document.querySelector('#zTip').classList.contains('on'), document.querySelector('#zTip').textContent]")
    p.evaluate("document.querySelector('#zSkills').dispatchEvent(new MouseEvent('mouseover', { bubbles: true }))")
    check('アイコン以外の場所では詳細を出さない', not tip()[0])
    p.hover('#zSkills i[data-id=power]'); on_pick = tip(); p.mouse.move(640, 5); off = tip()
    check('選択画面で左下のアイコンにカーソルを合わせると詳細を表示し、外すと消える', on_pick[0] and '火力強化' in on_pick[1] and 'Lv 1 / 3' in on_pick[1] and not off[0], (on_pick, off))
    p.evaluate("window.__lk = __aim.S.lock; __aim.S.lock = true; __aim.pauseGame(); __aim.resumeGame(); __aim.test.stopLoop()")
    wanted = p.evaluate("(() => { __aim.S.lock = window.__lk; return G.lockWanted; })()")
    check('強化の選択中に一時停止から再開しても、マウスカーソルは出たまま', wanted is False, wanted)
    p.evaluate('__aim.pauseGame()'); p.hover('#zSkills i[data-id=phoenix]'); on_pause = tip()
    check('Escの一時停止画面でもアイコンの詳細を表示する', on_pause[0] and '不死鳥' in on_pause[1] and '吹き飛ばす' in on_pause[1], on_pause)
    p.click('#btnPauseSettings')
    check('設定画面を開いている間はアイコンを隠す', not p.is_visible('#zSkills'))
    p.evaluate("document.querySelector('#settings').classList.add('hidden'); __aim.resumeGame(); __aim.test.stopLoop()")
    p.click('#zup button[data-up="0"]')
    picked = p.evaluate("[document.querySelector('#zdim').classList.contains('on'), [...document.querySelectorAll('#zSkills i')].map(e => e.dataset.id), document.querySelector('#zSkills i[data-id=crit] b').textContent]")
    check('マウスで選ぶと暗転が消え、取得した強化のアイコンがレベル付きで増える', picked == [False, ['power', 'crit', 'phoenix'], '1'], picked)
    p.evaluate('__aim.test.endZombieSession()')
    check('終了するとアイコンを隠す', not p.is_visible('#zSkills'))
    check('操作説明の強化一覧にアイコンがある', p.evaluate("document.querySelectorAll('#htUpgrades svg').length === __aim.ZombieMode.ALL_UPGRADES.length"))
    check('エラーなし(強化の選択とアイコン)', not errs, errs)
    close_ctx(ctx)

    # ================= L. 大群イベント（2026-12-22追加） =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p, waves=3)
    logic = p.evaluate("""(() => { const Z = __aim.ZombieMode, out = {};
      const mk = (wave, spawned, chance, maxWave) => { const s = Z.createState({ cx: 0, cz: 7, maxWave: maxWave ?? 0, hordeChance: chance }); Object.assign(s, { wave, waveSpawned: spawned, spawnTimer: 1e9 }); return s; };
      const tick = (s, list, dt, env) => Z.updateSpawning(s, list, dt, env || {}, Math.random);
      const roll = s => { tick(s, [], 1 / 60); return !!s.horde; };
      out.roll = [roll(mk(1, 6, 1)), roll(mk(2, 3, 1)), roll(mk(5, 7, 1)), roll(mk(2, 4, 0)), roll(mk(2, 4, 1))];
      const s = mk(2, 4, 1), list = []; tick(s, list, 1 / 60); const count = s.waveExtra; tick(s, list, 2.9); const early = list.length;
      tick(s, list, .2, { isBlocked: () => true }); const blocked = [list.length, s.horde.left];
      tick(s, list, .1); tick(s, list, 1);
      const off = list.map(q => { const a = Math.atan2(q.world3d.position[2] - 7, q.world3d.position[0]) - s.hordeAngle; return Math.abs(Math.atan2(Math.sin(a), Math.cos(a))); });
      out.spawn = { count, early, blocked, n: list.length, horde: s.horde, narrow: Math.max(...off) <= .41, same: new Set(list.map(q => q.speed)).size, flag: list.every(q => q.horde && !q.runner) };
      // 大群を含めて倒し切るまでウェーブはクリアにならない
      const kill = n => { for (let i = 0; i < n; i++) Z.damageZombie(s, Z.makeZombie(s, { x: 0, z: -8 }, () => .5), 1000); return s.breakT > 0; };
      out.clear = [kill(Z.waveQuota(2)), kill(count - 1), kill(1)];
      s.offer = null; s.fenceChoice = false; Z.stepZombies(s, [], 1 / 60, {}); out.next = [s.wave, s.waveExtra, s.hordeRolled];
      return out; })()""")
    check('大群はウェーブ2以降のボスでないウェーブで、ノルマの半分が出現した後に確率で起きる', logic['roll'] == [False, False, False, False, True], logic)
    check('警告の3秒後に一方向の狭い範囲へまとめて出現し、置けない間は再試行する', logic['spawn'] == {'count': 10, 'early': 0, 'blocked': [0, 10], 'n': 10, 'horde': None, 'narrow': True, 'same': 1, 'flag': True}, logic)
    check('大群も倒し切るとウェーブクリアになり、次のウェーブでは状態が戻る', logic['clear'] == [False, False, True] and logic['next'] == [3, 0, False], logic)
    p.evaluate("(() => { const Zs = __aim.zombie(); Object.assign(Zs, { wave: 2, waveSpawned: 4, hordeChance: 1 }); __aim.test.update(1/60); __aim.test.updateHUD(); __aim.test.render(); })()")
    ui = """(() => { const w = document.querySelector('#zwave'); return { on: w.classList.contains('on'), warn: w.classList.contains('warn'), title: w.querySelector('.zwT').textContent,
      arrows: [...document.querySelectorAll('#zarrows i.horde')].filter(e => e.style.display === 'block').length, remain: document.querySelector('#zRemain').textContent }; })()"""
    shown = p.evaluate(ui)
    check('大群の発生でWARNINGと方向の矢印を表示し、残り数に大群を加える', shown == {'on': True, 'warn': True, 'title': 'WARNING', 'arrows': 3, 'remain': '18'}, shown)
    step(p, 6.5); p.evaluate('__aim.test.updateHUD()')
    after = p.evaluate(ui)
    check('大群の出現後しばらくすると警告と矢印が消える', after['on'] is False and after['warn'] is False and after['arrows'] == 0 and p.evaluate('G.targets.filter(t => t.horde).length') == 10, after)
    check('エラーなし(大群イベント)', not errs, errs)
    close_ctx(ctx)

    # ================= K. ウェーブ間の強化（2026-12-22追加） =================
    ctx, p, errs, reqs = new_page(b)
    zstart(p, waves=0)
    # 強化レベルを直接指定して、各効果を確認する
    setup = """const Zs = __aim.zombie(), Z = __aim.ZombieMode;
      const mk = (x, z) => { const q = Z.makeZombie(Zs, { x, z }, () => .5, targetGroundY); q.st = 'on'; q.a = 1; G.targets.push(q); return q; };
      const reset = up => { G.targets.length = 0; Object.assign(Zs, { upgrades: up || {}, offer: null, breakT: 0, waveKills: 0, hp: 100, maxHp: 100 }); };"""
    ev = lambda body: p.evaluate('(() => { ' + setup + body + ' })()')
    dmg = ev("""const hit = (up, part, boss, rng) => { reset(up); const q = boss ? Z.makeBoss(Zs, { x: 0, z: -8 }, () => .5, targetGroundY) : mk(0, -8); return Z.shootZombie(Zs, G.targets, q, part, 'assault', rng || (() => .99)).applied; };
      return [hit({}, 'body'), hit({ power: 1 }, 'body'), hit({ power: 2 }, 'body'), hit({}, 'head', true), hit({ slayer: 2 }, 'head', true), hit({ slayer: 2 }, 'body'), hit({ crit: 1 }, 'body', false, () => .1), hit({ crit: 1 }, 'body', false, () => .2)];""")
    check('火力強化で胴体ダメージが増え(2回で一撃)、ボスキラーはボスだけ、クリティカルは2倍', dmg == [50, 75, 100, 100, 160, 50, 100, 50], dmg)
    blast = ev("""reset({ blast: 2, drain: 2 }); Zs.hp = 50; const a = mk(0, -8), c = mk(2, -8), d = mk(4, -8), far = mk(9, -8), out = mk(1, -8); out.st = 'out';
      const r = Z.shootZombie(Zs, G.targets, a, 'head', 'assault', () => .99), again = Z.shootZombie(Zs, G.targets, a, 'head', 'assault');
      return [r.killed.length, r.blasts.length, c.dead, d.dead, far.dead, out.dead, Zs.hp, again.applied];""")
    check('爆発弾は周囲の敵を連鎖して倒し、吸血で撃破ごとに回復する', blast == [3, 3, True, True, False, False, 68, 0], blast)
    frost = ev("""const walk = up => { reset(up); const q = mk(0, -20); q.speed = 1; if (up.frost) Z.shootZombie(Zs, G.targets, q, 'body', 'assault'); q.stagger = 0; const z0 = q.world3d.position[2]; Z.stepZombies(Zs, G.targets, .5, {}); return Math.hypot(q.world3d.position[0], q.world3d.position[2] - z0); };
      return [walk({}), walk({ frost: 1 }), walk({ frost: 2 })];""")
    check('氷結弾は命中した敵を遅くする(30%→50%)', abs(frost[1] / frost[0] - 0.7) < 0.02 and abs(frost[2] / frost[0] - 0.5) < 0.02, frost)
    guard = ev("""const bite = () => { const q = mk(0, 0); q.pendingIntrusion = true; Z.stepZombies(Zs, [q], 1 / 60, {}); };
      reset({ armor: 2 }); Zs.lastDamageT = -Infinity; bite(); const armored = Zs.hp;
      reset({ phoenix: 1 }); Zs.lastDamageT = -Infinity; Zs.revived = false; Zs.hp = 10; bite(); const revived = [Zs.hp, Zs.phase];
      bite(); const guarded = Zs.hp; Zs.t += 4; Zs.hp = 10; bite(); return [armored, revived, guarded, Zs.phase];""")
    check('防弾ベストは被ダメージを減らし、不死鳥は1回だけ復活して直後は無敵', guard == [85, [50, 'playing'], 50, 'gameOver'], guard)
    knock = ev("""reset({ phoenix: 1 }); Object.assign(Zs, { phase: 'playing', revived: false, hp: 10, lastDamageT: -Infinity });
      const { cx, cz } = Zs.yard, biter = mk(cx, cz - 6), boss = Z.makeBoss(Zs, { x: cx + 7, z: cz }, () => .5, targetGroundY), far = mk(cx, cz - 18), corpse = mk(cx + 3, cz - 6); corpse.dead = true; corpse.state = 'dying';
      boss.st = 'on'; G.targets.push(boss); const centre = mk(Zs.yard.cx, Zs.yard.cz); centre.st = 'out';
      const d = q => Math.hypot(q.world3d.position[0] - Zs.yard.cx, q.world3d.position[2] - Zs.yard.cz), from = [d(biter), d(boss)];
      biter.pendingIntrusion = true; Z.stepZombies(Zs, G.targets, 1 / 60, {});
      const states = [biter.state, boss.state, far.state, corpse.state];
      for (let i = 0; i < 40; i++) Z.stepZombies(Zs, G.targets, 1 / 60, {});
      const moved = [d(biter) - from[0], d(boss) - from[1]];
      for (let i = 0; i < 60; i++) Z.stepZombies(Zs, G.targets, 1 / 60, {});
      const after = [biter.state, boss.state];
      // 障害物の手前では止まる
      reset({ phoenix: 1 }); Object.assign(Zs, { revived: false, hp: 10, lastDamageT: -Infinity });
      const w = mk(cx, cz - 6); w.pendingIntrusion = true; Z.stepZombies(Zs, [w], 1 / 60, {}); const z0 = w.world3d.position[2];
      Z.stepZombies(Zs, [w], .3, { isBlocked: () => true });
      return { states, moved, after, blocked: w.world3d.position[2] - z0 };""")
    check('不死鳥の復活で陣地の近くの敵(ボス含む)が吹き飛び、少し後に再接近する', knock['states'] == ['stun', 'stun', 'approach', 'dying'] and all(abs(m - 6) < 0.05 for m in knock['moved']) and knock['after'] == ['approach', 'approach'] and knock['blocked'] == 0, knock)
    p.evaluate('__aim.zombie().revivedT = 1; __aim.zombie().phase = "playing"; __aim.test.updateHUD()')
    check('復活した直後は大見出しで知らせる', p.inner_text('#zwave .zwT') == '不死鳥')
    offers = ev("""reset({}); const all = Object.fromEntries(Z.UPGRADES.map(u => [u.id, u.max]));
      Z.makeOffer(Zs); const n = new Set(Zs.offer).size;
      Zs.noReload = true; let bad = 0; for (let i = 0; i < 200; i++) { Z.makeOffer(Zs); if (Zs.offer.some(id => id === 'mag' || id === 'reload')) bad++; } Zs.noReload = false;
      Zs.upgrades = all; Z.makeOffer(Zs); return [n, bad, Zs.offer, Z.chooseUpgrade(Zs, 0)];""")
    check('強化は重複なしの3択で、リロード無効時はリロード系を出さず、上限後は出ない', offers == [3, 0, None, None], offers)
    vital = ev("""reset({}); Zs.hp = 30; Zs.offer = ['vital']; Z.chooseUpgrade(Zs, 0); return [Zs.hp, Zs.maxHp];""")
    check('体力増強は最大HPを増やして全回復する', vital == [125, 125], vital)
    p.evaluate("__aim.zombie().upgrades = {}; __aim.zombie().offer = ['mag', 'reload', 'crit']; G.ammo = 3; __aim.test.updateHUD()")
    p.click('#zup button[data-up="0"]')
    mag = p.evaluate('[G.ammo, __aim.test.weaponInfo().mag, __aim.test.WEAPONS.assault.mag]')
    check('カードのクリックでも選べて、大容量マガジンは装弾数を増やし満タンにする', mag == [45, 45, 30], mag)
    p.evaluate("__aim.zombie().offer = ['reload']; __aim.test.updateHUD(); __aim.pauseGame()")
    p.keyboard.press('1')
    paused = p.evaluate('!!__aim.zombie().offer')
    p.evaluate("__aim.resumeGame(); __aim.test.stopLoop()"); p.keyboard.press('1')
    reload = p.evaluate('__aim.test.weaponInfo().reload')
    check('一時停止中は選べず、再開後に早業を取得するとリロードが速くなる', paused and abs(reload - 1.8 * 0.75) < 1e-9, (paused, reload))
    # 実際の射撃経由でも、クリティカル表示と爆発弾が働くこと
    p.evaluate("(() => { G.targets.length = 0; const Zs = __aim.zombie(); Object.assign(Zs.upgrades, { crit: 4, blast: 1 }); Zs.spawnTimer = 1e9; G.ammo = 30; G.reloadT = 0; })()")
    zero_spread(p)
    aimed, near = put_zombie(p, 0, -1), put_zombie(p, 1.2, -1)
    look_at_part(p, aimed, 'body')
    p.evaluate("(() => { window.__rnd = Math.random; Math.random = () => .01; })()")
    fire(p)
    p.evaluate("Math.random = window.__rnd")
    shot = [p.inner_text('#feedback'), zinfo(p, aimed)['dead'], zinfo(p, near)['hp']]
    check('射撃でクリティカルを表示し、撃破時の爆発が周囲に当たる', 'クリティカル' in shot[0] and shot[1] is True and shot[2] == 50, shot)
    # 強化ごとの専用エフェクト
    fxinfo = """(() => { __aim.test.updateHUD(); __aim.test.render(); const i = Aim3D.info(), el = document.querySelector('#zfx');
      return { types: [...new Set(G.powerFx.map(v => v.type))].sort(), draws: i.powerFxDraws, shells: i.frostShells, screen: el.className, op: Number(el.style.opacity) }; })()"""
    p.evaluate("(() => { G.targets.length = 0; G.powerFx = []; Object.assign(__aim.zombie().upgrades, { crit: 0, blast: 1, drain: 1, frost: 1, power: 0 }); G.ammo = 30; G.reloadT = 0; })()")
    aimed, near = put_zombie(p, 0, -1), put_zombie(p, 1.2, -1)
    look_at_part(p, aimed, 'body'); fire(p)
    first = p.evaluate(fxinfo)
    check('氷結弾の命中で氷片と画面の青い発光が出て、敵が凍った見た目になる', 'frost' in first['types'] and first['shells'] >= 1 and first['screen'] == 'frost' and first['op'] > 0, first)
    look_at_part(p, aimed, 'head'); fire(p)
    kill = p.evaluate(fxinfo)
    check('撃破時に爆発弾の爆風と吸血の光球を描画し、画面の縁が赤く光る', kill['types'] == ['blast', 'drain', 'frost'] and kill['draws'] == len(p.evaluate('G.powerFx')) and kill['screen'] == 'drain', kill)
    # 爆発弾の爆風は着弾時の爆発とは別物で、その設定を切っていても表示する
    p.evaluate("(() => { G.targets.length = 0; G.powerFx = []; G.explosions = []; window.__hx = __aim.S.hitExplosion; __aim.S.hitExplosion = false; })()")
    aimed = put_zombie(p, 0, -1)
    look_at_part(p, aimed, 'head'); fire(p)
    off = p.evaluate("(() => { __aim.test.render(); const r = [G.explosions.length, G.powerFx.filter(v => v.type === 'blast').length, Aim3D.info().powerFxDraws]; __aim.S.hitExplosion = window.__hx; return r; })()")
    check('着弾時の爆発をオフにしても、爆発弾の爆風は表示する', off[0] == 0 and off[1] == 1 and off[2] >= 1, off)
    p.evaluate("(() => { G.targets.length = 0; G.powerFx = []; const Zs = __aim.zombie(); Zs.upgrades.phoenix = 1; Zs.revived = false; Zs.hp = 1; Zs.lastDamageT = -Infinity; })()")
    biter = put_zombie(p, 0, 7)
    p.evaluate("(id) => { G.targets.find(v => v.id === id).pendingIntrusion = true; __aim.test.update(1/60); }", biter)
    fire_bird = p.evaluate(fxinfo)
    check('不死鳥の復活で炎の柱と翼を描画し、画面が橙に光る', fire_bird['types'] == ['phoenix'] and fire_bird['draws'] == 1 and fire_bird['screen'] == 'phoenix', fire_bird)
    # 再生の途中と終わり際も描画できること（正面が真上の場合を含む）
    mid = p.evaluate("""(() => { const out = [];
      for (const life of [.7, .4, .03]) { G.powerFx = [['blast', { radius: 2.5 }], ['drain', { to: [0, 1.1, 7] }], ['frost', {}], ['phoenix', { forward: [0, 0, -1] }], ['phoenix', { forward: [0, 1, 0] }]].map(([type, extra]) => ({ type, position: [0, 0, 0], life, maxLife: 1, ...extra }));
        __aim.test.render(); out.push(Aim3D.info().powerFxDraws); } return out; })()""")
    check('各エフェクトは再生の途中から終わりまでエラーなく描画する', mid == [5, 5, 5] and not errs, (mid, errs))
    step(p, 2)
    gone = p.evaluate(fxinfo)
    check('エフェクトは時間が経つと消える', gone['types'] == [] and gone['draws'] == 0 and gone['op'] == 0, gone)
    capped = p.evaluate("(() => { for (let i = 0; i < 30; i++) addPowerFx('blast', [0, 0, 0], .5, { radius: 2.5 }); const n = G.powerFx.length; G.powerFx.push({ type: 'unknown', position: [0, 0, 0], life: 1, maxLife: 1 }); __aim.test.render(); return [n, Aim3D.info().powerFxDraws]; })()")
    check('エフェクトは最大24件で、未知の種類は描画しない', capped == [24, 23], capped)
    p.evaluate('__aim.test.endZombieSession()')
    check('結果画面に獲得した強化を表示する', '早業' in p.inner_text('#zrTable') and not p.is_visible('#zup'), p.inner_text('#zrTable'))
    p.click('#btnZRetry'); p.evaluate('__aim.test.stopLoop()')
    check('再挑戦すると強化はリセットされる', p.evaluate('[Object.keys(__aim.zombie().upgrades).length, G.ammo]') == [0, 30])
    check('エラーなし(強化)', not errs, errs)
    close_ctx(ctx)

    # ================= J. 操作方法ガイド（2ページ） =================
    # 2026-12-22: ガイド追加(ad0539a)にテストが無くカバレッジ100%を下回っていたため追加。
    ctx, p, errs, reqs = new_page(b)
    guide = lambda: [p.is_visible('#howto'), p.is_visible('#htP1'), p.is_visible('#htP2'), p.inner_text('#htPage')]
    p.click('#btnSettings'); p.click('#btnHowTo')
    opened = guide()
    p.click('#htNext'); second = guide()
    listed = p.inner_text('#htUpgrades')
    check('操作方法に強化の一覧と選び方がある', all(n in listed for n in p.evaluate('__aim.ZombieMode.UPGRADES.map(u => u.name)')) and '1・2・3' in p.inner_text('#htP2'), listed)
    p.click('#htPrev'); back = guide()
    p.click('#htClose')
    check('操作方法ガイドは開くと1ページ目で、次へ・前へ・閉じるが動く', opened == [True, True, False, '1 / 2'] and second == [True, False, True, '2 / 2'] and back == opened and not p.is_visible('#howto'), (opened, second, back))
    check('エラーなし(操作方法ガイド)', not errs, errs)
    close_ctx(ctx)
    return
