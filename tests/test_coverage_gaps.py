"""実操作・環境異常で到達できるが、これまで未実行だった分岐の回帰テスト。

対象は「実際のプログラムが通る」処理のみ。到達しないコードは
tests/coverage_exclusions.py に理由付きで登録しており、ここでは呼び出さない。

  * キーボード入力(W/A/S/D/Shift/Ctrl/C/Space/V/R)と一時停止中の無視
  * 範囲端での折り返し、壁際で軸ごとに滑る移動
  * 自動連射(長押し)、セミ切替、真後ろを向いたときの精密射撃
  * 視点が横・後ろを向いて標的を置けない場合のスポーン失敗と再試行
  * 移動標的どうしの衝突回避、消滅中標的を含む視点合わせ、極端な視点入力
  * 中ボタン・movementX無し・クリックでのポインターロック再取得
  * 設定UI(描画品質、リロード無効化)
  * 全画面の要求/解除の失敗(同期例外・Promise拒否)
  * WebGL非対応・全シェーダー失敗時の安全な無効化
"""
import math

RUN_CFG = {'mode': 'flick', 'time': 60, 'diff': 'normal', 'size': 'M', 'move': 'none', 'freq': 'mid'}


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # ------------------------------------------------------------------
    # 訓練中(running)のキー入力・移動・射撃・視点
    # ------------------------------------------------------------------
    ctx, p, errs, reqs = new_page(b, cfg=RUN_CFG, settings={'lock': False, 'volume': 0})
    p.click('#btnStart')
    p.evaluate('G.cd = 0.01')  # カウントダウンを短縮して running へ
    check('網羅: 訓練がrunningへ遷移する', wait_phase(p, 'running', 12))
    # 以降は update() を直接呼んで決定的に進める(rafループは止める)。移動は障害物なしで検証する。
    p.evaluate("""() => {
      __aim.test.stopLoop(); G.targets = []; G.spawnQueued = 0; G.limit = 9999; G.t = 0;
      window.__origBlocked = Aim3D.isPlayerBlocked; Aim3D.isPlayerBlocked = () => false;
      G.player.x = 0; G.player.z = 0; G.player.originX = 0; G.player.originZ = 0; G.view.x = 0; G.view.y = 0;
    }""")

    # --- S/A キー: 後退・左移動 ---
    p.keyboard.down('s'); p.keyboard.down('a')
    keys = p.evaluate('() => ({s: G.keys.s === true, a: G.keys.a === true})')
    pos = p.evaluate('() => { updatePlayer(.1); return {x: G.player.x, z: G.player.z}; }')
    check('キー: S/Aキーで後退・左へ移動する', keys == {'s': True, 'a': True} and pos['x'] < 0 and pos['z'] > 0, (keys, pos))
    p.keyboard.up('s'); p.keyboard.up('a')
    check('キー: キーを離すとG.keysがfalseに戻る', p.evaluate('() => G.keys.s === false && G.keys.a === false'))

    # --- 範囲端を越える移動は境界で折り返す(D キー) ---
    p.keyboard.down('d')
    x = p.evaluate('() => { G.player.x = 7.9; G.player.z = 0; updatePlayer(.1); return G.player.x; }')
    check('移動: 範囲端を越える移動は境界で折り返す(8m端→7.58m)', abs(x - 7.58) < 1e-6, x)
    p.keyboard.up('d')

    # --- 壁際: 斜め移動が塞がれたら通れる軸だけで滑る ---
    p.keyboard.down('d'); p.keyboard.down('s')
    slide = p.evaluate("""() => {
      Aim3D.isPlayerBlocked = (x, z) => x > 0.01;   // x方向に壁がある
      G.player.x = 0; G.player.z = 0; updatePlayer(.1);
      const out = {x: G.player.x, z: G.player.z};
      Aim3D.isPlayerBlocked = () => false;
      return out;
    }""")
    check('移動: 壁際の斜め移動は壁に沿ってz軸だけ滑る', slide['x'] == 0 and slide['z'] > 0.3, slide)
    p.keyboard.up('d'); p.keyboard.up('s')

    # --- Space / Shift / Ctrl / C ---
    sp = p.evaluate("""() => {
      const e = new KeyboardEvent('keydown', {key: ' ', bubbles: true, cancelable: true});
      document.dispatchEvent(e);
      const down = G.keys.space === true, prevented = e.defaultPrevented;
      document.dispatchEvent(new KeyboardEvent('keyup', {key: ' ', bubbles: true}));
      return {down, prevented, up: G.keys.space === false};
    }""")
    check('キー: Spaceは押下で保持・既定動作を抑止し、解放でfalseに戻る', sp == {'down': True, 'prevented': True, 'up': True}, sp)
    mods = {}
    for key, name in (('Shift', 'shift'), ('Control', 'control'), ('c', 'c')):
        p.keyboard.down(key)
        mods[name] = p.evaluate("(n) => G.keys[n] === true", name)
        p.keyboard.up(key)
        mods[name + '_up'] = p.evaluate("(n) => G.keys[n] === false", name)
    check('キー: Shift/Ctrl/Cが押下・解放で反映される', all(mods.values()), mods)
    p.evaluate('G.paused = true')
    p.keyboard.down('w')
    ignored = p.evaluate('() => G.keys.w !== true')
    p.keyboard.up('w')
    p.evaluate('() => { G.paused = false; G.keys = Object.create(null); }')
    check('キー: 一時停止中の移動キーは無視される', ignored)

    # --- V: セミ/フル切替 ---
    v = p.evaluate("""() => {
      C.weapon = 'assault'; G.fireMode = 'auto';
      const press = opts => document.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key: 'v', bubbles: true}, opts)));
      press({}); const semi = G.fireMode === 'semi';
      press({repeat: true}); const repeatIgnored = G.fireMode === 'semi';
      press({}); const back = G.fireMode === 'auto';
      C.weapon = 'handgun'; press({}); const nonAutomatic = G.fireMode === 'auto';
      C.weapon = 'assault';
      return {semi, repeatIgnored, back, nonAutomatic};
    }""")
    check('キー: Vで連射武器のみセミ/フルが切り替わり、長押しリピートと非連射武器は無視',
          v == {'semi': True, 'repeatIgnored': True, 'back': True, 'nonAutomatic': True}, v)

    # --- R: リロード開始 / 完了で弾が戻る ---
    rl = p.evaluate("""() => {
      S.reload = true; C.weapon = 'assault'; G.ammo = 5; G.reloadT = 0; G.phase = 'running'; G.paused = false;
      document.dispatchEvent(new KeyboardEvent('keydown', {key: 'r', bubbles: true}));
      const started = G.reloadT > 0;
      update(2);   // リロード秒数(1.8s)を超えて進める
      const done = G.reloadT === 0 && G.ammo === __aim.test.weaponInfo().mag;
      G.ammo = 5;
      document.dispatchEvent(new KeyboardEvent('keydown', {key: 'r', bubbles: true, repeat: true}));
      const repeatIgnored = G.reloadT === 0;
      G.ammo = __aim.test.weaponInfo().mag;
      return {started, done, repeatIgnored};
    }""")
    check('キー: Rでリロード開始し、時間経過で弾数が満タンに戻る(長押しリピートは無視)', rl == {'started': True, 'done': True, 'repeatIgnored': True}, rl)

    # --- 長押しの自動連射 / セミ・非連射武器では連射しない ---
    auto = p.evaluate("""() => {
      G.targets = []; C.mode = 'flick'; C.weapon = 'assault'; S.reload = true; G.ammo = 30; G.reloadT = 0;
      G.phase = 'running'; G.paused = false; G.stats = __aim.test.newStats(); G.spawnQueued = 0;
      G.fireMode = 'auto'; G.triggerHeld = true; G.cool = .01; update(.02); const autoShots = G.stats.shots;
      G.fireMode = 'semi'; G.triggerHeld = true; G.cool = .01; update(.02); const semiShots = G.stats.shots;
      C.weapon = 'handgun'; G.fireMode = 'auto'; G.triggerHeld = true; G.cool = .01; update(.02); const manualShots = G.stats.shots;
      G.triggerHeld = false; C.weapon = 'assault'; G.cool = 0; G.fireMode = 'auto';
      return {autoShots, semiShots, manualShots};
    }""")
    check('射撃: 長押しはフルオートのみ自動連射し、セミ/非連射武器では連射しない', auto == {'autoShots': 1, 'semiShots': 1, 'manualShots': 1}, auto)

    # --- 精密射撃: 真後ろを向いて標的が投影できなくても射撃・集計が壊れない ---
    prec = p.evaluate("""() => {
      C.mode = 'precision'; C.weapon = 'assault'; G.view.x = 0; G.view.y = 0;
      G.targets = [__make3DTestTarget(W/2, H/2, .05)];
      G.view.x = __aim.test.pixelsPerDegree() * 180;   // 真後ろ: 標的は画面外(投影NaN)
      const nanX = Number.isNaN(tx(G.targets[0]));
      G.stats = __aim.test.newStats(); G.cool = 0; G.ammo = 30; G.reloadT = 0; G.phase = 'running'; G.paused = false;
      const fired = fire(), s = G.stats;
      const out = {nanX, fired, shots: s.shots, misses: s.misses, hits: s.hits, impacts: s.impacts.length};
      G.view.x = 0; G.targets = []; C.mode = 'flick';
      return out;
    }""")
    check('射撃: 標的が背後で投影不能でも精密射撃はミス扱いで着弾を記録しない',
          prec == {'nanX': True, 'fired': True, 'shots': 1, 'misses': 1, 'hits': 0, 'impacts': 0}, prec)

    # --- 真横を向くと標的を置けない: 生成失敗は待機のまま再試行される ---
    side = p.evaluate("""() => {
      C.mode = 'flick'; G.targets = []; G.spawnQueued = 2; G.view.x = W; G.view.y = 0; G.phase = 'running'; G.paused = false;
      const pick = __aim.test.pickPos(.055), spawn = __aim.test.spawnTarget({});
      update(.016);
      const out = {pick, spawn, targets: G.targets.length, queued: G.spawnQueued};
      G.view.x = 0; G.spawnQueued = 0;
      return out;
    }""")
    check('スポーン: 真横を向くと配置不能でnullを返し、待機中の出現数は減らない',
          side == {'pick': None, 'spawn': None, 'targets': 0, 'queued': 2}, side)

    # --- 視点合わせ: 消滅中の標的は無視 / 極端な上方向入力は上限へ ---
    look = p.evaluate("""() => {
      G.view.x = 0; G.view.y = 0;
      const fading = __make3DTestTarget(W/2, H/2, .05); fading.st = 'out'; G.targets = [fading];
      __aim.lookAt(W/2 + 60, H/2 + 10);
      const finiteAfterFading = Number.isFinite(G.view.x) && Number.isFinite(G.view.y);
      G.view.x = 0; G.view.y = 0; G.targets = [];
      __aim.lookAt(1e12, -1e12);
      const L = __aim.test.lookLimits(), clampedUp = Math.abs(G.view.y + L.up) < 1e-6, y = G.view.y;
      G.view.x = 0; G.view.y = 0;
      return {finiteAfterFading, clampedUp, y};
    }""")
    check('視点: 消滅中の標的を無視して視点合わせでき、極端な上方向入力は上限(-89度)へ丸める',
          look['finiteAfterFading'] and look['clampedUp'], look)

    # --- 移動標的どうしの衝突: 近接すると反転して位置を戻す ---
    col = p.evaluate("""() => {
      const origOcc = Aim3D.isOccluded; Aim3D.isOccluded = () => false;
      G.view.x = 0; G.view.y = 0; G.player.x = 0; G.player.z = 0;
      const a = __make3DTestTarget(W/2, H/2, .05, {worldMove: {axis: [1, 0, 0], range: 6, speed: 1}});
      const other = __make3DTestTarget(W/2, H/2, .05);
      other.world3d.position[0] += (a.world3d.radius + other.world3d.radius + .15) * .8;  // 接触距離の内側
      G.targets = [a, other];
      moveTarget(a, .1);
      const crashed = {offset: a.worldMove.offset, direction: a.worldMove.direction};
      other.world3d.position[0] += 20;                                                    // 十分離す
      a.worldMove.offset = 0; a.worldMove.direction = 1; a.world3d.position = a.worldMove.origin.slice();
      moveTarget(a, .1);
      const free = {offset: a.worldMove.offset, direction: a.worldMove.direction};
      Aim3D.isOccluded = origOcc; G.targets = [];
      return {crashed, free};
    }""")
    check('標的移動: 他標的と接触する位置へは進まず反転し、離れていれば通常どおり移動する',
          col['crashed']['offset'] == 0 and col['crashed']['direction'] == -1 and col['free']['offset'] > 0 and col['free']['direction'] == 1, col)

    # --- マウス: 中ボタンは無視 / movementXが無いmousemoveは無視 ---
    mouse = p.evaluate("""() => {
      G.phase = 'running'; G.paused = false; G.stats = __aim.test.newStats(); G.cool = 0; C.mode = 'flick';
      G.targets = []; G.ammo = 30; G.reloadT = 0; G.triggerHeld = false;
      const cv = document.querySelector('#cv'), ev = new MouseEvent('mousedown', {button: 1, bubbles: true, cancelable: true});
      cv.dispatchEvent(ev);
      const middleIgnored = G.stats.shots === 0 && ev.defaultPrevented === false && G.triggerHeld === false;
      const before = {x: G.view.x, y: G.view.y};
      document.dispatchEvent(new Event('mousemove'));   // movementX/Y が undefined
      const noMovementIgnored = G.view.x === before.x && G.view.y === before.y;
      return {middleIgnored, noMovementIgnored};
    }""")
    check('マウス: 中ボタンと、movementXを持たないmousemoveは視点・射撃に影響しない',
          mouse == {'middleIgnored': True, 'noMovementIgnored': True}, mouse)

    # --- クリックでポインターロックを再取得 ---
    p.evaluate("""() => {
      S.lock = true; window.__lockCalls = 0; G.phase = 'running'; G.paused = false;
      const cv = document.querySelector('#cv');
      cv.requestPointerLock = function () { window.__lockCalls++; return Promise.resolve(); };
    }""")
    p.click('#cv')
    calls = p.evaluate('() => window.__lockCalls')
    p.evaluate("() => { delete document.querySelector('#cv').requestPointerLock; S.lock = false; G.lockWanted = false; G.triggerHeld = false; }")
    check('マウス: ロック解除中に画面をクリックするとポインターロックを再要求する', calls >= 1, calls)
    p.evaluate('() => { Aim3D.isPlayerBlocked = window.__origBlocked; }')
    check('網羅: 訓練中の操作で実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # ------------------------------------------------------------------
    # カウントダウン中(開始前の3秒)のキー入力・クリック
    # ------------------------------------------------------------------
    ctx, p, errs, reqs = new_page(b, cfg=RUN_CFG, settings={'lock': False, 'volume': 0})
    p.click('#btnStart')
    p.evaluate("""() => {
      __aim.test.stopLoop();   // カウントダウン状態のまま固定する
      S.lock = true; window.__lockCalls = 0;
      document.querySelector('#cv').requestPointerLock = function () { window.__lockCalls++; return Promise.resolve(); };
    }""")
    phase = p.evaluate('() => G.phase')
    p.keyboard.down('w')
    w_down = p.evaluate('() => G.keys.w === true')
    p.keyboard.up('w')
    p.click('#cv')
    calls = p.evaluate('() => window.__lockCalls')
    shots = p.evaluate('() => G.stats.shots')
    check('カウントダウン中: 移動キーは受け付け、クリックでポインターロックを再要求するが射撃はしない',
          phase == 'countdown' and w_down and calls >= 1 and shots == 0, (phase, w_down, calls, shots))
    check('カウントダウン中の操作で実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    # ------------------------------------------------------------------
    # メニュー: 設定UI、全画面解除の失敗
    # ------------------------------------------------------------------
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0})
    p.click('#btnSettings')
    p.select_option('#sQuality', 'high')
    q = p.evaluate("() => ({quality: S.quality, saved: JSON.parse(localStorage.getItem('aimtrainer.settings.v1')).quality})")
    check('設定: 描画品質を変更すると反映・保存される', q == {'quality': 'high', 'saved': 'high'}, q)
    p.evaluate("() => { S.reload = true; C.weapon = 'assault'; G.reloadT = .8; G.ammo = 2; }")
    p.uncheck('#sReload')
    rel = p.evaluate("() => ({reload: S.reload, reloadT: G.reloadT, ammo: G.ammo, mag: __aim.test.weaponInfo().mag})")
    check('設定: リロードを無効にすると進行中のリロードを終了して弾数を満タンに戻す',
          rel['reload'] is False and rel['reloadT'] == 0 and rel['ammo'] == rel['mag'], rel)
    p.check('#sReload')

    fsq = p.evaluate("""async () => {
      Object.defineProperty(document, 'fullscreenElement', {configurable: true, get: () => document.documentElement});
      const orig = document.exitFullscreen; let called = 0;
      document.exitFullscreen = () => { called++; return Promise.reject(new Error('exit denied')); };
      __aim.test.quitToMenu();
      await new Promise(r => setTimeout(r, 30));
      delete document.fullscreenElement; document.exitFullscreen = orig;
      return {called, phase: G.phase};
    }""")
    check('全画面: 解除に失敗(Promise拒否)してもメニューへ戻れて例外を出さない', fsq == {'called': 1, 'phase': 'menu'} and not errs, (fsq, errs))
    close_ctx(ctx)

    # ------------------------------------------------------------------
    # 全画面の要求失敗(テストモード無効の実運用パス): Promise拒否 / 同期例外
    # ------------------------------------------------------------------
    fs_script = """(() => {
      window.__aimTestMode = false;
      Object.defineProperty(document, 'fullscreenEnabled', {configurable: true, get: () => true});
      window.__fsCalls = 0; window.__fsMode = 'reject';
      Element.prototype.requestFullscreen = function () {
        window.__fsCalls++;
        if (window.__fsMode === 'throw') throw new Error('sync fullscreen failure');
        return Promise.reject(new Error('fullscreen denied'));
      };
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=fs_script)
    p.click('#btnStart')
    p.wait_for_timeout(100)
    n1 = p.evaluate('() => window.__fsCalls')
    p.evaluate("() => { window.__fsMode = 'throw'; __aim.startSession(); }")
    n2 = p.evaluate('() => window.__fsCalls')
    p.wait_for_timeout(50)
    check('全画面: 要求が拒否・例外になっても訓練を開始でき、例外が外へ出ない',
          n1 == 1 and n2 == 2 and p.evaluate('() => G.phase') == 'countdown' and not errs, (n1, n2, errs))
    close_ctx(ctx)

    # ------------------------------------------------------------------
    # WebGL 非対応・全シェーダー失敗: 標的を生成せず、描画呼び出しも安全
    # ------------------------------------------------------------------
    no_webgl = """(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...args) {
        if (type === 'webgl' || type === 'experimental-webgl') return null;
        return original.call(this, type, ...args);
      };
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=no_webgl)
    r = p.evaluate("""() => ({
      spawn: __aim.test.spawnTarget({pos: {x: W/2, y: H/2}}),
      render: __aim.test.render(),
      startDisabled: document.getElementById('btnStart').disabled,
      errorShown: !document.getElementById('graphicsError').classList.contains('hidden')
    })""")
    check('WebGL非対応: 3D標的を生成せず描画もfalse、開始ボタンは無効でエラー画面を表示',
          r == {'spawn': None, 'render': False, 'startDisabled': True, 'errorShown': True}, r)
    check('WebGL非対応: 実行時エラーなし', not errs, errs)
    close_ctx(ctx)

    shader_fail = """(() => {
      WebGLRenderingContext.prototype.getShaderParameter = function () { return false; };
      console.error = function () {};
    })();"""
    ctx, p, errs, reqs = new_page(b, settings={'lock': False, 'volume': 0}, init_script=shader_fail)
    r = p.evaluate("""() => {
      const rendered = Aim3D.render({quality: 'standard', targets: []});
      return {rendered: rendered === undefined, info: Aim3D.info().supported === false && !!Aim3D.info().error};
    }""")
    check('全シェーダー失敗: 無効化された描画関数を呼んでも何も起きず、情報にエラーを保持', r == {'rendered': True, 'info': True}, r)
    check('全シェーダー失敗: 実行時エラーなし', not errs, errs)
    close_ctx(ctx)
