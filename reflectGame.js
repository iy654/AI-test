/*
 * ミニゲーム「反射ゲーム」: 上から見た2Dの跳弾パズル。
 * 画面遷移: メニュー → ミニゲーム一覧 → ステージ選択 → プレイ。
 * 前半は描画・DOMに依存しないロジック（ReflectGame.simulate など）、後半が画面。
 */
/*
 * 仕様の要点
 *  - 全40ステージ（ステージ選択は1ページ PER_PAGE 個）。1ステージの弾は3発（AMMO）。1発でクリア=星3、2発=星2、3発=星1。
 *  - 一度当てた的は、次の弾でも当たったまま残る。「撃ってはいけない人」に当たると即失敗。
 *  - 前のステージをクリアすると次が開く。星の最高記録は localStorage(KEY) に保存する。
 *  - 座標は 640x400 の盤面座標。角度はラジアンで、右が0、下向きが正（Canvasと同じ）。
 *  - 外部ライブラリは使わない。音は index.html の SFX / audioInit があれば利用する。
 * ステージを変更・追加するときは、ANSWERS（答え）と LEVELS（難易度）も合わせて更新する。
 */
(function (root) {
  'use strict';

  // W,H=盤面 / STEP=弾を1回で進める距離 / SPEED=弾速(毎秒) / TARGET_R,BULLET_R=当たり判定の半径
  // MAX_LEN=跳ね返り続ける弾を打ち切る飛距離 / AMMO=1ステージの弾数
  const W = 640, H = 400, STEP = 5, SPEED = 800, TARGET_R = 16, BULLET_R = 3, MAX_LEN = 4000, AMMO = 3;
  const PER_PAGE = 20; // ステージ選択の1ページの数
  const GUIDE_MAX = 450, GUIDE_AFTER = 0.35; // 予測線: 全体の最大長と、跳ね返り後に見せる割合（ステージの guide に掛ける）
  const KEY = 'aimtrainer.minigame.reflect.v1';

  /* ---- ステージ定義 ---- */
  const S = (x1, y1, x2, y2, move) => ({ x1, y1, x2, y2, steel: true, move });   // 鋼板: 跳ね返る
  const C = (x1, y1, x2, y2, move) => ({ x1, y1, x2, y2, steel: false, move });  // コンクリート: 弾が止まる
  // 外周。steel に 't' 'b' 'l' 'r' を含む辺は鋼板。
  const frame = steel => [
    (steel.includes('t') ? S : C)(10, 10, 630, 10), (steel.includes('r') ? S : C)(630, 10, 630, 390),
    (steel.includes('b') ? S : C)(10, 390, 630, 390), (steel.includes('l') ? S : C)(10, 10, 10, 390)
  ];
  // move: { axis: 'x'|'y', amp: 振れ幅, period: 周期(秒) }
  // ステージ1〜10。guide は予測線の長さの目安（小さいほど難しい）。
  const STAGES = [
    { hint: '上の鋼板で1回跳ね返そう', player: [100, 340], targets: [[540, 340]], guide: 260,
      walls: [...frame('t'), C(320, 140, 320, 390)] },
    { hint: '右の壁を使って下の部屋へ', player: [100, 100], targets: [[100, 320]], guide: 220,
      walls: [...frame('r'), C(10, 220, 430, 220)] },
    { hint: '1発で2つの的を撃ち抜こう', player: [80, 200], targets: [[200, 105], [440, 105]], guide: 200,
      walls: [...frame('t'), C(320, 90, 320, 390)] },
    { hint: '斜めの鋼板で向きを変える', player: [100, 340], targets: [[540, 70]], guide: 140,
      walls: [...frame(''), S(60, 110, 140, 30), C(220, 130, 220, 390), C(220, 130, 500, 130)] },
    { hint: '黄色の人は撃ってはいけない', player: [320, 360], targets: [[320, 60]], civilians: [[320, 210]], guide: 100,
      walls: [...frame('lr')] },
    { hint: '上と下で2回跳ね返す', player: [80, 340], targets: [[560, 220]], guide: 90,
      walls: [...frame('tb'), C(220, 100, 220, 390), C(430, 10, 430, 300)] },
    { hint: '動く鋼板。タイミングを合わせよう', player: [80, 340], targets: [[560, 340]], guide: 80,
      walls: [...frame(''), C(320, 110, 320, 390), S(270, 24, 370, 24, { axis: 'x', amp: 150, period: 4 })] },
    { hint: '3つの的。跳ね返る順番を考える', player: [60, 200], targets: [[155, 105], [345, 295], [535, 105]], guide: 70,
      walls: [...frame('tb'), C(250, 10, 250, 120), C(440, 280, 440, 390)] },
    { hint: '動く扉が開く瞬間を狙う', player: [80, 340], targets: [[560, 340]], civilians: [[560, 100]], guide: 60,
      walls: [...frame('t'), C(320, 130, 320, 390), C(440, 110, 440, 210, { axis: 'y', amp: 100, period: 3 })] },
    { hint: '最終問題。何度も跳ね返して奥の的へ', player: [50, 200], targets: [[590, 200]], civilians: [[590, 80]], guide: 50,
      walls: [...frame('tb'), C(140, 70, 140, 390), C(230, 10, 230, 140), C(230, 260, 230, 390), C(320, 10, 320, 320), C(410, 10, 410, 140), C(410, 260, 410, 390), C(500, 80, 500, 390)] }
  ];

  /* ---- ステージ11以降: 特殊な壁・弾（21以降は2ページ目） ---- */
  // 壁の種類: s=鋼板 c=コンクリート r=返し板(来た方向へ戻す) x=左右反転板(横向きの速度だけ反転) y=上下反転板(縦向きの速度だけ反転)
  // 弾の種類: pierce=コンクリートを1枚貫通 / split=最初の反射で3つに分裂 / blast=コンクリートに当たると爆発(爆風は壁を越える)
  const ADVANCED = /*ADVANCED*/[
    {"hint":"桃色は返し板。来た道をそのまま戻る","guide":230,"player":[320,200],"arc":[-55,55],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["r",600,20,600,380],["c",200,10,200,110],["c",200,290,200,390]],"targets":[[138,54]],"civilians":[[411,196],[387,136]]},
    {"hint":"橙は左右反転板。横向きの勢いだけが逆になる","guide":200,"player":[80,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["x",170,200,470,200],["c",320,10,320,120],["c",520,200,520,390]],"targets":[[421,174]],"civilians":[[268,249]]},
    {"hint":"緑は上下反転板。縦向きの勢いだけが逆になる","guide":180,"player":[80,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["y",320,90,320,310],["c",200,200,200,390],["c",450,10,450,150],["c",450,250,530,250]],"targets":[[347,217]],"civilians":[[227,272]]},
    {"bullet":"pierce","hint":"貫通弾はコンクリートを1枚だけ通り抜ける","guide":150,"player":[60,200],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",170,10,170,290],["c",320,110,320,390],["c",470,10,470,290]],"targets":[[250,311],[393,285]],"civilians":[[243,247]]},
    {"bullet":"split","hint":"分裂弾は最初の反射で3つに分かれる","guide":130,"player":[60,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",200,120,200,390],["c",340,10,340,230],["s",440,300,540,200],["c",480,120,630,120]],"targets":[[300,203],[234,37],[263,311]],"civilians":[[156,173],[172,324]]},
    {"bullet":"blast","hint":"爆発弾の爆風は壁の向こうに届く","guide":120,"player":[60,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["s",10,10,10,390],["c",160,90,160,390],["c",330,10,330,300],["c",460,110,460,390]],"targets":[[362,138]],"civilians":[[199,304],[122,273]]},
    {"portals":[[170,70],[520,320]],"hint":"紫の輪に入ると、もう一方の輪から出る","guide":120,"player":[60,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",320,10,320,390],["c",120,200,230,200]],"targets":[[600,130],[565,275]],"civilians":[[357,225]]},
    {"hint":"返し板と動く扉。帰り道のタイミング","guide":110,"player":[320,200],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["r",600,20,600,380],["c",220,10,220,120],["c",220,280,220,390],["c",450,150,450,250,{"axis":"y","amp":110,"period":4}]],"arc":[-60,60],"targets":[[152,292],[40,306]],"civilians":[[420,217],[400,131]]},
    {"portals":[[580,60],[80,70]],"hint":"2種類の反転板とワープの合わせ技","guide":100,"player":[60,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["x",180,180,330,180],["y",400,120,400,330],["c",150,10,150,110],["c",250,260,250,390],["c",490,200,630,200]],"targets":[[324,92],[151,148]],"civilians":[[205,204],[110,234]]},
    {"bullet":"split","hint":"最終問題。分裂・返し・反転をすべて使う","guide":90,"player":[320,350],"walls":[["s",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["y",30,60,30,340],["c",150,130,150,270],["c",490,100,490,260],["x",260,130,390,130],["c",250,260,390,260]],"targets":[[390,208],[278,166],[124,124]],"civilians":[[442,268],[222,322]]},
    {"hint":"2ページ目の始まり。跳ね返り方を読もう","guide":80,"player":[580,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",360,160,360,390],["c",370,10,370,170],["c",160,60,160,330],["c",320,10,320,180]],"targets":[[426,206],[395,311]],"civilians":[[451,309]]},
    {"hint":"返し板で来た道を戻る","guide":90,"player":[60,60],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",370,10,370,210],["c",280,160,280,390],["c",340,80,340,300],["r",280,140,280,370]],"targets":[[187,160],[292,119]],"civilians":[[112,213]]},
    {"hint":"左右反転板の先を読もう","guide":90,"player":[320,350],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",470,280,630,280],["c",430,10,430,150],["c",550,200,630,200],["x",490,240,630,240],["s",230,280,290,340]],"targets":[[199,103],[334,65]],"civilians":[[421,252]]},
    {"hint":"動く壁。撃つ瞬間が大事","guide":100,"player":[320,350],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",370,60,370,280],["c",450,260,630,260],["c",490,310,630,310],["c",10,220,90,220],["c",310,10,310,190],["s",150,120,240,210],["c",420,120,420,220,{"axis":"y","amp":100,"period":5}]],"targets":[[530,71]],"civilians":[[604,124]]},
    {"hint":"貫通弾で壁を1枚抜ける","bullet":"pierce","guide":90,"player":[60,60],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",440,150,440,390],["c",220,10,220,190],["c",10,220,170,220],["c",470,100,470,250],["c",300,130,430,130],["s",170,220,250,140]],"targets":[[372,107],[273,60]],"civilians":[[342,65]]},
    {"hint":"ワープした先の跳ね返りを読む","portals":[[550,350],[310,360]],"guide":80,"player":[60,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",240,210,450,210],["c",470,170,630,170],["c",140,160,310,160],["s",280,220,360,140]],"targets":[[592,314],[35,155]],"civilians":[[108,126],[509,317]]},
    {"hint":"分裂した弾で3つの的を狙う","bullet":"split","guide":60,"player":[60,60],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",460,140,460,390],["c",10,270,220,270],["c",290,180,290,390],["c",490,300,630,300],["s",290,170,360,100]],"targets":[[533,189],[311,323],[491,86]],"civilians":[[394,166],[297,134]]},
    {"hint":"爆風で壁の向こうを狙う","bullet":"blast","guide":70,"player":[580,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",160,280,360,280],["c",10,190,120,190],["c",10,210,100,210],["c",10,310,170,310],["c",10,250,200,250],["s",330,280,420,370]],"targets":[[256,254],[332,126]],"civilians":[[276,192],[454,274]]},
    {"hint":"左右と上下、2つの反転板","guide":70,"player":[60,340],"walls":[["c",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",460,130,460,310],["c",340,10,340,120],["c",490,260,490,390],["x",310,180,310,390],["y",10,270,210,270],["s",150,240,220,310]],"targets":[[242,62],[227,355]],"civilians":[[261,146],[150,368]]},
    {"hint":"扇の内側から返し板を使う","arc":[-60,60],"guide":70,"player":[320,200],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["r",600,20,600,380],["c",410,130,570,130],["c",10,200,140,200],["c",440,120,440,310],["c",10,260,200,260],["c",390,270,630,270],["r",440,120,440,380],["s",150,310,240,220]],"targets":[[33,107],[168,48]],"civilians":[[81,104],[164,109]]},
    {"hint":"貫通弾と動く壁","bullet":"pierce","guide":60,"player":[580,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",10,220,210,220],["c",310,250,310,390],["c",390,10,390,280],["c",340,110,340,320],["c",310,190,310,380],["s",370,180,370,280,{"axis":"y","amp":80,"period":4}]],"targets":[[250,275],[289,115]],"civilians":[[237,95],[501,206]]},
    {"hint":"ワープと反転板で3つの的","portals":[[480,220],[360,50]],"guide":60,"player":[580,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",350,240,350,340],["c",10,300,180,300],["c",370,130,470,130],["x",450,130,450,270]],"targets":[[560,140],[430,285],[574,213]],"civilians":[[530,189],[416,232]]},
    {"hint":"分裂と上下反転","bullet":"split","guide":70,"player":[580,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",270,10,270,130],["c",10,210,100,210],["c",350,170,490,170],["y",500,10,500,210]],"targets":[[603,189],[432,92],[454,209]],"civilians":[[350,121],[407,53]]},
    {"hint":"爆発とワープ","bullet":"blast","portals":[[340,310],[60,60]],"guide":40,"player":[60,200],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",180,220,180,390],["c",410,110,410,310],["c",330,90,440,90],["c",150,10,150,200],["s",230,80,330,180]],"targets":[[607,219],[533,42],[605,138]],"civilians":[[484,205],[608,88]]},
    {"hint":"動く壁と返し板","guide":50,"player":[60,60],"walls":[["c",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",150,210,150,390],["c",110,100,280,100],["c",350,210,350,390],["c",10,100,100,100],["c",110,110,230,110],["r",290,110,290,210],["s",170,160,240,90],["s",410,110,410,210,{"axis":"y","amp":80,"period":5}]],"targets":[[502,151],[370,103],[564,114]],"civilians":[[438,185],[535,182]]},
    {"hint":"貫通弾と2つの反転板","bullet":"pierce","guide":60,"player":[580,340],"walls":[["c",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",280,150,460,150],["c",500,110,500,360],["c",240,290,240,390],["x",10,220,210,220],["y",230,10,230,230]],"targets":[[361,278],[457,231],[228,253]],"civilians":[[262,311],[375,171],[323,231]]},
    {"hint":"分裂弾で4つの的","bullet":"split","guide":60,"player":[60,340],"walls":[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",250,160,350,160],["c",10,130,180,130],["c",10,200,90,200],["c",290,120,430,120],["x",430,100,430,280],["s",300,200,410,310]],"targets":[[480,66],[466,251],[556,310],[574,188]],"civilians":[[590,101]]},
    {"hint":"爆風と動く壁","bullet":"blast","guide":60,"player":[580,340],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",10,250,210,250],["c",530,160,630,160],["c",10,180,140,180],["s",170,310,280,200],["c",260,180,260,280,{"axis":"y","amp":90,"period":4}]],"targets":[[246,190],[377,292],[507,113]],"civilians":[[269,73]]},
    {"hint":"返し板・反転板・ワープ","portals":[[140,340],[180,110]],"guide":60,"player":[60,60],"walls":[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["s",10,10,10,390],["c",170,180,250,180],["c",490,220,580,220],["c",410,260,410,390],["c",370,310,550,310],["c",500,300,500,390],["r",420,90,420,310],["y",260,10,260,150],["s",350,180,450,280]],"targets":[[198,58],[288,59],[343,119]],"civilians":[[103,156],[48,288],[231,147]]},
    {"hint":"本当の最終問題。すべてを読み切れ","bullet":"split","guide":60,"player":[60,340],"walls":[["c",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",530,130,630,130],["c",480,300,630,300],["c",530,90,630,90],["r",320,290,320,390],["x",490,10,490,280],["y",480,10,480,210],["s",440,160,520,80]],"targets":[[381,276],[456,217],[280,215],[165,220]],"civilians":[[465,264],[268,307],[378,324]]}
  ]/*END*/;
  // ADVANCED は短い配列形式 [種類, x1, y1, x2, y2, move] で持っているので、ステージ1〜10と同じ形に直して追加する。
  // arc: 照準できる角度の範囲（度） / portals: ワープの出入口2点 / bullet: 弾の種類
  STAGES.push(...ADVANCED.map(a => Object.assign({}, a, {
    walls: a.walls.map(([type, x1, y1, x2, y2, move]) => ({ x1, y1, x2, y2, type, steel: type === 's', move }))
  })));

  // 答え: [角度(度), 撃つ時刻(秒・周期内), 前後の余裕(秒)]。時刻と余裕は動く壁があるステージだけ。全方向の総当たりで求めた値。
  const ANSWERS = [[303.7],[11.75],[321.65],[270],[205.85],[298.5],[307.2,1.51,0.21],[80.35],[306,2.98,0.4],[295.35],[36.2],[33.25],[292.2],[79.3],[293.65],[232.65],[285.15],[-23.7,0.62,0.82],[308.3],[353.65],
    [263.12],[292.07],[46.59],[66.54,0.93,0.41],[333.79],[229.73],[349.75],[113.73],[63],[45.98],[256.03,1.92,0.64],[333.45],[262.29],[245.85],[3.09,1.76,0.14],[349.12],[314.68],[102.69,2.08,0.3],[250.9],[342.96]];
  const LEVELS = [1,1,1,2,2,3,3,4,3,4, 4,2,2,5,4,3,3,4,4,5,
    3,3,3,3,3,4,4,4,4,4,4,4,4,5,5,5,5,5,5,5]; // 難易度(1〜5)。答えの角度の幅と仕掛けの数で決めた目安。1行目が1ページ目
  const LEVEL_NAME = ['かんたん', 'ふつう', 'むずかしい', '激ムズ', '地獄'];
  STAGES.forEach((s, i) => { s.answer = ANSWERS[i]; s.level = LEVELS[i]; });

  /* ---- ロジック ---- */
  const BLAST_R = 60, PORTAL_R = 16, SPLIT_ANGLE = 0.26;
  const typeOf = w => w.type || (w.steel ? 's' : 'c');
  // 時刻 t における壁の位置。動く壁は sin 波で往復する。
  function wallAt(w, t) {
    if (!w.move) return w;
    const d = Math.sin(t / w.move.period * Math.PI * 2) * w.move.amp, dx = w.move.axis === 'x' ? d : 0, dy = w.move.axis === 'y' ? d : 0;
    return { x1: w.x1 + dx, y1: w.y1 + dy, x2: w.x2 + dx, y2: w.y2 + dy, steel: w.steel, type: w.type };
  }
  // 点(px,py)と線分(a-b)の最短距離。1回の移動の途中で的をすり抜けないように使う。
  function segDist(px, py, ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy, u = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
    return Math.hypot(px - ax - dx * u, py - ay - dy * u);
  }
  const bulletAt = (x, y, angle) => ({ x, y, dx: Math.cos(angle), dy: Math.sin(angle), len: 0, bounces: 0, alive: true, pierce: 0, portal: -1, path: [[x, y]], trails: [] });
  // 1回の発射。分裂弾は bullets が増える。
  function makeShot(stage, angle, time) {
    const b = bulletAt(stage.player[0], stage.player[1], angle);
    b.pierce = stage.bullet === 'pierce' ? 1 : 0;
    return { bullets: [b], t: time || 0, alive: true, hits: [], civilian: false, bounces: 0, blasts: [], used: {} };
  }
  // 弾1個を STEP だけ進め、命中・ワープ・跳ね返り・分裂を処理する。
  // 途中で壁に当たった場合は、残りの距離を跳ね返った向きに進める（guard は角で無限に跳ね返るのを防ぐ）。
  function moveBullet(stage, shot, walls, b) {
    let remain = STEP;
    for (let guard = 0; b.alive && remain > 1e-6 && guard < 4; guard++) {
      let best = remain, hit = null;
      for (const w of walls) {
        const ex = w.x2 - w.x1, ey = w.y2 - w.y1, den = b.dx * ey - b.dy * ex;
        if (Math.abs(den) < 1e-9) continue;
        const k = ((w.x1 - b.x) * ey - (w.y1 - b.y) * ex) / den, u = ((w.x1 - b.x) * b.dy - (w.y1 - b.y) * b.dx) / den;
        if (k > 1e-4 && u >= 0 && u <= 1 && k <= best) { best = k; hit = w; }
      }
      // このステップで通る線分に触れた的を命中にする（弾は的を貫通して進む）
      const nx = b.x + b.dx * best, ny = b.y + b.dy * best;
      const touches = p => segDist(p[0], p[1], b.x, b.y, nx, ny) <= TARGET_R + BULLET_R;
      stage.targets.forEach((p, i) => { if (!shot.hits.includes(i) && touches(p)) shot.hits.push(i); });
      if ((stage.civilians || []).some(touches)) { shot.civilian = true; b.alive = false; }
      b.x = nx; b.y = ny; b.len += best; remain -= best;
      if (!b.alive) break;
      const gates = stage.portals || [];
      if (b.portal >= 0 && Math.hypot(b.x - gates[b.portal][0], b.y - gates[b.portal][1]) > PORTAL_R + STEP) b.portal = -1;
      const gate = gates.findIndex((p, i) => i !== b.portal && Math.hypot(b.x - p[0], b.y - p[1]) <= PORTAL_R);
      if (gate >= 0 && b.portal < 0) { // ワープ: 向きはそのまま、もう一方の出口へ
        b.path.push([b.x, b.y]); b.trails.push(b.path);
        b.portal = 1 - gate; b.x = gates[b.portal][0]; b.y = gates[b.portal][1]; b.path = [[b.x, b.y]]; shot.used.portal = true;
        break;
      }
      if (!hit) continue;
      b.path.push([nx, ny]);
      const type = typeOf(hit);
      if (type === 'c') {
        if (b.pierce > 0) { b.pierce--; shot.used.pierce = true; continue; }
        if (stage.bullet === 'blast') {
          shot.blasts.push([nx, ny]);
          const near = p => Math.hypot(p[0] - nx, p[1] - ny) <= BLAST_R;
          stage.targets.forEach((p, i) => { if (!shot.hits.includes(i) && near(p)) shot.hits.push(i); });
          if ((stage.civilians || []).some(near)) shot.civilian = true;
        }
        b.alive = false; break;
      }
      // ここからは跳ね返る壁。鋼板は壁の法線で反射し、特殊な板は速度の成分を反転する。
      const ix = b.dx, iy = b.dy;
      if (type === 'r') { b.dx = -b.dx; b.dy = -b.dy; }
      else if (type === 'x') b.dx = -b.dx;
      else if (type === 'y') b.dy = -b.dy;
      else {
        const ex = hit.x2 - hit.x1, ey = hit.y2 - hit.y1, l = Math.hypot(ex, ey), mx = -ey / l, my = ex / l, dot = b.dx * mx + b.dy * my;
        b.dx -= 2 * dot * mx; b.dy -= 2 * dot * my;
      }
      if (type !== 's') shot.used[type] = true;
      b.bounces++; shot.bounces = Math.max(shot.bounces, b.bounces);
      if (stage.bullet === 'split' && !shot.used.split) {
        shot.used.split = true;
        const angle = Math.atan2(b.dy, b.dx);
        for (const off of [-SPLIT_ANGLE, SPLIT_ANGLE]) {
          const c = bulletAt(nx, ny, angle + off); c.len = b.len; c.bounces = b.bounces;
          // 分裂直後に壁の裏へ抜けないよう、入射側にある分裂弾は出さない
          const ex = hit.x2 - hit.x1, ey = hit.y2 - hit.y1;
          if ((type !== 's') || (ex * c.dy - ey * c.dx) * (ex * iy - ey * ix) < 0) shot.bullets.push(c);
        }
      }
    }
    if (b.len >= MAX_LEN || b.x < 0 || b.x > W || b.y < 0 || b.y > H) b.alive = false;
  }
  // 弾を STEP だけ進める。画面表示・予測線・解の検証がすべてこの関数を使う。
  function stepShot(stage, shot) {
    const walls = stage.walls.map(w => wallAt(w, shot.t));
    for (const b of shot.bullets.slice()) if (b.alive) moveBullet(stage, shot, walls, b);
    shot.t += STEP / SPEED;
    shot.alive = shot.bullets.some(b => b.alive);
    return shot;
  }
  function simulate(stage, angle, time) {
    const shot = makeShot(stage, angle, time);
    while (shot.alive) stepShot(stage, shot);
    return shot;
  }
  // 照準できる角度が限られるステージ(stage.arc: 度)では、範囲内に丸める。
  function limitAim(stage, angle) {
    if (!stage.arc) return angle;
    const lo = stage.arc[0] * Math.PI / 180, hi = stage.arc[1] * Math.PI / 180, mid = (lo + hi) / 2, half = (hi - lo) / 2;
    const d = Math.atan2(Math.sin(angle - mid), Math.cos(angle - mid));
    return mid + Math.max(-half, Math.min(half, d));
  }
  // 使った弾数から星の数(1〜3)を決める。
  const starsFor = shots => Math.max(1, Math.min(3, AMMO + 1 - shots));
  // 保存データを検証する。壊れた値は0(未クリア)にし、ステージが増えても以前の記録はそのまま使える。
  function sanitizeStars(raw) {
    return STAGES.map((_, i) => { const v = Array.isArray(raw) ? Math.floor(Number(raw[i])) : 0; return v >= 1 && v <= 3 ? v : 0; });
  }

  const api = { STAGES, AMMO, KEY, makeShot, stepShot, simulate, limitAim, starsFor, sanitizeStars };
  root.ReflectGame = api;
  if (typeof document === 'undefined') return;

  /* ---- 画面 ---- */
  const el = id => document.getElementById(id);
  const SCREENS = ['miniList', 'miniStages', 'miniPlay'];
  let stars = sanitizeStars(null), memory = null;
  let cur = 0, page = 0, showAnswer = false, demo = false, shots = 0, done = [], bullet = null, lastPath = null, lastBlasts = [], aim = -Math.PI / 2, clock = 0, last = 0, raf = 0, over = false;

  function load() { try { stars = sanitizeStars(JSON.parse(localStorage.getItem(KEY))); } catch (e) { stars = sanitizeStars(memory); } }
  function save() { memory = stars.slice(); try { localStorage.setItem(KEY, JSON.stringify(stars)); } catch (e) { /* 保存不可の環境ではこの画面の間だけ保持 */ } }
  const sound = name => { if (typeof SFX !== 'undefined') SFX[name](); };
  const BULLET_NAME = { pierce: '貫通弾', split: '分裂弾', blast: '爆発弾' };
  const BULLET_COLOR = { pierce: '#7dff8a', split: '#ff8ad8', blast: '#ff8a3c' };
  const WALL_STYLE = { c: ['#8b8f80', 7], s: ['#5ee0ff', 9], r: ['#ff4fd8', 9], x: ['#ff9a2e', 9], y: ['#7ddc4a', 9] };
  const starHtml = n => [1, 2, 3].map(i => '<i class="' + (i <= n ? 'on' : '') + '">★</i>').join('');

  // ミニゲームの画面を切り替える。id が null ならメインメニューへ戻る。描画ループは必ず止める。
  function show(id) {
    cancelAnimationFrame(raf); raf = 0;
    SCREENS.forEach(s => el(s).classList.toggle('hidden', s !== id));
    el('menu').classList.toggle('hidden', !!id);
  }
  // ステージ選択（5列）。星・難易度を表示し、未開放のステージは鍵にする。
  function showStages() {
    load();
    const pages = Math.ceil(STAGES.length / PER_PAGE);
    el('mgGrid').innerHTML = STAGES.map((_, i) => {
      if (Math.floor(i / PER_PAGE) !== page) return '';
      const open = i === 0 || stars[i - 1] > 0 || stars[i] > 0;
      return '<button data-stage="' + i + '"' + (open ? '' : ' disabled') + ' aria-label="ステージ' + (i + 1) + (open ? ' 星' + stars[i] : ' 未開放') + '"><b>' + (open ? i + 1 : '🔒') + '</b><span class="mg-stars">' + starHtml(stars[i]) + '</span><small class="mg-lv' + STAGES[i].level + '">' + LEVEL_NAME[STAGES[i].level - 1] + '</small></button>';
    }).join('');
    el('mgTotal').textContent = '★ ' + stars.reduce((a, v) => a + v, 0) + ' / ' + STAGES.length * 3;
    el('mgPageNo').textContent = (page + 1) + ' / ' + pages + ' ページ';
    el('mgPagePrev').disabled = page === 0;
    el('mgPageNext').disabled = page === pages - 1;
    show('miniStages');
  }
  // ステージを最初の状態にして描画ループを開始する。照準の初期値は最初の的の方向。
  function startStage(i) {
    showAnswer = false; demo = false; cur = i; page = Math.floor(i / PER_PAGE); shots = 0; done = []; bullet = null; lastPath = null; lastBlasts = []; over = false; clock = 0; last = 0;
    const p = STAGES[i].player, t = STAGES[i].targets[0];
    aim = limitAim(STAGES[i], Math.atan2(t[1] - p[1], t[0] - p[0]));
    el('mgTitle').textContent = 'ステージ ' + (i + 1) + '　［' + LEVEL_NAME[STAGES[i].level - 1] + '］' + (BULLET_NAME[STAGES[i].bullet] ? '　' + BULLET_NAME[STAGES[i].bullet] : '');
    el('mgMsg').textContent = STAGES[i].hint;
    el('mgResult').classList.add('hidden');
    updateAmmo(); show('miniPlay'); draw(); raf = requestAnimationFrame(frameLoop);
  }
  function updateAmmo() { el('mgAmmo').textContent = '残弾 ' + '●'.repeat(AMMO - shots) + '○'.repeat(shots); }
  // 手本: 答えの角度と時刻で1発撃って見せる。弾数も星も数えない。終わったら挑戦を最初からにして、答えの線を残す。
  function playAnswer() {
    const stage = STAGES[cur];
    startStage(cur);
    showAnswer = true; demo = true; aim = stage.answer[0] * Math.PI / 180; clock = stage.answer[1] || 0;
    bullet = makeShot(stage, aim, clock); el('mgMsg').textContent = '手本を再生中…'; sound('shot');
  }
  function endDemo() {
    const stage = STAGES[cur], shot = bullet;
    startStage(cur); showAnswer = true; aim = stage.answer[0] * Math.PI / 180;
    el('mgMsg').textContent = (shot.hits.length === stage.targets.length ? '手本はここまで。' : '') +
      (stage.answer.length > 1 ? '緑の線に合わせ、自分の周りに緑の輪が出たときに撃ちます。' : '緑の線に合わせて撃ちます。');
  }
  // 1発撃つ。クリア/失敗の表示中、手本の再生中、弾が飛んでいる間は撃てない。
  function fire() {
    if (over || demo || bullet || shots >= AMMO) return;
    if (typeof audioInit === 'function') audioInit();
    shots++; bullet = makeShot(STAGES[cur], aim, clock); lastPath = null; updateAmmo(); sound('shot');
  }
  // クリア/失敗の結果を表示し、最高記録を更新したときだけ保存する。
  function finish(clear, text) {
    over = true;
    const got = clear ? starsFor(shots) : 0;
    if (got > stars[cur]) { stars[cur] = got; save(); }
    el('mgResultTitle').textContent = clear ? 'クリア！' : '失敗';
    el('mgResultStars').innerHTML = starHtml(got);
    el('mgResultText').textContent = text;
    el('mgNext').classList.toggle('hidden', !clear || cur === STAGES.length - 1);
    el('mgResult').classList.remove('hidden');
    sound(clear ? 'start' : 'foul');
  }
  // 経過時間ぶん弾を進め、止まったら判定する。弾が無い間は時計だけ進める（動く壁のため）。
  function advance(dt) {
    const stage = STAGES[cur];
    if (!bullet) { clock += dt; return; }
    for (let n = Math.max(1, Math.round(dt * SPEED / STEP)); n > 0 && bullet.alive; n--) {
      const bounces = bullet.bounces, hits = bullet.hits.length, blasts = bullet.blasts.length;
      stepShot(stage, bullet); clock = bullet.t;
      if (bullet.bounces > bounces) sound('impact');
      if (bullet.hits.length > hits) sound('hit');
      if (bullet.blasts.length > blasts) sound('shot');
    }
    if (bullet.alive) return;
    if (demo) return endDemo();
    const b = bullet; bullet = null; lastPath = trailsOf(b); lastBlasts = b.blasts;
    if (b.civilian) return finish(false, '撃ってはいけない人に当たりました。');
    for (const i of b.hits) if (!done.includes(i)) done.push(i);
    if (done.length === stage.targets.length) return finish(true, shots + '発でクリアしました。');
    if (shots >= AMMO) return finish(false, '弾切れです。');
    el('mgMsg').textContent = b.hits.length ? '命中。残りの的を狙いましょう。' : '外れ。黄色の線が弾の通り道です。';
  }
  const trailsOf = shot => shot.bullets.flatMap(b => b.trails.concat([b.path.concat([[b.x, b.y]])]));
  function frameLoop(now) {
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0; last = now;
    if (!over) advance(dt);
    draw(); raf = requestAnimationFrame(frameLoop);
  }
  // 盤面の描画。順番: 壁 → ワープ → 答え/弾道/爆風/予測線 → 的と人 → 自分 → 弾
  function draw() {
    const g = el('mgCanvas').getContext('2d'), stage = STAGES[cur];
    const line = (pts, color, width, dash) => { g.strokeStyle = color; g.lineWidth = width; g.setLineDash(dash || []); g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); g.setLineDash([]); };
    const disc = (p, r, color) => { g.fillStyle = color; g.beginPath(); g.arc(p[0], p[1], r, 0, Math.PI * 2); g.fill(); };
    g.fillStyle = '#23281b'; g.fillRect(0, 0, W, H);
    g.lineCap = 'round';
    for (const w of [...stage.walls].sort((a, b) => (typeOf(a) !== 'c') - (typeOf(b) !== 'c')).map(w => wallAt(w, clock)))
      line([[w.x1, w.y1], [w.x2, w.y2]], ...WALL_STYLE[typeOf(w)]);
    (stage.portals || []).forEach(p => { disc(p, PORTAL_R, '#8b5cf6'); disc(p, 9, '#23281b'); disc(p, 4, '#c9b0ff'); });
    if (stage.arc) { g.strokeStyle = '#a9b87277'; g.lineWidth = 2; g.beginPath(); g.arc(stage.player[0], stage.player[1], 34, stage.arc[0] * Math.PI / 180, stage.arc[1] * Math.PI / 180); g.stroke(); }
    if (showAnswer) { // 答えの弾道。動く壁のステージは、撃つ時刻の壁の位置で計算する
      const shot = makeShot(stage, stage.answer[0] * Math.PI / 180, stage.answer[1] || 0);
      while (shot.alive) stepShot(stage, shot);
      trailsOf(shot).forEach(p => line(p, '#8dff6a99', 2, [10, 6]));
      if (stage.answer.length > 1 && !bullet) {
        const P = stage.walls.find(w => w.move).move.period, off = Math.abs(((clock - stage.answer[1]) % P + P * 1.5) % P - P / 2);
        if (off <= stage.answer[2]) { g.strokeStyle = '#8dff6a'; g.lineWidth = 4; g.beginPath(); g.arc(stage.player[0], stage.player[1], 22, 0, Math.PI * 2); g.stroke(); }
      }
    }
    if (lastPath) lastPath.forEach(p => line(p, '#ffd34d', 2));
    for (const p of lastBlasts.concat(bullet ? bullet.blasts : [])) disc(p, BLAST_R, '#ff8a3c44');
    if (!over && !bullet) { // 予測線: 後半のステージほど短い
      const shot = makeShot(stage, aim, clock), b = shot.bullets[0];
      let first = 0;
      while (shot.alive && b.alive && b.len < Math.min(GUIDE_MAX, b.bounces ? first + stage.guide * GUIDE_AFTER : GUIDE_MAX)) { stepShot(stage, shot); if (!first && b.bounces) first = b.len; }
      trailsOf(shot).forEach(p => line(p, '#ffffff', 1.5, [5, 6]));
    }
    stage.targets.forEach((p, i) => {
      const hit = done.includes(i) || (bullet && bullet.hits.includes(i));
      disc(p, TARGET_R, hit ? '#6b7350' : '#e0503c'); disc(p, 10, '#fff'); disc(p, 5, hit ? '#6b7350' : '#e0503c');
    });
    for (const p of stage.civilians || []) { disc(p, TARGET_R, '#f0c23a'); disc([p[0], p[1] - 4], 5, '#3a2f10'); g.fillStyle = '#3a2f10'; g.fillRect(p[0] - 7, p[1] + 2, 14, 8); }
    const p = stage.player;
    line([p, [p[0] + Math.cos(aim) * 24, p[1] + Math.sin(aim) * 24]], '#a9b872', 7); disc(p, 12, '#a9b872');
    if (bullet) for (const b of bullet.bullets) if (b.alive) disc([b.x, b.y], 5, BULLET_COLOR[stage.bullet] || '#ffd34d');
  }

  // マウスの画面座標を盤面座標に直し、自分の位置からの角度を照準にする。
  function pointAim(e) {
    const r = el('mgCanvas').getBoundingClientRect(), p = STAGES[cur].player;
    aim = limitAim(STAGES[cur], Math.atan2((e.clientY - r.top) * H / r.height - p[1], (e.clientX - r.left) * W / r.width - p[0]));
  }
  const canvas = el('mgCanvas');
  // 照準は盤面の外でも追う（プレイ画面はブラウザ全体を覆う）。ボタンと結果表示の上では撃たない。タッチはなぞって離すと発射。
  const play = el('miniPlay'), onControl = e => !!e.target.closest('button, #mgResult');
  let armed = false;
  document.addEventListener('pointermove', e => { if (!play.classList.contains('hidden')) pointAim(e); });
  play.addEventListener('pointerdown', e => { armed = e.button === 0 && !onControl(e); if (armed) pointAim(e); });
  play.addEventListener('pointerup', e => { if (armed && e.button === 0 && !onControl(e)) { pointAim(e); fire(); } armed = false; });
  el('btnMini').addEventListener('click', () => show('miniList'));
  el('mgBackMenu').addEventListener('click', () => show(null));
  el('mgOpenReflect').addEventListener('click', showStages);
  el('mgPagePrev').addEventListener('click', () => { page--; showStages(); });
  el('mgPageNext').addEventListener('click', () => { page++; showStages(); });
  el('mgBackList').addEventListener('click', () => show('miniList'));
  el('mgBackStages').addEventListener('click', showStages);
  el('mgToStages').addEventListener('click', showStages);
  el('mgRetry').addEventListener('click', () => startStage(cur));
  el('mgRestart').addEventListener('click', () => startStage(cur));
  el('mgAnswer').addEventListener('click', playAnswer);
  el('mgNext').addEventListener('click', () => startStage(cur + 1));
  el('mgGrid').addEventListener('click', e => { const b = e.target.closest('button[data-stage]'); if (b && !b.disabled) startStage(Number(b.dataset.stage)); });
  // Esc で1つ前の画面に戻る。
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (!el('miniPlay').classList.contains('hidden')) showStages();
    else if (!el('miniStages').classList.contains('hidden')) show('miniList');
    else if (!el('miniList').classList.contains('hidden')) show(null);
  });
})(typeof window !== 'undefined' ? window : globalThis);
