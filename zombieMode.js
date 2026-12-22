/*
 * ゾンビモード ゲームロジック（描画・DOMから独立）。
 * 仕様: docs/AI-test_zombie_mode_spec_v1.0_20261216.md
 *
 * - すべての座標はワールド座標（x, z）。カメラの向きや画面座標には依存しない。
 * - 乱数・地形高さ・障害物判定は呼び出し側から注入できるため、単体テスト可能。
 * - 本ファイルは index.html の AIM練習ロジックへ依存しない（gameMode 分離）。
 */
(function (root) {
  'use strict';

  /* ---- 一元管理する設定値（初期バランス案。プレイテストで調整する仮値） ---- */
  const CFG = Object.freeze({
    maxHp: 100,                 // プレイヤー最大HP
    intrusionDamage: 20,        // 侵入1回のダメージ
    yardSide: 8,                // 陣地一辺（ワールド単位）
    reentryCooldown: 2.0,       // 同一ゾンビが再侵入してもダメージを与えない時間(秒)
    damageInterval: 0.25,       // プレイヤーへのダメージ適用の最小間隔(秒)
    maxIntrusionsPerFrame: 2,   // 同一フレームで適用する侵入ダメージの最大数
    spawnRingMin: 14,           // 陣地中心からのスポーン最小距離（陣地外・視界外から歩いて来る）
    spawnRingMax: 19,
    spawnSectors: 8,            // 360度を均等に分けた出現セクタ数（4方向への偏りを防ぐ）
    firstSpawnDelay: 1.5,
    startMaxAlive: 3,           // 開始時の同時出現数（3体以下）
    hardMaxAlive: 12,           // 同時出現の絶対上限
    killsPerWave: 6,            // ウェーブ1の敵数（以降 waveGrowth ずつ増える）
    waveGrowth: 2,
    waveBreak: 10,              // ウェーブクリア後、次のウェーブまでの待ち時間(秒)
    // ボス（2026-12-21）: bossWave に1体出現し、倒すとクリア。HPが2/3・1/3を切るたびにノックバック→停止→加速。
    bossEvery: 5, bossHpGrowth: 0.6, bossHp: 1200, // エンドレスでは2体目以降のボスのHPが +60% ずつ増える
 bossScale: 1.9, bossRadius: 0.85,
    bossSpeeds: Object.freeze([0.6, 0.95, 1.4]),       // フェーズ別の接近速度(m/s)
    bossAtkInterval: Object.freeze([2.4, 2.0, 1.5]),   // フェーズ別の攻撃周期(秒)
    bossAtkDamage: Object.freeze([25, 30, 35]),        // フェーズ別の1撃ダメージ
    bossKnockDist: 3.2, bossKnockDur: 0.45, bossStun: 1.0, bossKnockJump: 1.4, // ノックバックは弧を描いて飛ぶ（真後ろ±20°は除外）
    bossHopCd: Object.freeze([0, 3.6, 2.2]),           // 横移動(ジャンプ)の間隔(秒)。第1形態はなし
    bossHopDist: Object.freeze([0, 2.8, 3.8]), bossHopDur: 0.55, bossHopJump: 1.0,
    bossMinionCap: 3, bossMinionInterval: 5,           // ボス戦中の取り巻き（ボス含め同時3体まで）
    fenceMargin: 0.15,         // 柵(陣地境界)の外側でゾンビが止まる余白（ゾンビ半径に加算）
    zombieHp: 100,
    // 2026-12-21 変更: 武器に依らず 頭=1発で撃破 / 胴体=2発で撃破（体力の1/2）。四肢のみ武器ダメージ×倍率。
    headShotsToKill: 1,
    bodyShotsToKill: 2,
    limbMultiplier: 0.6,        // 四肢（腕・脚）
    attackDuration: 0.7,        // 侵入後の攻撃動作時間
    // 2026-12-21 変更: 侵入後は離脱せずその場に停止して攻撃を繰り返す（攻撃周期は reentryCooldown）。旧 retreatDuration(離脱→再侵入方式)は廃止。
    dyingDuration: 0.5,         // 倒れ込み時間（その後フェードアウトして消滅）
    staggerDuration: 0.18,      // 被弾時の怯み
    zombieRadius: 0.35,
    separationRadius: 0.8,
    maxSpeed: 5.2,              // 異常な速度上昇を防ぐ上限
    weaponDamage: Object.freeze({ handgun: 40, smg: 22, assault: 30, shotgun: 16, sniper: 150 }) // ゾンビモード専用の補正値（ペレット/発あたり）
  });

  const DIFFICULTY = Object.freeze({
    // 2026-12-21 敵の速度に幅を持たせる難易度を追加(slow=のんびり / extreme=猛スピード / insane=地獄)。speedは歩行速度倍率、intervalは出現間隔倍率。
    slow: Object.freeze({ speed: 0.6, interval: 1.5 }),
    easy: Object.freeze({ speed: 0.85, interval: 1.25 }),
    normal: Object.freeze({ speed: 1, interval: 1 }),
    hard: Object.freeze({ speed: 1.2, interval: 0.8 }),
    extreme: Object.freeze({ speed: 1.5, interval: 0.65 }),
    insane: Object.freeze({ speed: 1.9, interval: 0.5 })
  });
  const WEAPON_IDS = Object.freeze(['handgun', 'smg', 'assault', 'shotgun', 'sniper']);
  const ALIVE_CHOICES = Object.freeze([3, 5, 8]);
  const MAPS = Object.freeze({ forest: '暗闇の森', burnt: '焼野原', city: '市街地' });
  const WAVE_CHOICES = Object.freeze([3, 5, 7, 0]); // 最大ウェーブ。0=エンドレス（5ウェーブごとにボス）
  const DEFAULT_CONFIG = Object.freeze({ weapon: 'assault', difficulty: 'normal', maxAlive: 3, map: 'forest', maxWave: 5 });
  // ボスウェーブ判定: 固定ウェーブ制は最終ウェーブのみ、エンドレスは5の倍数ごと。
  const isBossWave = (state, wave) => state.maxWave > 0 ? wave === state.maxWave : wave % CFG.bossEvery === 0;
  const KEY_CONFIG = 'aimtrainer.zombie.config.v1';
  const KEY_HISTORY = 'aimtrainer.zombie.history.v1';
  const HISTORY_LIMIT = 200;

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const finite = (v, d) => (typeof v === 'number' && Number.isFinite(v) ? v : d);

  /* ---- 陣地（正方形）の幾何 ---- */
  function yardRect(cx, cz, side) {
    const h = (side == null ? CFG.yardSide : side) / 2;
    return { x0: cx - h, x1: cx + h, z0: cz - h, z1: cz + h, cx, cz };
  }
  function insideYard(x, z, yard) {
    return x >= yard.x0 && x <= yard.x1 && z >= yard.z0 && z <= yard.z1;
  }

  /* ---- 状態 ---- */
  function createState(opts) {
    const o = opts || {};
    const difficulty = DIFFICULTY[o.difficulty] ? o.difficulty : 'normal';
    const cap = clamp(Math.floor(finite(o.maxAlive, CFG.startMaxAlive)), 1, CFG.hardMaxAlive);
    return {
      phase: 'playing',              // 'playing' | 'gameOver'
      yard: yardRect(finite(o.cx, 0), finite(o.cz, 0), o.side),
      difficulty,
      userMaxAlive: cap,
      maxWave: WAVE_CHOICES.includes(o.maxWave) ? o.maxWave : DEFAULT_CONFIG.maxWave, bossCount: 0, bossSpawned: false,
      hp: CFG.maxHp, maxHp: CFG.maxHp,
      t: 0,                          // 生存時間（秒）
      kills: 0, wave: 1,
      waveKills: 0, waveSpawned: 0,  // 現ウェーブの撃破数・出現数（ノルマは waveQuota）
      breakT: 0, clearedWave: 0,     // >0 の間はウェーブクリア休憩中（次ウェーブまでの残り秒）
      damageCount: 0, damageTaken: 0,
      lastDamageT: -Infinity,
      spawnTimer: CFG.firstSpawnDelay,
      spawnBag: [],
      spawned: 0, nextId: 1,
      damageFlash: 0,                // HUD/被弾表現用（秒）
      hitDirs: []                    // 直近の被弾方向 [{x,z,life}]（矢印表示用）
    };
  }
  const waveForKills = kills => 1 + Math.floor(Math.max(0, kills) / CFG.killsPerWave);
  const waveQuota = wave => CFG.killsPerWave + CFG.waveGrowth * (Math.max(1, wave) - 1);
  function waveParams(state) {
    const wave = state.wave, d = DIFFICULTY[state.difficulty];
    return {
      maxAlive: Math.min(state.userMaxAlive, CFG.hardMaxAlive, CFG.startMaxAlive + (wave - 1)),
      spawnInterval: Math.max(0.9, (3.2 - 0.25 * (wave - 1)) * d.interval),
      speedScale: Math.min(2.6, (1 + 0.06 * (wave - 1)) * d.speed)
    };
  }

  /* ---- スポーン：陣地中心基準の360度。プレイヤーの向きには依存しない ---- */
  function nextSector(state, rng) {
    if (!state.spawnBag.length) {
      const bag = Array.from({ length: CFG.spawnSectors }, (_, i) => i);
      for (let i = bag.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [bag[i], bag[j]] = [bag[j], bag[i]]; }
      state.spawnBag = bag;
    }
    return state.spawnBag.pop();
  }
  function pickSpawnPoint(state, rng, isBlocked) {
    for (let attempt = 0; attempt < CFG.spawnSectors; attempt++) {
      const sector = nextSector(state, rng);
      const angle = (sector + rng()) * 2 * Math.PI / CFG.spawnSectors;
      const radius = CFG.spawnRingMin + rng() * (CFG.spawnRingMax - CFG.spawnRingMin);
      const x = state.yard.cx + Math.cos(angle) * radius, z = state.yard.cz + Math.sin(angle) * radius;
      if (insideYard(x, z, state.yard)) continue;
      if (isBlocked && isBlocked(x, z, 0.8)) continue; // 障害物に埋まる位置は避ける
      return { x, z, angle, sector };
    }
    return null;
  }

  function makeZombie(state, point, rng, groundY) {
    const wave = state.wave, scale = waveParams(state).speedScale;
    const runner = rng() < Math.min(0.4, 0.15 + 0.03 * (wave - 1));
    const walk = (0.9 + rng() * 0.5) * scale;
    const speed = clamp(runner ? walk * 1.9 : walk, 0.3, CFG.maxSpeed);
    const dx = state.yard.cx - point.x, dz = state.yard.cz - point.z;
    const heading = Math.atan2(dx, dz);
    const y = groundY ? groundY(point.x, point.z) : 0;
    const z = {
      id: state.nextId++, targetType: 'zombie', kind: 'zombie',
      st: 'in', a: 0, born: state.t, life: Infinity, marks: [],
      world3d: { position: [point.x, y, point.z], distance: Math.hypot(dx, dz), radius: 0.35 },
      yaw: heading, heading,
      humanMotion: { mode: 'normal', elapsed: 0, duration: 0, offset: 0, crouchBlend: 0, nextAt: Infinity },
      hp: CFG.zombieHp, hpMax: CFG.zombieHp,
      state: 'approach', stateT: 0,
      speed, runner, turnRate: 2.4 + rng() * 1.6, attackLength: CFG.attackDuration * (0.85 + rng() * 0.3),
      inside: false, pendingIntrusion: false, lastIntrusionT: -Infinity,
      stagger: 0, turnVel: 0, idleT: rng() * 10, dead: false, dyingT: 0, walkPhase: rng() * 2 * Math.PI,
      variant: { skin: rng(), cloth: rng(), build: 0.92 + rng() * 0.16 } // 見た目の個体差（描画側で利用）
    };
    return z;
  }
  /* ---- ボス：通常ゾンビを大型化し、HP・速度・攻撃を差し替える ---- */
  function makeBoss(state, point, rng, groundY) {
    const z = makeZombie(state, point, rng, groundY);
    z.boss = true; z.bossPhase = 1; z.runner = false;
    z.hp = z.hpMax = Math.round(CFG.bossHp * (1 + CFG.bossHpGrowth * (state.bossCount || 0))); z.speed = CFG.bossSpeeds[0]; z.turnRate = 1.3;
    z.attackLength = 0.9; z.atkInterval = CFG.bossAtkInterval[0]; z.atkDamage = CFG.bossAtkDamage[0];
    z.collR = CFG.bossRadius; z.world3d.radius = CFG.bossRadius;
    z.variant = { skin: 0.5, cloth: 0.5, build: CFG.bossScale };
    z.kbT = 0; z.kbDir = [0, 0];
    return z;
  }
  function bossEnterPhase(z, phase, yard) {
    z.bossPhase = phase; z.state = 'stun'; z.stateT = 0; z.pendingIntrusion = false; z.inside = false;
    z.speed = CFG.bossSpeeds[phase - 1]; z.atkInterval = CFG.bossAtkInterval[phase - 1]; z.atkDamage = CFG.bossAtkDamage[phase - 1];
    const dx = z.world3d.position[0] - yard.cx, dz = z.world3d.position[2] - yard.cz, l = Math.hypot(dx, dz) || 1;
    // 陣地(柵)から離れる向きを基準に、後方へ、真後ろから15〜70°左右どちらかにずらして吹き飛ばす
    const off = (15 + Math.random() * 55) * (Math.random() < 0.5 ? -1 : 1) * Math.PI / 180, a = Math.atan2(dz, dx) + off;
    z.kbT = CFG.bossKnockDur; z.kbDir = [Math.cos(a), Math.sin(a)];
    z.hopCd = CFG.bossHopCd[phase - 1] || Infinity; z.hopT = 0;
  }
  function pushOutOfFence(yard, fm, x, z) { // 柵の内側(陣地側)へ入り込んだ位置を、最も浅い辺の外へ押し戻す
    if (x > yard.x0 - fm && x < yard.x1 + fm && z > yard.z0 - fm && z < yard.z1 + fm) {
      const pen = [x - (yard.x0 - fm), (yard.x1 + fm) - x, z - (yard.z0 - fm), (yard.z1 + fm) - z], k = pen.indexOf(Math.min(...pen));
      if (k === 0) x = yard.x0 - fm; else if (k === 1) x = yard.x1 + fm; else if (k === 2) z = yard.z0 - fm; else z = yard.z1 + fm;
    }
    return [x, z];
  }

  /* ---- 被弾 ---- */
  function damageFor(weaponId, part) {
    if (part === 'head') return CFG.zombieHp / CFG.headShotsToKill;
    if (part !== 'limb') return CFG.zombieHp / CFG.bodyShotsToKill;
    const base = CFG.weaponDamage[weaponId] != null ? CFG.weaponDamage[weaponId] : CFG.weaponDamage.assault;
    return base * CFG.limbMultiplier;
  }
  function damageZombie(state, z, amount) {
    if (!z || z.dead || z.state === 'dying' || state.phase === 'gameOver') return { applied: 0, killed: false };
    const applied = Math.min(z.hp, Math.max(0, amount));
    z.hp -= applied; if (!z.boss) z.stagger = CFG.staggerDuration; // ボスは被弾で怯まない（フェーズ移行時のみ停止）
    if (z.hp <= 1e-9) {
      z.hp = 0; z.dead = true; z.state = 'dying'; z.dyingT = 0; z.pendingIntrusion = false;
      state.kills++; state.waveKills++;
      if (z.boss) {
        if (state.maxWave > 0) { state.cleared = true; state.clearDelay = 1.6; } // 最終ウェーブのボス撃破でゲームクリア
        else if (state.breakT <= 0) { state.breakT = CFG.waveBreak; state.clearedWave = state.wave; state.hp = state.maxHp; state.purgeMinions = true; } // エンドレス: ボス撃破でウェーブクリア→続行（残った取り巻きは倒れる）
        return { applied, killed: true };
      }
      if (!isBossWave(state, state.wave) && state.waveKills >= waveQuota(state.wave) && state.breakT <= 0) { state.breakT = CFG.waveBreak; state.clearedWave = state.wave; state.hp = state.maxHp; } // ウェーブクリア: HP全回復
      return { applied, killed: true };
    }
    if (z.boss) { // HP 2/3・1/3 を下回ったらフェーズ移行
      const f = z.hp / z.hpMax, np = f <= 1 / 3 ? 3 : f <= 2 / 3 ? 2 : 1;
      if (np > z.bossPhase) bossEnterPhase(z, np, state.yard);
    }
    return { applied, killed: false };
  }

  /* ---- 更新 ---- */
  function turnToward(current, desired, maxStep) {
    let d = desired - current;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    return current + clamp(d, -maxStep, maxStep);
  }
  function moveWithAvoidance(z, heading, step, env) {
    // 簡易な障害物回避：前方が塞がれていれば左右へ角度をずらす（経路探索は行わない）
    for (const off of [0, 0.6, -0.6, 1.2, -1.2]) {
      const h = heading + off, nx = z.world3d.position[0] + Math.sin(h) * step, nz = z.world3d.position[2] + Math.cos(h) * step;
      if (!env.isBlocked || !env.isBlocked(nx, nz, CFG.zombieRadius)) return { x: nx, z: nz, heading: h };
    }
    return null;
  }

  function aliveCount(zombies) {
    let n = 0; for (const z of zombies) if (z.targetType === 'zombie' && !z.dead && z.st !== 'out') n++;
    return n;
  }

  /**
   * ゾンビ全体を dt 秒進める。
   * env: { groundY(x,z), isBlocked(x,z,r), player:{x,z} }（すべてワールド座標）
   * 戻り値: { intrusions: 今フレームでダメージが成立した回数, gameOverNow: このフレームで初めてgameOverになったか }
   */
  function stepZombies(state, zombies, dt, env) {
    const out = { intrusions: 0, gameOverNow: false, sources: [] }; // sources: 今回ダメージを与えたゾンビの[x,z]（被弾方向表示用）
    if (state.phase === 'gameOver' || !(dt > 0)) return out;
    if (state.cleared) { // ボス撃破: 倒れる演出の後にクリア
      state.clearDelay -= dt;
      if (state.clearDelay <= 0) { state.phase = 'gameOver'; out.gameOverNow = true; return out; }
    }
    if (!(state.breakT > 0)) state.t += dt; // ウェーブ間の休憩は生存時間に含めない
    state.bannerT = Math.max(0, (state.bannerT || 0) - dt); // 新ウェーブ開始の大見出し表示時間
    if (state.breakT > 0) {
      state.breakT -= dt;
      if (state.breakT <= 0) { state.breakT = 0; state.bannerT = 2.5; state.wave++; state.waveKills = 0; state.waveSpawned = 0; state.bossSpawned = false; state.boss = null; state.spawnTimer = CFG.firstSpawnDelay; }
    }
    state.damageFlash = Math.max(0, state.damageFlash - dt);
    const yard = state.yard, now = state.t, list = zombies.filter(z => z.targetType === 'zombie');
    const player = env.player || { x: yard.cx, z: yard.cz };
    if (state.purgeMinions) { // エンドレスのボス撃破: 取り巻きを倒れさせ、休憩中に攻撃されないようにする（撃破数には数えない）
      for (const z of list) if (!z.dead && z.st !== 'out') Object.assign(z, { hp: 0, dead: true, state: 'dying', dyingT: 0, pendingIntrusion: false });
      state.purgeMinions = false;
    }

    for (const z of list) {
      if (z.st === 'out') continue;
      const pos = z.world3d.position;
      if (z.state === 'dying') {
        z.dyingT += dt;
        z.humanMotion.crouchBlend = clamp(z.dyingT / (CFG.dyingDuration * 0.8), 0, 1);
        if (z.dyingT >= CFG.dyingDuration) { z.st = 'out'; z.a = 1; }
        continue;
      }
      z.stateT += dt;
      z.stagger = Math.max(0, z.stagger - dt);
      if (z.boss && z.state === 'stun') { // ノックバック→停止。終わったら次フェーズの速さで再接近
        if (z.kbT > 0) {
          const kd = Math.min(dt, z.kbT), mv = CFG.bossKnockDist * kd / CFG.bossKnockDur;
          pos[0] += z.kbDir[0] * mv; pos[2] += z.kbDir[1] * mv; z.kbT -= kd;
          [pos[0], pos[2]] = pushOutOfFence(yard, (z.collR || CFG.zombieRadius) + CFG.fenceMargin, pos[0], pos[2]);
          const u = 1 - z.kbT / CFG.bossKnockDur; // 弧を描いて吹き飛ぶ
          pos[1] = (env.groundY ? env.groundY(pos[0], pos[2]) : 0) + CFG.bossKnockJump * 4 * u * (1 - u);
          z.world3d.distance = Math.hypot(pos[0] - yard.cx, pos[2] - yard.cz);
        }
        z.humanMotion.crouchBlend = 0.25; z.idleT += dt;
        if (z.stateT >= CFG.bossStun) { z.state = 'approach'; z.stateT = 0; z.humanMotion.crouchBlend = 0; pos[1] = env.groundY ? env.groundY(pos[0], pos[2]) : pos[1]; }
        continue;
      }
      if (z.boss && z.bossPhase >= 2) { // 形態が進むと横ジャンプで間合いをずらす
        if (z.state === 'hop') {
          const fmH = (z.collR || CFG.zombieRadius) + CFG.fenceMargin, hd = CFG.bossHopDist[z.bossPhase - 1];
          z.hopT += dt; const u = Math.min(1, z.hopT / CFG.bossHopDur), mv = hd / CFG.bossHopDur * dt;
          [pos[0], pos[2]] = pushOutOfFence(yard, fmH, pos[0] + z.hopDir[0] * mv, pos[2] + z.hopDir[1] * mv);
          pos[1] = (env.groundY ? env.groundY(pos[0], pos[2]) : 0) + CFG.bossHopJump * 4 * u * (1 - u);
          z.world3d.distance = Math.hypot(pos[0] - yard.cx, pos[2] - yard.cz);
          z.inside = pos[0] > yard.x0 - fmH - 0.1 && pos[0] < yard.x1 + fmH + 0.1 && pos[2] > yard.z0 - fmH - 0.1 && pos[2] < yard.z1 + fmH + 0.1;
          z.walkPhase += mv / 1.25 * 2 * Math.PI; z.idleT += dt;
          if (u >= 1) { z.state = z.inside ? 'attack' : 'approach'; z.stateT = 0; z.hitDone = false; z.hopCd = CFG.bossHopCd[z.bossPhase - 1] * (0.8 + Math.random() * 0.4); pos[1] = env.groundY ? env.groundY(pos[0], pos[2]) : pos[1]; }
          continue;
        }
        z.hopCd -= dt;
        if (z.hopCd <= 0 && (z.state === 'approach' || z.state === 'attack')) {
          const fx = yard.cx - pos[0], fz = yard.cz - pos[2], fl = Math.hypot(fx, fz) || 1, side = Math.random() < 0.5 ? -1 : 1, fw = z.bossPhase === 3 ? 0.5 : 0;
          let hx = -fz / fl * side + fx / fl * fw, hz = fx / fl * side + fz / fl * fw; const hl = Math.hypot(hx, hz) || 1;
          z.hopDir = [hx / hl, hz / hl]; z.state = 'hop'; z.stateT = 0; z.hopT = 0; z.pendingIntrusion = false;
          continue;
        }
      }
      // 目標：接近=陣地中心 / 攻撃=その場に停止してプレイヤーの方を向く
      let tx = yard.cx, tz = yard.cz, speed = z.speed;
      if (z.state === 'attack') { tx = player.x; tz = player.z; speed = 0; }
      let dx = tx - pos[0], dz = tz - pos[2];
      const dist = Math.hypot(dx, dz);
      const prevHeading = z.heading;
      if (dist > 1e-6) z.heading = turnToward(z.heading, Math.atan2(dx, dz), z.turnRate * dt);
      z.turnVel = (z.heading - prevHeading) / Math.max(dt, 1e-6); // 旋回速度(rad/s): 方向転換モーションに使う
      z.idleT += dt;
      let step = speed * dt * (z.stagger > 0 ? 0.15 : 1);
      if (z.state === 'approach' && dist < 1e-3) step = 0;
      let nx = pos[0], nz = pos[2];
      if (step > 0) { const moved = moveWithAvoidance(z, z.heading, step, env); if (moved) { nx = moved.x; nz = moved.z; } }
      // 簡易分離：近すぎる個体から離れる。1フレームの変位は通常速度の範囲に制限して瞬間移動・速度上昇を防ぐ。
      let sx = 0, sz = 0;
      for (const o of list) {
        if (o === z || o.st === 'out' || o.state === 'dying') continue;
        const ox = nx - o.world3d.position[0], oz = nz - o.world3d.position[2], d = Math.hypot(ox, oz);
        if (d > 1e-4 && d < CFG.separationRadius) { const k = (1 - d / CFG.separationRadius); sx += ox / d * k; sz += oz / d * k; }
      }
      const sl = Math.hypot(sx, sz);
      if (sl > 1e-6) { const cap = Math.max(step, z.speed * dt) * 0.6, m = Math.min(cap, sl * z.speed * dt); nx += sx / sl * m; nz += sz / sl * m; }
      // 柵: ゾンビは陣地境界(柵)を越えられない。柵の外側で止まり、取り付いた瞬間から攻撃（柵を壊す）を始める。
      const fm = (z.collR || CFG.zombieRadius) + CFG.fenceMargin;
      if (nx > yard.x0 - fm && nx < yard.x1 + fm && nz > yard.z0 - fm && nz < yard.z1 + fm) {
        const pen = [nx - (yard.x0 - fm), (yard.x1 + fm) - nx, nz - (yard.z0 - fm), (yard.z1 + fm) - nz], k = pen.indexOf(Math.min(...pen));
        if (k === 0) nx = yard.x0 - fm; else if (k === 1) nx = yard.x1 + fm; else if (k === 2) nz = yard.z0 - fm; else nz = yard.z1 + fm;
      }
      z.walkPhase += Math.hypot(nx - pos[0], nz - pos[2]) / 1.25 * 2 * Math.PI; // 1歩幅(1.25m)で1周期: 移動量に同期させ足の滑りを防ぐ
      pos[0] = nx; pos[2] = nz; pos[1] = env.groundY ? env.groundY(nx, nz) : pos[1];
      z.yaw = z.heading;
      z.world3d.distance = Math.hypot(nx - yard.cx, nz - yard.cz);

      // 柵への取り付き検出：柵に到達した瞬間に攻撃開始（以降は攻撃周期ごとに1回ダメージ）
      const nowInside = nx > yard.x0 - fm - 0.1 && nx < yard.x1 + fm + 0.1 && nz > yard.z0 - fm - 0.1 && nz < yard.z1 + fm + 0.1;
      if (!z.inside && nowInside && z.state === 'approach' && now - z.lastIntrusionT >= CFG.reentryCooldown) { z.state = 'attack'; z.stateT = 0; z.hitDone = false; } // 柵に触れたら攻撃モーション開始（ダメージはモーション終了時）
      z.inside = nowInside;

      // 状態遷移
      if (z.state === 'attack') {
        z.humanMotion.crouchBlend = 0.45 * Math.sin(Math.PI * clamp(z.stateT / z.attackLength, 0, 1)); // 攻撃動作（前傾）
        // 攻撃モーションが終わった瞬間に1回だけダメージ。以降は攻撃周期ごとに次のモーションを開始。
        if (!z.hitDone && z.stateT >= z.attackLength) { z.pendingIntrusion = true; z.hitDone = true; }
        else if (z.hitDone && z.stateT >= (z.atkInterval || CFG.reentryCooldown)) { z.stateT = 0; z.hitDone = false; }
      }
    }

    // 侵入ダメージの適用：1イベント1回、最小間隔と1フレーム上限で集中を防ぐ
    let applied = 0;
    for (const z of list) {
      if (!z.pendingIntrusion || z.dead || z.st === 'out' || state.cleared) { if (z.dead || state.cleared) z.pendingIntrusion = false; continue; }
      if (applied >= CFG.maxIntrusionsPerFrame || now - state.lastDamageT < CFG.damageInterval) break;
      z.pendingIntrusion = false; z.lastIntrusionT = now;
      state.lastDamageT = now; applied++; out.sources.push([z.world3d.position[0], z.world3d.position[2]]);
      const before = state.hp;
      state.hp = clamp(state.hp - (z.atkDamage || CFG.intrusionDamage), 0, state.maxHp);
      state.damageTaken += before - state.hp; state.damageCount++; state.damageFlash = 0.35;
    }
    out.intrusions = applied;
    if (state.hp <= 0 && state.phase !== 'gameOver') { state.phase = 'gameOver'; out.gameOverNow = true; }
    return out;
  }

  /** スポーン管理。新規ゾンビは zombies 配列へ追加し、追加した個体を返す。 */
  function updateSpawning(state, zombies, dt, env, rng) {
    if (state.phase === 'gameOver') return null;
    state.spawnTimer -= dt;
    if (state.spawnTimer > 0) return null;
    const params = waveParams(state);
    const bossWave = isBossWave(state, state.wave);
    // 2026-12-22 ボス出現後も取り巻き(通常ゾンビ)を出し続ける（ボス含め同時 bossMinionCap 体まで）。旧: ボス出現後は一切出さなかった。
    if (state.cleared || state.breakT > 0 || (!bossWave && state.waveSpawned >= waveQuota(state.wave))) { state.spawnTimer = 0.2; return null; } // 休憩中・ノルマ分出現済みは出さない
    if (aliveCount(zombies) >= (bossWave ? CFG.bossMinionCap : params.maxAlive)) { state.spawnTimer = 0.2; return null; } // 上限到達中は待機
    const point = pickSpawnPoint(state, rng, env.isBlocked);
    if (!point) { state.spawnTimer = 0.25; return null; }
    const spawnBoss = bossWave && !state.bossSpawned;
    const z = spawnBoss ? makeBoss(state, point, rng, env.groundY) : makeZombie(state, point, rng, env.groundY);
    if (spawnBoss) { state.bossSpawned = true; state.boss = z; state.bossCount++; }
    zombies.push(z); state.spawned++; state.waveSpawned++;
    state.spawnTimer = bossWave ? (spawnBoss ? CFG.bossMinionInterval : Math.max(params.spawnInterval, CFG.bossMinionInterval)) : params.spawnInterval;
    return z;
  }

  /* ---- 保存データ（型・値を検証して不正値は既定値へ補正） ---- */
  function sanitizeConfig(raw) {
    const o = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
    const alive = Math.floor(finite(o.maxAlive, DEFAULT_CONFIG.maxAlive));
    return {
      weapon: WEAPON_IDS.includes(o.weapon) ? o.weapon : DEFAULT_CONFIG.weapon,
      difficulty: DIFFICULTY[o.difficulty] ? o.difficulty : DEFAULT_CONFIG.difficulty,
      maxAlive: ALIVE_CHOICES.includes(alive) ? alive : DEFAULT_CONFIG.maxAlive,
      map: MAPS[o.map] ? o.map : DEFAULT_CONFIG.map,
      maxWave: WAVE_CHOICES.includes(Number(o.maxWave)) && o.maxWave != null ? Number(o.maxWave) : DEFAULT_CONFIG.maxWave
    };
  }
  function sanitizeRecord(r) {
    if (!r || typeof r !== 'object') return null;
    const num = (k, lo, hi) => clamp(finite(r[k], 0), lo, hi);
    const ts = typeof r.ts === 'string' && !Number.isNaN(Date.parse(r.ts)) ? r.ts : null;
    if (!ts) return null;
    return {
      ts, weapon: WEAPON_IDS.includes(r.weapon) ? r.weapon : DEFAULT_CONFIG.weapon,
      difficulty: DIFFICULTY[r.difficulty] ? r.difficulty : DEFAULT_CONFIG.difficulty,
      survival: num('survival', 0, 86400), wave: Math.floor(num('wave', 1, 9999)), kills: Math.floor(num('kills', 0, 99999)),
      damageCount: Math.floor(num('damageCount', 0, 99999)), damageTaken: num('damageTaken', 0, 999999),
      shots: Math.floor(num('shots', 0, 9999999)), hits: Math.floor(num('hits', 0, 9999999)), acc: num('acc', 0, 100)
    };
  }
  function sanitizeHistory(arr) {
    return (Array.isArray(arr) ? arr : []).map(sanitizeRecord).filter(Boolean).slice(-HISTORY_LIMIT);
  }
  function makeRecord(state, stats, config) {
    const shots = Math.max(0, (stats && stats.shots) | 0), hits = Math.max(0, (stats && stats.hits) | 0);
    return sanitizeRecord({
      ts: new Date().toISOString(), weapon: config.weapon, difficulty: state.difficulty,
      survival: state.t, wave: state.wave, kills: state.kills,
      damageCount: state.damageCount, damageTaken: state.damageTaken,
      shots, hits, acc: shots ? hits / shots * 100 : 0
    });
  }

  const api = {
    CFG, DIFFICULTY, WEAPON_IDS, ALIVE_CHOICES, DEFAULT_CONFIG, KEY_CONFIG, KEY_HISTORY, HISTORY_LIMIT,
    MAPS, WAVE_CHOICES, isBossWave, waveQuota, makeBoss, yardRect, insideYard, createState, waveForKills, waveParams, pickSpawnPoint, makeZombie, damageFor, damageZombie,
    stepZombies, updateSpawning, aliveCount, sanitizeConfig, sanitizeRecord, sanitizeHistory, makeRecord
  };
  root.ZombieMode = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
