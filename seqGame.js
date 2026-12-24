/*
 * ミニゲーム「順番おぼえ射撃」: 訓練場に立つ3Dの的が順番に光るので、同じ順番で撃つ。
 * 画面遷移: メニュー → ミニゲーム一覧 → ステージ選択 → プレイ。
 * 3D描画・視点操作・命中判定は index.html の本体（render / mouseLookBy / trackingContact）を使う。
 */
/*
 * 仕様の要点
 *  - 全20ステージ。覚える数は短い順番から1つずつ増え、ステージの目標の数を撃ち切ればクリア。
 *  - 撃ち間違えると同じ順番をもう一度見る。ミス0回=星3、1回=星2、2回=星1、3回で失敗。
 *  - 的に当たらない射撃は数えない（外してもミスにならない）。移動はできず、視点だけ動かす。
 *  - 前のステージをクリアすると次が開く。星の最高記録は localStorage(KEY) に保存する。
 */
(function () {
  'use strict';

  const KEY = 'aimtrainer.minigame.sequence.v1', MAX_MISS = 3, SPREAD = 11; // SPREAD=的どうしの角度(度)
  const BASE = '#4a524a', LIT = '#fff000', HIT = '#4fd14f', WRONG = '#e0402f';
  const LEVEL_NAME = ['かんたん', 'ふつう', 'むずかしい', '激ムズ', '地獄'];
  // goal=最後に覚える数 / targets=的の数 / on=1つが光る秒数 / level=難易度(1〜5)
  const STAGES = [3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 10].map((goal, i) => ({
    goal, targets: 6 + Math.floor(i / 5), on: Math.round((0.55 - i * 0.015) * 1000) / 1000, level: 1 + Math.floor(i / 4)
  }));
  const starsFor = miss => miss >= MAX_MISS ? 0 : MAX_MISS - miss;
  const sanitizeStars = raw => STAGES.map((_, i) => { const v = Array.isArray(raw) ? Math.floor(Number(raw[i])) : 0; return v >= 1 && v <= 3 ? v : 0; });

  const el = id => document.getElementById(id);
  let stars = sanitizeStars(null), memory = null, prevMode = 'aim';
  // phase: 'show'=光らせて見せている / 'input'=撃つ番 / 'next'=次へ進む前の間 / 'over'=結果表示
  let cur = 0, seq = [], pos = 0, miss = 0, phase = 'over', timer = 0, paused = false, flash = null, raf = 0, last = 0;

  function load() { try { stars = sanitizeStars(JSON.parse(localStorage.getItem(KEY))); } catch (e) { stars = sanitizeStars(memory); } }
  function save() { memory = stars.slice(); try { localStorage.setItem(KEY, JSON.stringify(stars)); } catch (e) { /* 保存不可の環境ではこの画面の間だけ保持 */ } }
  const starHtml = n => [1, 2, 3].map(i => '<i class="' + (i <= n ? 'on' : '') + '">★</i>').join('');
  const playing = () => G.phase === 'seq';

  function showStages() {
    load();
    el('sqGrid').innerHTML = STAGES.map((s, i) => {
      const open = i === 0 || stars[i - 1] > 0 || stars[i] > 0;
      return '<button data-stage="' + i + '"' + (open ? '' : ' disabled') + ' aria-label="ステージ' + (i + 1) + (open ? ' 星' + stars[i] : ' 未開放') + '"><b>' + (open ? i + 1 : '🔒') + '</b><span class="mg-stars">' + starHtml(stars[i]) + '</span><small class="mg-lv' + s.level + '">' + LEVEL_NAME[s.level - 1] + '</small></button>';
    }).join('');
    el('sqTotal').textContent = '★ ' + stars.reduce((a, v) => a + v, 0) + ' / ' + STAGES.length * 3;
    el('miniList').classList.add('hidden');
    el('sqStages').classList.remove('hidden');
  }

  // 的は自分の正面に扇状に並べる。手前と奥を交互にして奥行きを出す。
  function makeTargets(n) {
    return Array.from({ length: n }, (_, i) => {
      const a = (i - (n - 1) / 2) * SPREAD * Math.PI / 180, d = i % 2 ? 13 : 10, x = Math.sin(a) * d, z = 7 - Math.cos(a) * d;
      const y = -0.12 + 0.1 * Math.sin(x * 0.12 + z * 0.04) + 0.05 * Math.cos(x * 0.24 - z * 0.07); // 地面の高さ
      return { id: 'seq' + i, targetType: 'ground', st: 'live', a: 1, color: BASE, yaw: -a, world3d: { position: [x, y, z], radius: 0.6, distance: d } };
    });
  }

  function startStage(i) {
    audioInit();
    if (!playing()) prevMode = G.gameMode;
    cur = i; miss = 0; seq = []; flash = null; paused = false;
    G.gameMode = 'aim'; G.phase = 'seq';
    G.keys = Object.create(null); Object.assign(G.player, { x: 0, z: 0, originX: 0, originZ: 0, height: 1.7, jumpY: 0, vy: 0, grounded: true });
    G.view.x = 0; G.view.y = 0; G.ads = 0; G.adsWanted = false; G.reloadT = 0; G.inspectT = 0; G.rec = 0; G.flash = 0; G.shake = 0;
    G.tracers = []; G.explosions = []; G.deathFx = []; G.targets = makeTargets(STAGES[i].targets);
    ['menu', 'sqStages', 'sqPause', 'sqResult'].forEach(id => el(id).classList.add('hidden'));
    el('sqPlay').classList.remove('hidden');
    const start = Math.max(2, STAGES[i].goal - 3);
    while (seq.length < start) grow();
    watch();
    requestLock();
    cancelAnimationFrame(raf); last = 0; raf = requestAnimationFrame(frame);
  }
  // 順番を1つ伸ばす。同じ的は続けない。
  function grow() {
    let n;
    do { n = Math.floor(Math.random() * STAGES[cur].targets); } while (n === seq[seq.length - 1]);
    seq.push(n);
  }
  function watch() {
    phase = 'show'; pos = 0; timer = 0; flash = null;
    G.targets.forEach(t => { t.color = BASE; });
    say('よく見て覚えよう');
  }
  function say(text) {
    el('sqMsg').textContent = text;
    el('sqInfo').textContent = 'ステージ ' + (cur + 1) + '　覚える数 ' + seq.length + ' / ' + STAGES[cur].goal + '　ミス ' + miss + ' / ' + MAX_MISS;
  }

  // 画面中央の照準で撃つ。当たった的のうち一番手前を選ぶ。
  function shoot() {
    if (!playing() || paused || phase !== 'input') return;
    G.rec = 1; G.flash = 1; SFX.shot();
    const camera = cameraOpts(), ray = screenRay(W / 2, H / 2, camera);
    const hit = G.targets.map(t => trackingContact(t, camera, ray)).filter(Boolean).sort((a, b) => a.depth - b.depth)[0];
    if (!hit) return;
    const i = G.targets.indexOf(hit.t);
    light(i, i === seq[pos] ? HIT : WRONG, 0.25);
    if (i !== seq[pos]) {
      miss++; SFX.foul();
      if (miss >= MAX_MISS) return finish(false, '3回まちがえました。');
      phase = 'next'; timer = 1.1; say('まちがい！ もう一度見せます');
      return;
    }
    SFX.hit(); pos++;
    if (pos < seq.length) return say('撃て！ ' + pos + ' / ' + seq.length);
    if (seq.length >= STAGES[cur].goal) return finish(true, miss ? 'ミス ' + miss + ' 回でクリアしました。' : 'ノーミスでクリアしました。');
    grow(); phase = 'next'; timer = 0.9; say('成功！ 次は1つ増えます');
  }
  function light(i, color, seconds) {
    if (flash) G.targets[flash.i].color = BASE;
    G.targets[i].color = color; flash = { i, t: seconds };
  }
  function finish(clear, text) {
    phase = 'over';
    const got = clear ? starsFor(miss) : 0;
    if (got > stars[cur]) { stars[cur] = got; save(); }
    say(clear ? 'クリア！' : '失敗');
    el('sqResultTitle').textContent = clear ? 'クリア！' : '失敗';
    el('sqResultStars').innerHTML = starHtml(got);
    el('sqResultText').textContent = text;
    el('sqNext').classList.toggle('hidden', !clear || cur === STAGES.length - 1);
    el('sqResult').classList.remove('hidden');
    releaseLock();
    SFX[clear ? 'start' : 'foul']();
  }

  function advance(dt) {
    G.rec = Math.max(0, G.rec - dt / 0.16); G.flash = Math.max(0, G.flash - dt * 14);
    if (flash && (flash.t -= dt) <= 0) { G.targets[flash.i].color = BASE; flash = null; }
    if (phase === 'next') {
      if ((timer -= dt) <= 0) watch();
    } else if (phase === 'show') {
      const on = STAGES[cur].on, step = on + 0.25, before = timer;
      timer += dt;
      // 0.8秒待ってから、step 秒ごとに順番の的を光らせる
      const k = Math.floor((timer - 0.8) / step);
      if (k >= 0 && k < seq.length && k !== Math.floor((before - 0.8) / step)) { light(seq[k], LIT, on); SFX.count(); }
      if (timer >= 0.8 + seq.length * step) { phase = 'input'; say('撃て！ 0 / ' + seq.length); }
    }
  }
  // 光っている的を輪で囲む。3Dの色だけだと遠くの的が見分けにくいため。
  function mark() {
    const t = flash && G.targets[flash.i], x = t ? tx(t) : NaN, m = el('sqMark');
    m.classList.toggle('hidden', !Number.isFinite(x));
    if (Number.isFinite(x)) Object.assign(m.style, { left: x + 'px', top: ty(t) + 'px', borderColor: t.color });
  }
  function frame(now) {
    if (!playing()) return;
    const dt = last ? Math.min(0.25, (now - last) / 1000) : 0; last = now;
    if (!paused) advance(dt);
    render();
    mark();
    el('crosshair').classList.toggle('hidden', paused || phase === 'over'); // render() は本体の訓練中以外は照準を隠すので戻す
    raf = requestAnimationFrame(frame);
  }

  function pause() {
    if (!playing() || paused || phase === 'over') return;
    paused = true; el('sqPause').classList.remove('hidden'); releaseLock();
  }
  function resume() { paused = false; el('sqPause').classList.add('hidden'); requestLock(); }
  // 3Dの射撃場を片付けて、ステージ選択へ戻る。
  function leave() {
    cancelAnimationFrame(raf); raf = 0; phase = 'over';
    el('sqPlay').classList.add('hidden');
    quitToMenu();
    setGameMode(prevMode);
    el('menu').classList.add('hidden');
    showStages();
  }

  el('mgOpenSeq').addEventListener('click', showStages);
  el('sqBackList').addEventListener('click', () => { el('sqStages').classList.add('hidden'); el('miniList').classList.remove('hidden'); });
  el('sqGrid').addEventListener('click', e => { const b = e.target.closest('button[data-stage]'); if (b && !b.disabled) startStage(Number(b.dataset.stage)); });
  el('sqResume').addEventListener('click', resume);
  el('sqQuit').addEventListener('click', leave);
  el('sqToStages').addEventListener('click', leave);
  el('sqRetry').addEventListener('click', () => startStage(cur));
  el('sqNext').addEventListener('click', () => startStage(cur + 1));
  document.addEventListener('mousemove', e => { if (playing() && !paused && phase !== 'over') mouseLookBy(e.movementX, e.movementY, 1); });
  document.addEventListener('mousedown', e => {
    if (!playing() || paused || phase === 'over' || e.button !== 0 || e.target.closest('button')) return;
    e.preventDefault();
    if (!document.pointerLockElement) requestLock();
    shoot();
  });
  // マウスの固定中に Esc を押すとブラウザが固定を解くので、それを一時停止にする。
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement) pause(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  // 本体や反射ゲームの Esc 処理より先に判定する（capture）。
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (playing()) { if (phase === 'over') leave(); else if (!paused) pause(); else resume(); }
    else if (!el('sqStages').classList.contains('hidden')) el('sqBackList').click();
    else return;
    e.stopImmediatePropagation();
  }, true);

  window.SeqGame = { STAGES, KEY, MAX_MISS, starsFor, sanitizeStars, state: () => ({ stage: cur, seq: seq.slice(), pos, miss, phase, paused }) };
})();
