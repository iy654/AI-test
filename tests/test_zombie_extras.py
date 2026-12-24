"""ゾンビモードの追加機能（2026-12-24）の回帰テスト。

主武器・副武器、手榴弾、特殊ゾンビ、柵の耐久、レアスキルと引き直し、天候と時間。
ゲームループ(rAF)を止め、__aim.test.update(dt) で時間を進める。
"""

# ルールだけを確かめる部分で使う共通の準備（画面を介さず ZombieMode を直接呼ぶ）
SETUP = """
  const Z = __aim.ZombieMode;
  const mk = (o) => Z.createState(Object.assign({ cx: 0, cz: 7, maxWave: 0 }, o));
  const put = (s, list, x, z, type, props) => { const q = Z.applyType(Z.makeZombie(s, { x, z }, () => .5), type); q.st = 'on'; q.a = 1; Object.assign(q, props || {}); list.push(q); return q; };
  const run = (s, list, sec, env) => { const acc = { breaks: [], fenceHits: [], sources: [], booms: [], bombs: [], killed: [], blasts: [] };
    for (let i = 0; i < Math.round(sec * 60); i++) { const r = Z.stepZombies(s, list, 1 / 60, env || { player: { x: 0, z: 7 } }); for (const k of Object.keys(acc)) acc[k].push(...r[k]); } return acc; };
"""


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, p, errs, reqs = new_page(b)

    def logic(body):
        return p.evaluate('(() => {' + SETUP + body + '})()')

    # ---- 武器の差 ----
    r = logic("return ['sniper','assault','shotgun'].map(w => Z.damageFor(w, 'body'));")
    check('スナイパーは胴体1発、他の武器は胴体2発', r == [100, 50, 50], r)

    # ---- 特殊ゾンビ ----
    r = logic("""const s = mk(), l = [], a = put(s, l, 0, -5, 'armored'), o = {};
      const h = Z.shootZombie(s, l, a, 'head', 'assault', () => 0); o.helmet = [h.helmet, a.helmet, a.hp];
      Z.shootZombie(s, l, a, 'head', 'assault', () => 0); o.second = a.dead;
      const c = put(s, l, 0, -5, 'armored'); let n = 0; while (!c.dead) { Z.shootZombie(s, l, c, 'body', 'assault', () => 0); n++; } o.body = n;
      o.sniper = ['head', 'body'].map(part => { const q = put(s, l, 0, -5, 'armored'); Z.shootZombie(s, l, q, part, 'sniper', () => 0); return q.dead; });
      return o;""")
    check('装甲: 兜が頭への1発を防ぎ、胴体は3発必要', r['helmet'] == [True, 0, 100] and r['second'] and r['body'] == 3, r)
    check('装甲: スナイパーは装甲を貫通して1発で倒す', r['sniper'] == [True, True], r)

    r = logic("""const s = mk(), l = [], o = {};
      s.playerPos = { x: 0, z: 7 };
      const bomb = put(s, l, 0, 5, 'bomber'), near = put(s, l, 1, 5, null), far = put(s, l, 9, 5, null);
      const h = Z.shootZombie(s, l, bomb, 'head', 'assault', () => 0);
      o.kill = [bomb.dead, near.dead, far.dead, h.killed.length, h.bombs.length, s.hp];
      const inside = put(s, l, 0, 2.6, 'bomber', { inside: true, side: 2 }); Z.shootZombie(s, l, inside, 'head', 'assault', () => 0); o.fence = s.fence.hp[2];
      return o;""")
    check('爆発型: 倒すと周囲を巻き込み、近くのプレイヤーもダメージを受ける', r['kill'] == [True, True, False, 2, 1, 75], r)
    check('爆発型: 柵に張り付いた状態で爆発すると柵も壊れる', r['fence'] == 60, r)

    r = logic("""const o = {};
      const s = mk(), l = [], q = put(s, l, 0, -3, 'bomber'); const a = run(s, l, 12); o.atFence = [q.dead, s.fence.hp[2], a.bombs.length, s.hp];
      const s2 = mk(), l2 = [], q2 = put(s2, l2, 0, -3, 'bomber'); s2.fence.hp[2] = 0; const a2 = run(s2, l2, 12); o.inside = [q2.dead, s2.hp < 100, a2.sources.length > 0];
      const s3 = mk(), l3 = []; s3.fence = null; put(s3, l3, 0, 1, 'bomber'); run(s3, l3, 8); o.nofence = s3.hp;
      return o;""")
    check('爆発型: 柵に到達すると自爆して柵を大きく削る（HPは減らない）', r['atFence'] == [True, 60, 1, 100], r)
    check('爆発型: 侵入した個体の自爆はプレイヤーに当たる', r['inside'] == [True, True, True] and r['nofence'] == 75, r)

    r = logic("""const s = mk(), seq = (wave, v) => { s.wave = wave; return Z.rollType(s, () => v); };
      return [seq(1, .999), seq(2, 0), seq(2, .999), seq(3, .999), [...new Set(Array.from({ length: 100 }, (_, i) => String(seq(6, i / 100))))].sort()];""")
    check('特殊ゾンビはウェーブ1には出ず、進むほど種類が増える', r == [None, None, 'armored', 'bomber', ['armored', 'bomber', 'crawler', 'null']], r)

    r = logic("""const s = mk({ maxAlive: 3 }); return [1, 2, 5, 20].map(w => { s.wave = w; return Z.waveParams(s).maxAlive; });""")
    check('同時出現数は開始時の設定からウェーブごとに1体増え、12体で止まる', r == [3, 4, 7, 12], r)

    # ---- 柵 ----
    r = logic("""const s = mk(), l = [], q = put(s, l, 0, -2, null), o = {};
      s.hp = s.maxHp = 1000;
      const a = run(s, l, 7); o.hit = [s.fence.hp[2] < 120, s.hp, a.fenceHits.includes(2), q.breached];
      const a2 = run(s, l, 20); o.broke = [s.fence.hp[2], a2.breaks, q.breached, q.world3d.position[2] > 3, s.hp < 1000];
      const hp = s.hp; run(s, l, 3, { player: { x: 3, z: 7 } }); o.chase = [q.world3d.position[0] > 1, q.state];
      return o;""")
    check('柵が残っている間は柵の耐久だけが減り、HPは減らない', r['hit'] == [True, 1000, True, None], r)
    check('柵が壊れると敵が侵入してプレイヤーを直接攻撃する', r['broke'] == [0, [2], True, True, True], r)
    check('侵入した敵はプレイヤーを追いかける', r['chase'][0], r)

    r = logic("""const s = mk(), o = {};
      o.before = Z.chooseFence(s, 0);
      Z.clearWave(s, () => 0); o.wait = [s.fenceChoice, Z.chooseFence(s, 0)];
      Z.chooseUpgrade(s, 0); s.fence.hp = [0, 50, 120, 10]; o.bad = Z.chooseFence(s, 5); Z.chooseFence(s, 0); o.repair = s.fence.hp.slice();
      Z.clearWave(s, () => 0); Z.chooseUpgrade(s, 0); s.fence.hp = [0, 50, 120, 10]; Z.chooseFence(s, 1); o.reinforce = [s.fence.max, s.fence.hp];
      Z.stepZombies(s, [], 1 / 60, {}); o.wave = s.wave;
      return o;""")
    check('柵の選択は強化を選んだ後だけ', r['before'] is False and r['wait'] == [True, False] and r['bad'] is False, r)
    check('修理は全回復、補強は最大耐久+60（壊れた辺も立て直る）', r['repair'] == [120] * 4 and r['reinforce'] == [180, [60, 110, 180, 70]] and r['wave'] == 2, r)

    r = logic("""const s = mk(), l = [], q = put(s, l, 0, -2, null, { breached: false }); s.fence.hp[2] = 1000; s.upgrades.g_steel = 1; s.upgrades.phoenix = 1;
      run(s, l, 12); const o = { thorns: q.hp < 100 };
      q.breached = true; q.world3d.position[2] = 6; s.hp = 1; q.dead = false; q.st = 'on'; q.dyingT = 0; q.state = 'attack'; q.hitDone = false; q.stateT = 0; q.hp = 100;
      run(s, l, 1.2); o.revived = [s.revived === true, q.breached];
      return o;""")
    check('鋼鉄の柵は叩いた敵へ反撃する', r['thorns'], r)
    check('不死鳥は侵入した敵も外へ吹き飛ばす', r['revived'][0], r)

    # ---- レアスキルと引き直し ----
    r = logic("""const s = mk(), o = {};
      Z.clearWave(s, () => .999); o.rare = s.offer.every(id => id.startsWith('g_'));
      const before = s.offer.slice(); o.first = Z.reroll(s, () => .999); o.changed = s.offer.every(id => !before.includes(id));
      o.second = Z.reroll(s, () => 0); o.left = s.rerolls;
      s.offer = null; o.none = Z.reroll(s, () => 0);
      return o;""")
    check('金色のレアスキルが強化の候補に出る', r['rare'], r)
    check('引き直しは1ゲームで1回だけで、同じ候補は出ない', r['first'] is True and r['changed'] and r['second'] is False and r['left'] == 0 and r['none'] is False, r)

    r = logic("""const o = {}, take = id => { const s = mk(); s.offer = [id]; o[id + '_def'] = Z.chooseUpgrade(s, 0).rare; return s; };
      const base = { mag: 30, reload: 2 };
      let s = take('g_fortress'); o.fortress = [s.maxHp, s.hp]; s.playerPos = { x: 0, z: 7 }; let l = []; const bm = put(s, l, 0, 6, 'bomber'); Z.shootZombie(s, l, bm, 'head', 'assault', () => 0); o.armor = s.hp;
      s = take('g_vampire'); s.hp = 50; l = []; Z.shootZombie(s, l, put(s, l, 0, -5), 'head', 'assault', () => 0); o.vampire = [s.maxHp, s.hp];
      s = take('g_overdrive'); l = []; let q = put(s, l, 0, -5); Z.shootZombie(s, l, q, 'body', 'assault', () => .9); o.over = q.dead;
      s = take('g_absolute'); l = []; q = put(s, l, 0, -5); const n = put(s, l, 1, -5); Z.shootZombie(s, l, q, 'body', 'assault', () => .9); o.slow = q.slowK; Z.shootZombie(s, l, q, 'head', 'assault', () => .9); o.absolute = n.dead;
      s = take('g_arsenal'); const w = Z.weaponStats(s, base); o.arsenal = [w.mag, w.reload];
      s = take('g_bomber'); o.bomber = [s.grenades, Z.grenadeCap(s)];
      s = take('g_pierce'); s = take('g_steel'); o.steel = [s.fence.max, s.fence.hp[0]];
      return o;""")
    check('レア: 不落の要塞（最大HP+75・被ダメ軽減）と血の饗宴（撃破で回復）', r['fortress'] == [175, 175] and r['armor'] == 156 and r['vampire'] == [125, 60], r)
    check('レア: 暴走火力で胴体1発、絶対零度爆破で減速と爆発', r['over'] and r['slow'] == 0.7 and r['absolute'], r)
    check('レア: 武器庫・爆撃手・鋼鉄の柵の数値', r['arsenal'] == [60, 1] and r['bomber'] == [4, 5] and r['steel'] == [320, 320] and r['g_pierce_def'] is True, r)

    # ---- 手榴弾 ----
    r = logic("""const s = mk(), l = [], o = {};
      const a = put(s, l, 0, 0, 'armored', { speed: 0 }), bm = put(s, l, 1, 0, 'bomber', { speed: 0 }), far = put(s, l, 12, 0, null, { speed: 0 });
      o.throw = [Z.throwGrenade(s, [0, 1, 0], [0, 0, 0]), s.grenades, s.thrown.length];
      const res = run(s, l, 2.5, { player: { x: 0, z: 1 }, groundY: () => 0 });
      o.boom = [res.booms.length, a.dead, bm.dead, far.dead, s.thrown.length, res.killed.length, res.bombs.length, res.sources.length > 0];
      s.grenades = 0; o.empty = Z.throwGrenade(s, [0, 1, 0], [0, 0, 1]);
      Z.clearWave(s, () => 0); o.refill = s.grenades; Z.clearWave(s, () => 0); Z.clearWave(s, () => 0); Z.clearWave(s, () => 0); o.cap = s.grenades;
      return o;""")
    check('手榴弾は範囲内の敵をまとめて倒し、爆発型は誘爆する', r['throw'] == [True, 1, 1] and r['boom'] == [1, True, True, False, 0, 2, 1, True], r)
    check('手榴弾は0個では投げられず、ウェーブクリアで補充される（上限3）', r['empty'] is False and r['refill'] == 1 and r['cap'] == 3, r)

    # ---- 天候と時間 ----
    r = logic("""return [3, 5, 7, 0].map(maxWave => { const s = mk({ maxWave }); return [1, 2, 3, 4, 5, 7, 12].map(w => { s.wave = w; return Z.weatherStage(s); }); });""")
    check('天候の段階はウェーブが進むほど不気味になり、最後は赤い月', r[0][:3] == [1, 3, 5] and r[1][:5] == [1, 2, 3, 4, 5] and r[2][:6] == [1, 2, 2, 3, 4, 5] and r[3] == [1, 2, 3, 4, 5, 5, 5], r)

    # ---- ボスの動きと最終形態の防御、鉄の補強（2026-12-24） ----
    r = logic("""const o = {}, boss = phase => { const s = mk({ maxWave: 3 }), q = Z.makeBoss(s, { x: 0, z: -14 }, () => .5); Object.assign(q, { bossPhase: phase, hp: 400, speed: .8, st: 'on', a: 1, hopCd: 99 }); return [s, q]; };
      for (const phase of [1, 2, 3]) { const [s, q] = boss(phase), l = [q]; let lo = 0, hi = 0, windup = false, rush = false; const dirs = new Set();
        for (let i = 0; i < 60 * 14; i++) { Z.stepZombies(s, l, 1 / 60, { player: { x: 0, z: 7 } }); const x = q.world3d.position[0]; lo = Math.min(lo, x); hi = Math.max(hi, x); dirs.add(q.weaveDir); windup = windup || q.windT > 0; rush = rush || q.rushT > 0; }
        o['p' + phase] = { side: hi - lo, turns: dirs.size, rush, windup, z: q.world3d.position[2] }; }
      o.guard = [2, 3].map(phase => { const [s, q] = boss(phase); Z.damageZombie(s, q, 100); return 400 - q.hp; });
      return o;""")
    check('ボスは第2形態から左右に振れながら迫る', r['p1']['side'] < .2 and r['p2']['side'] > 1 and r['p3']['side'] > 1 and r['p2']['turns'] == 2 and r['p3']['turns'] == 2 and r['p2']['z'] > -8, r)
    check('ボスの第3形態は溜めて突進し、受けるダメージが減る', r['p3']['rush'] and r['p3']['windup'] and not r['p2']['rush'] and r['guard'] == [100, 55], r)

    # ---- 端の条件（追加した処理の分岐） ----
    r = logic("""const o = {};
      { const s = mk({ maxWave: 3 }), q = Z.makeBoss(s, { x: 0, z: -12 }, () => .5); Object.assign(q, { bossPhase: 3, st: 'on', a: 1, hopCd: .1, rushCd: 99 });
        const l = [q]; let hops = 0, was = false; for (let i = 0; i < 60 * 20; i++) { Z.stepZombies(s, l, 1 / 60, { player: { x: 0, z: 7 } }); if (q.state === 'hop' && !was) hops++; was = q.state === 'hop'; } o.hops = hops; }
      { const s = mk(); s.wave = 6; o.fallback = Z.rollType(s, () => 2); }
      { const s = mk(), l = []; s.upgrades.g_bomber = 1; const far = put(s, l, 5.5, 0, null, { speed: 0 }), gone = put(s, l, 0, 0, null, { dead: true });
        s.thrown.push({ p: [0, .1, 0], v: [0, 0, 0], t: .01 }); run(s, l, .1, { player: { x: 0, z: 7 } }); o.big = [far.dead, gone.dead]; }
      { const s = mk(), l = [], q = put(s, l, 0, -3, 'bomber'); s.fence.hp[2] = 30; const a = run(s, l, 12); o.broke = [q.dead, s.fence.hp[2], a.breaks]; }
      { const s = mk(), l = [], q = put(s, l, 0, 7, null, { breached: true, state: 'attack' }), far = put(s, l, 2.5, 7, null, { breached: true });
        s.upgrades.phoenix = 1; s.hp = 1; run(s, l, 2.5); o.phoenix = [s.revived, far.breached]; }
      { const s = mk(), l = [], q = Z.makeBoss(s, { x: 0, z: -9 }, () => .5); q.st = 'on'; l.push(q); s.upgrades.g_absolute = 1; Z.shootZombie(s, l, q, 'body', 'assault', () => .9); o.bossSlow = q.slowK; }
      { const s = mk(), l = [], q = put(s, l, 0, 6, 'bomber'); s.playerPos = { x: 0, z: 7 }; s.breakT = 3; Z.shootZombie(s, l, q, 'head', 'assault', () => 0); o.rest = s.hp; }
      { const s = mk({ maxWave: 3 }), q = Z.makeBoss(s, { x: 0, z: s.yard.z0 + .3 }, () => .5), l = [q], rnd = Math.random; Object.assign(q, { st: 'on', a: 1, breached: true });
        Math.random = () => 0; Z.damageZombie(s, q, 500); Math.random = rnd; run(s, l, .7); o.bossOut = [q.bossPhase, q.breached]; }
      return o;""")
    check('最終形態は跳び続け、大型手榴弾は遠くの敵も倒す', r['hops'] >= 2 and r['big'] == [True, True], r)
    check('爆発型の自爆で柵が倒れる', r['broke'] == [True, 0, [2]], r)
    check('不死鳥は侵入した敵を外へ戻し、ボスの減速は半分', r['phoenix'] == [True, False] and r['bossSlow'] == .35, r)
    check('侵入中のボスが形態移行で柵の外へ飛ぶと、外から出直す', r['bossOut'] == [2, False], r)
    check('ウェーブの合間は爆発に巻き込まれてもHPが減らない', r['rest'] == 100 and r['fallback'] in ('crawler', 'armored', 'bomber'), r)

    # ---- ボスの角ドリル ----
    r = logic("""const o = {}, ground = () => 0;
      const go = (phase, player, sec, move) => { const s = mk({ maxWave: 3 }), q = Z.makeBoss(s, { x: 0, z: -12 }, () => .5), l = [q]; Object.assign(q, { bossPhase: phase, st: 'on', a: 1, speed: 0, hopCd: 99, rushCd: 99 });
        const acc = { warns: 0, shots: 0, max: 0, sources: 0, stood: true };
        for (let i = 0; i < Math.round(sec * 60); i++) { const z = q.world3d.position[2], p = move ? move(q, s) : player, res = Z.stepZombies(s, l, 1 / 60, { player: p, groundY: ground });
          acc.warns += res.drillWarns; acc.shots += res.drillShots; acc.max = Math.max(acc.max, s.drills.length); acc.sources += res.sources.length; }
        return Object.assign(acc, { hp: s.hp, fence: Math.min(...s.fence.hp), left: s.drills.length }); };
      const here = { x: 0, z: 7 };
      o.hit = go(1, here, 7);
      o.side = go(1, null, 7, (q, s) => ({ x: s.drills.length ? 2 : 0, z: 7 }));
      o.crouch = go(1, { x: 0, z: 7, height: 1.1 }, 7);
      o.jump = go(1, { x: 0, z: 7, jumpY: 1.2 }, 7);
      o.fan = go(3, here, 7);
      o.near = go(1, { x: 0, z: -11 }, 7);
      return o;""")
    check('ボスの角ドリルは予告の後に柵を越えて飛び、当たるとHPだけが減る', r['hit']['warns'] == 1 and r['hit']['shots'] == 1 and r['hit']['hp'] == 85 and r['hit']['fence'] == 120 and r['hit']['sources'] == 1, r['hit'])
    check('角ドリルは横移動・しゃがみ・ジャンプで避けられる', [r[k]['hp'] for k in ('side', 'crouch', 'jump')] == [100, 100, 100] and r['side']['shots'] == 1, r)
    check('第3形態は扇状に3本撃ち、近すぎる相手には撃たない', r['fan']['max'] == 3 and r['fan']['hp'] == 75 and r['near']['warns'] == 0, (r['fan'], r['near']))

    r = logic("""return [{ weapon: 'sniper', subWeapon: 'smg' }, { weapon: 'handgun', subWeapon: 'handgun' }, { weapon: 'smg', subWeapon: 'zzz' }].map(c => Z.sanitizeConfig(c).subWeapon);""")
    check('副武器は主武器と別の武器になる', r == ['smg', 'assault', 'handgun'], r)
    close_ctx(ctx)

    # ================= 画面操作 =================
    ctx, p, errs, reqs = new_page(b)
    p.click('#gameModes button[data-gamemode=zombie]')
    p.select_option('#zSelWeapon', 'sniper'); p.select_option('#zSelSub', 'assault'); p.select_option('#zSelWave', '0')
    p.click('#btnZStart')
    p.evaluate('__aim.test.stopLoop()')
    p.evaluate('(() => { __aim.zombie().hordeChance = 0; for (let i = 0; i < 200; i++) __aim.test.update(1/60); __aim.zombie().spawnTimer = 1e9; G.targets = []; __aim.test.updateHUD(); })()')
    frames = lambda n: p.evaluate('n => { for (let i = 0; i < n; i++) __aim.test.update(1/60); __aim.test.updateHUD(); __aim.test.render(); }', n)
    weapon = lambda: p.evaluate('[__aim.test.activeWeaponId(), G.ammo]')

    check('開始時は主武器を持つ', weapon() == ['sniper', 5], weapon())
    p.evaluate('G.ammo = 3'); p.keyboard.press('2'); second = weapon(); frames(30); p.keyboard.press('1'); back = weapon()
    check('数字キーで主武器と副武器を切り替え、残弾は武器ごとに残る', second == ['assault', 30] and back == ['sniper', 3], (second, back))
    p.mouse.wheel(0, 100); p.wait_for_function("__aim.test.activeWeaponId() === 'assault'")
    p.wait_for_timeout(250); p.mouse.wheel(0, -100); p.wait_for_function("__aim.test.activeWeaponId() === 'sniper'")
    check('マウスホイールでも武器を切り替える', True)
    check('装備表示に2つの武器と手榴弾の数が出る', all(t in p.inner_text('#zGear') for t in ['スナイパーライフル', 'アサルトライフル', '手榴弾 × 2']), p.inner_text('#zGear'))

    p.keyboard.press('g'); thrown = p.evaluate('[__aim.zombie().grenades, __aim.zombie().thrown.length]'); frames(10)
    flying = p.evaluate('Aim3D.info().grenades')
    frames(100)
    fx = p.evaluate('G.powerFx.map(e => e.type)')
    check('Gキーで手榴弾を投げ、飛んでいる弾と爆発を描画する', thrown == [1, 1] and flying == 1 and 'grenade' in fx and 'grenadeSmoke' in fx, (thrown, flying, fx))

    # 兜の破壊と貫通弾（実際の射撃）
    p.evaluate('for (const w of Object.values(__aim.test.WEAPONS)) w.spread = 0')
    p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; G.view.x = 0; G.view.y = 0; G.player.x = G.player.z = 0; G.targets = [];
      for (const z of [-1, -4]) { const q = Z.applyType(Z.makeZombie(Zs, { x: 0, z }, () => .5, targetGroundY), 'armored'); q.st = 'on'; q.a = 1; q.speed = 0; q.heading = q.yaw = 0; G.targets.push(q); }
      Zs.upgrades.g_pierce = 1; })()""")
    p.keyboard.press('2')
    pos = p.evaluate("(() => { const r = humanRegions(G.targets[0]).find(v => v.part === 'head'); return { x: r.x, y: r.y }; })()")
    aim_at(p, pos['x'], pos['y'])
    p.evaluate('(() => { G.cool = 0; __aim.test.fire(); })()')
    helm = p.evaluate("[G.targets[0].helmet, G.targets[0].hp, document.querySelector('#feedback').textContent]")
    check('装甲の頭を撃つと兜が外れる', helm == [0, 100, '兜を破壊！'], helm)
    p.keyboard.press('1')
    pos = p.evaluate("(() => { const r = humanRegions(G.targets[0]).find(v => v.part === 'body'); return { x: r.x, y: r.y }; })()")
    aim_at(p, pos['x'], pos['y'])
    p.evaluate('(() => { G.cool = 0; __aim.test.fire(); })()')
    both = p.evaluate('G.targets.map(t => t.dead)')
    check('貫通弾は後ろの敵にも当たる', both == [True, True], both)

    # 柵の表示と倒壊・爆発型の演出
    p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; G.targets = []; Zs.fence.hp = [120, 40, 10, 120];
      for (const [x, z, t] of [[0, 1.5, null], [1.2, 0, 'bomber'], [-3.5, -6, 'crawler']]) { const q = Z.applyType(Z.makeZombie(Zs, { x, z }, () => .5, targetGroundY), t); q.st = 'on'; q.a = 1; G.targets.push(q); } })()""")
    frames(2)
    drawn = p.evaluate('[Aim3D.info().special, G.targets.length]')
    check('特殊ゾンビを描画する', drawn[0] == 2, drawn)
    p.evaluate("(() => { G.targets[1].breached = true; })()")
    frames(600)
    broke = p.evaluate("[__aim.zombie().fence.hp[2], Aim3D.info().fenceBroken, document.querySelector('#zFenceNum').textContent, __aim.zombie().hp < __aim.zombie().maxHp]")
    check('柵が壊れると倒れた柵を描き、耐久図に表示する', broke == [0, 1, '1辺が倒壊', True], broke)
    p.evaluate('(() => { const t = G.targets.find(v => v.type === "crawler"); const Zs = __aim.zombie(); __aim.test.applyZombieDamage([{ t, part: "head" }]); Zs.hp = Zs.maxHp; })()')

    # 強化 → 引き直し → 柵の選択
    p.evaluate('(() => { G.targets = []; __aim.ZombieMode.clearWave(__aim.zombie(), () => .999); })()')
    frames(1)
    gold = p.locator('#zup button.rare').count()
    before = p.evaluate('__aim.zombie().offer')
    p.keyboard.press('f'); frames(1)
    after = p.evaluate('__aim.zombie().offer')
    check('レアは金色のカードで表示し、Fキーで引き直せる', gold == 3 and before != after and p.locator('#zReroll').is_disabled(), (gold, before, after))
    p.keyboard.press('1'); frames(1)
    cards = p.locator('#zup button[data-fence]').count()
    check('強化の後に柵の修理か補強を選ぶ', cards == 2 and '柵' in p.inner_text('#zwave'), (cards, p.inner_text('#zwave')))
    p.keyboard.press('2'); frames(1)
    check('柵を補強すると次のウェーブが始まる', p.evaluate('[__aim.zombie().fence.max, __aim.zombie().wave]') == [180, 2] and not p.is_visible('#zup'), p.evaluate('__aim.zombie().wave'))
    bar = p.evaluate("[document.querySelector('#zFLabel').textContent, getComputedStyle(document.querySelector('#zFPlus')).display, Aim3D.info().fenceIron]")
    check('上部の柵バーに補強分を表示し、柵に鉄板が付く', '補強 +60' in bar[0] and bar[1] != 'none' and bar[2] == 0, bar)
    iron = p.evaluate("(() => { const s = __aim.zombie(), out = []; for (const [max, hp] of [[240, 240], [240, 60], [360, 360]]) { s.fence.max = max; s.fence.hp = [hp, hp, hp, hp]; __aim.test.render(); out.push(Aim3D.info().fenceIron); } s.fence.max = 180; s.fence.hp = [180, 180, 180, 180]; return out; })()")
    check('鉄板は補強段階で付き、耐久が減ると剥がれる', iron[0] > iron[1] > 0 and iron[2] == iron[0], iron)
    p.evaluate('(() => { __aim.ZombieMode.clearWave(__aim.zombie(), () => 0); })()'); frames(1)
    p.click('#zup button[data-up="0"]'); frames(1); p.click('#zup button[data-fence="0"]'); frames(1)
    check('クリックでも柵を選べる', p.evaluate('__aim.zombie().wave') == 3)

    # 爆発の瞬間・装甲の描画・操作できない状態
    p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; const q = Z.applyType(Z.makeZombie(Zs, { x: 0, z: -3 }, () => .5, targetGroundY), 'armored'); q.st = 'on'; q.a = 1; G.targets = [q];
      Zs.thrown.push({ p: [0, .1, -6], v: [0, 0, 0], t: .001 }); G.powerFx = []; })()""")
    frames(1); frames(3)
    drawn = p.evaluate('[Aim3D.info().special, G.powerFx.some(e => e.type === "grenade")]')
    check('装甲ゾンビと爆発の瞬間を描画する', drawn == [1, True], drawn)
    p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; const q = Z.applyType(Z.makeZombie(Zs, { x: 0, z: -3 }, () => .5, targetGroundY), 'armored'); q.st = 'on'; q.a = 1; G.targets = [q]; __aim.test.render(); })()""")
    check('兜をかぶった装甲ゾンビを描画する', p.evaluate('[G.targets[0].helmet, Aim3D.info().special]') == [1, 1])
    refused = p.evaluate("""(() => { const t = __aim.test, Zs = __aim.zombie(), o = [t.chooseZombieFence(0), t.switchWeapon(G.zSlot)];
      const n = Zs.grenades; Zs.grenades = 0; o.push(t.throwZombieGrenade()); Zs.grenades = n;
      G.paused = true; o.push(t.switchWeapon(1 - G.zSlot), t.throwZombieGrenade()); G.paused = false;
      const left = Zs.rerolls; Zs.rerolls = 0; o.push(t.rerollZombieOffer()); Zs.rerolls = left; return o; })()""")
    check('選択中でない・停止中・弾切れの操作は受け付けない', refused == [False] * 6, refused)

    # 被弾・硬化した装甲・貫通（射撃結果の反映）
    hit = p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode, put = (x, z, t) => { const q = Z.applyType(Z.makeZombie(Zs, { x, z }, () => .5, targetGroundY), t); q.st = 'on'; q.a = 1; return q; };
      G.player.x = G.player.z = 0; G.shake = 0; Zs.hp = Zs.maxHp; const bm = put(0, -1.5, 'bomber'), boss = Z.makeBoss(Zs, { x: 6, z: -12 }, () => .5); boss.st = 'on'; boss.bossPhase = 3; G.targets = [bm, boss]; Zs.playerPos = { x: 0, z: 0 };
      __aim.test.applyZombieDamage([{ t: bm, part: 'head' }, { t: boss, part: 'body' }]); const o = [Zs.hp < Zs.maxHp, G.shake > 0, boss.hp < boss.hpMax]; Zs.hp = Zs.maxHp; return o; })()""")
    check('爆発の巻き添えと硬化したボスへの命中を反映する', hit == [True, True, True], hit)
    # 横向きの敵は手前の腕と胴が重なる。貫通弾はより手前の部位を当たりにする。
    p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode; const q = Z.makeZombie(Zs, { x: 0, z: -3 }, () => .5, targetGroundY); q.st = 'on'; q.a = 1; q.speed = 0; q.heading = q.yaw = Math.PI / 2; q.hp = 1e9; G.targets = [q]; G.view.x = G.view.y = 0; Zs.upgrades.g_pierce = 1; __aim.test.render(); })()""")
    for yaw_sign in (1, -1):
        p.evaluate('s => { const q = G.targets[0]; q.heading = q.yaw = s * Math.PI / 2; }', yaw_sign)
        for part_index in range(8):
            pos = p.evaluate('i => { const v = humanRegions(G.targets[0]); const r = v[i % v.length]; return { x: r.x, y: r.y }; }', part_index)
            aim_at(p, pos['x'], pos['y'])
            p.evaluate('(() => { G.cool = 0; G.reloadT = 0; G.ammo = 5; __aim.test.fire(); })()')
    check('重なった部位への貫通射撃でもエラーにならない', p.evaluate('G.targets[0].hp < 1e9') and not errs, errs)

    # 画面の細部
    p.evaluate('(() => { __aim.ZombieMode.clearWave(__aim.zombie(), () => 0); __aim.zombie().rerolls = 1; })()'); frames(1)
    before = p.evaluate('__aim.zombie().offer')
    p.evaluate("document.querySelector('#zup').click()"); p.click('#zReroll'); frames(1)
    check('引き直しボタンでも候補を引き直す', p.evaluate('__aim.zombie().offer') != before)
    p.evaluate('(() => { const s = __aim.zombie(); s.offer = null; s.fenceChoice = false; s.breakT = 0; s.spawnTimer = 1e9; s.horde = null; G.targets = []; G.breachT = 2; s.revivedT = 0; __aim.test.updateHUD(); })()')
    warn = p.inner_text('#zwave')
    p.evaluate('(() => { __aim.zombie().revivedT = 2; __aim.test.updateHUD(); })()')
    revived = p.inner_text('#zwave')
    check('柵が壊れると警告を出し、不死鳥の表示を優先する', '柵が壊れた' in warn and '不死鳥' in revived, (warn, revived))
    bolt = p.evaluate("""(() => { const s = __aim.zombie(); s.wave = 4; s.revivedT = 0; return [.45, .25, 0].map(v => { G.bolt = v; __aim.test.render(); return document.querySelector('#zBolt').style.opacity; }); })()""")
    check('雷雨では稲光が2回光る', bolt == ['0.55', '0.55', '0'], bolt)
    gear = p.evaluate("(() => { S.reload = false; __aim.test.updateHUD(); const t = document.querySelector('#zGear').textContent; S.reload = true; return t; })()")
    check('リロードなし設定では装備欄の残弾を出さない', '/' not in gear, gear)

    # 角ドリルの予告と弾の描画、被弾の反映
    seen = p.evaluate("""(() => { const Zs = __aim.zombie(), Z = __aim.ZombieMode, q = Z.makeBoss(Zs, { x: 0, z: -12 }, () => .5, targetGroundY); Object.assign(q, { st: 'on', a: 1, speed: 0, drillCd: 0, hopCd: 99 });
      Zs.spawnTimer = 1e9; Zs.breakT = 0; G.player.x = G.player.z = 0; G.targets = [q]; Zs.boss = q; const o = {}, step = n => { for (let i = 0; i < n; i++) { __aim.test.update(1/60); } __aim.test.render(); };
      step(2); o.aim = Aim3D.info().drillAims; step(40); o.locked = q.drillWind <= Z.CFG.bossDrill.lock; step(20); o.fly = [Aim3D.info().drills, Zs.drills.length]; const hp = Zs.hp; step(120); o.hurt = [Zs.hp < hp, Zs.drills.length]; G.targets = []; Zs.boss = null; Zs.hp = Zs.maxHp; return o; })()""")
    check('角ドリルの予告線と飛ぶドリルを描画し、被弾を反映する', seen == {'aim': 1, 'locked': True, 'fly': [1, 1], 'hurt': [True, 0]}, seen)

    # 天候と時間の表示
    seen = []
    for wave in (1, 2, 3, 4, 5):
        p.evaluate('w => { const s = __aim.zombie(); s.wave = w; s.spawnTimer = 1e9; G.ambT = 0; G.boltT = 0; G.targets = []; }', wave)
        frames(2)
        seen.append(p.evaluate("[Aim3D.info().stage, document.querySelector('#zStage').textContent, getComputedStyle(document.querySelector('#zRain')).display]"))
    check('ウェーブに応じて時間と天候が変わる', [v[0] for v in seen] == [1, 2, 3, 4, 5] and '赤い月' in seen[4][1] and [v[2] for v in seen] == ['none', 'none', 'block', 'block', 'block'], seen)
    p.evaluate('__aim.test.quitToMenu()')
    check('メニューへ戻ると天候の演出を消し、主武器に戻る', p.evaluate("[getComputedStyle(document.querySelector('#zRain')).display, G.zSlot]") == ['none', 0])
    p.mouse.wheel(0, 100); p.wait_for_timeout(100)
    check('メニューではホイールで武器を切り替えない', p.evaluate('G.zSlot') == 0)
    check('エラーなし(追加機能)', not errs, errs)
    close_ctx(ctx)
