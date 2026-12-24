/*
 * ミニゲーム「氷の床」: 箱の矢印ボタンを押して氷の上を滑らせ、ゴールまで運ぶパズル。
 * 画面遷移: メニュー → ミニゲーム一覧 → ステージ選択 → プレイ。
 * 前半は描画・DOMに依存しないロジック（IceGame.slide など）、後半が画面。
 */
/*
 * 仕様の要点
 *  - 全40ステージ（ステージ選択は1ページ PER_PAGE 個）。すべてのゴール(G)に箱(B)が同時に止まればクリア。
 *  - 箱の上下左右の矢印ボタンを押すとその向きへ滑り、壁か別の箱に当たるまで止まらない。
 *    ボタンは動ける向きにだけ出る。
 *  - 仕掛け: #=岩 *=雪(そこで止まる) O=穴(落ちると失敗) P=ペンギン(当てると失敗) ^ > v < =矢印(向きが変わる)
 *  - 最短手数(par)+1手以内=星3、+3手以内=星2、それ以上=星1。上限は par + EXTRA 手。「1手戻す」は手数も戻る。
 *  - 前のステージをクリアすると次が開く。星の最高記録は localStorage(KEY) に保存する。
 *  - 盤面は横10×縦7マス。向きは 0=上 1=右 2=下 3=左。
 * ステージは STAGES の map を編集する。par と answer（[x, y, 向き] の列）も合わせて更新する（幅優先探索で求めた値）。
 */
(function (root) {
  'use strict';

  const COLS = 10, ROWS = 7, CELL = 56, W = COLS * CELL, H = ROWS * CELL, EXTRA = 6, SPEED = 14, PAD_R = 12, PER_PAGE = 20; // SPEED=毎秒のマス数 / PAD_R=矢印ボタンの半径
  const KEY = 'aimtrainer.minigame.ice.v1';
  const DIRS = [[0, -1], [1, 0], [0, 1], [-1, 0]];
  const ARROW = { '^': 0, '>': 1, 'v': 2, '<': 3 };

  const STAGES = /*STAGES*/[
    {"map":["..........","...#....#.","##..B....G","..........","#.....#...",".....#....","......#..."],"par":1,"answer":[[4,2,1]]},
    {"map":["..........","..##..#...","...#.B.##.","..........","...#......",".......#..",".#..G....."],"par":2,"answer":[[5,2,3],[4,2,2]]},
    {"map":["..G#..B...","#........#","...#.....#","...##.....",".........#","..........",".#........"],"par":3,"answer":[[6,0,2],[6,6,3],[2,6,0]]},
    {"map":["........G.","#.#..#.B..",".........#","....#.....","....#.....",".......#.#",".#.......#"],"par":4,"answer":[[7,1,3],[6,1,2],[6,6,1],[8,6,0]]},
    {"map":["..#.......",".....#..##","#.....B...","...#.#..#.","........G#","..........","......#..."],"par":5,"answer":[[6,2,3],[1,2,2],[1,6,1],[5,6,0],[5,4,1]]},
    {"map":["...BG...##","..#.......","G.........","...#...B.#","...#......",".......#..",".........#"],"par":4,"answer":[[3,0,2],[3,2,3],[7,3,3],[4,3,0]]},
    {"map":["....#.#...","....#.#...","..........","......#...","...#G....#","......B#..","..B....G.."],"par":5,"answer":[[2,6,1],[6,5,2],[9,6,3],[6,6,0],[6,4,3]]},
    {"map":["..#.......",".......B..","..........","G.B.G...#.","...#..#...","...#..#..#","#.....#..."],"par":6,"answer":[[7,1,0],[7,0,3],[2,3,1],[3,0,2],[7,3,3],[3,3,3]]},
    {"map":["...#......",".....G#...",".....#....","..#.......","..#.B.GB.#","...#.#...#",".........."],"par":7,"answer":[[4,4,1],[7,4,0],[7,0,1],[9,0,2],[9,3,3],[3,3,0],[3,1,1]]},
    {"map":["........##","....##....","..........","G.....#...",".#.#BB....",".#........","...G#....."],"par":7,"answer":[[4,4,0],[5,4,3],[4,4,0],[4,2,3],[0,2,2],[4,3,3],[0,6,1]]},
    {"map":["......#..#","......#...","..#..*....","#*.......B","#*........",".........G",".....#...."],"par":6,"answer":[[9,3,2],[9,6,3],[6,6,0],[6,2,3],[5,2,2],[5,5,1]]},
    {"map":["...*...#.G","..B.#.....","........#.","..*.....G.","...#......","B......#.#","#.......*."],"par":7,"answer":[[2,1,2],[2,3,1],[9,3,0],[0,5,1],[6,5,2],[6,6,1],[8,6,0]]},
    {"map":[".#O.OG....","......#..B","....#.....","..O.#...O.","#....B....","......G#..","..#......."],"par":8,"answer":[[9,1,2],[5,4,2],[9,6,3],[6,6,0],[6,2,3],[5,2,2],[5,5,1],[5,6,0]]},
    {"map":["......#...",".B....G...","....P.....",".........#","....##...#","....B..##.",".P.......G"],"par":8,"answer":[[1,1,1],[9,1,0],[9,0,3],[7,0,2],[7,4,3],[6,4,0],[4,5,2],[4,6,1]]},
    {"map":["......B...",".#.....B#.","O.....#..#",".*#.......","...O.#....","......O*..","....#.G..G"],"par":9,"answer":[[6,0,2],[7,1,2],[6,1,1],[7,5,2],[7,1,2],[7,6,3],[7,5,2],[5,6,1],[7,6,1]]},
    {"map":["..#B.....>","..........","##.......v",">......#.#","...G......","......#...","G.B.#....."],"par":9,"answer":[[2,6,1],[3,0,2],[3,6,3],[0,6,0],[6,3,0],[6,0,3],[3,0,2],[3,5,2],[3,6,3]]},
    {"map":[".....#....","#........G","..B...^...","<#.....#..","v...#OO..G",".#....B...","......#..."],"par":10,"answer":[[2,2,1],[6,0,1],[6,5,1],[9,5,0],[9,1,3],[9,0,2],[1,1,1],[9,6,3],[7,6,0],[7,4,1]]},
    {"map":[".......#..","..........","...#...##.","...G#.....","#.B..*....",".#G.*#....",".....GB..B"],"par":10,"answer":[[2,4,0],[2,0,3],[0,0,2],[0,3,1],[3,3,2],[6,6,3],[3,6,0],[9,6,3],[4,6,0],[4,5,3]]},
    {"map":[".....#...#","....G.B...","....G>#...","P.##...#..",".#...*B...","...P..*...","^.....^..."],"par":11,"answer":[[6,1,3],[6,4,3],[5,4,0],[5,2,0],[0,1,1],[5,1,1],[9,1,2],[9,6,3],[6,5,0],[6,3,3],[4,3,0]]},
    {"map":["......O##.",".......#G.","...B...B.G","....#.#.v.",".......#.O","....v....G",".#...P..B."],"par":23,"answer":[[3,2,3],[7,2,3],[1,2,2],[1,5,3],[0,2,2],[0,4,1],[6,4,2],[0,5,0],[8,6,3],[6,6,0],[6,4,3],[0,4,0],[0,1,1],[0,0,2],[6,1,3],[0,6,0],[0,1,1],[6,1,2],[6,2,1],[0,2,1],[8,2,0],[7,6,0],[7,5,1]]},
    {"map":["...#.#....",".*....#...","#.#.....*.","........#.",".......#..",".....#.B..",".G....#..."],"par":6,"answer":[[7,5,3],[6,5,0],[6,2,3],[3,2,0],[3,1,3],[1,1,2]]},
    {"map":[".#......v#",".G....##..","..#B......",".........^","#..#......","..........","v^...#...."],"par":8,"answer":[[3,2,0],[3,0,3],[2,0,2],[2,1,1],[5,1,2],[5,5,3],[0,5,2],[0,6,1]]},
    {"map":[".....#.#..",".........#","......#.#.","G.B...#...","G.#.......",".#........",".....#...B"],"par":7,"answer":[[2,3,3],[9,6,3],[6,6,0],[6,4,3],[3,4,2],[3,6,3],[0,6,0]]},
    {"map":[".#.#.....#",".*......#.","..B.......",".B.......*","...#......","..#.#.*...","G.....G..."],"par":8,"answer":[[2,2,1],[9,2,2],[9,3,2],[1,3,1],[9,3,2],[9,6,3],[9,5,3],[6,5,2]]},
    {"map":["..........","G..GB..O#.","##.O##....",".#OO......","..........","..........","#B......#."],"par":9,"answer":[[1,6,0],[1,4,1],[9,4,0],[9,0,3],[0,0,2],[0,1,1],[4,1,0],[4,0,3],[0,0,2]]},
    {"map":["..BG.....#",".#.>......","...#.....^","..B#......","..>.......",".....#.#..",".<..G....#"],"par":9,"answer":[[2,0,1],[2,3,0],[8,0,3],[2,0,2],[9,4,2],[9,5,3],[8,5,0],[8,0,3],[4,0,2]]},
    {"map":["..........","...B..#.#.","....#...G.","##.......#","..P...B.PP",".........#","......#..G"],"par":10,"answer":[[3,1,1],[5,1,2],[6,4,0],[6,2,3],[5,6,0],[5,3,1],[8,3,0],[5,2,1],[7,2,2],[7,6,1]]},
    {"map":["*.#...B.#G",".O........","....B*....",".......G.O",".......*..","..........","#..O##.#.."],"par":11,"answer":[[6,0,1],[7,0,2],[4,2,0],[4,0,1],[7,0,2],[7,4,1],[9,4,2],[9,6,3],[8,6,0],[8,1,1],[9,1,0]]},
    {"map":["...#..v...","..v.......","#*..#G...v","......#...","#.*.......","..B#..B...","...^....G."],"par":11,"answer":[[2,5,0],[2,4,1],[6,5,0],[9,4,3],[7,4,2],[6,4,1],[9,4,0],[9,6,3],[7,6,0],[7,0,3],[6,2,3]]},
    {"map":["G.....#.##",".......#.P","..........",".B......G.","...*O.#.*.",".#........","<.O....Bv."],"par":12,"answer":[[1,3,1],[9,3,2],[9,6,3],[8,6,0],[8,4,0],[7,6,1],[8,6,0],[8,1,2],[8,4,3],[7,4,0],[7,2,3],[0,2,0]]},
    {"map":[".....BG...","...##.....",".B........",".#..#....G","#.#...##..",".....#....","G.....B..#"],"par":9,"answer":[[1,2,0],[6,6,1],[8,6,0],[5,0,1],[1,0,1],[7,0,2],[7,3,1],[8,0,2],[8,6,3]]},
    {"map":["....B.#...","..*G......","#........G","..#....#B.","...B.G#...",".#.....#.#",".*..*....."],"par":10,"answer":[[8,3,2],[8,6,3],[4,6,0],[4,0,3],[0,0,2],[0,1,1],[4,1,3],[2,1,2],[2,2,1],[3,4,1]]},
    {"map":["O.........",".....BG...","..#.....O.","...G#..BO.","#...#....#","G...#B....","......#..#"],"par":11,"answer":[[5,1,1],[7,3,3],[5,3,0],[5,5,0],[9,1,3],[5,1,3],[5,0,2],[5,6,3],[0,6,0],[0,1,2],[0,3,1]]},
    {"map":["....G.B...","...#B.#.v.",".B....#...",".........v",".#........",".#......G.",".<.#.<#G.."],"par":12,"answer":[[6,0,3],[1,2,1],[5,2,0],[0,0,1],[5,0,2],[4,1,2],[4,5,1],[4,0,2],[4,5,1],[9,5,0],[9,6,3],[4,6,0]]},
    {"map":["G.G..B....","...#....#.","B..P...P.G",".O#.......","..#....O#.",".......B..","...##....."],"par":13,"answer":[[5,0,1],[0,2,0],[7,5,1],[9,5,0],[9,0,3],[0,0,2],[0,6,1],[2,6,0],[2,5,1],[9,5,0],[9,1,0],[9,0,3],[1,0,3]]},
    {"map":["Bv.G..#...","##.#..B..*","......*^..","........B.","..<...G...",".....#...G","#........*"],"par":14,"answer":[[0,0,1],[6,1,3],[4,1,0],[1,0,1],[4,0,2],[4,6,1],[8,3,1],[9,3,2],[9,6,3],[1,6,0],[1,2,1],[9,5,3],[6,2,2],[6,5,1]]},
    {"map":["......B...",".....#.#.#",".O.**.v...","......#.O.","B.........","..vv..##..",".P..G..G.."],"par":16,"answer":[[6,0,2],[6,2,3],[4,2,2],[0,4,1],[9,4,2],[4,6,1],[9,6,0],[9,2,3],[6,2,3],[4,2,2],[4,6,1],[8,6,1],[9,6,0],[9,2,3],[6,2,3],[4,2,2]]},
    {"map":["..........","..P....B..","..#..#....","...G<#....","G........B","*....##..O","GO*#<..B.."],"par":16,"answer":[[7,6,3],[7,1,2],[4,6,0],[7,6,3],[4,6,0],[0,3,2],[0,5,1],[4,5,0],[1,3,3],[0,3,2],[0,5,1],[4,5,0],[2,3,3],[0,3,2],[9,4,3],[0,5,2]]},
    {"map":[".*......BG","#...#O....",".G....>...","........<.",".G..O#..##","..B...P*..","#...P..B.."],"par":18,"answer":[[8,0,2],[7,6,0],[7,5,0],[7,0,1],[9,0,2],[9,3,3],[0,3,2],[0,5,1],[1,5,0],[2,5,0],[2,0,3],[1,3,0],[1,1,1],[1,0,2],[3,1,3],[1,3,0],[1,1,0],[1,0,1]]},
    {"map":["...#...#..",".*....#.G.","<....B^#..","O...BOP...",".#.....>..","G......*B.","......#G.."],"par":20,"answer":[[5,2,0],[5,0,3],[4,3,2],[4,0,2],[8,5,3],[7,5,3],[4,5,3],[4,6,0],[0,5,1],[4,0,2],[4,5,3],[4,4,1],[5,5,1],[7,5,0],[9,4,0],[9,0,3],[8,4,0],[8,0,1],[9,0,2],[9,6,3]]}
  ]/*END*/;
  const HINTS = {
    0: '矢印を押すと、その向きに箱が滑ります', 1: '箱は壁にぶつかるまで止まりません', 2: '止まる場所を先に考えよう',
    3: '遠回りが近道になることも', 4: '1箱の総仕上げ', 5: '箱が2つ。全部のゴールを同時に埋めよう',
    6: '箱どうしはぶつかると止まります', 7: 'もう一方の箱を足場にする', 8: '一度ゴールから動かす手もある', 9: '2箱の総仕上げ',
    10: '白い雪のマスでは、箱が止まります', 11: '雪と相方の箱を使い分けよう', 12: '穴に落とすと失敗です',
    13: 'ペンギンに箱を当ててはいけない', 14: '穴と雪。止まる場所に注意', 15: '黄色の矢印で、滑る向きが変わります',
    16: '矢印の先に穴がないか確認しよう', 17: '箱が3つ。順番が大切', 18: '矢印・雪・ペンギンの合わせ技', 19: '1ページ目の最終問題。仕掛けを使いこなそう',
    20: '雪のマスで止まる位置を作ろう',
    21: '矢印の向きをよく見て',
    22: '2ページ目の2箱。足場を作ろう',
    23: '雪をどちらの箱が使うか',
    24: '穴のそばは慎重に',
    25: '矢印で遠くの列へ運ぶ',
    26: 'ペンギンの前で止める足場が必要',
    27: '雪と穴。止まるか落ちるか',
    28: '雪と矢印の組み合わせ',
    29: '全部の仕掛けが登場',
    30: '3箱。先に動かす箱を見極めよう',
    31: '3箱と雪。止め役を決める',
    32: '3箱と穴。安全な道を探そう',
    33: '3箱と矢印。回り道を考える',
    34: '穴とペンギンに挟まれた3箱',
    35: '雪と矢印を使いこなす',
    36: '2箱の超難問',
    37: '全部入りの3箱',
    38: '長い手順。ゴールから逆に考えよう',
    39: '氷の床、本当の最終問題'
  };
  const LEVELS = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5,
    3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5]; // 難易度(1〜5)。1行が1ページ
  const LEVEL_NAME = ['かんたん', 'ふつう', 'むずかしい', '激ムズ', '地獄'];
  STAGES.forEach((s, i) => { s.level = LEVELS[i]; s.hint = HINTS[i]; });

  /* ---- ロジック ---- */
  const charAt = (stage, x, y) => (x < 0 || y < 0 || x >= COLS || y >= ROWS) ? '#' : stage.map[y][x];
  const cellsOf = (stage, ch) => stage.map.flatMap((row, y) => [...row].flatMap((c, x) => c === ch ? [[x, y]] : []));
  const startBoxes = stage => cellsOf(stage, 'B');
  const goalsOf = stage => cellsOf(stage, 'G');
  // boxes[i] を向き dir へ滑らせる。path=通るマス、fail='hole' | 'penguin' | ''。元の場所に残る場合は moved=false。
  function slide(stage, boxes, i, dir) {
    let [x, y] = boxes[i], d = dir, fail = '';
    const path = [[x, y]], seen = new Set();
    for (;;) {
      const nx = x + DIRS[d][0], ny = y + DIRS[d][1], c = charAt(stage, nx, ny);
      if (c === '#' || boxes.some((b, j) => j !== i && b[0] === nx && b[1] === ny)) break;
      if (c === 'P') { fail = 'penguin'; break; }
      x = nx; y = ny; path.push([x, y]);
      if (c === 'O') { fail = 'hole'; break; }
      if (c === '*') break;
      if (c in ARROW) d = ARROW[c];
      const key = x + ',' + y + ',' + d; // 矢印でぐるぐる回り続けないようにする
      if (seen.has(key)) break;
      seen.add(key);
    }
    const next = boxes.map((b, j) => j === i ? [x, y] : b);
    return { boxes: next, path, fail, moved: !!fail || x !== boxes[i][0] || y !== boxes[i][1] };
  }
  const cleared = (stage, boxes) => goalsOf(stage).every(g => boxes.some(b => b[0] === g[0] && b[1] === g[1]));
  const starsFor = (stage, moves) => moves <= stage.par + 1 ? 3 : moves <= stage.par + 3 ? 2 : 1;
  function sanitizeStars(raw) {
    return STAGES.map((_, i) => { const v = Array.isArray(raw) ? Math.floor(Number(raw[i])) : 0; return v >= 1 && v <= 3 ? v : 0; });
  }

  const api = { STAGES, COLS, ROWS, CELL, EXTRA, KEY, slide, cleared, startBoxes, goalsOf, starsFor, sanitizeStars };
  root.IceGame = api;
  if (typeof document === 'undefined') return;

  /* ---- 画面 ---- */
  const el = id => document.getElementById(id);
  const SCREENS = ['iceStages', 'icePlay'];
  let stars = sanitizeStars(null), memory = null;
  let cur = 0, page = 0, boxes = [], history = [], anim = null, over = false, demo = null, wait = 0, hover = null, last = 0, raf = 0;

  function load() { try { stars = sanitizeStars(JSON.parse(localStorage.getItem(KEY))); } catch (e) { stars = sanitizeStars(memory); } }
  function save() { memory = stars.slice(); try { localStorage.setItem(KEY, JSON.stringify(stars)); } catch (e) { /* 保存不可の環境ではこの画面の間だけ保持 */ } }
  const sound = name => { if (typeof SFX !== 'undefined') SFX[name](); };
  const starHtml = n => [1, 2, 3].map(i => '<i class="' + (i <= n ? 'on' : '') + '">★</i>').join('');

  // id が iceStages/icePlay ならその画面へ、'miniList' ならミニゲーム一覧へ移る。描画ループは必ず止める。
  function show(id) {
    cancelAnimationFrame(raf); raf = 0;
    SCREENS.forEach(s => el(s).classList.toggle('hidden', s !== id));
    el('miniList').classList.toggle('hidden', id !== 'miniList');
  }
  function showStages() {
    load();
    const pages = Math.ceil(STAGES.length / PER_PAGE);
    el('igGrid').innerHTML = STAGES.map((s, i) => {
      if (Math.floor(i / PER_PAGE) !== page) return '';
      const open = i === 0 || stars[i - 1] > 0 || stars[i] > 0;
      return '<button data-stage="' + i + '"' + (open ? '' : ' disabled') + ' aria-label="ステージ' + (i + 1) + (open ? ' 星' + stars[i] : ' 未開放') + '"><b>' + (open ? i + 1 : '🔒') + '</b><span class="mg-stars">' + starHtml(stars[i]) + '</span><small class="mg-lv' + s.level + '">' + LEVEL_NAME[s.level - 1] + '</small></button>';
    }).join('');
    el('igTotal').textContent = '★ ' + stars.reduce((a, v) => a + v, 0) + ' / ' + STAGES.length * 3;
    el('igPageNo').textContent = (page + 1) + ' / ' + pages + ' ページ';
    el('igPagePrev').disabled = page === 0;
    el('igPageNext').disabled = page === pages - 1;
    show('iceStages');
  }
  function startStage(i) {
    cur = i; page = Math.floor(i / PER_PAGE); boxes = startBoxes(STAGES[i]); history = []; anim = null; over = false; demo = null; hover = null; last = 0;
    el('igTitle').textContent = 'ステージ ' + (i + 1) + '　［' + LEVEL_NAME[STAGES[i].level - 1] + '］';
    el('igMsg').textContent = STAGES[i].hint;
    el('igResult').classList.add('hidden');
    updateMoves(); show('icePlay'); draw(); raf = requestAnimationFrame(frameLoop);
  }
  function updateMoves() {
    const s = STAGES[cur];
    el('igMoves').textContent = '手数 ' + history.length + ' / ' + (s.par + EXTRA) + '（★3は' + (s.par + 1) + '手以内）';
  }
  // 箱 i を向き dir へ撃つ。結果の判定は滑り終わってから行う。
  function push(i, dir) {
    const r = slide(STAGES[cur], boxes, i, dir);
    if (!r.moved) return false;
    history.push(boxes); updateMoves();
    anim = { i, r, t: 0 }; sound('shot');
    return true;
  }
  function settle() {
    const stage = STAGES[cur], r = anim.r;
    anim = null; boxes = r.boxes;
    if (r.fail) return finish(false, r.fail === 'hole' ? '箱が穴に落ちました。' : 'ペンギンに箱が当たりました。');
    sound('impact');
    if (cleared(stage, boxes)) {
      if (demo) { startStage(cur); el('igMsg').textContent = '手本はここまで。自分で挑戦してみよう。'; return; }
      return finish(true, history.length + '手でクリアしました。');
    }
    if (!demo && history.length >= stage.par + EXTRA) finish(false, '手数の上限です。');
  }
  function finish(clear, text) {
    over = true;
    const got = clear ? starsFor(STAGES[cur], history.length) : 0;
    if (got > stars[cur]) { stars[cur] = got; save(); }
    el('igResultTitle').textContent = clear ? 'クリア！' : '失敗';
    el('igResultStars').innerHTML = starHtml(got);
    el('igResultText').textContent = text;
    el('igNext').classList.toggle('hidden', !clear || cur === STAGES.length - 1);
    el('igBackOne').classList.toggle('hidden', clear);
    el('igResult').classList.remove('hidden');
    sound(clear ? 'start' : 'foul');
  }
  function undo() {
    if (demo || anim || !history.length) return;
    boxes = history.pop(); over = false;
    el('igResult').classList.add('hidden'); updateMoves();
  }
  // 手本: 最初の状態から最短手順を1手ずつ再生する。星は付かない。
  function playAnswer() {
    startStage(cur);
    demo = STAGES[cur].answer.slice(); wait = 0.5; el('igMsg').textContent = '手本を再生中…';
  }
  function advance(dt) {
    if (anim) {
      anim.t += dt * SPEED;
      if (anim.t >= anim.r.path.length - 1) { settle(); wait = 0.45; }
    } else if (demo && demo.length && (wait -= dt) <= 0) {
      const [x, y, d] = demo.shift();
      push(boxes.findIndex(b => b[0] === x && b[1] === y), d);
    }
  }
  function frameLoop(now) {
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0; last = now;
    if (!over) advance(dt);
    draw(); raf = requestAnimationFrame(frameLoop);
  }

  // 箱の描かれる位置(マス単位)。滑っている箱は経路の途中を補間する。
  function boxPos(i) {
    if (!anim || anim.i !== i) return boxes[i];
    const p = anim.r.path, k = Math.min(Math.floor(anim.t), p.length - 1), a = p[k], b = p[Math.min(k + 1, p.length - 1)], f = anim.t - k;
    return [a[0] + (b[0] - a[0]) * Math.min(1, f), a[1] + (b[1] - a[1]) * Math.min(1, f)];
  }
  // 矢印ボタンの一覧。箱の上下左右のうち、動ける向きだけを盤面座標で返す。
  function pads() {
    if (anim || over || demo) return [];
    const off = CELL * 0.72;
    return boxes.flatMap(([x, y], i) => DIRS.flatMap(([dx, dy], dir) => slide(STAGES[cur], boxes, i, dir).moved
      ? [{ i, dir, x: (x + 0.5) * CELL + dx * off, y: (y + 0.5) * CELL + dy * off }] : []));
  }
  function draw() {
    const g = el('igCanvas').getContext('2d'), stage = STAGES[cur];
    const rect = (x, y, pad, color) => { g.fillStyle = color; g.fillRect(x * CELL + pad, y * CELL + pad, CELL - pad * 2, CELL - pad * 2); };
    const disc = (x, y, r, color) => { g.fillStyle = color; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); };
    const arrow = (cx, cy, d, color, size) => {
      const [dx, dy] = DIRS[d]; g.fillStyle = color; g.beginPath();
      g.moveTo(cx + dx * size, cy + dy * size);
      g.lineTo(cx - dx * size * 0.6 - dy * size * 0.8, cy - dy * size * 0.6 + dx * size * 0.8);
      g.lineTo(cx - dx * size * 0.6 + dy * size * 0.8, cy - dy * size * 0.6 - dx * size * 0.8);
      g.fill();
    };
    g.fillStyle = '#9fd3e6'; g.fillRect(0, 0, W, H);
    for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
      const c = stage.map[y][x], cx = (x + 0.5) * CELL, cy = (y + 0.5) * CELL;
      rect(x, y, 1, (x + y) % 2 ? '#bfe6f3' : '#b2dfef');
      if (c === '#') { rect(x, y, 2, '#565d52'); rect(x, y, 9, '#6d7566'); }
      else if (c === '*') { rect(x, y, 3, '#fbfdff'); disc(cx - 10, cy + 6, 4, '#d7e6ee'); disc(cx + 9, cy - 8, 3, '#d7e6ee'); }
      else if (c === 'O') { disc(cx, cy, CELL * 0.4, '#3b7ea1'); disc(cx, cy, CELL * 0.32, '#0b2233'); }
      else if (c === 'P') { disc(cx, cy + 3, 19, '#20242b'); disc(cx, cy + 8, 12, '#fff'); disc(cx - 6, cy - 7, 3, '#fff'); disc(cx + 6, cy - 7, 3, '#fff'); arrow(cx, cy + 1, 2, '#f0a02a', 6); }
      else if (c in ARROW) { rect(x, y, 5, '#f6d96b'); arrow(cx, cy, ARROW[c], '#6b5200', 16); }
    }
    g.strokeStyle = '#d0392b'; g.lineWidth = 4;
    for (const [x, y] of goalsOf(stage)) { g.strokeRect(x * CELL + 6, y * CELL + 6, CELL - 12, CELL - 12); disc((x + 0.5) * CELL, (y + 0.5) * CELL, 6, '#d0392b'); }
    boxes.forEach((_, i) => {
      if (anim && anim.i === i && anim.r.fail === 'hole' && anim.t >= anim.r.path.length - 1) return;
      const [x, y] = boxPos(i), done = !anim && goalsOf(stage).some(p => p[0] === x && p[1] === y);
      rect(x, y, 7, done ? '#4f8a3a' : '#8a5a2b'); rect(x, y, 12, done ? '#72b356' : '#b9813f');
      g.strokeStyle = done ? '#4f8a3a' : '#8a5a2b'; g.lineWidth = 4; g.beginPath();
      g.moveTo(x * CELL + 13, y * CELL + 13); g.lineTo((x + 1) * CELL - 13, (y + 1) * CELL - 13); g.stroke();
    });
    // 矢印ボタン。乗っているボタンは黄色にする。難易度3まではすべった先も表示する。
    const on = b => hover && hover.i === b.i && hover.dir === b.dir;
    for (const b of pads()) {
      disc(b.x, b.y, PAD_R, on(b) ? '#ffd34d' : '#23281bcc');
      arrow(b.x, b.y, b.dir, on(b) ? '#23281b' : '#fff', 7);
    }
    if (hover && !anim && !over && !demo) {
      const { i, dir } = hover;
      if (stage.level <= 3) {
        const r = slide(stage, boxes, i, dir);
        if (r.moved) {
          g.strokeStyle = r.fail ? '#d0392b' : '#2b5f75'; g.lineWidth = 3; g.setLineDash([6, 6]); g.beginPath();
          r.path.forEach((p, k) => g[k ? 'lineTo' : 'moveTo']((p[0] + 0.5) * CELL, (p[1] + 0.5) * CELL)); g.stroke();
          const e = r.path[r.path.length - 1]; g.strokeRect(e[0] * CELL + 9, e[1] * CELL + 9, CELL - 18, CELL - 18); g.setLineDash([]);
        }
      }
    }
  }
  // ポインターが乗っている矢印ボタンを返す。重なる所では中心が近いほうを選ぶ。
  function pick(e) {
    const c = el('igCanvas'), r = c.getBoundingClientRect();
    // object-fit:contain の余白を除いて盤面座標に直す
    const k = Math.min(r.width / W, r.height / H), px = (e.clientX - r.left - (r.width - W * k) / 2) / k, py = (e.clientY - r.top - (r.height - H * k) / 2) / k;
    const dist = b => Math.hypot(px - b.x, py - b.y);
    return pads().filter(b => dist(b) <= PAD_R + 4).sort((a, b) => dist(a) - dist(b))[0] || null;
  }
  const canvas = el('igCanvas');
  canvas.addEventListener('pointermove', e => { hover = pick(e); canvas.style.cursor = hover ? 'pointer' : 'default'; });
  canvas.addEventListener('pointerleave', () => { hover = null; });
  canvas.addEventListener('pointerdown', e => {
    if (e.button !== 0 || anim || over || demo) return;
    hover = pick(e);
    if (!hover) return;
    if (typeof audioInit === 'function') audioInit();
    push(hover.i, hover.dir);
  });
  el('mgOpenIce').addEventListener('click', showStages);
  el('igPagePrev').addEventListener('click', () => { page--; showStages(); });
  el('igPageNext').addEventListener('click', () => { page++; showStages(); });
  el('igBackList').addEventListener('click', () => show('miniList'));
  el('igBackStages').addEventListener('click', showStages);
  el('igToStages').addEventListener('click', showStages);
  el('igRetry').addEventListener('click', () => startStage(cur));
  el('igRestart').addEventListener('click', () => startStage(cur));
  el('igUndo').addEventListener('click', undo);
  el('igBackOne').addEventListener('click', undo);
  el('igAnswer').addEventListener('click', playAnswer);
  el('igNext').addEventListener('click', () => startStage(cur + 1));
  el('igGrid').addEventListener('click', e => { const b = e.target.closest('button[data-stage]'); if (b && !b.disabled) startStage(Number(b.dataset.stage)); });
  // Esc で1つ前の画面に戻る。Z で1手戻す、R でやり直し。
  document.addEventListener('keydown', e => {
    const playing = !el('icePlay').classList.contains('hidden');
    if (e.key === 'Escape') {
      if (playing) showStages();
      else if (!el('iceStages').classList.contains('hidden')) show('miniList');
    } else if (playing && !e.ctrlKey && !e.metaKey) {
      if (e.code === 'KeyZ') undo();
      else if (e.code === 'KeyR') startStage(cur);
    }
  });
})(typeof window !== 'undefined' ? window : globalThis);
