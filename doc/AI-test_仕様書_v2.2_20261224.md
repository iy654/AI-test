# AI-test 射撃訓練・ゾンビモード・ミニゲーム 完全再現仕様書 v2.2

- 作成日: 2026-12-24
- 対象: `main` のコミット `64ba302` から、使われていない処理・旧コード・ファイルを削除した版
- 目的: この1ファイルと §12 の画像素材だけで、現行と同じ画面・操作・ルール・数値・見た目・保存形式のプログラムを作れること
- 旧版の仕様書・報告書はこの版に置き換える

## 0. 読み方と再現の手順

1. §1〜§11 は人が読むための仕様。**付録A〜Eは現行ソースの全文**である。
2. 本文に書かれていない形状・色・座標・処理順は付録に従う。**本文と付録が食い違う場合は付録を正とする。**
3. 同一のものを作る最短手順: 付録A〜Eを各見出しのパスへそのまま保存し、§12 の画像素材を置き、`index.html` を開く。
4. 「現行の挙動」(§11) は不自然に見えても同じにする。
5. 作成後は §13 の受け入れ確認を行う。

## 1. 全体構成

ブラウザだけで動く一人称視点の射撃ゲーム。ビルドなし・外部ライブラリなし・外部通信なし。`index.html` を開けば動く（`file://` 可）。画面の言語は日本語、タイトルは「現代戦 AIMトレーナー」。

| パス | 内容 | 公開するもの |
|---|---|---|
| `index.html` | DOM/CSS、入力、射撃判定、HUD、設定、保存、AIM練習、ゾンビモードとの接続、FPS表示 | `window.__aim`（テスト用） |
| `renderer3d.js` | WebGL 1 の独自3D描画、3マップの生成、銃・ゾンビ・エフェクト | `window.Aim3D` |
| `zombieMode.js` | ゾンビモードのルール（DOM・描画に非依存） | `window.ZombieMode` / `module.exports` |
| `reflectGame.js` | ミニゲーム「反射ゲーム」（ロジック＋画面） | `window.ReflectGame` |
| `iceGame.js` | ミニゲーム「氷の床」（ロジック＋画面） | `window.IceGame` |
| `assets/tex/tex_data.js` | 全テクスチャ(data URI)。ゲームはこの1ファイルだけを読む | `window.TEXDATA` |
| `tools/serve.ps1` | 確認用の簡易HTTPサーバ | — |

スクリプトの読込順（変えない）: `assets/tex/tex_data.js` → `renderer3d.js` → `zombieMode.js` → `index.html` 内の本体 → FPS表示 → `reflectGame.js` → `iceGame.js`。

WebGL が使えない場合は「3D描画を利用できません」を出し、開始ボタンを無効にする（2D描画への代替はない）。ミニゲームは2D Canvasなので動く。

## 2. 画面と遷移

```
メニュー ─┬─ AIM練習モード ─ 訓練開始 → カウントダウン3秒 → 実行 ⇄ 一時停止 → 結果（再挑戦 / 設定変更 / メニュー）
          ├─ ゾンビモード   ─ 開始     → カウントダウン3秒 → 実行 ⇄ 一時停止 → GAME OVER / GAME CLEAR
          ├─ 🎮 ミニゲーム ─ 一覧 ─┬─ 反射ゲーム: ステージ選択 → プレイ → 結果
          │                         └─ 氷の床    : ステージ選択 → プレイ → 結果
          └─ 設定（📖 操作方法 2ページ）、記録のCSV出力、記録の削除（確認ダイアログ）
```

- 起動直後はAIM練習モードが選択されている。
- 開始時にポインターロック（生入力 `unadjustedMovement`、失敗時は通常）と全画面化を試みる。
- 一時停止になる条件: Esc、実行中のポインターロック解除、タブが非表示。停止中は時間・標的・入力判定が止まる。Escでの再開は停止から400ms経過後のみ。
- メニューへ戻ると全画面を解除し、効果・弾道・標的をすべて消す。

## 3. 保存データ（localStorage）

| キー | 内容 | 既定値・制限 |
|---|---|---|
| `aimtrainer.settings.v1` | 設定 | `{deathEffect:true, sensX:1, sensY:1, fov:90, recoil:true, recoilAmt:1, shake:true, flash:true, reload:true, hitExplosion:true, volume:0.6, mute:false, crossColor:'#e8f06a', crossType:'cross', crossSize:10, crossThickness:2, lock:true, quality:'standard'}`（`lock` はテスト時のみ参照） |
| `aimtrainer.config.v1` | AIM練習の条件 | `{mode:'flick', time:60, diff:'normal', move:'none', freq:'2', weapon:'assault', area:'standard', targetColor:'#687568', droneEnabled:true, droneMax:'1', droneMove:'free', dronePattern:'orbit'}` |
| `aimtrainer.history.v1` | AIM練習の記録配列 | 最新500件 |
| `aimtrainer.zombie.config.v1` | ゾンビの条件 | `{weapon:'assault', subWeapon:'handgun', difficulty:'normal', maxAlive:3, map:'forest', maxWave:5}` |
| `aimtrainer.zombie.history.v1` | ゾンビの記録配列 | 最新200件 |
| `aimtrainer.minigame.reflect.v1` | 反射ゲームの星（20要素、0〜3） | 不正値は0 |
| `aimtrainer.minigame.ice.v1` | 氷の床の星（20要素、0〜3） | 不正値は0 |
| `aimtrainer.drone-visible-v2` | `'1'`: ドローン有効化の一度だけの移行が済んだ印 | 未設定なら `droneEnabled=true` にする |

読込時の移行: `size` は削除。`move` の旧値 `v`/`r` は `hv`。`freq` の旧値 `low/mid/high` は `1/2/3`。不正値は既定値。副武器が主武器と同じなら、主武器がハンドガンの場合アサルト、それ以外はハンドガンにする。

## 4. 共通仕様（射撃訓練とゾンビモード）

### 4.1 操作

| 入力 | 動作 |
|---|---|
| マウス移動 | 視点。水平は360度連続、垂直は±89度 |
| 左クリック（長押し） | 射撃。AUTO対応武器は長押しで連射 |
| 右クリック（長押し） | ADS（0.12秒で移行） |
| W A S D / Shift / Space / Ctrl・C | 移動 / 低速 / ジャンプ / しゃがみ |
| R / V / T / Esc | リロード / AUTO・SEMI切替 / 武器を眺める(1.4秒) / 一時停止・再開 |
| 1・2・ホイール / G / 1〜3 / F | （ゾンビ）武器切替 / 手榴弾 / 強化・柵の選択 / 引き直し |

- ホイールの武器切替は180ms間隔以上。
- ウィンドウがフォーカスを失うと押下状態をすべて解除。
- ポインターロック成立直後のマウス移動は2回無視する。

### 4.2 視点と座標系

- ワールド座標: プレイヤー位置は `(x, z)=(player.x, 7+player.z)`、目の高さは `player.height + jumpY`（立ち1.7、しゃがみ1.1、1秒あたり係数12で補間）。
- `yaw=0` で -Z 方向、右が +X。
- マウス: `yaw変化(度)= movementX × sensX × ADS係数 × 0.1`、垂直も同様に `sensY`。ADS係数は、ADS中で武器の `adsFov<0.4` なら0.38、それ以外0.65、非ADSは1。
- 内部値: `view.x = yaw × W/fov`（±180度で循環）、`view.y = -pitch × H/55`。垂直の限界は `H×89/55`。
- 実効FOV: `fov × (1 - ads × (1 - adsFov))`。FOVは水平画角、60〜120（既定90）。
- 照準は常に画面中央。

### 4.3 移動

- 速度 5.2 m/s、Shift 3.0 m/s、しゃがみは×0.48。斜めは正規化。
- ジャンプ初速5.5、重力15。押しっぱなしで連続ジャンプしない（1回押すごと）。
- 移動範囲: AIM練習は開始地点中心の幅16×奥行12。ゾンビは陣地8×8の内側0.9（一辺6.2）。
- 障害物（半径0.48）に当たる場合は移動量の大きい軸から順に、通れる軸だけ滑る。

### 4.4 武器

| 武器 | 間隔(秒) | 連射 | 装弾 | リロード(秒) | 拡散σ(度) | 反動 | ADS画角比 | 射程帯(m) | 標的寸法係数 | ペレット |
|---|---|---|---|---|---|---|---|---|---|---|
| ハンドガン | 0.28 | × | 12 | 1.25 | 0.42 | 0.72 | 0.68 | 5〜20 | 0.82 | 1 |
| ショットガン | 0.82 | × | 6 | 2.1 | 1.6 | 1.9 | 0.76 | 5〜15 | 1.25 | 8 |
| スナイパー | 1.05 | × | 5 | 2.25 | 0.12 | 2.2 | 0.34 | 20〜30 | 0.7 | 1 |
| アサルト | 0.105 | ○ | 30 | 1.8 | 0.30 | 1 | 0.62 | 10〜30 | 0.9 | 1 |
| サブマシンガン | 0.065 | ○ | 30 | 1.55 | 0.58 | 1.35 | 0.72 | 5〜20 | 1.05 | 1 |

- 選択欄の並び: ハンドガン、サブマシンガン、アサルトライフル、ショットガン、スナイパーライフル。
- リロード設定が無効なら弾数無制限。弾切れで撃つと自動でリロード開始。予備弾の概念はない。
- 射撃間隔中のクリックは無視（先行入力なし）。AUTOで押し続けていれば間隔終了時に次弾。

### 4.5 射撃と命中判定

1. 有効拡散 `σ' = σ × (1 - ads×0.82)`。画面焦点距離 `f = W/(2·tan(実効fov/2))`。弾1発ごとに正規乱数(Box-Muller) g を2個取り、着弾画面点 = 中央 + `tan(g×σ')×f`。ショットガンは8点。
2. 候補は「退場中でなく、出現アニメが55%以上」の標的。部位ごとの楕円（画面投影）の内側であることと、3Dレイと楕円体の交差（半径を頭0.965倍、胴体 横0.94/縦0.97 倍に縮める）の両方を満たす最も手前の部位に当たる。ドローンは画面投影の円。
3. 弾道線は0.35秒、最大30本（ショットガンは3本まで）。当たらなければ18m先まで。
4. 命中数は「命中した射撃回数」。
5. 反動は `rec = 武器の反動値` を代入し、約0.16秒で1減る速さで戻る。画面揺れは反動値（上限2）、毎秒7減。マズルフラッシュは毎秒14減。反動はビューモデルの見た目のみで照準は動かない。

### 4.6 人型の寸法

高さ1.7。頭: 中心高0.90、半径0.10。胴: 中心高0.38、幅0.32×高0.78×奥行0.18（いずれも高さに対する比）。しゃがみ: 頭を0.22下げ、胴を0.08下げ、胴の高さを34%縮める。基準点は足元。

### 4.7 画面表示

- 照準: 十字 / ドット / 〇 / □、サイズ4〜24px、太さ1〜6px、色は黄緑`#e8f06a`・白・橙・水色・赤。十字の腕=サイズ、隙間=max(2, サイズ×0.3)。
- スナイパーでADS量0.65超はスコープの黒枠を表示。
- 右下: 射撃状態（AUTO/SEMI/射撃間隔/リロード残秒）、残弾／装弾数（無制限時「弾数無制限」）、最初の標的までの距離、ADS、視点角度、操作案内。
- FPS表示: 右下の上段。0.5秒ごと。50以上は緑、30以上は黄、未満は赤。
- 命中文字: 中央付近に0.8秒で浮き上がって消える。

### 4.8 音（WebAudio合成、音声ファイルなし）

`tone(周波数, 秒, 波形, 音量, 遅延)` は指数減衰。`noise(秒, 音量, ハイパスHz)` は `(1-i/n)^2.2` で減衰する白色雑音。全体音量は設定値（ミュートで0）。

| 名前 | 内容 |
|---|---|
| shot | noise(.16,.55,250) + tone(90,.12,square,.25) |
| hit / impact | tone(1300,.07,sine,.3) / noise(.05,.25,1500) |
| start / count | tone(880,.35,sine,.35) / tone(520,.12,sine,.25) |
| foul / end | tone(140,.25,sawtooth,.25) / tone(660,.18) → 0.2秒後 tone(440,.3) |
| hurt, warn, boom, clank, wood, breach, swap, toss, moan, thunder, over | 付録Aの `SFX` を参照 |

## 5. AIM練習モード（射撃訓練）

### 5.1 条件

| 項目 | 選択肢 |
|---|---|
| 訓練モード | フリック / トラッキング / 反応速度 / 精密射撃 |
| 制限時間 | 30 / 60 / 90 秒 |
| 難易度 | 初級 / 標準 / 上級。選ぶと `move, freq` を 固定,1 / 固定,2 / 水平,3 に書き換える |
| 標的移動 | 固定 / 水平移動 / 水平移動＋動作 |
| 地面標的の色 | 任意色（胴は×0.82、頭は×1.45） |
| 標的の上限数 | 1〜5 |
| ドローン | 有効/無効、同時1〜5、移動=自由形/一定移動型/ランダム、パターン=立体周回/左右・高度往復 |

難易度の速度値（ドローン速度に使う）: 初級0.12 / 標準0.20 / 上級0.32。ドローン速度 = max(2.1, 値×4)。

### 5.2 モードごとの進行

| モード | 進行 |
|---|---|
| フリック | 開始時に上限数を一括出現。撃破した数だけ即補充 |
| 精密射撃 | 常に1体。上限数の設定は出現待ち行列の初期数に使う。撃破後0.2〜0.25秒で次を出す |
| トラッキング | 地面標的1体。HP100、照準の線が部位に交差している間だけ毎秒100減（1秒で撃破）。0.35秒後に次。地面標的への射撃は命中数のみ数え、撃破も加点もしない |
| 反応速度 | 「待機…」1.0〜2.6秒 → 「撃て！」で1体（ドローン有効時は50%でドローン）。撃破後0.6秒あけて繰り返す。待機中の射撃はフライング（射撃数に含めない） |

反応速度以外では、ドローン有効時に同時数まで常に補充する（トラッキングでは撃破後0.35秒待つ）。

### 5.3 標的の出現と移動

- 出現位置: 距離 `rand(max(射程下限, 範囲奥行/2+2), 射程上限)`、x は開始地点 ±(範囲幅/2+6)、z = 7+開始z-距離。地面標的は胴の位置が障害物で隠れる候補を捨てる（12回まで）。標的同士の重なりは許可。
- 出現・退場アニメは0.14秒。時間切れで消えることはない。
- 地面の高さ: `-0.12 + 0.1·sin(0.12x+0.04z) + 0.05·cos(0.24x-0.07z)`。
- 水平移動: X軸往復、速度は1.4/1.6/1.8 m/sから抽選、幅は `2×max(0, (16+12)/2 - |x-開始x|)`。移動範囲(+余白1.2)内に入らないよう外へ押し出す。障害物に隠れる位置では折り返す。
- トラッキングは移動「固定」でも X軸往復（幅 min(8, 距離×0.3)）。
- 水平移動＋動作: 0.2〜0.45秒おきに50%でジャンプ（高さ0.85、0.9秒、sin軌道）か、しゃがみ（1.15秒、前後20%で補間）。
- ドローン: 半径 `0.43×標的寸法係数`、高さ3.8〜5.0で出現、移動中は3.8〜9.2に制限。
  - 自由形: 位相 `p=ph+t·v·0.24`, `p2=ph2+t·v·0.16`。x=原点+sin(p)·RX·0.72、z=原点+sin(p2)·RZ·0.52、y=原点+sin(0.63p)+0.45·sin(0.7p2)
  - 左右・高度往復: x=sin(p)·RX、z=sin(0.5p)·RZ·0.45、y=sin(0.5p)·1.6
  - ランダム: 7点を2.4秒ずつ smoothstep で巡回

### 5.4 得点と集計

| 対象 | 点 |
|---|---|
| 地面標的 頭 / 胴 | 200 / 100 |
| ドローン 中心(中心距離/半径≤0.33) / 有効(≤0.66) / 外周 | 150 / 100 / 50、さらに撃破ボーナス+50 |
| トラッキング追従 | 追従時間(秒)×50 を合計に加算（四捨五入） |

記録項目: ts, key, mode, diff, time, move, freq, area, shots, hits, misses, acc, avgRt, bestRt, avgErrPct, avgErrPx, score, fouls, headshots, bodyHits, trackT, trackPct, trackingKills, group。`key` は `mode|diff|move|freq|time|area`。

- 反応時間: フリック/精密は出現から命中まで、反応速度は合図から最初の射撃まで。
- グルーピング（精密）: 着弾の最寄り地面標的に対する相対位置(半径比)を蓄積し、重心からの平均距離×100。2発以上で算出。
- 結果画面は同じ key の前回との差を「▲/▼」と「（改善）」で表示（ミス数・反応時間・誤差・フライング・散布は小さいほど改善）。
- CSV `aim-records.csv`（BOM付き）の列: ts,mode,diff,time,move,freq,area,shots,hits,headshots,bodyHits,misses,acc,avgRt,bestRt,avgErrPct,avgErrPx,score,fouls,trackPct,trackingKills,group

改善ポイントの条件: トラッキングは追従率55%未満/以上で別文。他は、射撃0 / 命中率<60% / 平均誤差>55% / 平均反応>0.8秒(精密以外) / フライング>0(反応) / 散布>40%(精密)。該当なしは「大きな弱点は見当たりません」。文面は付録Aの `showResult`。

## 6. ゾンビモード

夜の野外で中央の正方形陣地(8×8、中心は開始地点)を柵越しに守るウェーブ制サバイバル。HPが0でゲームオーバー。

### 6.1 条件

| 項目 | 選択肢（既定） |
|---|---|
| 主武器・副武器 | 5種（アサルト・ハンドガン） |
| 難易度(速度倍率/出現間隔倍率) | 入門0.6/1.5、初級0.85/1.25、**標準1/1**、上級1.2/0.8、激ムズ1.5/0.65、地獄1.9/0.5 |
| マップ | **暗闇の森** / 焼野原 / 市街地（見た目と障害物が変わる） |
| 最大ウェーブ | 3 / **5** / 7 / エンドレス(0) |
| 開始時の同時出現数 | **3** / 5 / 8 |

ボスウェーブ: 固定制は最終ウェーブ、エンドレスは5の倍数。

### 6.2 ウェーブと出現

- ノルマ `6 + 2×(W-1)`。ノルマ分を出し切り、全ノルマ数を撃破するとクリア（大群の数はノルマに加算）。
- 同時出現数 `min(12, 開始数 + W-1)`。出現間隔 `max(0.9, (3.2-0.25(W-1))×間隔倍率)` 秒。最初の出現は1.5秒後。
- 速度倍率 `min(2.6, (1+0.06(W-1))×難易度)`。歩行速度 `rand(0.9,1.4)×倍率`、確率 `min(0.4, 0.15+0.03(W-1))` の走者は×1.9。範囲0.3〜5.2 m/s。
- 出現位置: 中心から14〜19m、360度を8セクタに分けシャッフルした順で使う。障害物(半径0.8)は避ける。
- ウェーブクリア: HP全回復、手榴弾補充、強化3択 → 柵の選択 → 直ちに次ウェーブ。開始時に大見出し2.5秒。選択中はポインターロックを解除し操作停止、生存時間も止まる。

### 6.3 敵の行動

- 状態: approach → attack、hop(ボス)、stun(吹き飛び)、dying(0.5秒で倒れ、フェードして消滅)。
- 陣地中心へ向かう。旋回速度2.4〜4.0 rad/s。障害物は進行角を 0, ±0.6, ±1.2 rad とずらして回避。個体同士は0.8以内で反発。
- 柵(陣地境界の外側 半径+0.15)で止まり攻撃。攻撃モーション 0.7×(0.85〜1.15)秒の終了時に1回、以後2.0秒周期。通常の与ダメージ20。
- 柵が残る辺は柵の耐久を削る。壊れた辺からは侵入し、プレイヤーを追って直接攻撃（到達距離 約1.3）。
- プレイヤーへのダメージは0.25秒以上の間隔、1フレーム2件まで。
- 被弾で0.18秒ひるみ（移動15%。ボスはひるまない）。

### 6.4 ダメージと特殊ゾンビ

敵HPは100。

| 部位 | ダメージ |
|---|---|
| 頭 | 100（1発） |
| 胴 | 50（2発）。スナイパーは100 |
| 四肢 | 武器値×0.6（handgun40, smg22, assault30, shotgun16, sniper150） |

1回の射撃で同じ敵には最も重い部位（頭>胴>四肢）で1回だけ適用（ショットガンも同じ）。

| 種類 | 出現開始W / 割合(Wごと増分, 上限) | 特徴 |
|---|---|---|
| 這う敵 crawler | 2 / 14%(+4%, 25%) | 速度×1.2、低い姿勢 |
| 装甲 armored | 2 / 12%(+5%, 30%) | 速度×0.8。兜が頭への1発を防ぐ。頭以外は2/3。スナイパーは兜と装甲を無視 |
| 爆発型 bomber | 3 / 10%(+4%, 20%) | 速度×0.9。撃破または攻撃時に半径3で爆発（敵100、プレイヤー25、取り付いた柵60）。連鎖する |

### 6.5 大群イベント

ウェーブ2以降のボスでないウェーブで、ノルマの半分が出た時点に35%の確率で1回。3秒の警告（画面中央 WARNING、黄色い大矢印、警告音）の後、1方向(±0.4rad)から `min(16, 8+W)` 体がまとまって出現。速度は1.3×速度倍率で全員同じ。

### 6.6 ボス

- HP `1200×(1+0.6×出現済みボス数)`、大きさ1.9倍、衝突半径0.85。名称は形態順にブルート / ミュータント / バーサーカー。
- HPが2/3以下・1/3以下で形態移行: 吹き飛び（距離4.6 / 5.6、0.6秒、高さ1.8、離れる向きから55〜105度ずらす）＋停止1.0秒。

| 形態 | 速度 | 攻撃周期 | 攻撃力 | 横跳び(間隔/距離) | 蛇行(rad) | ドリル(間隔/速度/威力/本数) |
|---|---|---|---|---|---|---|
| 1 | 0.6 | 2.4 | 25 | なし | なし | 6 / 12 / 15 / 1 |
| 2 | 0.95 | 2.0 | 30 | 3.6秒 / 2.8 | 0.95 | 4.5 / 14 / 20 / 1 |
| 3 | 1.4 | 1.5 | 35 | 2.2秒 / 3.8（時々2連続） | 1.15 | 3.8 / 16 / 25 / 3(間隔1.6) |

- 第3形態: 受けるダメージ45%減（HPバーが鋼色、「装甲硬化」表示）。5秒ごとに0.6秒溜め、0.8秒間2.6倍速で突進。
- 角ドリル: 予告0.9秒（地面に赤い線。残り0.35秒で狙い固定）。高さ2.2から高さ1.2を狙う。半径0.45、柵や敵をすり抜ける。当たる高さは足元+0.25〜頭-0.1（しゃがみ・ジャンプで避けられる）。射程40。プレイヤーとの距離2.5未満では撃たない。角は1.8秒で生え直す。
- ボス戦中は取り巻きを同時3体（ボス含む）まで、5秒以上の間隔で出す。
- 固定制はボス撃破の1.6秒後に GAME CLEAR。エンドレスは取り巻きが倒れてウェーブクリアとなり続行。

### 6.7 柵

4辺（西・東・北・南）各耐久120。強化の後に「修理」（全辺全回復）か「補強」（最大+60、各辺+60回復、壊れた辺も復活）を選ぶ。補強段階(最大4)に応じて鉄の装飾が増える。HUD: 左上に4辺を色分けした図（>60%緑、>30%黄、残りは赤、倒壊は暗赤。視点に合わせて回転）と、上部に平均値バー。辺が壊れると「柵が壊れた！」警告2.5秒。

### 6.8 手榴弾

開始2個、ウェーブクリアで+1、上限3。信管1.5秒、初速9（上向き+3）、重力14、地面で跳ねる。爆発半径4、ダメージ150（兜も壊れる）。プレイヤーにはダメージなし。投擲後0.45秒は射撃不可。

### 6.9 強化（ウェーブクリアごとに3択）

| 名前 | 上限 | 効果 |
|---|---|---|
| 火力強化 | 3 | ダメージ+50% |
| ボスキラー | 3 | ボスへ+30% |
| 急所狙い | 4 | クリティカル率+15%（ダメージ2倍） |
| 体力増強 | 4 | 最大HP+25（取得時に全回復） |
| 防弾ベスト | 4 | 被ダメージ-12% |
| 爆発弾 | 2 | 撃破時に半径2.5へ50 / 100 |
| 吸血 | 3 | 撃破ごとにHP+3×Lv |
| 氷結弾 | 2 | 命中した敵を2秒間30% / 50%減速（ボスは半分） |
| 早業 ※ | 2 | リロード-25%×Lv |
| 大容量マガジン ※ | 2 | 装弾+50%×Lv |
| 不死鳥 | 1 | HP0で一度だけ半分で復活。3秒無敵、半径10の敵を6吹き飛ばし1.5秒停止 |

※はリロード有効時のみ候補。

レア（金色、各1回）: 候補の各枠が12%で置き換わる。

| 名前 | 効果 |
|---|---|
| 暴走火力 | ダメージ+100%、クリティカル率+25% |
| 不落の要塞 | 最大HP+75、被ダメージ-25% |
| 絶対零度爆破 | 70%減速、撃破時に150の爆発 |
| 血の饗宴 | 撃破ごとにHP+10、最大HP+25 |
| 無限の武器庫 ※ | 装弾2倍、リロード半分 |
| 爆撃手 | 手榴弾の威力と範囲1.5倍、所持上限と補充+2 |
| 貫通弾 | 弾が敵を貫通 |
| 鋼鉄の柵 | 柵の最大+200して全修理。柵を叩いた敵に25 |

- 被ダメージ軽減の上限は75%。
- 引き直しは1ゲームで1回（直前の候補は、残りが3つ以上ある限り出さない）。
- 取得済みは左下にアイコン(Lv付き)で表示し、カーソルで説明を出す。

### 6.10 天候と時間

| 段階 | 時刻 | 名称 | 演出 |
|---|---|---|---|
| 1 | 21:00 | 静かな夜 | 星と月 |
| 2 | 23:00 | 霧が出てきた | 霧、うめき声 |
| 3 | 0:00 | 冷たい雨 | 雨170本 |
| 4 | 2:00 | 雷雨と濃霧 | 雨320本、稲光と雷鳴(6〜14秒) |
| 5 | 3:33 | 赤い月 | 赤い月、赤い灰70 |

段階はウェーブ番号（最大5）。最大3では 1,3,5、最大7では 1,2,2,3,4,4,5。

### 6.11 HUDと結果

- 上部中央: 時刻と天候、HPバー(40%以下で数値が赤)、柵バー、WAVE・撃破・残り(ボス時「BOSS」)・残存・生存秒、取得強化。
- ボスウェーブは下部にボス名と3分割のHPバー。
- 画面外の敵は中心の周りの矢印（攻撃中は赤、距離で濃さ。最大20個）。被弾方向は大きな赤矢印1.3秒。焼野原は水色/紫。
- 被弾で画面端が赤く点滅。右下に主・副武器と手榴弾数。
- 結果: 到達ウェーブ、撃破数、生存時間、被ダメージ(回数/合計)、射撃数、命中率、獲得した強化、生存時間の自己ベスト。
- 記録: ts, weapon, difficulty, survival, wave, kills, damageCount, damageTaken, shots, hits, acc。

## 7. 3D描画（renderer3d.js）

数値と形状の正は付録B。要点のみ。

- WebGL 1、頂点形式は11要素（位置3・法線3・色3・粗さ/材質2）。地形と背景は起動時に一度だけ生成し、動く物は毎フレーム追記する。
- 主シェーダはテクスチャ付きの簡易PBR（失敗時は簡易シェーダ）。空・炎/煙・遠景ビルは別シェーダ。
- 描画解像度: devicePixelRatio の上限を 軽量1 / 標準1.5 / 高品質2。軽量と距離22m超のゾンビは細部を省く。
- マップ: 森（地面・山並み・針葉樹74・広葉樹30・岩・草・小石、AIM練習もこれ）、焼野原（焦土・炭化した幹・岩・火線と残り火）、市街地（道路格子・建物・車・街灯・瓦礫。60m角チャンクでカリングし、125mより先は円筒に貼った夜景の絵）。
- 森の樹木・岩・草の配置は `Math.random` のため**読み込みのたびに変わる**。焼野原・市街地・炎の位置は固定シードで毎回同じ。
- 昼空（AIM練習）は3種の雲量から読込ごとに抽選（URLの `?sky=0|1|2` で固定可）。
- 視点モデル（銃）は固定画角の別パスで画面右下に描く。ADSで中央へ寄り、0.14（スナイパーはさらに0.55）下がる。5武器それぞれ固有の形状。
- 効果: 命中爆発(0.9秒)、ゾンビの血しぶきと染み(4.5秒)、爆発弾・吸血・氷結・手榴弾・不死鳥。

## 8. ミニゲーム「反射ゲーム」（reflectGame.js）

上から見た2Dの跳弾パズル。盤面 640×400、全20ステージ。

### 8.1 ルール
- 弾は1ステージ3発。全ての的に当てればクリア。1発=★3、2発=★2、3発=★1。当てた的は次の弾にも持ち越す。
- 黄色の人（撃ってはいけない人）に当たると即失敗。
- 前のステージをクリアすると次が開く。
- 弾は1ステップ5px、秒速800px。的と人の判定半径16＋弾半径3（移動した線分との距離）。飛距離4000または盤面外で消滅。
- 壁: s=鋼板(法線で反射) / c=コンクリート(止まる) / r=返し板(速度を完全反転) / x=左右反転 / y=上下反転。1ステップ内の反射は最大4回。
- ワープ: 半径16の2つの輪。向きを保って相手側へ。出た直後は21px離れるまで再突入しない。
- 弾種: pierce=コンクリートを1枚貫通 / split=最初の反射で±0.26radの2発を追加（鋼板で分裂するときは、入射側に出る分だけ） / blast=コンクリートに当たると半径60の爆風（壁を越える）。
- 動く壁: 位置 = 基準 + sin(t/周期×2π)×振幅（軸方向）。弾が無い間も時刻は進む。

### 8.2 画面と操作
- 照準はマウス位置の方向（盤面の外でも可）。`arc` があるステージは角度を範囲内に丸める。左ボタンを離して発射（ボタンや結果表示の上は除く）。タッチはなぞって離す。
- 予測線: 白の点線。跳ね返る前は最大450px、跳ね返った後は `guide×0.35` px まで。
- 「答えを見る」: 手本を1発再生（弾数・星に数えない）。終了後は最初の状態に戻り、緑の答え線を残す。動く壁のステージは撃つ時刻に自分の周りへ緑の輪。
- 外れた弾の軌跡は黄色で残る。Escで1つ前の画面。
- 色: 鋼板 #5ee0ff(幅9)、コンクリート #8b8f80(幅7)、返し板 #ff4fd8、左右反転 #ff9a2e、上下反転 #7ddc4a、ワープ #8b5cf6、背景 #23281b。

### 8.3 全ステージ定義

座標は `[x,y]`、壁は `[種類,x1,y1,x2,y2(,動き)]`。答えは `[角度(度)(,撃つ時刻(秒),許容幅(秒))]`。右が0度、下向きが正。

**ステージ1**（かんたん）「上の鋼板で1回跳ね返そう」

- player: [100,340] / targets: [[540,340]] / guide: 260 / answer: [303.7]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",320,140,320,390]]`

**ステージ2**（かんたん）「右の壁を使って下の部屋へ」

- player: [100,100] / targets: [[100,320]] / guide: 220 / answer: [11.75]
- walls: `[["c",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",10,220,430,220]]`

**ステージ3**（かんたん）「1発で2つの的を撃ち抜こう」

- player: [80,200] / targets: [[200,105],[440,105]] / guide: 200 / answer: [321.65]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",320,90,320,390]]`

**ステージ4**（ふつう）「斜めの鋼板で向きを変える」

- player: [100,340] / targets: [[540,70]] / guide: 140 / answer: [270]
- walls: `[["c",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["s",60,110,140,30],["c",220,130,220,390],["c",220,130,500,130]]`

**ステージ5**（ふつう）「黄色の人は撃ってはいけない」

- player: [320,360] / targets: [[320,60]] / guide: 100 / answer: [205.85] / civilians: [[320,210]]
- walls: `[["c",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["s",10,10,10,390]]`

**ステージ6**（むずかしい）「上と下で2回跳ね返す」

- player: [80,340] / targets: [[560,220]] / guide: 90 / answer: [298.5]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",220,100,220,390],["c",430,10,430,300]]`

**ステージ7**（むずかしい）「動く鋼板。タイミングを合わせよう」

- player: [80,340] / targets: [[560,340]] / guide: 80 / answer: [307.2,1.51,0.21]
- walls: `[["c",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",320,110,320,390],["s",270,24,370,24,{"axis":"x","amp":150,"period":4}]]`

**ステージ8**（激ムズ）「3つの的。跳ね返る順番を考える」

- player: [60,200] / targets: [[155,105],[345,295],[535,105]] / guide: 70 / answer: [80.35]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",250,10,250,120],["c",440,280,440,390]]`

**ステージ9**（むずかしい）「動く扉が開く瞬間を狙う」

- player: [80,340] / targets: [[560,340]] / guide: 60 / answer: [306,2.98,0.4] / civilians: [[560,100]]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",320,130,320,390],["c",440,110,440,210,{"axis":"y","amp":100,"period":3}]]`

**ステージ10**（激ムズ）「最終問題。何度も跳ね返して奥の的へ」

- player: [50,200] / targets: [[590,200]] / guide: 50 / answer: [295.35] / civilians: [[590,80]]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",140,70,140,390],["c",230,10,230,140],["c",230,260,230,390],["c",320,10,320,320],["c",410,10,410,140],["c",410,260,410,390],["c",500,80,500,390]]`

**ステージ11**（激ムズ）「桃色は返し板。来た道をそのまま戻る」

- player: [320,200] / targets: [[138,54]] / guide: 230 / answer: [36.2] / civilians: [[411,196],[387,136]] / arc: [-55,55]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["r",600,20,600,380],["c",200,10,200,110],["c",200,290,200,390]]`

**ステージ12**（ふつう）「橙は左右反転板。横向きの勢いだけが逆になる」

- player: [80,340] / targets: [[421,174]] / guide: 200 / answer: [33.25] / civilians: [[268,249]]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["x",170,200,470,200],["c",320,10,320,120],["c",520,200,520,390]]`

**ステージ13**（ふつう）「緑は上下反転板。縦向きの勢いだけが逆になる」

- player: [80,340] / targets: [[347,217]] / guide: 180 / answer: [292.2] / civilians: [[227,272]]
- walls: `[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["y",320,90,320,310],["c",200,200,200,390],["c",450,10,450,150],["c",450,250,530,250]]`

**ステージ14**（地獄）「貫通弾はコンクリートを1枚だけ通り抜ける」

- player: [60,200] / targets: [[250,311],[393,285]] / guide: 150 / answer: [79.3] / civilians: [[243,247]] / bullet: "pierce"
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",170,10,170,290],["c",320,110,320,390],["c",470,10,470,290]]`

**ステージ15**（激ムズ）「分裂弾は最初の反射で3つに分かれる」

- player: [60,340] / targets: [[300,203],[234,37],[263,311]] / guide: 130 / answer: [293.65] / civilians: [[156,173],[172,324]] / bullet: "split"
- walls: `[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["c",200,120,200,390],["c",340,10,340,230],["s",440,300,540,200],["c",480,120,630,120]]`

**ステージ16**（むずかしい）「爆発弾の爆風は壁の向こうに届く」

- player: [60,340] / targets: [[362,138]] / guide: 120 / answer: [232.65] / civilians: [[199,304],[122,273]] / bullet: "blast"
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["c",10,390,630,390],["s",10,10,10,390],["c",160,90,160,390],["c",330,10,330,300],["c",460,110,460,390]]`

**ステージ17**（むずかしい）「紫の輪に入ると、もう一方の輪から出る」

- player: [60,340] / targets: [[600,130],[565,275]] / guide: 120 / answer: [285.15] / civilians: [[357,225]] / portals: [[170,70],[520,320]]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["c",320,10,320,390],["c",120,200,230,200]]`

**ステージ18**（激ムズ）「返し板と動く扉。帰り道のタイミング」

- player: [320,200] / targets: [[152,292],[40,306]] / guide: 110 / answer: [-23.7,0.62,0.82] / civilians: [[420,217],[400,131]] / arc: [-60,60]
- walls: `[["s",10,10,630,10],["c",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["r",600,20,600,380],["c",220,10,220,120],["c",220,280,220,390],["c",450,150,450,250,{"axis":"y","amp":110,"period":4}]]`

**ステージ19**（激ムズ）「2種類の反転板とワープの合わせ技」

- player: [60,340] / targets: [[324,92],[151,148]] / guide: 100 / answer: [308.3] / civilians: [[205,204],[110,234]] / portals: [[580,60],[80,70]]
- walls: `[["s",10,10,630,10],["s",630,10,630,390],["c",10,390,630,390],["c",10,10,10,390],["x",180,180,330,180],["y",400,120,400,330],["c",150,10,150,110],["c",250,260,250,390],["c",490,200,630,200]]`

**ステージ20**（地獄）「最終問題。分裂・返し・反転をすべて使う」

- player: [320,350] / targets: [[390,208],[278,166],[124,124]] / guide: 90 / answer: [353.65] / civilians: [[442,268],[222,322]] / bullet: "split"
- walls: `[["s",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["y",30,60,30,340],["c",150,130,150,270],["c",490,100,490,260],["x",260,130,390,130],["c",250,260,390,260]]`

## 9. ミニゲーム「氷の床」（iceGame.js）

氷の上の箱を滑らせて全ゴールを同時に埋めるパズル。横10×縦7マス（1マス56px）、全20ステージ。

### 9.1 ルール
- 箱の上下左右に出る丸い矢印ボタン（動ける向きのみ、半径12、中心から0.72マス）を押すと、その向きへ滑る。
- 壁・岩 `#`・別の箱の手前で止まる。雪 `*` は乗ったマスで止まる。穴 `O` は落ちて失敗。ペンギン `P` はぶつかると失敗。矢印 `^ > v <` は向きが変わる（同じ位置・向きを2度通ると停止）。`G`=ゴール、`B`=箱の初期位置、`.`=氷。
- 星: 手数 ≤ 最短(par)+1 → ★3、≤ par+3 → ★2、それ以外★1。手数の上限は par+6（到達で失敗）。
- 「1手戻す」(Z)は手数も戻る。失敗後も戻せる。「やり直し」(R)。Escで1つ前の画面。
- 滑る速さは毎秒14マス。手本は最短手順を0.45秒間隔で再生（星なし）。
- 難易度3以下は、ボタンに乗せると滑る先を点線表示（失敗する場合は赤）。
- 前のステージをクリアすると次が開く。

### 9.2 全ステージ定義

`answer` は `[箱のx, 箱のy, 向き]` の列（向き 0=上 1=右 2=下 3=左）。

**ステージ1**（かんたん・par 1）「矢印を押すと、その向きに箱が滑ります」

```
..........
...#....#.
##..B....G
..........
#.....#...
.....#....
......#...
```
- answer: `[[4,2,1]]`

**ステージ2**（かんたん・par 2）「箱は壁にぶつかるまで止まりません」

```
..........
..##..#...
...#.B.##.
..........
...#......
.......#..
.#..G.....
```
- answer: `[[5,2,3],[4,2,2]]`

**ステージ3**（かんたん・par 3）「止まる場所を先に考えよう」

```
..G#..B...
#........#
...#.....#
...##.....
.........#
..........
.#........
```
- answer: `[[6,0,2],[6,6,3],[2,6,0]]`

**ステージ4**（かんたん・par 4）「遠回りが近道になることも」

```
........G.
#.#..#.B..
.........#
....#.....
....#.....
.......#.#
.#.......#
```
- answer: `[[7,1,3],[6,1,2],[6,6,1],[8,6,0]]`

**ステージ5**（ふつう・par 5）「1箱の総仕上げ」

```
..#.......
.....#..##
#.....B...
...#.#..#.
........G#
..........
......#...
```
- answer: `[[6,2,3],[1,2,2],[1,6,1],[5,6,0],[5,4,1]]`

**ステージ6**（ふつう・par 4）「箱が2つ。全部のゴールを同時に埋めよう」

```
...BG...##
..#.......
G.........
...#...B.#
...#......
.......#..
.........#
```
- answer: `[[3,0,2],[3,2,3],[7,3,3],[4,3,0]]`

**ステージ7**（ふつう・par 5）「箱どうしはぶつかると止まります」

```
....#.#...
....#.#...
..........
......#...
...#G....#
......B#..
..B....G..
```
- answer: `[[2,6,1],[6,5,2],[9,6,3],[6,6,0],[6,4,3]]`

**ステージ8**（ふつう・par 6）「もう一方の箱を足場にする」

```
..#.......
.......B..
..........
G.B.G...#.
...#..#...
...#..#..#
#.....#...
```
- answer: `[[7,1,0],[7,0,3],[2,3,1],[3,0,2],[7,3,3],[3,3,3]]`

**ステージ9**（むずかしい・par 7）「一度ゴールから動かす手もある」

```
...#......
.....G#...
.....#....
..#.......
..#.B.GB.#
...#.#...#
..........
```
- answer: `[[4,4,1],[7,4,0],[7,0,1],[9,0,2],[9,3,3],[3,3,0],[3,1,1]]`

**ステージ10**（むずかしい・par 7）「2箱の総仕上げ」

```
........##
....##....
..........
G.....#...
.#.#BB....
.#........
...G#.....
```
- answer: `[[4,4,0],[5,4,3],[4,4,0],[4,2,3],[0,2,2],[4,3,3],[0,6,1]]`

**ステージ11**（むずかしい・par 6）「白い雪のマスでは、箱が止まります」

```
......#..#
......#...
..#..*....
#*.......B
#*........
.........G
.....#....
```
- answer: `[[9,3,2],[9,6,3],[6,6,0],[6,2,3],[5,2,2],[5,5,1]]`

**ステージ12**（むずかしい・par 7）「雪と相方の箱を使い分けよう」

```
...*...#.G
..B.#.....
........#.
..*.....G.
...#......
B......#.#
#.......*.
```
- answer: `[[2,1,2],[2,3,1],[9,3,0],[0,5,1],[6,5,2],[6,6,1],[8,6,0]]`

**ステージ13**（むずかしい・par 8）「穴に落とすと失敗です」

```
.#O.OG....
......#..B
....#.....
..O.#...O.
#....B....
......G#..
..#.......
```
- answer: `[[9,1,2],[5,4,2],[9,6,3],[6,6,0],[6,2,3],[5,2,2],[5,5,1],[5,6,0]]`

**ステージ14**（激ムズ・par 8）「ペンギンに箱を当ててはいけない」

```
......#...
.B....G...
....P.....
.........#
....##...#
....B..##.
.P.......G
```
- answer: `[[1,1,1],[9,1,0],[9,0,3],[7,0,2],[7,4,3],[6,4,0],[4,5,2],[4,6,1]]`

**ステージ15**（激ムズ・par 9）「穴と雪。止まる場所に注意」

```
......B...
.#.....B#.
O.....#..#
.*#.......
...O.#....
......O*..
....#.G..G
```
- answer: `[[6,0,2],[7,1,2],[6,1,1],[7,5,2],[7,1,2],[7,6,3],[7,5,2],[5,6,1],[7,6,1]]`

**ステージ16**（激ムズ・par 9）「黄色の矢印で、滑る向きが変わります」

```
..#B.....>
..........
##.......v
>......#.#
...G......
......#...
G.B.#.....
```
- answer: `[[2,6,1],[3,0,2],[3,6,3],[0,6,0],[6,3,0],[6,0,3],[3,0,2],[3,5,2],[3,6,3]]`

**ステージ17**（激ムズ・par 10）「矢印の先に穴がないか確認しよう」

```
.....#....
#........G
..B...^...
<#.....#..
v...#OO..G
.#....B...
......#...
```
- answer: `[[2,2,1],[6,0,1],[6,5,1],[9,5,0],[9,1,3],[9,0,2],[1,1,1],[9,6,3],[7,6,0],[7,4,1]]`

**ステージ18**（地獄・par 10）「箱が3つ。順番が大切」

```
.......#..
..........
...#...##.
...G#.....
#.B..*....
.#G.*#....
.....GB..B
```
- answer: `[[2,4,0],[2,0,3],[0,0,2],[0,3,1],[3,3,2],[6,6,3],[3,6,0],[9,6,3],[4,6,0],[4,5,3]]`

**ステージ19**（地獄・par 11）「矢印・雪・ペンギンの合わせ技」

```
.....#...#
....G.B...
....G>#...
P.##...#..
.#...*B...
...P..*...
^.....^...
```
- answer: `[[6,1,3],[6,4,3],[5,4,0],[5,2,0],[0,1,1],[5,1,1],[9,1,2],[9,6,3],[6,5,0],[6,3,3],[4,3,0]]`

**ステージ20**（地獄・par 23）「最終問題。仕掛けを使いこなそう」

```
......O##.
.......#G.
...B...B.G
....#.#.v.
.......#.O
....v....G
.#...P..B.
```
- answer: `[[3,2,3],[7,2,3],[1,2,2],[1,5,3],[0,2,2],[0,4,1],[6,4,2],[0,5,0],[8,6,3],[6,6,0],[6,4,3],[0,4,0],[0,1,1],[0,0,2],[6,1,3],[0,6,0],[0,1,1],[6,1,2],[6,2,1],[0,2,1],[8,2,0],[7,6,0],[7,5,1]]`

## 10. 操作方法ガイド

設定 →「📖 操作方法」。1ページ目=キーボード・マウス・右下表示の説明、2ページ目=射撃訓練・標的・ゾンビモード・強化一覧（強化の定義から自動生成）。文面は付録A。

## 11. 現行の挙動（同じにする点）

- 移動範囲の設定欄はなく、常に「標準」。
- 精密射撃は「標的の上限数」に関係なく同時1体。
- ゾンビモードの副武器の残弾は持ち替えても保持し、リロードは持ち替えで中断する。強化を選ぶと全武器が満タンになる。
- 弾倉・反動などの強化はゾンビモードだけに適用し、AIM練習の保存設定は書き換えない。

## 12. 画像素材

テキストからは作れないため、次のファイルを同じパスに置く。全テクスチャを data URI で持つ1ファイル。

| パス | バイト数 | SHA-256 |
|---|---|---|
| `assets/tex/tex_data.js` | 1053224 | `123fb33d2d93dd41515298a751d7b57982d5b0b03208bcceb251259a6889845f` |

- `tex_data.js` は `window.TEXDATA={'ファイル名':'data:...;base64,...'}` の形。キーは ground_diff.jpg / ground_nor.jpg / ground_ra.png / bark_diff.jpg / bark_nor.jpg / detail.png / facade.png / sky.png / fx.png。
- `ground_ra.png` は R=地面の粗さ G=地面AO B=樹皮の粗さ。`detail.png` は R=葉 G=焼けた幹 B=岩。`fx.png` は炎・煙・光・月。`facade.png` は建物の壁と窓。`sky.png` は R=快晴 G=雲少し B=曇り。
- 地面と樹皮は Poly Haven の CC0 素材 Forest Ground 01 / Bark Brown 02 の縮小版。元画像と生成スクリプトはコミット `64ba302` の履歴にある。

## 13. 受け入れ確認

1. `index.html` を開きエラーが出ず、メニューが表示される。
2. AIM練習の4モードが §5 のとおり進み、結果と記録が残る。
3. 5武器の連射・単発・装弾・ADS（スナイパーはスコープ）が §4.4 と一致する。
4. ゾンビモードの3マップ、ウェーブ進行、強化と柵の選択、大群、ボス3形態、GAME CLEAR / GAME OVER が §6 のとおり。
5. 反射ゲーム・氷の床の全ステージが「答えを見る」でクリアできる。
6. 再読込後も設定・記録・星が残る。

---

# 付録: 現行ソース全文

## 付録A: `index.html`

~~~~html
<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>現代戦 AIMトレーナー</title>
<style>
:root{--bg:#12140e;--panel:#1c1f16;--panel2:#262a1c;--line:#3c4229;--ink:#dcdfd0;--dim:#9a9f88;--acc:#a9b872;--warn:#d9a35b}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font-family:"Hiragino Sans","Yu Gothic UI","Noto Sans JP",system-ui,sans-serif;overflow:hidden}
#world3d{position:fixed;inset:0;width:100%;height:100%;display:block;z-index:0;background:linear-gradient(#78b9e8 0%,#c5e2ee 62%,#e5e7d8 100%)}#cv{position:fixed;inset:0;width:100%;height:100%;display:block;cursor:none;z-index:1;background:transparent;outline:none}#crosshair{--arm:8px;--gap:3px;--thickness:2px;--size:10px;position:fixed;left:50%;top:50%;width:calc(var(--arm)*2 + var(--gap)*2);height:calc(var(--arm)*2 + var(--gap)*2);transform:translate(-50%,-50%);z-index:6;pointer-events:none;color:#e8f06a}#crosshair i{position:absolute;display:block;background:currentColor;box-shadow:0 0 2px #000}#crosshair .left{right:calc(50% + var(--gap));top:50%;transform:translateY(-50%);width:var(--arm);height:var(--thickness)}#crosshair .right{left:calc(50% + var(--gap));top:50%;transform:translateY(-50%);width:var(--arm);height:var(--thickness)}#crosshair .top{bottom:calc(50% + var(--gap));left:50%;transform:translateX(-50%);width:var(--thickness);height:var(--arm)}#crosshair .bottom{top:calc(50% + var(--gap));left:50%;transform:translateX(-50%);width:var(--thickness);height:var(--arm)}#crosshair .dot,#crosshair .ring,#crosshair .square{display:none;left:50%;top:50%;transform:translate(-50%,-50%)}#crosshair .dot{width:var(--size);height:var(--size);border-radius:50%}#crosshair .ring,#crosshair .square{width:calc(var(--size)*2);height:calc(var(--size)*2);background:transparent;border:var(--thickness) solid currentColor}#crosshair .ring{border-radius:50%}#crosshair[data-shape="dot"] .left,#crosshair[data-shape="dot"] .right,#crosshair[data-shape="dot"] .top,#crosshair[data-shape="dot"] .bottom,#crosshair[data-shape="circle"] .left,#crosshair[data-shape="circle"] .right,#crosshair[data-shape="circle"] .top,#crosshair[data-shape="circle"] .bottom,#crosshair[data-shape="square"] .left,#crosshair[data-shape="square"] .right,#crosshair[data-shape="square"] .top,#crosshair[data-shape="square"] .bottom{display:none}#crosshair[data-shape="dot"] .dot,#crosshair[data-shape="circle"] .ring,#crosshair[data-shape="square"] .square{display:block}
#scope{display:none;position:fixed;inset:0;z-index:4;pointer-events:none;background:radial-gradient(circle at center,transparent 0 38.5%,rgba(0,0,0,.82) 39% 100%)}#scope.active{display:block}#scope:after{content:"";position:absolute;left:50%;top:50%;width:min(78vw,78vh);aspect-ratio:1;transform:translate(-50%,-50%);border:2px solid rgba(205,215,205,.8);border-radius:50%}#feedback{position:fixed;z-index:5;left:50%;top:43%;transform:translate(-50%,-50%);pointer-events:none;color:#f2f4e0;font-weight:700;text-shadow:0 2px 5px #000;opacity:0}#feedback.active{animation:feedback-pop .8s ease-out}@keyframes feedback-pop{0%{opacity:0;transform:translate(-50%,-35%)}20%{opacity:1}100%{opacity:0;transform:translate(-50%,-100%)}}
.hidden{display:none!important}
.screen{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(10,12,7,.82);z-index:20;overflow:auto;padding:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:20px 24px;width:min(760px,100%);max-height:100%;overflow:auto;box-shadow:0 8px 30px rgba(0,0,0,.5)}
h1{font-size:20px;margin:0 0 4px;letter-spacing:.08em}
h2{font-size:15px;margin:16px 0 8px;color:var(--acc);letter-spacing:.06em;font-weight:600}
.sub{color:var(--dim);font-size:12px;margin-bottom:12px}
.modes{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.modes button{padding:10px 6px}
button{font:inherit;color:var(--ink);background:var(--panel2);border:1px solid var(--line);border-radius:4px;padding:8px 14px;cursor:pointer}
button:hover{border-color:var(--acc)}
button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
button.sel{background:#3b4524;border-color:var(--acc);color:#fff}
button.primary{background:#55652f;border-color:var(--acc);font-weight:700;padding:11px 26px}
button.danger{border-color:#7a4a3a;color:#e0b0a0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
label.f{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--dim)}
select,input[type=number],input[type=color]{font:inherit;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:4px;padding:7px}
input[type=color]{width:100%;height:36px;padding:3px;cursor:pointer}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:14px}
.note{font-size:12px;color:var(--dim);line-height:1.6;margin:8px 0}
.selnote{font-size:11px;color:var(--dim);line-height:1.5}
.slider{display:grid;grid-template-columns:130px 1fr 52px;gap:8px;align-items:center;font-size:13px;margin:6px 0}
.chk{display:flex;gap:8px;align-items:center;font-size:13px;margin:6px 0}
#hud{position:fixed;inset:0;pointer-events:none;z-index:10;font-variant-numeric:tabular-nums}
#hud .box{position:absolute;background:rgba(10,12,7,.62);border:1px solid var(--line);padding:6px 10px;font-size:13px;line-height:1.55;border-radius:3px}
#hL{left:10px;top:10px}#hR{right:10px;top:10px;text-align:right}#hB{left:10px;bottom:10px;font-size:11px;color:var(--dim)}
#hR .big{font-size:22px;font-weight:700}
#ready{right:10px;bottom:10px;font-size:12px}
#cue{position:fixed;left:50%;top:30%;transform:translateX(-50%);font-size:34px;letter-spacing:.2em;color:#e8ecd0;text-shadow:0 2px 8px #000;z-index:11;pointer-events:none}
#cue.sm{font-size:20px}
table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left}
th{color:var(--dim);font-weight:500}
th:nth-child(n+2){text-align:right}
td.n{text-align:right;font-variant-numeric:tabular-nums}
.pos{color:#9ccf7a}.neg{color:#d9a35b}
/* ---- ゾンビモード（2026-12-16 追加）---- */
.gmodes{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:6px 0 4px}
.gmodes button{padding:12px 6px;font-weight:700}
#world3d.night.burnt{background:linear-gradient(#0b0507 0%,#2b0e09 50%,#7a3512 100%)}
#world3d.night{background:linear-gradient(#02040b 0%,#07101f 45%,#17233d 100%)} /* ゾンビモード専用の夜空（地平線は完全な黒にしない） */
#zHud{left:50%;top:10px;transform:translateX(-50%);min-width:300px;text-align:center}
#zHud .zrow{display:flex;gap:14px;justify-content:center;font-size:13px;margin-top:3px}
#zHpBar{height:12px;background:#34372c;border:1px solid #7c8068;border-radius:6px;overflow:hidden;margin:3px 0}
#zHpFill{height:100%;width:100%;background:linear-gradient(90deg,#c0392b,#e67e22);transition:width .12s}
#zHpNum{font-size:15px;font-weight:700}
#zHud.low #zHpNum{color:#ff6b5a}
#zarrows{position:fixed;inset:0;pointer-events:none;z-index:8;overflow:hidden}
#zarrows i{position:absolute;left:0;top:0;width:34px;height:42px;margin:-21px 0 0 -17px;background:#ff9a2e;clip-path:polygon(50% 0,100% 100%,50% 76%,0 100%);filter:drop-shadow(0 0 4px rgba(0,0,0,.9));display:none}
#zarrows i.atk{background:#ff2a1a}
#zarrows i.horde,#zarrows.b i.horde{background:#ffd000;width:52px;height:64px;margin:-32px 0 0 -26px}
#zarrows i.dmg{background:#ff1208;width:56px;height:70px;margin:-35px 0 0 -28px}
#zboss{position:fixed;left:50%;bottom:64px;transform:translateX(-50%);width:min(620px,70vw);z-index:9;pointer-events:none;display:none;text-align:center;text-shadow:0 2px 6px #000}
#zboss.on{display:block}
#zboss .zbN{font-size:18px;font-weight:800;letter-spacing:.12em;color:#ffd7a0;margin-bottom:5px}
#zboss .zbBar{position:relative;height:18px;background:rgba(0,0,0,.65);border:2px solid #d8c8a8;border-radius:4px;overflow:hidden}
#zboss .zbBar i{position:absolute;left:0;top:0;bottom:0;width:100%;background:linear-gradient(#ff5a3a,#a8140c);transition:width .12s}
#zboss .zbBar b{position:absolute;top:0;bottom:0;width:2px;background:rgba(255,255,255,.75)}
#zwave{position:fixed;left:0;right:0;top:30%;text-align:center;pointer-events:none;z-index:10;display:none;text-shadow:0 0 18px #000,0 4px 8px #000}
#zwave.on{display:block}
#zwave .zwT{font-size:min(10vw,140px);white-space:nowrap;font-weight:900;color:#ffe45e;letter-spacing:.04em;line-height:1.05}
#zwave .zwS{font-size:min(6vw,56px);font-weight:700;color:#fff;margin-top:14px}
#zwave.pick{top:130px}
#zwave.warn{top:max(calc(50vh - 31vmin + 44px),192px)} /* 大群の矢印のすぐ下 */
#zwave.warn .zwT{font-size:min(8vw,84px,11vh);color:#ff3a24}
#zwave.warn .zwS{font-size:min(3.5vw,28px,4vh);margin-top:4px}
#zwave.pick .zwT{font-size:min(8vw,84px)}
#zwave.pick .zwS{font-size:min(3.5vw,28px)}
#zfx{position:fixed;inset:0;pointer-events:none;z-index:9;opacity:0}
#zfx.drain{background:radial-gradient(circle at center,transparent 62%,rgba(255,30,80,.55) 100%)}
#zfx.frost{background:radial-gradient(circle at center,transparent 62%,rgba(120,210,255,.5) 100%)}
#zfx.phoenix{background:radial-gradient(circle at center,rgba(255,220,120,.12) 20%,rgba(255,110,0,.75) 100%)}
#zup{position:fixed;left:50%;bottom:72px;transform:translateX(-50%);width:min(820px,94vw);display:none;gap:10px;z-index:11}
#zup.on{display:flex}
#zup button .zic{width:44px;height:44px}
#zdim{position:fixed;inset:0;z-index:9;display:none;background:rgba(10,12,7,.62)}
#zdim.on{display:block}
.zic{display:inline-block;width:26px;height:26px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;vertical-align:middle}
#zSkills{position:fixed;left:12px;bottom:12px;z-index:25;display:none;flex-wrap:wrap-reverse;gap:6px;max-width:min(230px,40vw)}
#zSkills.on{display:flex}
body:has(#settings:not(.hidden)) #zSkills{display:none}
#zSkills i{position:relative;display:flex;align-items:center;justify-content:center;width:42px;height:42px;background:rgba(10,12,7,.85);border:2px solid #ffe45e;border-radius:8px;color:#ffe45e;font-style:normal;cursor:help}
#zSkills i b{position:absolute;right:-4px;bottom:-5px;min-width:16px;padding:0 3px;font-size:11px;line-height:16px;border-radius:8px;background:#ffe45e;color:#111}
#zTip{position:fixed;z-index:26;display:none;width:min(260px,80vw);padding:8px 10px;background:rgba(10,12,7,.96);border:1px solid #ffe45e;border-radius:6px;color:#fff;font-size:13px;line-height:1.5;pointer-events:none}
#zTip.on{display:block}
#zTip b{color:#ffe45e}
#htUpgrades .zic{color:#ffe45e}
#zup button{flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;padding:12px 8px;background:rgba(10,12,7,.9);border:2px solid #ffe45e;border-radius:8px;color:#fff;cursor:pointer;text-align:center}
#zup button b{font-size:18px;color:#ffe45e}
#zup button span{font-size:13px;line-height:1.45}
#zup button small{font-size:11px;opacity:.75}
#zUpList{max-width:min(520px,80vw);margin-top:4px;font-size:12px;color:#ffe45e}
#zUpList:empty{display:none}
#zarrows.b i{background:#33e6ff}
#zarrows.b i.atk{background:#e04dff}
#zarrows.b i.dmg{background:#ff4df0}
#zdmg{position:fixed;inset:0;pointer-events:none;z-index:9;opacity:0;background:radial-gradient(circle at center,transparent 55%,rgba(200,20,10,.65) 100%)}
#hud.zm #hL,#hud.zm #hR,#hud.zm #hB{display:none}
#hud:not(.zm) #zFence,#hud:not(.zm) #zGear{display:none}
#zStage{font-size:12px;color:#c9b8d8;margin-top:2px}
#zFLabel{font-size:11px;margin-top:2px}
#zFLabel b{color:#9fd4ff}
#zFBar{position:relative;height:9px;background:#34372c;border:1px solid #7c8068;border-radius:5px;overflow:hidden;margin:2px 0}
#zFBar i{position:absolute;top:0;bottom:0;left:0;width:0;transition:width .12s}
#zFBase{background:linear-gradient(90deg,#8a5a2b,#c4863f)}
#zFPlusBg{background:repeating-linear-gradient(135deg,#3f5266 0 4px,#2a3948 4px 8px);border-left:2px solid #fff}
#zFPlus{background:linear-gradient(#e2f2ff,#6fa8d6)}
#zboss.guard .zbN{color:#cfe4ff}
#zboss.guard .zbBar{border-color:#cfe4ff;box-shadow:0 0 12px rgba(150,200,255,.8)}
#zboss.guard .zbBar i{background:linear-gradient(#c8d4e4,#5d6b80)}
#zFence{left:12px;top:12px;width:112px;white-space:nowrap;text-align:center;font-size:11px}
#zFenceMap{width:52px;height:52px;margin:8px auto 6px;border:6px solid #7ac74f;position:relative}
#zFenceMap:after{content:"";position:absolute;left:50%;top:50%;width:8px;height:8px;margin:-4px 0 0 -4px;border-radius:50%;background:#fff}
#zGear{right:12px;bottom:74px;min-width:190px}
#zGear div{opacity:.55;white-space:nowrap}
#zGear div.sel{opacity:1;color:#ffe45e;font-weight:700}
#zGear div.nade{opacity:1;border-top:1px solid var(--line);margin-top:3px;padding-top:3px}
#zRain{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:2;display:none}
#zMood,#zBolt{position:fixed;inset:0;pointer-events:none;z-index:3;opacity:0}
#zBolt{background:#dfe8ff}
#zup{flex-wrap:wrap}
#zup #zReroll{flex:0 0 100%;flex-direction:row;justify-content:center;padding:7px;border-color:#9a9f88}
#zup #zReroll:disabled{opacity:.4;cursor:default}
#zup button.rare{background:linear-gradient(160deg,rgba(120,88,0,.96),rgba(40,26,0,.96));border-color:#ffcc33;box-shadow:0 0 18px rgba(255,200,40,.75),inset 0 0 14px rgba(255,220,90,.35)}
#zup button.rare b,#zup button.rare .zic{color:#ffd84a}
#zup button.rare small{color:#ffe9a0;opacity:1;font-weight:700}
#zSkills i.rare{background:#5a4200;border-color:#ffcc33;box-shadow:0 0 8px #ffcc33}
#hud:not(.zm) #zHud{display:none}
/* ミニゲーム（反射ゲーム） */
#btnMini{width:100%;padding:12px 6px;font-weight:700;margin:4px 0}
.mg-card{width:min(720px,100%)}
.mg-head{flex-wrap:wrap;display:flex;align-items:center;gap:12px;margin-bottom:10px}
.mg-head h1{margin:0;flex:1}
.mg-game{display:flex;flex-direction:column;align-items:flex-start;gap:4px;width:100%;padding:16px}
#mgGrid,#igGrid{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
#mgGrid button,#igGrid button{display:flex;flex-direction:column;align-items:center;gap:6px;padding:14px 2px}
#mgGrid button b,#igGrid button b{font-size:24px}
#mgGrid button:disabled,#igGrid button:disabled{opacity:.45;cursor:default}
.mg-stars{white-space:nowrap}
#mgGrid small,#igGrid small{font-size:11px}.mg-lv1{color:#8fd46a}.mg-lv2{color:#5ee0ff}.mg-lv3{color:#ffd34d}.mg-lv4{color:#ff9a2e}.mg-lv5{color:#ff5a5a}
.mg-stars i{font-style:normal;color:#55584a}
.mg-stars i.on{color:#ffcc33}
.mg-stage{position:relative}
#mgCanvas{display:block;width:100%;max-height:60vh;object-fit:contain;aspect-ratio:8/5;margin:0 auto;border:1px solid var(--line);border-radius:4px;touch-action:none;cursor:crosshair}
#mgResult,#igResult{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;background:rgba(10,12,7,.82)}
#mgResultStars,#igResultStars{font-size:44px}
#miniPlay{cursor:crosshair;user-select:none}
#icePlay{user-select:none}#igTitle{white-space:nowrap}
#igCanvas{display:block;width:100%;max-height:60vh;object-fit:contain;aspect-ratio:10/7;margin:0 auto;border:1px solid var(--line);border-radius:4px;touch-action:none}
.mg-game+.mg-game{margin-top:8px}
/* 操作方法ガイド */
.kgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}
.ki{display:flex;flex-wrap:wrap;align-items:center;gap:5px;background:var(--panel2);border:1px solid var(--line);border-radius:4px;padding:8px}
.ki p{flex-basis:100%;margin:2px 0 0;font-size:12px;color:var(--dim);line-height:1.5}
.kb{display:inline-block;min-width:30px;padding:4px 9px;text-align:center;font:700 13px monospace;color:#fff;background:linear-gradient(#444a36,#2b2f20);border:1px solid #6b7350;border-bottom-width:3px;border-radius:5px}
.kb.ms{border-radius:12px}
.mock{position:relative;height:70px;background:linear-gradient(#2d3a2a,#3b3626);border:1px solid var(--line);border-radius:4px;overflow:hidden}
.mock.tall{height:120px;background:linear-gradient(#6d8fb0 0%,#9db6c4 55%,#6b6a3e 55%,#4e4a2c 100%)}
.mock.night{background:linear-gradient(#02040b 0%,#17233d 55%,#2a2b1d 55%,#1a1a12 100%)}
.mockbar{position:absolute;background:rgba(10,12,7,.75);border:1px solid var(--line);padding:3px 8px;font:11px monospace;border-radius:3px;color:var(--ink);white-space:nowrap}
.tgt{position:absolute;bottom:8px;width:26px;height:64px;transform:translateX(-50%)}
.tgt i{position:absolute;left:5px;top:0;width:16px;height:16px;border-radius:50%;background:#687568}
.tgt u{position:absolute;left:0;top:18px;width:26px;height:44px;background:#687568;border-radius:3px}
.hpb{position:absolute;left:50%;top:6px;width:40px;height:5px;margin-left:-20px;background:linear-gradient(90deg,#91cf66 70%,#34372c 70%);border:1px solid #7c8068}
.drn{position:absolute;width:34px;height:10px;background:#333;border-radius:5px;box-shadow:-14px -4px 0 -2px #555,14px -4px 0 -2px #555,0 0 8px #5ee0ff}
.zom{position:absolute;bottom:10px;width:20px;height:56px;background:#4d6b3a;border-radius:8px 8px 3px 3px;transform:translateX(-50%)}
.zom::before{content:"";position:absolute;left:5px;top:9px;width:4px;height:4px;background:#f33;box-shadow:7px 0 #f33}
.zhud{position:absolute;left:50%;top:5px;transform:translateX(-50%);background:rgba(10,12,7,.7);border:1px solid var(--line);padding:3px 10px;font:700 11px monospace;text-align:center}
.zhud .zb{height:6px;background:#34372c;border-radius:3px;margin:2px 0}.zhud .zb i{display:block;width:100%;height:100%;background:linear-gradient(90deg,#c0392b,#e67e22);border-radius:3px}
.zhud small{font-weight:400;font-size:10px;color:var(--dim)}
@media(max-width:560px){.modes{grid-template-columns:repeat(2,1fr)}.card{padding:14px}.slider{grid-template-columns:100px 1fr 44px}}
</style>
</head>
<body>
<canvas id="world3d" aria-hidden="true"></canvas>
<div id="cv" tabindex="0" aria-label="射撃場の操作領域"></div><div id="crosshair" class="hidden" aria-hidden="true"><i class="left"></i><i class="right"></i><i class="top"></i><i class="bottom"></i><i class="dot"></i><i class="ring"></i><i class="square"></i></div><div id="scope" aria-hidden="true"></div><div id="feedback" aria-live="polite"></div>

<div id="hud" class="hidden">
  <div id="hL" class="box">スコア <b id="hScore">0</b><br><span id="hShotStats">命中 <b id="hHit">0</b> / 射撃 <b id="hShots">0</b><br>命中率 <b id="hAcc">-</b></span><!-- 2026-12-14: 上部追従HP表示を無効化。旧UI: <span id="hTrack" class="trackStatus">追従HP / 撃破数</span> --></div>
  <div id="hR" class="box">残り時間<br><span class="big" id="hTime">60.0</span> 秒</div>
  <div id="hB" class="box"><span id="hCfg"></span></div>
  <div id="ready" class="box">射撃: <b id="hReady">READY</b> <span id="hAmmo" style="opacity:.85"></span><span id="hControls" style="opacity:.75"></span></div>
  <div id="zFence" class="box"><div>柵の耐久</div><div id="zFenceMap"></div><div id="zFenceNum"></div></div>
  <div id="zGear" class="box"></div>
  <div id="zHud" class="box"><div id="zStage"></div><div>HP <span id="zHpNum">100 / 100</span></div><div id="zHpBar"><div id="zHpFill"></div></div><div id="zFTop"><div id="zFLabel"></div><div id="zFBar"><i id="zFPlusBg"></i><i id="zFBase"></i><i id="zFPlus"></i></div></div>
   <div class="zrow"><span>WAVE <b id="zWave">1</b></span><span>撃破 <b id="zKills">0</b></span><span>残り <b id="zRemain">0</b>体</span><span>残存 <b id="zAlive">0</b></span><span>生存 <b id="zTime">0.0</b>秒</span></div><div id="zUpList"></div></div>
</div>
<div id="zdmg" aria-hidden="true"></div>
<div id="zfx" aria-hidden="true"></div>
<canvas id="zRain" aria-hidden="true"></canvas><div id="zMood" aria-hidden="true"></div><div id="zBolt" aria-hidden="true"></div>
<div id="zarrows" aria-hidden="true"></div>
<div id="zboss" aria-hidden="true"><div class="zbN"></div><div class="zbBar"><i></i><b style="left:33.3%"></b><b style="left:66.6%"></b></div></div>
<div id="zwave" aria-live="polite"><div class="zwT">WAVE CLEAR</div><div class="zwS"></div></div>
<div id="zdim"></div>
<div id="zup" aria-label="強化の選択"></div>
<div id="zSkills" aria-label="取得した強化"></div><div id="zTip" role="tooltip"></div>
<div id="cue" class="hidden"></div><div id="graphicsError" class="screen hidden" style="z-index:50"><div class="card" style="max-width:520px"><h1>3D描画を利用できません</h1><p class="note">この環境ではWebGL 3D描画を初期化できません。2D描画への切り替えは行わず、WebGL対応ブラウザ・GPU設定で再読み込みしてください。</p><div class="row"><button class="primary" onclick="location.reload()">再読み込み</button></div></div></div>

<div id="menu" class="screen">
 <div class="card">
  <h1>現代戦 AIMトレーナー</h1>
  <div class="sub">射撃訓練場でエイムを鍛える練習ツール ／ 記録はこのブラウザ内にのみ保存されます</div>
  <h2>ゲームモード</h2>
  <div class="gmodes" id="gameModes"><button data-gamemode="aim" class="sel">AIM練習モード</button><button data-gamemode="zombie">ゾンビモード</button></div>
  <!-- ミニゲームの入口。#gameModes(AIM/ゾンビの切替)とは別の画面へ移るため、外に置く -->
  <button id="btnMini">🎮 ミニゲーム</button>
  <div id="aimPanel">
  <h2>訓練モード</h2>
  <div class="modes" id="modes">
   <button data-mode="flick">フリック</button>
   <button data-mode="tracking">トラッキング</button>
   <button data-mode="reaction">反応速度</button>
   <button data-mode="precision">精密射撃</button>
  </div>
  <div class="note" id="modeDesc"></div>
  <h2>訓練条件</h2>
  <div class="grid">
   <label class="f">武器<select id="selWeapon"><option value="handgun">ハンドガン</option><option value="smg">サブマシンガン</option><option value="assault">アサルトライフル</option><option value="shotgun">ショットガン</option><option value="sniper">スナイパーライフル</option></select></label>
   <label class="f">制限時間<select id="selTime"><option value="30">30 秒</option><option value="60">60 秒</option><option value="90">90 秒</option></select></label>
   <label class="f">難易度<select id="selDiff"><option value="easy">初級</option><option value="normal">標準</option><option value="hard">上級</option></select></label>
   <label class="f">標的移動<select id="selMove"><option value="none">固定</option><option value="h">水平移動</option><option value="hv">水平移動＋動作</option></select></label>
   <label class="f">地面型標的の色<input id="selTargetColor" type="color" value="#687568" aria-label="地面型標的の色"></label>
   <label class="f">標的の上限数<select id="selFreq"><option value="1">1体</option><option value="2">2体</option><option value="3">3体</option><option value="4">4体</option><option value="5">5体</option></select></label>
  </div>
  <h2>ドローン型標的</h2>
  <div class="chk"><input type="checkbox" id="sDroneEnabled"><label for="sDroneEnabled">ドローン標的を有効にする</label></div>
  <div class="grid">
   <label class="f">ドローン同時出現数<select id="sDroneMax"><option value="1">1体</option><option value="2">2体</option><option value="3">3体</option><option value="4">4体</option><option value="5">5体</option></select></label>
   <label class="f">ドローン移動種類<select id="sDroneMove"><option value="free">自由形</option><option value="pattern">一定移動型</option><option value="random">ランダム</option></select></label>
   <label class="f">一定移動パターン<select id="sDronePattern"><option value="orbit">立体周回</option><option value="sweep">左右・高度往復</option></select></label>
  </div>
  <div class="note">ドローン数は地面標的数と別に管理します。ドローン移動設定は次回出現から反映されます。</div>
  <div class="note" id="lockNote">マウスで左右を連続360度回転・上下は約89度まで、WASDで移動、Shiftで低速移動、Spaceでジャンプ、Ctrl/Cでしゃがみます。床のシアン線が移動範囲です。訓練開始時にポインターロックと全画面化を試みます。<b>Esc</b>キーで一時停止できます。</div>
  <div class="row">
   <button class="primary" id="btnStart">訓練開始</button>
   <button id="btnSettings">設定</button>
   <button id="btnCsv">記録をCSV出力</button>
   <button id="btnReset" class="danger">記録を削除</button>
  </div>
  <h2>この条件の過去記録</h2>
  <div id="histInfo" class="note"></div>
  </div>
  <div id="zombiePanel" class="hidden">
   <h2>ゾンビモード（防衛サバイバル）</h2>
   <div class="note">夜の野外で中央の正方形陣地を守ります。ゾンビは360度の外周から出現し、陣地へ侵入するとHPが減ります。HPが0になるとゲームオーバーです。</div>
   <div class="grid">
    <label class="f">主武器<select id="zSelWeapon"><option value="handgun">ハンドガン</option><option value="smg">サブマシンガン</option><option value="assault">アサルトライフル</option><option value="shotgun">ショットガン</option><option value="sniper">スナイパーライフル</option></select></label>
    <label class="f">副武器<select id="zSelSub"><option value="handgun">ハンドガン</option><option value="smg">サブマシンガン</option><option value="assault">アサルトライフル</option><option value="shotgun">ショットガン</option><option value="sniper">スナイパーライフル</option></select></label>
    <label class="f">難易度<select id="zSelDiff"><option value="slow">入門</option><option value="easy">初級</option><option value="normal">標準</option><option value="hard">上級</option><option value="extreme">激ムズ</option><option value="insane">地獄</option></select><span class="selnote" id="zDiffNote"></span></label>
    <label class="f">マップ<select id="zSelMap"><option value="forest">暗闇の森</option><option value="burnt">焼野原</option><option value="city">市街地</option></select></label>
    <label class="f">最大ウェーブ<select id="zSelWave"><option value="3">3</option><option value="5">5</option><option value="7">7</option><option value="0">エンドレス</option></select><span class="selnote" id="zWaveNote"></span></label>
    <label class="f">開始時の同時出現数（毎ウェーブ+1）<select id="zSelAlive"><option value="3">3体</option><option value="5">5体</option><option value="8">8体</option></select></label>
   </div>
   <div class="note">操作: マウスで360度視点、WASDで陣地内を移動、左クリック射撃、右クリックADS、Rリロード、1・2またはホイールで武器切替、Gで手榴弾、Escで一時停止。</div>
   <div class="row">
    <button class="primary" id="btnZStart">ゾンビモード開始</button>
    <button id="btnZSettings">設定</button>
    <button id="btnZBack">モード選択へ戻る</button>
    <button id="btnZReset" class="danger">ゾンビ記録を削除</button>
   </div>
   <h2>ゾンビモードの記録</h2>
   <div id="zHistInfo" class="note"></div>
  </div>
 </div>
</div>

<!-- ミニゲーム（反射ゲーム）の画面。一覧 → ステージ選択 → プレイの順に切り替える。処理は reflectGame.js -->
<div id="miniList" class="screen hidden">
 <div class="card mg-card" style="width:min(440px,100%)">
  <div class="mg-head"><h1>ミニゲーム</h1><button id="mgBackMenu">← メニュー</button></div>
  <button id="mgOpenReflect" class="mg-game"><b>反射ゲーム</b><span class="selnote">鋼板で弾を跳ね返して的を撃つパズル（全20ステージ）</span></button>
  <button id="mgOpenIce" class="mg-game"><b>氷の床</b><span class="selnote">矢印で箱を滑らせ、ゴールへ運ぶパズル（全20ステージ）</span></button>
 </div>
</div>
<div id="miniStages" class="screen hidden">
 <div class="card mg-card" style="width:min(520px,100%)">
  <div class="mg-head"><h1>ステージ選択</h1><span id="mgTotal"></span><button id="mgBackList">← 戻る</button></div>
  <div id="mgGrid"></div>
  <div class="note">1発でクリアすると★3、2発で★2、3発で★1です。クリアすると次のステージが開きます。</div>
 </div>
</div>
<div id="miniPlay" class="screen hidden">
 <div class="card mg-card">
  <div class="mg-head"><h1 id="mgTitle"></h1><span id="mgAmmo"></span><button id="mgAnswer">答えを見る</button><button id="mgRestart">やり直し</button><button id="mgBackStages">← ステージ選択</button></div>
  <div class="mg-stage">
   <canvas id="mgCanvas" width="640" height="400" aria-label="反射ゲームの盤面"></canvas>
   <div id="mgResult" class="hidden"><h1 id="mgResultTitle"></h1><div id="mgResultStars" class="mg-stars"></div><div id="mgResultText"></div><div class="row"><button id="mgNext" class="primary">次のステージ →</button><button id="mgRetry">もう一度</button><button id="mgToStages">ステージ選択</button></div></div>
  </div>
  <div class="note" id="mgMsg" aria-live="polite"></div>
  <div class="note">マウスで狙って左クリックで発射（盤面の外でもOK。タッチはなぞって離す）。水色＝鋼板（跳ね返る）／灰色＝コンクリート（止まる）／桃色＝返し板（来た方向へ戻る）／橙＝左右反転板／緑＝上下反転板／紫の輪＝ワープ</div>
 </div>
</div>

<!-- ミニゲーム「氷の床」の画面。処理は iceGame.js -->
<div id="iceStages" class="screen hidden">
 <div class="card mg-card" style="width:min(520px,100%)">
  <div class="mg-head"><h1>ステージ選択</h1><span id="igTotal"></span><button id="igBackList">← 戻る</button></div>
  <div id="igGrid"></div>
  <div class="note">最短+1手以内でクリアすると★3、+3手以内で★2、それ以上は★1です。クリアすると次のステージが開きます。</div>
 </div>
</div>
<div id="icePlay" class="screen hidden">
 <div class="card mg-card">
  <div class="mg-head"><h1 id="igTitle"></h1><span id="igMoves"></span><button id="igAnswer">答えを見る</button><button id="igUndo">1手戻す (Z)</button><button id="igRestart">やり直し (R)</button><button id="igBackStages">← ステージ選択</button></div>
  <div class="mg-stage">
   <canvas id="igCanvas" width="560" height="392" aria-label="氷の床の盤面"></canvas>
   <div id="igResult" class="hidden"><h1 id="igResultTitle"></h1><div id="igResultStars" class="mg-stars"></div><div id="igResultText"></div><div class="row"><button id="igNext" class="primary">次のステージ →</button><button id="igBackOne">1手戻す</button><button id="igRetry">もう一度</button><button id="igToStages">ステージ選択</button></div></div>
  </div>
  <div class="note" id="igMsg" aria-live="polite"></div>
  <div class="note">箱のまわりの矢印を押すと、その向きへ滑ります。赤枠＝ゴール／灰色＝岩／白＝雪（止まる）／黒い穴＝落ちると失敗／ペンギン＝当てると失敗／黄色の矢印＝向きが変わる。難易度「激ムズ」以上は滑る先が表示されません。</div>
 </div>
</div>

<div id="settings" class="screen hidden">
 <div class="card">
  <h1>設定</h1>
  <div class="row" style="margin-top:6px"><button id="btnHowTo">📖 操作方法</button></div>
  <h2>マウス・視野</h2>
  <div class="slider"><span>水平感度</span><input type="range" id="sSensX" min="0.2" max="3" step="0.05"><output id="oSensX"></output></div>
  <div class="slider"><span>垂直感度</span><input type="range" id="sSensY" min="0.2" max="3" step="0.05"><output id="oSensY"></output></div>
  <div class="slider"><span>視野角(FOV)</span><input type="range" id="sFov" min="60" max="120" step="1"><output id="oFov"></output></div>
  <h2>射撃フィードバック</h2>
  <div class="chk"><input type="checkbox" id="sReload"><label for="sReload">リロードを有効にする</label></div>
  <div class="chk"><input type="checkbox" id="sRecoil"><label for="sRecoil">反動を有効にする</label></div>
  <div class="slider"><span>反動の強さ</span><input type="range" id="sRecoilAmt" min="0.2" max="2" step="0.1"><output id="oRecoilAmt"></output></div>
  <div class="chk"><input type="checkbox" id="sShake"><label for="sShake">画面揺れ</label></div>
  <div class="chk"><input type="checkbox" id="sFlash"><label for="sFlash">マズルフラッシュ</label></div>
  <div class="chk"><input type="checkbox" id="sHitExplosion"><label for="sHitExplosion">標的命中時の爆発エフェクト</label></div>
  <div class="chk"><input type="checkbox" id="sDeathEffect"><label for="sDeathEffect">ゾンビ撃破エフェクト（血しぶきと地面の染み）</label></div>
  <h2>音</h2>
  <div class="slider"><span>音量</span><input type="range" id="sVol" min="0" max="1" step="0.05"><output id="oVol"></output></div>
  <div class="chk"><input type="checkbox" id="sMute"><label for="sMute">ミュート</label></div>
  <h2>グラフィック</h2>
  <label class="f" style="max-width:220px">描画品質<select id="sQuality"><option value="low">軽量</option><option value="standard">標準</option><option value="high">高品質</option></select></label>
  <h2>照準</h2>
  <label class="f" style="max-width:240px">照準の種類<select id="sCrossType"><option value="cross">十字</option><option value="dot">ドット</option><option value="circle">〇</option><option value="square">□</option></select></label>
  <div class="slider"><span>照準サイズ</span><input type="range" id="sCrossSize" min="4" max="24" step="1"><output id="oCrossSize"></output></div>
  <div class="slider"><span>照準の太さ</span><input type="range" id="sCrossThickness" min="1" max="6" step="1"><output id="oCrossThickness"></output></div>
  <label class="f" style="max-width:200px">照準色<select id="sCrossColor"><option value="#e8f06a">黄緑</option><option value="#ffffff">白</option><option value="#ff9a3c">橙</option><option value="#5ee0ff">水色</option><option value="#ff5a5a">赤</option></select></label>
  <div class="row"><button class="primary" id="btnSettingsClose">閉じる</button></div>
 </div>
</div>

<div id="howto" class="screen hidden" style="z-index:45">
 <div class="card">
  <h1>操作方法 <span id="htPage" class="note" style="letter-spacing:0">1 / 2</span></h1>
  <div id="htP1">
   <h2>キーボード</h2>
   <div class="kgrid">
    <div class="ki"><span class="kb">W</span><span class="kb">A</span><span class="kb">S</span><span class="kb">D</span><p>前後左右に移動</p></div>
    <div class="ki"><span class="kb">1</span><span class="kb">2</span><span class="kb">3</span><p>ゾンビモード: 主武器(1)・副武器(2)の切替。ウェーブクリア後は強化と柵の選択</p></div>
    <div class="ki"><span class="kb">G</span><p>手榴弾を投げる（ゾンビモード）</p></div>
    <div class="ki"><span class="kb">F</span><p>強化の引き直し（1ゲームで1回）</p></div>
    <div class="ki"><span class="kb ms">ホイール</span><p>主武器と副武器の切替（ゾンビモード）</p></div>
    <div class="ki"><span class="kb">Shift</span><p>低速移動</p></div>
    <div class="ki"><span class="kb">Space</span><p>ジャンプ</p></div>
    <div class="ki"><span class="kb">Ctrl</span><span class="kb">C</span><p>しゃがみ（移動が遅くなる）</p></div>
    <div class="ki"><span class="kb">R</span><p>リロード（設定で有効時）</p></div>
    <div class="ki"><span class="kb">V</span><p>射撃モード切替 AUTO / SEMI（連射できる武器のみ）</p></div>
    <div class="ki"><span class="kb">Esc</span><p>一時停止 / 再開</p></div>
   </div>
   <h2>マウス</h2>
   <div class="kgrid">
    <div class="ki"><span class="kb ms">🖱 移動</span><p>視点操作（左右は360度、上下は約89度）</p></div>
    <div class="ki"><span class="kb ms">左クリック</span><p>射撃（長押しで連射）</p></div>
    <div class="ki"><span class="kb ms">右クリック</span><p>ADS（スコープを覗く）</p></div>
   </div>
   <h2>画面右下の表示</h2>
   <div class="mock"><div class="mockbar" style="right:8px;bottom:34px;color:#9f9">FPS 60</div><div class="mockbar" style="right:8px;bottom:8px">射撃: <b>AUTO</b> ／ 9 / 30 ／ 12m ／ 視点 356°・左長押し・右クリックADS・Rリロード・V切替</div></div>
   <div class="note">下段が射撃状態（モード／残弾／距離／視点角度）、その上の緑文字がFPS（描画の滑らかさ）です。</div>
  </div>
  <div id="htP2" class="hidden">
   <h2>🎯 射撃訓練（AIM練習モード）</h2>
   <div class="note">フリック・トラッキング・反応速度・精密射撃の4種から選び、制限時間内のスコアと命中率を競います。武器・難易度・標的の動きはメニューで変更できます。結果画面に改善ポイントが表示されます。</div>
   <h2>🧍 地面型標的</h2>
   <div class="mock tall"><div class="tgt" style="left:18%"><i></i><u></u></div><div class="tgt" style="left:50%"><i></i><u></u></div><div class="tgt" style="left:78%"><i></i><u></u></div><div class="hpb" style="left:50%"></div></div>
   <div class="note">地面に立つ人型の標的です。頭部・胴体など命中部位でスコアが変わり、頭上のHPバーがなくなると撃破です。「標的移動」で固定／水平移動／水平移動＋動作を選べ、色も変更できます。</div>
   <h2>🛸 ドローン型標的</h2>
   <div class="mock tall"><div class="drn" style="left:25%;top:22%"></div><div class="drn" style="left:68%;top:40%"></div></div>
   <div class="note">空中を飛ぶ標的です。メニューで有効化し、同時出現数と動き（自由形・一定移動型・ランダム）を選べます。上下方向の視点移動と偏差撃ちが必要です。</div>
   <h2>🧟 ゾンビモード</h2>
   <div class="mock tall night"><div class="zhud">HP 100 / 100<div class="zb"><i></i></div><small>WAVE 1　撃破 0　残り 8体　生存 0.0秒</small></div><div class="zom" style="left:20%"></div><div class="zom" style="left:60%"></div><div class="zom" style="left:82%"></div></div>
   <div class="note">夜の野外で中央の陣地を守る防衛サバイバルです。360度の外周からゾンビが迫り、陣地に入られるとHPが減ります。ウェーブをクリアするとHPが全回復し、ボスが登場するウェーブもあります。ボスは柵を飛び越える角のドリルを撃ってきます。地面の赤い線を見て、横移動やしゃがみ（C）で避けてください。画面端の矢印で敵と被弾の方向を確認できます。HPが0でゲームオーバーです。</div>
   <h2>⬆ ウェーブ間の強化（ゾンビモード）</h2>
   <div class="note">ウェーブをクリアすると、強化が3つ表示されます。画面が少し暗くなってマウスカーソルが出るので、カードをクリックするか、キーの 1・2・3 で1つ選んでください。選んでいる間は視点・移動・射撃が止まります。取得した強化は画面左下にアイコンで表示され、選択中や一時停止中（Esc）にカーソルを合わせると詳しい内容を確認できます。選ぶとすぐ次のウェーブが始まります。効果はそのプレイ中ずっと続き、同じ強化は上限まで重ねられます。「早業」「大容量マガジン」はリロードが有効な場合だけ出ます。</div>
   <div class="note"><b>大群イベント</b>: ウェーブ2以降、たまに「WARNING」の表示と黄色い矢印が出て、矢印の方向から大量の敵がまとまって押し寄せます（ボスのウェーブでは起きません）。爆発弾でまとめて倒すチャンスです。</div>
   <div class="note"><b>柵</b>: 4辺それぞれに耐久があり、ゾンビに叩かれると減ります。壊れた辺からは陣地に入られ、直接攻撃されます。ウェーブクリアの強化の後に「修理」か「補強」を選びます。<br><b>特殊なゾンビ</b>: 装甲（兜が頭への1発を防ぎ、胴体も硬い。スナイパーは貫通）／爆発型（倒すと爆発。近くで倒すと自分も受ける。群れの中で倒すと巻き込める）／這う敵（低くて見つけにくい）。<br><b>天候と時間</b>: ウェーブが進むと霧・雨・雷・赤い月へと変わります。<br><b>レアスキル</b>: 金色のカードはたまに出る強力な強化です。</div>
   <table id="htUpgrades" class="note"></table>
  </div>
  <div class="row"><button id="htPrev" class="hidden">← 前のページ</button><button id="htNext">次のページ →</button><button class="primary" id="htClose">閉じる</button></div>
 </div>
</div>

<div id="pause" class="screen hidden">
 <div class="card" style="width:min(420px,100%)">
  <h1>一時停止中</h1>
  <div class="note">タイマー・標的・入力判定は停止しています。</div>
  <div class="row"><button class="primary" id="btnResume">再開</button><button id="btnPauseSettings">設定</button><button id="btnQuit" class="danger">訓練を中止</button></div>
 </div>
</div>

<div id="result" class="screen hidden">
 <div class="card">
  <h1>訓練結果</h1>
  <div class="sub" id="rCfg"></div>
  <table id="rTable"></table>
  <h2>改善ポイント</h2>
  <div class="note" id="rAdvice"></div>
  <div class="row"><button class="primary" id="btnRetry">再挑戦</button><button id="btnChange">設定変更</button><button id="btnMenu">メニューへ戻る</button></div>
 </div>
</div>

<div id="zresult" class="screen hidden">
 <div class="card" style="width:min(520px,100%)">
  <h1 id="zrTitle" style="color:#e0705a">GAME OVER</h1>
  <div class="sub" id="zrCfg"></div>
  <table id="zrTable"></table>
  <div class="note" id="zrBest"></div>
  <div class="row"><button class="primary" id="btnZRetry">もう一度プレイ</button><button id="btnZMenu">モード選択へ戻る</button></div>
 </div>
</div>

<div id="confirm" class="screen hidden" style="z-index:40">
 <div class="card" style="width:min(400px,100%)">
  <h1 id="confirmTitle">記録の削除</h1>
  <div class="note" id="confirmText">保存されているすべての訓練記録を削除します。元に戻せません。</div>
  <div class="row"><button class="danger" id="btnConfirmYes">削除する</button><button id="btnConfirmNo">キャンセル</button></div>
 </div>
</div>

<script src="./assets/tex/tex_data.js"></script><!-- 画像のdata URI版(file://でもWebGLに使える) -->
<script src="./renderer3d.js"></script>
<script src="./zombieMode.js"></script>
<script>
'use strict';
/* ============ 基本ユーティリティ・設定・保存 ============ */
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rand = (a, b) => a + Math.random() * (b - a);
const KEY_S = 'aimtrainer.settings.v1', KEY_C = 'aimtrainer.config.v1', KEY_H = 'aimtrainer.history.v1';
// lock is retained for test fixtures and old saves; live FPS play always uses relative pointer input.
const DEF_SET = { deathEffect: true, sensX: 1, sensY: 1, fov: 90, recoil: true, recoilAmt: 1, shake: true, flash: true, reload: true, hitExplosion: true, volume: 0.6, mute: false, crossColor: '#e8f06a', crossType: 'cross', crossSize: 10, crossThickness: 2, lock: true, quality: 'standard' };
const DEF_CFG = { mode: 'flick', time: 60, diff: 'normal', move: 'none', freq: '2', weapon: 'assault', area: 'standard', targetColor: '#687568', droneEnabled: true, droneMax: '1', droneMove: 'free', dronePattern: 'orbit' };
const MOVE_AREA = { standard: { width: 16, depth: 12 } };
const WEAPONS = { handgun:{name:'ハンドガン',cooldown:.28,recoil:.72,automatic:false,mag:12,reload:1.25,spread:0.42,adsFov:.68,range:[5,20],targetSize:.82}, shotgun:{name:'ショットガン',cooldown:.82,recoil:1.9,automatic:false,mag:6,reload:2.1,spread:1.6,pellets:8,adsFov:.76,range:[5,15],targetSize:1.25}, sniper:{name:'スナイパーライフル',cooldown:1.05,recoil:2.2,automatic:false,mag:5,reload:2.25,spread:0.12,adsFov:.34,range:[20,30],targetSize:.7}, assault:{name:'アサルトライフル',cooldown:.105,recoil:1,automatic:true,mag:30,reload:1.8,spread:0.30,adsFov:.62,range:[10,30],targetSize:.9}, smg:{name:'サブマシンガン',cooldown:.065,recoil:1.35,automatic:true,mag:30,reload:1.55,spread:0.58,adsFov:.72,range:[5,20],targetSize:1.05} };
// ゾンビモードは AIM練習の保存設定(C.weapon)を書き換えず、専用設定 ZC.weapon を使う。
function activeWeaponId(){ return G.gameMode==='zombie' ? (G.zSlot ? ZC.subWeapon : ZC.weapon) : (C.weapon||'assault'); }
function weaponInfo(){ const w = WEAPONS[activeWeaponId()] || WEAPONS.assault; return G.gameMode==='zombie' && G.Z ? ZombieMode.weaponStats(G.Z, w) : w; }
function weaponCooldown(){ return weaponInfo().cooldown; }
function startReload(){const w=weaponInfo();if(!S.reload||G.reloadT>0||G.ammo>=w.mag)return false;G.reloadT=w.reload;G.reloadDuration=w.reload;G.triggerHeld=false;SFX.count();return true;}
function shotAim(){const e=effAim(),w=weaponInfo(),sigma=w.spread*(1-(G.ads||0)*.82),focal=W/(2*Math.tan(cameraOpts().fov*Math.PI/360)),gauss=()=>Math.sqrt(-2*Math.log(Math.max(1e-6,Math.random())))*Math.cos(2*Math.PI*Math.random());return{x:e.x+Math.tan(gauss()*sigma*Math.PI/180)*focal,y:e.y+Math.tan(gauss()*sigma*Math.PI/180)*focal};}
function loadObj(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' && !Array.isArray(v) ? Object.assign({}, d, v) : { ...d }; } catch (e) { return { ...d }; } }
function saveObj(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* 保存不可環境では無視 */ } }
function loadHist() { try { const v = JSON.parse(localStorage.getItem(KEY_H)); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
function saveHist(h) { try { localStorage.setItem(KEY_H, JSON.stringify(h.slice(-500))); } catch (e) { } }
let S = loadObj(KEY_S, DEF_SET);
let C = loadObj(KEY_C, DEF_CFG);
let ZC = ZombieMode.sanitizeConfig(loadObj(ZombieMode.KEY_CONFIG, ZombieMode.DEFAULT_CONFIG)); // ゾンビモード専用設定（AIM練習の設定と分離）
// 2026-12-15: 標的をプレイヤー相当の固定サイズに統一し、旧保存設定の標的サイズを移行。
if(Object.prototype.hasOwnProperty.call(C,'size')){delete C.size;saveObj(KEY_C,C);}
// 2026-12-14: 以前の初期値(false)で保存済みの利用者にも、表示改善を一度だけ反映する。
try { if(localStorage.getItem('aimtrainer.drone-visible-v2')!=='1'){C.droneEnabled=true;saveObj(KEY_C,C);localStorage.setItem('aimtrainer.drone-visible-v2','1');} } catch(e) { C.droneEnabled=true; }

const MODE_NAME = { flick: 'フリック', tracking: 'トラッキング', reaction: '反応速度', precision: '精密射撃' };
const MODE_DESC = {
  flick: '画面内のランダムな位置に出現する標的へ素早く照準を移して撃ちます。出現から命中までの時間と精度を測ります。',
  tracking: '標的を1秒間追い続けると撃破して次の標的が出現します。追従率と撃破数も記録します。',
  reaction: '「待機」のあと合図とともに標的が1体出現します。ドローン有効時は地面標的かドローンのどちらか一方です。合図から最初の射撃までを測ります。',
  precision: '標的を1体ずつ撃ちます。時間より精度重視で、中心からの距離とグルーピング(散布)を表示します。'
};
const DIFF_NAME = { slow: '入門', easy: '初級', normal: '標準', hard: '上級', extreme: '激ムズ', insane: '地獄' };
const DIFF_NOTE = { slow: '※ 敵の移動がかなり遅く、出現もゆっくりです。', easy: '※ 敵の移動がやや遅く、出現もゆっくりです。', normal: '※ 標準の速さです。', hard: '※ 敵の移動がやや速く、出現も早めです。', extreme: '※ 敵の移動がかなり速く、出現もかなり早いです。', insane: '※ 敵が非常に速く、次々に出現します。' };
const MOVE_NAME = { none: '固定', h: '水平移動', hv: '水平移動＋動作' };
const FREQ_NAME = { 1: '1体', 2: '2体', 3: '3体', 4: '4体', 5: '5体' };
// 難易度プリセット（移動・出現頻度・速度・表示時間・間隔・同時数）
const PRESET = { easy: { move: 'none', freq: '1' }, normal: { move: 'none', freq: '2' }, hard: { move: 'h', freq: '3' } };
const DIFFP = {
  easy: { speed: 0.12, max: 2 },
  normal: { speed: 0.20, max: 3 },
  hard: { speed: 0.32, max: 4 }
};
// 地面型の移動標的は全モードで同じ速度帯を使用。ドローン(最低2.1)とは速度差を維持。
const GROUND_TARGET_SPEEDS = Object.freeze([1.4, 1.6, 1.8]);

/* ============ 音（WebAudio合成。ユーザー操作後に有効化） ============ */
let AC = null;
function audioInit() { if (!AC) { try { AC = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { AC = null; } } if (AC && AC.state === 'suspended') AC.resume(); }
function vol() { return S.mute ? 0 : clamp(S.volume, 0, 1); }
function tone(freq, dur, type, gain, when) {
  if (!AC || vol() <= 0) return;
  const t0 = AC.currentTime + (when || 0), o = AC.createOscillator(), g = AC.createGain();
  o.type = type || 'sine'; o.frequency.value = freq;
  g.gain.setValueAtTime(gain * vol(), t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g).connect(AC.destination); o.start(t0); o.stop(t0 + dur + 0.02);
}
function noise(dur, gain, hp) {
  if (!AC || vol() <= 0) return;
  const n = Math.floor(AC.sampleRate * dur), buf = AC.createBuffer(1, n, AC.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.2);
  const s = AC.createBufferSource(), g = AC.createGain(), f = AC.createBiquadFilter();
  f.type = 'highpass'; f.frequency.value = hp || 300; g.gain.value = gain * vol();
  s.buffer = buf; s.connect(f).connect(g).connect(AC.destination); s.start();
}
const SFX = {
  shot() { noise(0.16, 0.55, 250); tone(90, 0.12, 'square', 0.25); },
  hit() { tone(1300, 0.07, 'sine', 0.3); },
  impact() { noise(0.05, 0.25, 1500); },
  start() { tone(880, 0.35, 'sine', 0.35); },
  count() { tone(520, 0.12, 'sine', 0.25); },
  foul() { tone(140, 0.25, 'sawtooth', 0.25); },
  end() { tone(660, 0.18, 'sine', 0.3); tone(440, 0.3, 'sine', 0.3, 0.2); },
  hurt() { noise(0.18, 0.5, 200); tone(110, 0.22, 'sawtooth', 0.35); }, // ゾンビモード: 侵入ダメージ
  warn() { for (let i = 0; i < 3; i++) { tone(760, 0.22, 'square', 0.22, i * 0.5); tone(540, 0.22, 'square', 0.22, i * 0.5 + 0.25); } }, // ゾンビモード: 大群の警告
  // 2026-12-24 ゾンビモードの追加音
  boom() { noise(0.7, 0.9, 40); tone(60, 0.55, 'sine', 0.7); tone(38, 0.8, 'triangle', 0.5, 0.05); },
  clank() { tone(2100, 0.09, 'square', 0.18); tone(1500, 0.14, 'triangle', 0.25, 0.03); },
  wood() { noise(0.07, 0.22, 600); },
  breach() { noise(0.55, 0.6, 180); tone(95, 0.45, 'sawtooth', 0.35); },
  swap() { noise(0.05, 0.18, 2500); tone(420, 0.05, 'square', 0.1, 0.06); },
  toss() { noise(0.12, 0.2, 900); },
  moan() { const f = 70 + Math.random() * 60; tone(f, 0.9, 'sawtooth', 0.09); tone(f * 0.93, 1.1, 'sawtooth', 0.07, 0.25); },
  thunder() { noise(1.8, 0.55, 30); tone(45, 1.4, 'sine', 0.35, 0.1); },
  over() { tone(300, 0.35, 'sawtooth', 0.3); tone(200, 0.45, 'sawtooth', 0.3, 0.3); tone(120, 0.7, 'sawtooth', 0.3, 0.7); }
};

/* ============ 3D viewport and camera ============ */
const cv = $('cv');
let W=800,H=600;
const LOOK={yaw:180,up:89/55,down:89/55};
function pixelsPerDegree(){return W/clamp(S.fov,60,120);}
function viewYawDegrees(){return G.view.x/pixelsPerDegree();}
function lookLimits(){return{x:pixelsPerDegree()*LOOK.yaw,up:H*LOOK.up,down:H*LOOK.down};}

const G = { phase:'menu',gameMode:'aim',Z:null,deathFx:[],powerFx:[],paused:false,aim:{x:400,y:300},view:{x:0,y:0},player:{x:0,z:0,height:1.7,jumpY:0,vy:0,grounded:true,originX:0,originZ:0},keys:Object.create(null),targets:[],tracers:[],explosions:[],inspectT:0,triggerHeld:false,fireMode:'auto',ads:0,ammo:30,reloadT:0 };
function resize(){
  const ow=W,oh=H;W=Math.max(320,window.innerWidth);H=Math.max(240,window.innerHeight);
  if(G.aim&&ow&&oh){G.aim.x=W/2;G.aim.y=H/2;G.view.x=(G.view.x||0)/ow*W;G.view.y=(G.view.y||0)/oh*H;}
  clampView();
  if(G.phase!=='running'&&G.phase!=='countdown')render();
}

/* ============ ゲームロジック（描画と分離。dt基準で更新） ============ */
let TID = 0, raf = 0, lastTs = 0;
const ANIM = 0.14;           // 標的の出現・退場アニメーション秒
const TRACKING_HP = 100, TRACKING_DAMAGE_PER_SEC = 100, TRACKING_SCORE_PER_SEC = 50, TRACKING_RESPAWN_SEC = .35;
// 2026-12-15: 人型地面標的の寸法・得点・固有動作を一元管理する。
const HUMAN_TARGET = Object.freeze({height:1.7,headCenter:.90,bodyCenter:.38,headRadius:.10,torsoWidth:.32,torsoHeight:.78,torsoDepth:.18,crouchHeadDrop:.22,crouchBodyDrop:.08,crouchTorsoShorten:.34,headScore:200,bodyScore:100,jumpHeight:.85,jumpDuration:.9,crouchDuration:1.15,actionTransitionMin:.2,actionTransitionMax:.45,});
// 射撃間隔は選択中の武器ごとに変化する
function newStats() { return { shots: 0, hits: 0, headshots:0, bodyHits:0, misses: 0, score: 0, fouls: 0, rts: [], errPct: [], errPx: [], impacts: [], trackT: 0, trackTotal: 0, trackingKills: 0 }; }
Object.assign(G, { stats: newStats(), t: 0, cd: 3, cool: 0, rec: 0, recT: 0, shake: 0, flash: 0, spawnT: 0, trackSpawnT: 0, droneSpawnT: 0, rs: 'wait', rWait: 0, cueT: 0, rFirst: false, limit: 60, cueTimer: 0 });

function normalizedFreq(value, fallback) {
  const aliases = { low: '1', mid: '2', high: '3' };
  const n = Number(aliases[String(value)] || value);
  return Number.isInteger(n) && n >= 1 && n <= 5 ? String(n) : String(fallback);
}
function params() {
  const d = DIFFP[C.diff] || DIFFP.normal;
  // 2026-12-15: 旧モード別サイズ係数を廃止し、全モードで固定人型寸法を使う。
  const rn = .075;
  const limit = Number(normalizedFreq(C.freq, d.max));
  // 2026-12-14: 精密射撃は1標的ずつ完了する設計へ変更。旧 max:limit は複数標的を同時に出し、精度測定を混在させていた。
  return { speed: d.speed, max: C.mode === 'precision' ? 1 : limit, rn };
}
function tScale(t) { return t.st === 'in' ? t.a : t.st === 'out' ? t.a : 1; }
function curR(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;const c=cameraOpts(),regions=humanRegions(t,c);if(regions.length>1){const head=regions.find(q=>q.part==='head'),body=regions.find(q=>q.part==='body');return Math.max(body.sx,body.sy,Math.abs(head.y-body.y)+head.sy);}const p=Aim3D.projectPoint(t.world3d.position,c);return p&&p.visible?t.world3d.radius*W/(2*Math.tan(c.fov*Math.PI/360)*p.depth)*(.35+.65*tScale(t)):NaN;}
/*
 * Tracking uses the same visible-part + 3D ray intersection rule as fire().
 * Ground targets must intersect the crosshair ray inside the projected head
 * or torso silhouette. Drones retain their existing projected circular test.
 */
function trackingContact(t,camera,ray){
  // 2026-12-16 16:55 JST: V8 precise coverageでdefault parameter initializerが未実行扱いとなる環境差を解消。
  // 省略時のみ従来と同じ既定値を本文で補完し、明示nullはそのまま保持して既存APIの意味を変えない。
  camera=camera===undefined?cameraOpts():camera;
  ray=ray===undefined?screenRay(W/2,H/2,camera):ray;
  if(!t?.world3d||!Aim3D?.projectPoint)return null;
  if(t.targetType==='drone'){
    const projection=Aim3D.projectPoint(t.world3d.position,camera),radius=curR(t);
    if(!projection?.visible||projection.depth<=.05||!Number.isFinite(radius)||radius<=0)return null;
    return Math.hypot(W/2-projection.x,H/2-projection.y)<=radius
      ?{t,depth:projection.depth,part:'drone'}:null;
  }
  if(!ray)return null;
  const forwardDepth=ray.direction.reduce((sum,v,i)=>sum+v*ray.forward[i],0);
  // 2026-12-16: V8 precise coverageで最短候補更新の条件ブロックが未到達扱いになるため、
  // 条件付き逐次更新を候補収集＋深度ソートへ置換。最も近い可視部位を返す判定仕様は維持する。
  const hits=humanRegions(t,camera)
    .map(region=>{
      const nx=(W/2-region.x)/Math.max(1,region.sx),ny=(H/2-region.y)/Math.max(1,region.sy),q=Math.hypot(nx,ny);
      if(q>1)return null;
      const distance=rayEllipsoidDistance(ray,region);
      return {t,depth:distance===null?null:distance*forwardDepth,part:region.part};
    })
    .filter(hit=>hit!==null&&hit.depth!==null);
  hits.sort((a,b)=>a.depth-b.depth);
  return hits[0]||null;
}
function targetYaw(t){return Number(t?.yaw??t?.worldMove?.yaw??0)||0;}
// ゾンビの姿勢情報。描画(renderer3d.js)と当たり判定(humanRegions)が同じ zombieRig() に渡す。
function zombiePayload(t){return t.targetType==='zombie'?{type:t.type,helmet:t.helmet,state:t.state,stateT:t.stateT,attackLength:t.attackLength,dyingT:t.dyingT,dyingDuration:ZombieMode.CFG.dyingDuration,stagger:t.stagger,turnVel:t.turnVel,idleT:t.idleT,runner:t.runner,walkPhase:t.walkPhase,variant:t.variant,boss:t.boss?t.bossPhase:0,drillWind:t.drillWind,hornT:t.hornT}:undefined;}
// ゾンビの部位: 頭・胴体・四肢(腕2・脚2)。zombieRig() が返す姿勢から楕円体を作り、見た目と一致させる。
function zombieParts(t){
  const rig=Aim3D.zombieRig({position:t.world3d.position,alpha:t.a,zombie:zombiePayload(t)}),p=t.world3d.position,yaw=targetYaw(t),c=Math.cos(yaw),s=Math.sin(yaw);
  const w=q=>[p[0]+q[0]*c+q[2]*s,p[1]+q[1],p[2]-q[0]*s+q[2]*c];
  return [
    {part:'head',position:w(rig.head.c),radius:rig.head.r,score:HUMAN_TARGET.headScore},
    {part:'body',position:w(rig.torso.c),rx:rig.torso.rx,ry:rig.torso.ry,rz:rig.torso.rz,score:HUMAN_TARGET.bodyScore},
    ...[...rig.arms,...rig.legs].map(l=>({part:'limb',position:w(l.hit.c),rx:l.hit.rx,ry:l.hit.ry,rz:l.hit.rz,score:0}))
  ];
}
function humanRegions(t,camera=cameraOpts()){
  if(!t?.world3d||t.targetType==='drone')return [];
  const p=t.world3d.position,pose=t.humanMotion||{offset:0,crouchBlend:0},foot=p[1]+(pose.offset||0),height=HUMAN_TARGET.height*Math.max(.015,Math.min(1,t.a??1)),crouch=clamp(pose.crouchBlend||0,0,1);
  const parts=t.targetType==='zombie'?zombieParts(t):[
    {part:'head',position:[p[0],foot+height*(HUMAN_TARGET.headCenter-HUMAN_TARGET.crouchHeadDrop*crouch),p[2]],radius:HUMAN_TARGET.headRadius*height,score:HUMAN_TARGET.headScore},
    {part:'body',position:[p[0],foot+height*(HUMAN_TARGET.bodyCenter-HUMAN_TARGET.crouchBodyDrop*crouch),p[2]],rx:HUMAN_TARGET.torsoWidth*height*.5,ry:HUMAN_TARGET.torsoHeight*height*.5*(1-HUMAN_TARGET.crouchTorsoShorten*crouch),rz:HUMAN_TARGET.torsoDepth*height*.5,score:HUMAN_TARGET.bodyScore}
  ];
  // 2026-12-15: renderer3d.js rotates the mesh with target.yaw, not worldMove.yaw.
  const yaw=targetYaw(t);
  return parts.map(q=>{const projection=Aim3D.projectPoint(q.position,camera);if(!projection||!projection.visible||projection.depth<=.05)return null;const focal=W/(2*Math.tan(camera.fov*Math.PI/360)),relativeYaw=camera.yaw*Math.PI/180+yaw,projectedRadius=q.part!=='head'?Math.hypot(q.rx*Math.cos(relativeYaw),q.rz*Math.sin(relativeYaw)):q.radius,sx=projectedRadius*focal/projection.depth,sy=(q.radius||q.ry)*focal/projection.depth;return {...q,yaw,x:projection.x,y:projection.y,depth:projection.depth,sx,sy,radius:Math.max(sx,sy)};}).filter(Boolean);
}
// Convert a screen-space pellet to a world-space ray using the same camera basis as the renderer.
function screenRay(x,y,camera){
  if(!Aim3D?.pointFromScreen)return null;
  const point=Aim3D.pointFromScreen(x,y,1,camera),origin=Aim3D.pointFromScreen(W/2,H/2,0,camera);
  const vector=point.map((v,i)=>v-origin[i]),length=Math.hypot(...vector);
  if(!Number.isFinite(length)||length<=1e-8)return null;
  return {origin,direction:vector.map(v=>v/length),forward:Aim3D.cameraInfo(camera).direction};
}
// Ray/ellipsoid intersection is conservative relative to the low-poly meshes used by renderer3d.js.
function rayEllipsoidDistance(ray,region){
  if(!ray||!region?.position)return null;
  const yaw=Number(region.yaw)||0,c=Math.cos(yaw),s=Math.sin(yaw),center=region.position;
  const ox=ray.origin[0]-center[0],oz=ray.origin[2]-center[2];
  const localOrigin=[ox*c-oz*s,ray.origin[1]-center[1],ox*s+oz*c];
  const d=ray.direction,localDirection=[d[0]*c-d[2]*s,d[1],d[0]*s+d[2]*c];
  // Mesh inset prevents the smooth mathematical ellipsoid from exceeding the faceted visible mesh silhouette.
  const radii=region.part==='head'
    ? [region.radius*.965,region.radius*.965,region.radius*.965]
    : [region.rx*.94,region.ry*.97,region.rz*.94];
  if(!radii.every(v=>Number.isFinite(v)&&v>0))return null;
  const a=localDirection.reduce((sum,v,i)=>sum+(v/radii[i])**2,0);
  const b=2*localOrigin.reduce((sum,v,i)=>sum+v*localDirection[i]/(radii[i]**2),0);
  const q=localOrigin.reduce((sum,v,i)=>sum+(v/radii[i])**2,0)-1,disc=b*b-4*a*q;
  if(disc<0||a<=1e-12)return null;
  const root=Math.sqrt(disc),near=(-b-root)/(2*a),far=(-b+root)/(2*a);
  if(near>1e-5)return near;
  return far>1e-5?far:null;
}
function cameraOpts() { const fov=S.fov*(1-(G.ads||0)*(1-weaponInfo().adsFov)); return {yaw:viewYawDegrees(),pitch:-(G.view.y/Math.max(1,H))*55,fov,baseFov:S.fov,width:W,height:H,player:G.player}; }
function yardBounds(){const h=ZombieMode.CFG.yardSide/2;return {x0:G.player.originX-h,x1:G.player.originX+h,z0:G.player.originZ-h,z1:G.player.originZ+h};}
function areaBounds() { if(G.gameMode==='zombie'){const h=ZombieMode.CFG.yardSide/2-0.9;return {x0:G.player.originX-h,x1:G.player.originX+h,z0:G.player.originZ-h,z1:G.player.originZ+h};} const a=MOVE_AREA[C.area]||MOVE_AREA.standard; return {x0:G.player.originX-a.width/2,x1:G.player.originX+a.width/2,z0:G.player.originZ-a.depth/2,z1:G.player.originZ+a.depth/2}; }
function keepTargetOutsideMoveArea(point, cam) {
  const b=areaBounds(), margin=1.2, eyeX=G.player.originX, eyeZ=7+G.player.originZ;
  let dx=point[0]-eyeX,dz=point[2]-eyeZ,len=Math.hypot(dx,dz);
  if(len<0.001){dx=Math.sin(cam.yaw*Math.PI/180);dz=-Math.cos(cam.yaw*Math.PI/180);len=1;}
  dx/=len;dz/=len;
  const inside=()=>point[0]>b.x0-margin&&point[0]<b.x1+margin&&point[2]>7+b.z0-margin&&point[2]<7+b.z1+margin;
  for(let step=0;inside()&&step<80;step++){point[0]+=dx*.5;point[2]+=dz*.5;}
  return {x:point[0],z:point[2]};
}
function updatePlayer(dt) {
  const keys=G.keys, forward=(keys.w?1:0)-(keys.s?1:0), strafe=(keys.d?1:0)-(keys.a?1:0), len=Math.hypot(forward,strafe)||1, yaw=viewYawDegrees()*Math.PI/180, speed=(keys.shift?3.0:5.2)*(keys.control||keys.c?0.48:1);
  if(forward||strafe){
    const f=forward/len,r=strafe/len,b=areaBounds(),xStep=(Math.sin(yaw)*f+Math.cos(yaw)*r)*speed*dt,zStep=(-Math.cos(yaw)*f+Math.sin(yaw)*r)*speed*dt;
    // 境界(青枠)では両モードともクランプして停止する。旧AIM練習の「折り返し」は壁に押し付けると内外を往復してがくがくするため廃止。
    const fold=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
    const x0=G.player.x,z0=G.player.z,x1=fold(x0+xStep,b.x0,b.x1),z1=fold(z0+zStep,b.z0,b.z1);
    const blocked=(x,z)=>!!(Aim3D?.isPlayerBlocked&&Aim3D.isPlayerBlocked(x,7+z));
    if(!blocked(x1,z1)){G.player.x=x1;G.player.z=z1;}
    else {
      // 2026-12-14 09:00 JST: 斜め移動時も障害物との接触を守り、通行可能な軸だけへ滑らせる。
      // 斜め合成移動が遮られた場合は移動量の大きい軸を先に試し、壁際で操作不能にならないようにする。
      if(Math.abs(xStep)>=Math.abs(zStep)){
        if(!blocked(x1,z0))G.player.x=x1;
        if(!blocked(G.player.x,z1))G.player.z=z1;
      }else{
        if(!blocked(x0,z1))G.player.z=z1;
        if(!blocked(x1,G.player.z))G.player.x=x1;
      }
    }
  }
  if(keys.space&&G.player.grounded){G.player.vy=5.5;G.player.grounded=false;keys.space=false;}
  if(!G.player.grounded){G.player.vy-=15*dt;G.player.jumpY+=G.player.vy*dt;if(G.player.jumpY<=0){G.player.jumpY=0;G.player.vy=0;G.player.grounded=true;}}
  const targetHeight=(keys.control||keys.c)?1.1:1.7; G.player.height+=(targetHeight-G.player.height)*Math.min(1,dt*12);
}
function tx(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;const body=t.targetType!=='drone'&&humanRegions(t).find(q=>q.part==='body');if(body)return body.x;const p=Aim3D.projectPoint(t.world3d.position,cameraOpts());return p&&p.visible?p.x:NaN;}
function ty(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;const body=t.targetType!=='drone'&&humanRegions(t).find(q=>q.part==='body');if(body)return body.y;const p=Aim3D.projectPoint(t.world3d.position,cameraOpts());return p&&p.visible?p.y:NaN;}
function effAim() { return { x: W / 2, y: H / 2 }; }
function wrapYawPan(x) { const span=2*lookLimits().x; return ((x+span/2)%span+span)%span-span/2; }
function clampView() { if (!G.view) return; const L = lookLimits(); G.view.x = wrapYawPan(Number(G.view.x) || 0); G.view.y = clamp(Number(G.view.y) || 0, -L.up, L.down); }
function lookAtScreen(x, y) {
  // Build the requested screen ray in the current camera basis, then solve the absolute yaw/pitch.
  const o = cameraOpts(), yaw = o.yaw * Math.PI / 180, pitch = o.pitch * Math.PI / 180;
  const dx = Number(x) - W / 2, dy = Number(y) - H / 2;
  if (!Number.isFinite(dx) || !Number.isFinite(dy)) return;
  // When the requested screen point is an active 3D target, aim from its world-space position directly.
  const matched = G.targets.find(t => {
    if (!t.world3d || t.st === 'out') return false;
    const px = tx(t), py = ty(t);
    return Number.isFinite(px) && Number.isFinite(py) && Math.abs(px - Number(x)) < .5 && Math.abs(py - Number(y)) < .5;
  });
  if (matched) {
    const p = (matched.targetType!=='drone'&&humanRegions(matched).find(q=>q.part==='body')?.position)||matched.world3d.position, player = o.player || {};
    const vx = p[0] - (player.x || 0), vy = p[1] - ((player.height || 1.7) + (player.jumpY || 0)), vz = p[2] - (7 + (player.z || 0));
    const desiredYaw = Math.atan2(vx, -vz) * 180 / Math.PI;
    const desiredPitch = Math.atan2(vy, Math.hypot(vx, vz)) * 180 / Math.PI;
    G.view.x = desiredYaw * pixelsPerDegree();
    G.view.y = -desiredPitch * H / 55;
    clampView(); G.aim.x = W / 2; G.aim.y = H / 2;
    return;
  }
  const focal = W / (2 * Math.tan(o.fov * Math.PI / 360));
  const L = lookLimits();
  // 2026-12-16: 外部呼び出し・テストフックから極端な有限座標が渡された場合も、
  // 巨大値を通常の透視レイ計算へ流さず視点上下限へ安全に丸める。通常座標では後続のレイ計算を使う。
  if (Math.abs(dx) > focal * 1e6 && Math.abs(dy) > focal * 1e6) {
    G.view.x = Math.sign(dx) * L.x;
    G.view.y = dy > 0 ? L.down : -L.up;
    clampView(); G.aim.x = W / 2; G.aim.y = H / 2;
    return;
  }
  const forward = [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)];
  const right = [Math.cos(yaw), 0, Math.sin(yaw)];
  const up = [-Math.sin(yaw) * Math.sin(pitch), Math.cos(pitch), Math.cos(yaw) * Math.sin(pitch)];
  const ray = forward.map((v, i) => v + right[i] * dx / focal - up[i] * dy / focal);
  const desiredYaw = Math.atan2(ray[0], -ray[2]) * 180 / Math.PI;
  const desiredPitch = Math.atan2(ray[1], Math.hypot(ray[0], ray[2])) * 180 / Math.PI;
  G.view.x = desiredYaw * pixelsPerDegree();
  G.view.y = -desiredPitch * H / 55;
  clampView();
  G.aim.x = W / 2; G.aim.y = H / 2;
} // 指定位置を中央へ（透視投影に合わせて相対角度へ変換）
function activeTargets() { return G.targets.filter(t => t.st !== 'out'); }
function activeGroundTargets() { return activeTargets().filter(t=>t.targetType!=='drone'); }
function activeDroneTargets() { return activeTargets().filter(t=>t.targetType==='drone'); }

// 標的は視点ではなく、開始地点を基準にした前方の固定レーンから生成する。
function pickWorldSpawn(cam, weapon, rn) {
  const bounds=areaBounds(), laneHalf=bounds.x1-bounds.x0>0?(bounds.x1-bounds.x0)/2+6:14;
  const distance=rand(Math.max(weapon.range[0],(bounds.z1-bounds.z0)/2+2),weapon.range[1]);
  const x=G.player.originX+rand(-laneHalf,laneHalf);
  const z=7+G.player.originZ-distance;
  const point=[x,1.38+rand(-.12,.12),z];
  return {point,distance:Math.hypot(x-cam.player.x,z-(7+cam.player.z))};
}
function targetGroundY(x,z){return-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);}
function horizontalTargetRange(point) {
  const width=(MOVE_AREA[C.area]||MOVE_AREA.standard).width;
  return 2*Math.max(0,(width+12)/2-Math.abs(point[0]-G.player.originX));
}
function targetMoveRange(point,type) {
  const horizontal=horizontalTargetRange(point);
  if(type==='h'||type==='hv')return horizontal;
  return Math.min(1.5,Math.hypot(point[0]-G.player.originX,point[2]-(7+G.player.originZ))*.12);
}
function spawnTarget(opts) {
  const p = params();
  if(!Aim3D?.supported)return null;
  const isDrone=opts?.targetType==='drone';
  const selectedMove=!isDrone?C.move:'none';
  const droneSpeed=Math.max(2.1,p.speed*4);
  const t={id:++TID,targetType:isDrone?'drone':'ground',moveType:isDrone?null:selectedMove,trackHp:C.mode==='tracking'?TRACKING_HP:null,trackHpMax:C.mode==='tracking'?TRACKING_HP:null,rn:p.rn,st:'in',a:0,born:G.t,marks:[],phase:rand(0,6)};
  if(!isDrone)t.humanMotion={mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:G.t+rand(HUMAN_TARGET.actionTransitionMin,HUMAN_TARGET.actionTransitionMax)};
  const w=weaponInfo(), cam=cameraOpts(); let distance,point;
  {
    // 2026-12-14: Reject ground-target spawn candidates whose player-to-target ray is blocked.
    // A bounded retry keeps the spawn queue pending when every candidate is occluded.
    let attempts=0;
    do {
      ({point,distance}=pickWorldSpawn(cam,w,p.rn));
      const occlusionPoint=isDrone?point:[point[0],targetGroundY(point[0],point[2])+HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter,point[2]];
      if(isDrone||!Aim3D.isOccluded||!Aim3D.isOccluded(occlusionPoint,cam))break;
      point=null;
    } while(++attempts<12);
    if(!point)return null;
    if(isDrone){
      const b=areaBounds(),halfX=(b.x1-b.x0+12)/2,halfZ=(b.z1-b.z0+12)/2;
      const visibleHalfX=Math.min(halfX,distance*.48);
      point[0]=clamp(point[0],G.player.originX-visibleHalfX,G.player.originX+visibleHalfX);
      distance=Math.hypot(point[0]-cam.player.x,point[2]-(7+cam.player.z));
      point[1]=rand(3.8,5.0);
      t.world3d={position:point,distance,radius:.43*w.targetSize*clamp(p.rn/.075,.65,1.4)};
      const droneMode=['free','pattern','random'].includes(C.droneMove)?C.droneMove:'free';
      const path=droneMode==='random'?Array.from({length:7},(_,i)=>i===0?point.slice():[
        clamp(point[0]+rand(-halfX*.65,halfX*.65),b.x0-6,b.x1+6),rand(3.8,6.8),rand(point[2]-halfZ*.5,point[2]+halfZ*.5)
      ]):null;
      t.worldMove={mode:droneMode,pattern:C.dronePattern==='sweep'?'sweep':'orbit',origin:point.slice(),path,startedAt:G.t,phase:t.phase,phase2:rand(0,Math.PI*2),yaw:rand(0,Math.PI*2),speed:droneSpeed,rangeX:halfX,rangeZ:halfZ,rangeY:1.6};
    } else {
    point[1]=targetGroundY(point[0],point[2]);
      t.world3d={position:point,distance,radius:.35};
    if(C.mode==='tracking'){
      // 2026-12-15: トラッキングの速度を通常の地面移動標的と共通化。ドローン最低速度(2.1)より低い速度帯を使用。
      const trackingSpeed=GROUND_TARGET_SPEEDS[Math.floor(Math.random()*GROUND_TARGET_SPEEDS.length)],axis=[1,0,0];
      const trackingRange=selectedMove==='none'?Math.min(8,distance*.3):targetMoveRange(point,selectedMove);
      t.worldMove={origin:point.slice(),axis,offset:0,direction:1,range:trackingRange,speed:trackingSpeed};
    } else if(selectedMove==='h'||selectedMove==='hv'){
      const speed=GROUND_TARGET_SPEEDS[Math.floor(Math.random()*GROUND_TARGET_SPEEDS.length)];
      const direction=Math.random()<.5?-1:1;
      t.worldMove={origin:point.slice(),axis:[1,0,0],offset:0,direction,range:targetMoveRange(point,selectedMove),speed};
    }
    }
  }
  G.targets.push(t);return t;
}
function killTarget(t) { if (t.st !== 'out') { t.st = 'out'; t.a = 1; if(t.targetType!=='drone'&&(C.mode==='flick'||C.mode==='precision'))G.spawnQueued=(G.spawnQueued||0)+1; if(C.mode==='precision')G.spawnT=Math.max(G.spawnT,.2); if(C.mode==='tracking'){if(t.targetType==='drone')G.droneSpawnT=TRACKING_RESPAWN_SEC;else G.trackSpawnT=TRACKING_RESPAWN_SEC;} } }

function moveTarget(t, dt) {
  if(!t.world3d||!Aim3D?.supported)return;
  if(t.targetType==='drone'){
    const m=t.worldMove,now=G.t,phase=m.phase+now*m.speed*.24,phase2=m.phase2+now*m.speed*.16,p=t.world3d.position;
    if(m.mode==='random'){
      const segmentDuration=2.4,elapsed=Math.max(0,now-m.startedAt),segment=Math.floor(elapsed/segmentDuration)%m.path.length;
      const fraction=(elapsed%segmentDuration)/segmentDuration,eased=fraction*fraction*(3-2*fraction),from=m.path[segment],to=m.path[(segment+1)%m.path.length];
      for(let i=0;i<3;i++)p[i]=from[i]+(to[i]-from[i])*eased;
    }else if(m.mode==='pattern'&&m.pattern==='sweep'){
      p[0]=m.origin[0]+Math.sin(phase)*m.rangeX;
      p[2]=m.origin[2]+Math.sin(phase*.5)*m.rangeZ*.45;
      p[1]=m.origin[1]+Math.sin(phase*.5)*m.rangeY;
    }else{
      p[0]=m.origin[0]+Math.sin(phase)*m.rangeX*.72;
      p[2]=m.origin[2]+Math.sin(phase2)*m.rangeZ*.52;
      p[1]=m.origin[1]+Math.sin(phase*.63)+Math.sin(phase2*.7)*.45;
    }
    const b=areaBounds();p[0]=clamp(p[0],b.x0-6,b.x1+6);p[2]=clamp(p[2],m.origin[2]-m.rangeZ,m.origin[2]+m.rangeZ);p[1]=clamp(p[1],3.8,9.2);
    t.world3d.distance=Math.hypot(p[0]-G.player.x,p[2]-(7+G.player.z));return;
  }
  // 2026-12-15: ジャンプ・しゃがみは「水平移動＋動作(hv)」を選んだ地面標的だけに適用。固定・水平移動では棒立ちを維持。
  const motion=t.humanMotion;
  if(motion&&t.moveType==='hv'){
    if(motion.mode==='normal'&&G.t>=motion.nextAt){
      const roll=Math.random();
      if(roll<.5){motion.mode='jump';motion.duration=HUMAN_TARGET.jumpDuration;motion.elapsed=0;motion.crouchBlend=0;}
      else {motion.mode='crouch';motion.duration=HUMAN_TARGET.crouchDuration;motion.elapsed=0;motion.crouchBlend=0;}
    }
    if(motion.mode!=='normal'){
      motion.elapsed=Math.min(motion.duration,motion.elapsed+dt);
      const q=clamp(motion.elapsed/Math.max(.001,motion.duration),0,1);
      if(motion.mode==='jump')motion.offset=HUMAN_TARGET.jumpHeight*Math.sin(Math.PI*q);
      else {const blend=q<.2?clamp((q/.2)**2*(3-2*q/.2),0,1):q>.8?clamp(((1-q)/.2)**2*(3-2*(1-q)/.2),0,1):1;motion.crouchBlend=blend;}
      if(q>=1){motion.mode='normal';motion.offset=0;motion.crouchBlend=0;motion.nextAt=G.t+rand(HUMAN_TARGET.actionTransitionMin,HUMAN_TARGET.actionTransitionMax);}
    }
  }
  if(t.worldMove&&t.world3d&&Aim3D.projectPoint){
    const m=t.worldMove,limit=m.range/2,oldOffset=m.offset,oldDirection=m.direction;m.offset+=m.direction*m.speed*dt;
    if(m.offset>limit){m.offset=limit-(m.offset-limit);m.direction=-1;}else if(m.offset< -limit){m.offset=-limit+(-limit-m.offset);m.direction=1;}
    m.offset=clamp(m.offset,-limit,limit);
    for(let i=0;i<3;i++)t.world3d.position[i]=m.origin[i]+m.axis[i]*m.offset;
    const cam=cameraOpts();
    if(Aim3D.isOccluded&&Aim3D.isOccluded(t.world3d.position,cam)){
      m.offset=oldOffset;m.direction=-oldDirection;
      for(let i=0;i<3;i++)t.world3d.position[i]=m.origin[i]+m.axis[i]*m.offset;
    }
    // Clearance is anchored to the session origin, not the moving camera.
    const beforeX=t.world3d.position[0],beforeZ=t.world3d.position[2],outside=keepTargetOutsideMoveArea(t.world3d.position,cam);m.origin[0]+=outside.x-beforeX;m.origin[2]+=outside.z-beforeZ;
    t.world3d.distance=Math.hypot(t.world3d.position[0]-cam.player.x,t.world3d.position[2]-(7+cam.player.z));
    let projected=Aim3D.projectPoint(t.world3d.position,cam);
    if(projected&&projected.visible){
      // 2026-12-14: Target overlap is permitted by the confirmed specification.
      // The former world-space collision reversal is retained as commented history:
      // overlapping targets must not push, reverse, jitter, or alter each other's paths.
    }
    return;
  }
}

/* ---- セッション管理 ---- */
function condKey(c) { return [c.mode, c.diff, c.move, c.freq, c.time, c.area || 'standard'].join('|'); }
function requestFullscreen() {
  if (window.__aimTestMode || !document.fullscreenEnabled || document.fullscreenElement || !document.documentElement.requestFullscreen) return;
  try { const fs=document.documentElement.requestFullscreen(); if(fs&&fs.catch)fs.catch(()=>{}); } catch (e) { }
}
function startSession() {
  audioInit();
  G.gameMode='aim'; G.Z=null; $('hud').classList.remove('zm'); $('zdmg').style.opacity=0; // AIM練習はゾンビ状態を持たない
  G.keys=Object.create(null); G.player.x=G.player.originX=0; G.player.z=G.player.originZ=0; G.player.height=1.7; G.player.jumpY=0; G.player.vy=0; G.player.grounded=true;
  G.stats = newStats(); G.targets = []; G.tracers=[]; G.explosions=[]; G.deathFx=[]; G.powerFx=[]; G.inspectT=0; G.t = 0; G.cd = 3; G.cool = 0; G.triggerHeld = false; G.ads = 0; G.adsWanted = false; G.reloadT = 0; G.ammo = weaponInfo().mag; G.rec = 0; G.shake = 0; G.flash = 0; G.spawnT = 0; G.trackSpawnT=0; G.droneSpawnT=0; G.spawnQueued=0; G.lastSpawn = null;
  G.limit = Number(C.time) || 60; G.paused = false; G.phase = 'countdown'; G.rs = 'wait'; G.rWait = 0; G.cueTimer = 0; G.lastCount = 4;
  G.aim.x = W / 2; G.aim.y = H / 2; G.view.x = 0; G.view.y = 0;
  ['menu', 'settings', 'pause', 'result'].forEach(id => $(id).classList.add('hidden'));
  $('hud').classList.remove('hidden'); $('cue').classList.remove('hidden');
  requestLock();
  requestFullscreen();
  updateHUD(); startLoop(); cv.focus();
}
function beginRun() {
  G.phase = 'running'; G.t = 0; SFX.start(); setCue('開始', 0.7);
  if (G.gameMode === 'zombie') return; // ゾンビモードのスポーンは updateZombieMode() が管理する
  if (C.mode === 'flick') {
    G.spawnT = 0;
    const p = params();
    G.spawnQueued = p.max;
    while (G.spawnQueued > 0 && activeGroundTargets().length < p.max) {
      if (spawnTarget({})) G.spawnQueued--;
      else break; // failed spawn remains queued and is retried by update()
    }
  }
  if (C.mode === 'tracking') spawnTarget({});
  if (C.mode === 'precision') G.spawnQueued = params().max;
  if (C.mode === 'reaction') { G.rs = 'wait'; G.rWait = rand(1.0, 2.6); }
}
function setCue(text, secs, small) { const c = $('cue'); c.textContent = text; c.classList.toggle('sm', !!small); c.classList.toggle('hidden', !text); G.cueTimer = secs || 0; }

/* ============ ゾンビモード（ロジックは zombieMode.js。ここは本体との接続） ============ */
function zombieEnv() {
  // ワールド座標: x = player.x、z = 7 + player.z（renderer3d.js の basis() と同じ規約）
  return {
    groundY: targetGroundY,
    isBlocked: (x, z, r) => !!(Aim3D?.isPlayerBlocked && Aim3D.isPlayerBlocked(x, z, r)),
    player: { x: G.player.x, z: 7 + G.player.z, jumpY: G.player.jumpY, height: G.player.height }
  };
}
function startZombieSession() {
  audioInit();
  G.gameMode = 'zombie'; G.Z = null; G.zOfferShown = null; G.powerFx = []; hideZombieSkills();
  resetZombieGear(); G.ambT = 6; G.boltT = 4; G.bolt = 0; G.breachT = 0; G.woodT = 0;
  G.keys = Object.create(null); G.player.x = G.player.originX = 0; G.player.z = G.player.originZ = 0; G.player.height = 1.7; G.player.jumpY = 0; G.player.vy = 0; G.player.grounded = true;
  G.stats = newStats(); G.targets = []; G.tracers = []; G.explosions = []; G.deathFx = []; G.inspectT = 0; G.t = 0; G.cd = 3; G.cool = 0; G.triggerHeld = false; G.ads = 0; G.adsWanted = false; G.reloadT = 0; G.ammo = weaponInfo().mag; G.rec = 0; G.shake = 0; G.flash = 0; G.spawnT = 0; G.trackSpawnT = 0; G.droneSpawnT = 0; G.spawnQueued = 0; G.lastSpawn = null;
  G.limit = Infinity; G.paused = false; G.phase = 'countdown'; G.rs = 'idle'; G.rWait = 0; G.cueTimer = 0; G.lastCount = 4;
  G.aim.x = W / 2; G.aim.y = H / 2; G.view.x = 0; G.view.y = 0;
  G.Z = ZombieMode.createState({ cx: G.player.originX, cz: 7 + G.player.originZ, difficulty: ZC.difficulty, maxAlive: ZC.maxAlive, maxWave: ZC.maxWave, noReload: !S.reload });
  ['menu', 'settings', 'pause', 'result', 'zresult'].forEach(id => $(id).classList.add('hidden'));
  $('hud').classList.add('zm'); $('hud').classList.remove('hidden'); $('cue').classList.remove('hidden'); $('zdmg').style.opacity = 0;
  requestLock();
  requestFullscreen();
  updateHUD(); startLoop(); cv.focus();
}
function updateZombieMode(dt) {
  const Zs = G.Z;
  if (!Zs || Zs.phase === 'gameOver' || G.phase !== 'running') return;
  const env = zombieEnv();
  env.rng = Math.random;
  updateZombieAmbience(Zs, dt);
  const alerted = Zs.hordeAlertT > 0;
  ZombieMode.updateSpawning(Zs, G.targets, dt, env, Math.random);
  if (!alerted && Zs.hordeAlertT > 0) SFX.warn(); // 大群イベントの警告音
  const r = ZombieMode.stepZombies(Zs, G.targets, dt, env);
  if (r.intrusions || r.sources.length) { SFX.hurt(); G.shake = Math.max(G.shake, 1); for (const s of r.sources) Zs.hitDirs.push({ x: s[0], z: s[1], life: 1.3 }); }
  for (const b of r.booms) { addExplosion(b.position, b.radius); SFX.boom(); const d = Math.hypot(b.position[0] - G.player.x, b.position[2] - (7 + G.player.z)); G.shake = Math.max(G.shake, clamp(2.4 - d / 8, .4, 2)); }
  zombieKillEffects(r);
  if (r.drillWarns) SFX.warn(); // ドリルの予告
  if (r.drillShots) SFX.toss();
  G.woodT = Math.max(0, G.woodT - dt); G.breachT = Math.max(0, G.breachT - dt);
  if (r.fenceHits.length && G.woodT === 0) { SFX.wood(); G.woodT = .3; }
  if (r.breaks.length) { SFX.breach(); G.breachT = 2.5; G.shake = Math.max(G.shake, 1.4); }
  for (const h of Zs.hitDirs) h.life -= dt;
  Zs.hitDirs = Zs.hitDirs.filter(h => h.life > 0);
  if (r.revived) { addPowerFx('phoenix', [G.player.x, 0, 7 + G.player.z], 1.8, { forward: Aim3D.cameraInfo(cameraOpts()).direction }); SFX.start(); }
  if (r.gameOverNow) endZombieSession();
}
// 1発（ショットガンは全ペレット）につき、同じゾンビへは最も重い部位（頭>胴体>四肢）で1回だけダメージを与える。
const ZPART_RANK = { head: 3, body: 2, limb: 1 };
function addPowerFx(type, position, life, extra) {
  G.powerFx.push({ type, position: [position[0], position[1], position[2]], life, maxLife: life, ...extra });
  G.powerFx.splice(0, Math.max(0, G.powerFx.length - 24));
}
function applyZombieDamage(contacts) {
  const wid = activeWeaponId(), best = new Map();
  let crit = false;
  for (const c of contacts) {
    if (c.t.targetType !== 'zombie') continue;
    const cur = best.get(c.t);
    if (!cur || ZPART_RANK[c.part] > ZPART_RANK[cur]) best.set(c.t, c.part);
  }
  for (const [t, part] of best) {
    const res = ZombieMode.shootZombie(G.Z, G.targets, t, part, wid, Math.random);
    if (res.crit) crit = true;
    const tp = t.world3d.position;
    if (res.helmet) { G.helmetBroke = true; SFX.clank(); }
    if (res.applied && t.boss && t.bossPhase === 3) SFX.clank(); // 硬化した装甲に当たる音
    if (res.applied && (ZombieMode.upLevel(G.Z, 'frost') || ZombieMode.upLevel(G.Z, 'g_absolute'))) addPowerFx('frost', [tp[0], tp[1] + 1.1, tp[2]], .6);
    if (res.playerHit) { SFX.hurt(); G.shake = Math.max(G.shake, 1.2); G.Z.hitDirs.push({ x: res.playerHit[0], z: res.playerHit[1], life: 1.3 }); }
    zombieKillEffects(res);
  }
  return crit;
}
// 手榴弾・爆発型の爆発（光る火球と、光らない煙の2層）
function addExplosion(position, radius) { addPowerFx('grenade', position, 1.5, { radius }); addPowerFx('grenadeSmoke', position, 1.9, { radius }); }
// 撃破・爆発の演出（射撃・手榴弾・自爆で共通）
function zombieKillEffects(res) {
  const drain = ZombieMode.upLevel(G.Z, 'drain') || ZombieMode.upLevel(G.Z, 'g_vampire');
  for (const k of res.killed) {
    const q = k.world3d.position;
    SFX.count(); G.deathFx.push({ position: [q[0], q[1] + 1, q[2]], life: 4.5, maxLife: 4.5 });
    if (drain) addPowerFx('drain', [q[0], q[1] + 1.1, q[2]], 1, { to: [G.player.x, 1.1, 7 + G.player.z] });
  }
  for (const b of res.blasts) addPowerFx('blast', b, .8, { radius: ZombieMode.UP.blastRadius });
  for (const b of res.bombs) { addExplosion([b[0], b[1] + .6, b[2]], ZombieMode.CFG.types.bomber.radius); SFX.boom(); G.shake = Math.max(G.shake, 1.2); }
}
// 選択を確定した後: 弾を込め直して操作へ戻る
function afterZombieChoice() {
  G.zAmmo = [null, null]; G.reloadT = 0; G.ammo = weaponInfo().mag; SFX.count(); updateHUD();
  if (!zPicking()) { requestLock(); cv.focus(); }
  return true;
}
function chooseZombieUpgrade(i) {
  if (G.phase !== 'running' || G.paused || !G.Z || !ZombieMode.chooseUpgrade(G.Z, i)) return false;
  return afterZombieChoice();
}
function chooseZombieFence(i) {
  if (G.phase !== 'running' || G.paused || !G.Z || !ZombieMode.chooseFence(G.Z, i)) return false;
  return afterZombieChoice();
}
function rerollZombieOffer() {
  if (G.phase !== 'running' || G.paused || !G.Z || !ZombieMode.reroll(G.Z, Math.random)) return false;
  SFX.swap(); updateHUD(); return true;
}
/* ---- 主武器・副武器と手榴弾 ---- */
function resetZombieGear() { G.zSlot = 0; G.zAmmo = [null, null]; G.throwT = 0; G.swapAt = 0; }
function switchWeapon(slot) {
  if (G.gameMode !== 'zombie' || !G.Z || G.phase !== 'running' || G.paused || zPicking() || slot === G.zSlot) return false;
  G.zAmmo[G.zSlot] = G.ammo; G.zSlot = slot; G.reloadT = 0; G.triggerHeld = false;
  G.ammo = G.zAmmo[slot] == null ? weaponInfo().mag : G.zAmmo[slot];
  G.cool = Math.max(G.cool, .35); G.rec = 0; G.throwT = .35; SFX.swap(); updateHUD(); return true;
}
function throwZombieGrenade() {
  if (G.gameMode !== 'zombie' || !G.Z || G.phase !== 'running' || G.paused || zPicking()) return false;
  const cam = cameraOpts(), dir = Aim3D.cameraInfo(cam).direction, origin = Aim3D.pointFromScreen(W / 2, H / 2, .6, cam);
  if (!ZombieMode.throwGrenade(G.Z, origin, dir)) return false;
  G.throwT = .45; G.cool = Math.max(G.cool, .45); SFX.toss(); updateHUD(); return true;
}
/* ---- 天候と時間の演出 ---- */
function updateZombieAmbience(Zs, dt) {
  const stage = ZombieMode.weatherStage(Zs);
  G.throwT = Math.max(0, G.throwT - dt); G.bolt = Math.max(0, G.bolt - dt);
  if (stage >= 2 && (G.ambT -= dt) <= 0) { SFX.moan(); G.ambT = [8, 7, 5, 3.5][stage - 2] + Math.random() * 3; }
  if (stage === 4 && (G.boltT -= dt) <= 0) { G.bolt = .5; SFX.thunder(); G.boltT = 6 + Math.random() * 8; }
}
function renderZombieWeather(stage) {
  const rain = $('zRain'), mood = $('zMood');
  const moodBg = stage === 5 ? 'radial-gradient(circle at center,transparent 35%,rgba(90,0,10,.75) 100%)' : 'radial-gradient(circle at center,transparent 45%,rgba(0,0,8,.8) 100%)';
  if (mood.dataset.stage !== String(stage)) { mood.dataset.stage = String(stage); mood.style.background = moodBg; }
  mood.style.opacity = [0, .25, .45, .65, .7][stage - 1] || 0;
  $('zBolt').style.opacity = stage === 4 ? (G.bolt > .38 || (G.bolt > .2 && G.bolt < .28) ? .55 : 0) : 0;
  const drops = [0, 0, 170, 320, 70][stage - 1] || 0;
  rain.style.display = drops ? 'block' : 'none';
  if (!drops) return;
  if (rain.width !== W || rain.height !== H) { rain.width = W; rain.height = H; }
  const c = rain.getContext('2d'), t = G.t, embers = stage === 5;
  c.clearRect(0, 0, W, H);
  c.strokeStyle = 'rgba(175,195,225,.38)'; c.fillStyle = 'rgba(255,60,35,.7)'; c.lineWidth = 1; c.beginPath();
  for (let i = 0; i < drops; i++) {
    const rx = (i * 0.61803398875) % 1, ry = (i * 0.41421356237) % 1, fast = 1 + (i % 5) * .12;
    if (embers) c.fillRect((rx * W + Math.sin(t + i) * 30) % W, H - ((ry * H + t * 40 * fast) % H), 2.5, 2.5); // 赤い月の夜は赤い灰が舞い上がる
    else { const x = (rx * (W + 120) - t * 90) % (W + 120), y = (ry * H + t * 900 * fast) % H; c.moveTo(x < 0 ? x + W + 120 : x, y); c.lineTo((x < 0 ? x + W + 120 : x) - 3, y + 22); }
  }
  c.stroke();
}
function hideZombieWeather() { $('zRain').style.display = 'none'; $('zMood').style.opacity = 0; $('zBolt').style.opacity = 0; }
// 強化のアイコン（24x24の線画）
const ZICONS = {
  power: '<path d="M12 3l7 8h-4v4H9v-4H5z"/><path d="M9 19h6"/>',
  slayer: '<path d="M4 7l4 4 4-7 4 7 4-4-2 12H6z"/>',
  crit: '<circle cx="12" cy="12" r="7"/><path d="M12 2v6M12 16v6M2 12h6M16 12h6"/>',
  vital: '<path d="M12 20C5 15 3 11 4 8c1-4 6-4 8-1 2-3 7-3 8 1 1 3-1 7-8 12z"/><path d="M12 9v6M9 12h6"/>',
  armor: '<path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/>',
  blast: '<path d="M12 2l2 6 6-3-3 6 5 3-6 1 2 6-6-4-5 5 1-7-5-2 6-2-2-6 5 4z"/>',
  drain: '<path d="M12 3s7 8 7 12a7 7 0 0 1-14 0c0-4 7-12 7-12z"/><path d="M9 15a3 3 0 0 0 3 3"/>',
  frost: '<path d="M12 2v20M3 7l18 10M3 17L21 7M9 4l3 3 3-3M9 20l3-3 3 3"/>',
  reload: '<path d="M20 12a8 8 0 1 1-3-6"/><path d="M18 2v5h-5"/>',
  mag: '<path d="M7 3h10l-1 18H8z"/><path d="M9 8h6M9 12h6M9 16h6"/>',
  phoenix: '<path d="M12 21c-4 0-6-3-6-6 0-4 4-6 5-12 3 3 3 6 2 8 2 0 3-2 3-3 2 2 3 4 3 7 0 3-3 6-7 6z"/><path d="M12 21c-2-1-2-4 0-6 2 2 2 5 0 6z"/>'
};
// レアスキルは元になる強化のアイコンを金色で表示する
const ZICON_ALIAS = { g_overdrive: 'power', g_fortress: 'armor', g_absolute: 'frost', g_vampire: 'drain', g_arsenal: 'mag', g_bomber: 'blast', g_pierce: 'crit', g_steel: 'armor' };
const zIcon = id => '<svg class="zic" viewBox="0 0 24 24" aria-hidden="true">' + ZICONS[ZICON_ALIAS[id] || id] + '</svg>';
const zPicking = () => G.gameMode === 'zombie' && !!(G.Z && (G.Z.offer || G.Z.fenceChoice));
const ZFENCE_CARDS = Object.freeze([['修理', '4辺すべての耐久を全回復する', 'vital'], ['補強', '最大耐久を+60し、その分だけ回復する（壊れた辺も立て直る）', 'armor']]);
function hideZombieSkills() { ['zSkills', 'zTip', 'zdim'].forEach(id => $(id).classList.remove('on')); }
// 画面左下の取得済みアイコン。内容が変わったときだけ作り直す。
function updateZombieSkills(Zs) {
  const host = $('zSkills'), owned = ZombieMode.ALL_UPGRADES.filter(u => ZombieMode.upLevel(Zs, u.id));
  const sig = owned.map(u => u.id + ZombieMode.upLevel(Zs, u.id)).join();
  if (host.dataset.sig !== sig) {
    host.dataset.sig = sig; $('zTip').classList.remove('on');
    host.innerHTML = owned.map(u => '<i data-id="' + u.id + '"' + (u.rare ? ' class="rare"' : '') + '>' + zIcon(u.id) + (u.max > 1 ? '<b>' + ZombieMode.upLevel(Zs, u.id) + '</b>' : '') + '</i>').join('');
  }
  host.classList.add('on');
}
$('zSkills').addEventListener('mouseover', e => {
  const el = e.target.closest('i[data-id]'), tip = $('zTip');
  if (!el) return;
  const u = ZombieMode.ALL_UPGRADES.find(v => v.id === el.dataset.id), r = el.getBoundingClientRect();
  tip.innerHTML = '<b>' + u.name + '</b>　Lv ' + ZombieMode.upLevel(G.Z, u.id) + ' / ' + u.max + '<br>' + u.desc;
  tip.style.left = r.left + 'px'; tip.style.bottom = (window.innerHeight - r.top + 8) + 'px'; tip.classList.add('on');
});
$('zSkills').addEventListener('mouseout', () => $('zTip').classList.remove('on'));
// 選択カードは内容が変わったときだけ作り直す（毎フレーム作り直すとクリックできないため）。
function updateZombieUpgrades(Zs) {
  const host = $('zup'), offer = Zs.offer, view = offer || (Zs.fenceChoice ? ZFENCE_CARDS : null);
  if (G.zOfferShown !== view) {
    G.zOfferShown = view;
    if (view) { releaseLock(); clearInput(); } // 視点と操作を止め、マウスカーソルで選べるようにする
    if (offer) host.innerHTML = offer.map((id, i) => {
      const u = ZombieMode.ALL_UPGRADES.find(v => v.id === id);
      return '<button data-up="' + i + '"' + (u.rare ? ' class="rare"' : '') + '><span class="kb">' + (i + 1) + '</span>' + zIcon(id) + '<b>' + u.name + '</b><span>' + u.desc + '</span><small>' + (u.rare ? '★ レアスキル ★' : 'Lv ' + ZombieMode.upLevel(Zs, id) + ' → ' + (ZombieMode.upLevel(Zs, id) + 1) + ' / ' + u.max) + '</small></button>';
    }).join('') + '<button id="zReroll"' + (Zs.rerolls > 0 ? '' : ' disabled') + '><span class="kb">F</span><span>引き直し（残り ' + Zs.rerolls + ' 回・1ゲームで1回）</span></button>';
    else host.innerHTML = view ? view.map((c, i) => '<button data-fence="' + i + '"><span class="kb">' + (i + 1) + '</span>' + zIcon(c[2]) + '<b>柵を' + c[0] + '</b><span>' + c[1] + '</span></button>').join('') : '';
  }
  host.classList.toggle('on', !!view);
  $('zdim').classList.toggle('on', !!view);
  updateZombieSkills(Zs);
  const list = zombieUpgradeText(Zs);
  if ($('zUpList').textContent !== list) $('zUpList').textContent = list;
}
// 画面の縁の発光: 不死鳥を最優先し、次に吸血・氷結。
function updateZombieScreenFx() {
  const el = $('zfx'), list = G.powerFx, e = ['phoenix', 'drain', 'frost'].map(type => list.filter(v => v.type === type).pop()).find(Boolean);
  el.className = e ? e.type : '';
  el.style.opacity = e ? (e.life / e.maxLife).toFixed(2) : 0;
}
function zombieUpgradeText(Zs) {
  return ZombieMode.ALL_UPGRADES.filter(u => ZombieMode.upLevel(Zs, u.id)).map(u => u.name + (u.max > 1 ? ' Lv' + ZombieMode.upLevel(Zs, u.id) : '')).join('／');
}
$('zup').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.id === 'zReroll') rerollZombieOffer();
  else if (b.dataset.fence != null) chooseZombieFence(Number(b.dataset.fence));
  else chooseZombieUpgrade(Number(b.dataset.up));
});
function loadZombieHist() { try { return ZombieMode.sanitizeHistory(JSON.parse(localStorage.getItem(ZombieMode.KEY_HISTORY))); } catch (e) { return []; } }
function saveZombieHist(h) { try { localStorage.setItem(ZombieMode.KEY_HISTORY, JSON.stringify(h.slice(-ZombieMode.HISTORY_LIMIT))); } catch (e) { } }
function endZombieSession() {
  if (G.phase === 'gameOver') return; // 二重実行を防ぐ（状態遷移は一度だけ）
  G.phase = 'gameOver'; G.triggerHeld = false; G.adsWanted = false; G.ads = 0; stopLoop(); setCue('', 0); SFX.over();
  releaseLock();
  const rec = ZombieMode.makeRecord(G.Z, G.stats, ZC); G.lastZ = rec;
  const h = loadZombieHist(), prevBest = h.length ? Math.max(...h.map(x => x.survival)) : null;
  h.push(rec); saveZombieHist(h);
  $('hud').classList.add('hidden'); $('zdmg').style.opacity = 0; $('zarrows').replaceChildren(); $('zwave').classList.remove('on'); $('zboss').classList.remove('on'); $('zup').classList.remove('on'); $('zfx').style.opacity = 0; hideZombieSkills();
  showZombieResult(rec, prevBest);
}
const ZW_NAME = { handgun: 'ハンドガン', smg: 'サブマシンガン', assault: 'アサルトライフル', shotgun: 'ショットガン', sniper: 'スナイパーライフル' };
function showZombieResult(r, prevBest) {
  const cl = !!(G.Z && G.Z.cleared); $('zrTitle').textContent = cl ? 'GAME CLEAR' : 'GAME OVER'; $('zrTitle').style.color = cl ? '#ffe45e' : '#e0705a';
  $('zrCfg').textContent = 'マップ: ' + ZombieMode.MAPS[ZC.map] + '／武器: ' + ZW_NAME[r.weapon] /* weapon は sanitizeRecord で検証済みのため常にZW_NAMEに存在 */ + '＋' + ZW_NAME[ZC.subWeapon] + '／難易度: ' + DIFF_NAME[r.difficulty] + '／開始時の出現数: ' + ZC.maxAlive + '体／最大ウェーブ: ' + (ZC.maxWave ? ZC.maxWave : 'エンドレス');
  const rows = [['到達ウェーブ', r.wave], ['撃破数', r.kills], ['生存時間', r.survival.toFixed(1) + ' 秒'], ['被ダメージ', r.damageCount + ' 回 / 合計 ' + r.damageTaken.toFixed(0)], ['射撃数', r.shots], ['命中率', r.shots ? r.acc.toFixed(1) + '%' : '-'], ['獲得した強化', (G.Z && zombieUpgradeText(G.Z)) || 'なし']];
  $('zrTable').innerHTML = rows.map(x => '<tr><td>' + x[0] + '</td><td class="n"><b>' + x[1] + '</b></td></tr>').join('');
  $('zrBest').textContent = prevBest == null ? '初めての記録です。' : r.survival > prevBest ? '生存時間の自己ベストを更新しました（前回最高 ' + prevBest.toFixed(1) + ' 秒）。' : '生存時間の自己ベスト: ' + prevBest.toFixed(1) + ' 秒';
  $('zresult').classList.remove('hidden');
}
// 画面外の敵の方向と、直近の被弾方向を画面上の矢印で示す（FPS定番の被弾インジケータ）。矢印は画面中心の周りに配置。
const ZARROW_MAX = 20;
function updateZombieArrows(Zs) {
  const host = $('zarrows'), cam = cameraOpts(), R = Math.min(W, H) * 0.36, items = [];
  for (const t of G.targets) {
    if (t.targetType !== 'zombie' || t.dead || t.st === 'out') continue;
    const p = t.world3d.position, pr = Aim3D.projectPoint([p[0], p[1] + 1, p[2]], cam);
    if (pr.depth > 0.05 && pr.x >= 0 && pr.x <= W && pr.y >= 0 && pr.y <= H) continue; // 画面内にいる敵は矢印不要
    items.push({ b: Aim3D.bearing(p, cam), cls: t.state === 'attack' ? 'atk' : '', op: clamp(1.15 - t.world3d.distance / 25, 0.35, 1) });
  }
  if (Zs.hordeAlertT > 0) { // 大群が来る方向を大きな矢印で示す（画面内の向きでも表示する）
    const b = Aim3D.bearing([Zs.yard.cx + Math.cos(Zs.hordeAngle) * 16, 0, Zs.yard.cz + Math.sin(Zs.hordeAngle) * 16], cam), blink = 0.55 + 0.45 * Math.abs(Math.sin(Zs.hordeAlertT * 6));
    for (const d of [-0.16, 0, 0.16]) items.unshift({ b: b + d, cls: 'horde', op: blink, big: true });
  }
  for (const h of Zs.hitDirs) items.push({ b: Aim3D.bearing([h.x, 0, h.z], cam), cls: 'dmg', op: clamp(h.life / 0.6, 0, 1), big: true });
  while (host.children.length < Math.min(items.length, ZARROW_MAX)) host.appendChild(document.createElement('i'));
  for (let i = 0; i < host.children.length; i++) {
    const el = host.children[i], it = items[i];
    if (!it || i >= ZARROW_MAX) { el.style.display = 'none'; continue; }
    const r = it.cls === 'horde' ? Math.min(R * 0.86, H / 2 - 148) : R * (it.big ? 1.12 : 1); // 大群の矢印は上部のHP表示に重ならない内側へ
    el.style.display = 'block'; el.className = it.cls; el.style.opacity = it.op;
    el.style.transform = 'translate(' + (W / 2 + Math.sin(it.b) * r) + 'px,' + (H / 2 - Math.cos(it.b) * r) + 'px) rotate(' + it.b + 'rad)';
  }
}
function updateZombieHUD() {
  const Zs = G.Z; if (!Zs) return;
  updateZombieArrows(Zs);
  $('zHpNum').textContent = Math.ceil(Zs.hp) + ' / ' + Zs.maxHp;
  $('zHpFill').style.width = (Zs.hp / Zs.maxHp * 100).toFixed(1) + '%';
  $('zHud').classList.toggle('low', Zs.hp / Zs.maxHp <= .4);
  const bossWv = ZombieMode.isBossWave(Zs, Zs.wave);
  $('zRemain').textContent = Zs.breakT > 0 ? 0 : bossWv ? 'BOSS' : Math.max(0, ZombieMode.waveQuota(Zs.wave) + Zs.waveExtra - Zs.waveKills);
  { const bz = $('zboss'), B = Zs.boss, on = !!B && !B.dead && B.st !== 'out'; bz.classList.toggle('on', on);
    if (on) { bz.firstChild.textContent = 'BOSS ／ ' + ['ブルート', 'ミュータント', 'バーサーカー'][B.bossPhase - 1] + (B.bossPhase === 3 ? '【装甲硬化】' : ''); bz.classList.toggle('guard', B.bossPhase === 3); bz.lastChild.firstChild.style.width = (B.hp / B.hpMax * 100).toFixed(1) + '%'; } }
  $('zarrows').classList.toggle('b', ZC.map === 'burnt'); // 焼野原は炎と被らない水色/紫の矢印
  const wv = $('zwave'), br = Zs.breakT > 0, bn = !br && Zs.bannerT > 0; wv.classList.toggle('on', br || bn);
  const sky = ZombieMode.STAGES[ZombieMode.weatherStage(Zs) - 1];
  if (bn) { wv.firstChild.textContent = 'WAVE ' + Zs.wave; wv.lastChild.textContent = (bossWv ? 'BOSS 出現！ ' : '') + sky.time + '　' + sky.name; }
  if (br) { wv.firstChild.textContent = 'WAVE ' + Zs.clearedWave + ' CLEAR'; wv.lastChild.textContent = Zs.offer ? '強化を1つ選んでください［クリック または キー 1・2・3］' : Zs.fenceChoice ? '柵を修理するか補強するか選んでください［キー 1・2］' : ''; }
  const warn = !br && Zs.hordeAlertT > 0;
  if (warn) { wv.classList.add('on'); wv.firstChild.textContent = 'WARNING'; wv.lastChild.textContent = '大群が接近中！ 矢印の方向に注意'; }
  if (Zs.revivedT > 0 && !br) { wv.classList.add('on'); wv.firstChild.textContent = '不死鳥'; wv.lastChild.textContent = '復活しました'; }
  const breach = !br && !warn && G.breachT > 0 && !(Zs.revivedT > 0);
  if (breach) { wv.classList.add('on'); wv.firstChild.textContent = 'WARNING'; wv.lastChild.textContent = '柵が壊れた！ 侵入される'; }
  wv.classList.toggle('warn', (warn || breach) && !(Zs.revivedT > 0));
  wv.classList.toggle('pick', br && !!(Zs.offer || Zs.fenceChoice)); // 選択カードと重ならないよう見出しを小さく上へ寄せる
  $('zStage').textContent = sky.time + '　' + sky.name;
  updateZombieGear(Zs);
  updateZombieUpgrades(Zs);
  $('zWave').textContent = Zs.wave; $('zKills').textContent = Zs.kills; $('zAlive').textContent = ZombieMode.aliveCount(G.targets); $('zTime').textContent = Zs.t.toFixed(1);
  updateZombieScreenFx();
  $('zdmg').style.opacity = Math.min(1, Zs.damageFlash / .35).toFixed(2); // 被弾時に画面端を赤く点滅
  updateWeaponHUD();
}

// 右下の装備表示（主武器・副武器・手榴弾）と左上の柵の耐久図
function updateZombieGear(Zs) {
  const rows = [ZC.weapon, ZC.subWeapon].map((id, i) => {
    const sel = i === (G.zSlot || 0), mag = ZombieMode.weaponStats(Zs, WEAPONS[id]).mag, ammo = sel ? G.ammo : G.zAmmo[i] == null ? mag : G.zAmmo[i];
    return '<div' + (sel ? ' class="sel"' : '') + '>[' + (i + 1) + '] ' + ZW_NAME[id] + (S.reload ? '　' + ammo + ' / ' + mag : '') + '</div>';
  }).join('') + '<div class="nade">[G] 手榴弾 × ' + Zs.grenades + '</div>';
  const gear = $('zGear'); if (gear.dataset.sig !== rows) { gear.dataset.sig = rows; gear.innerHTML = rows; }
  const f = Zs.fence; $('zFence').style.display = f ? '' : 'none'; $('zFTop').style.display = f ? '' : 'none';
  if (!f) return;
  // 上部の柵バー: 4辺の平均。木の色が元の耐久、白い区切りより右の鉄色が補強で増えた分
  const base = ZombieMode.CFG.fenceHp, avg = f.hp.reduce((s, v) => s + v, 0) / f.hp.length, plus = f.max - base, pc = v => (v / f.max * 100).toFixed(1) + '%';
  $('zFLabel').innerHTML = '柵 ' + Math.ceil(avg) + ' / ' + f.max + (plus > 0 ? '　<b>（補強 +' + plus + '）</b>' : '');
  $('zFBase').style.width = pc(Math.min(avg, base));
  $('zFPlusBg').style.display = $('zFPlus').style.display = plus > 0 ? '' : 'none';
  $('zFPlusBg').style.left = $('zFPlus').style.left = pc(base); $('zFPlusBg').style.width = pc(plus); $('zFPlus').style.width = pc(Math.max(0, avg - base));
  const col = h => h <= 0 ? '#3a0b0b' : h / f.max > .6 ? '#7ac74f' : h / f.max > .3 ? '#e6b32e' : '#e5432d', map = $('zFenceMap');
  [map.style.borderLeftColor, map.style.borderRightColor, map.style.borderTopColor, map.style.borderBottomColor] = f.hp.map(col);
  map.style.transform = 'rotate(' + (-viewYawDegrees()) + 'deg)'; // 画面の上が常に正面になるよう回す
  const broken = f.hp.filter(h => h <= 0).length;
  $('zFenceNum').textContent = broken ? broken + '辺が倒壊' : '最弱 ' + Math.ceil(Math.min(...f.hp)) + ' / ' + f.max;
}

function update(dt) {
  if(G.phase==='running') updatePlayer(dt);
  G.ads=clamp(G.ads+(G.adsWanted?1:-1)*dt/0.12,0,1);
  if(G.reloadT>0){if(!S.reload){G.reloadT=0;G.ammo=weaponInfo().mag;}else{G.reloadT=Math.max(0,G.reloadT-dt);if(G.reloadT===0)G.ammo=weaponInfo().mag;}}
  G.rec = Math.max(0, G.rec - dt / 0.16 * 1);               // 反動は一定時間で元に戻る（フレームレート非依存）
  G.shake = Math.max(0, G.shake - dt * 7); G.flash = Math.max(0, G.flash - dt * 14);
  G.inspectT=Math.max(0,(G.inspectT||0)-dt);
  for(let i=G.tracers.length-1;i>=0;i--){G.tracers[i].life-=dt;if(G.tracers[i].life<=0)G.tracers.splice(i,1);}
  for(let i=G.explosions.length-1;i>=0;i--){G.explosions[i].life-=dt;if(G.explosions[i].life<=0)G.explosions.splice(i,1);}
  for(let i=G.deathFx.length-1;i>=0;i--){G.deathFx[i].life-=dt;if(G.deathFx[i].life<=0)G.deathFx.splice(i,1);}
  for(let i=G.powerFx.length-1;i>=0;i--){G.powerFx[i].life-=dt;if(G.powerFx[i].life<=0)G.powerFx.splice(i,1);}

  if (G.cueTimer > 0) { G.cueTimer -= dt; if (G.cueTimer <= 0 && G.phase === 'running') { if (C.mode === 'reaction' && G.rs === 'wait') setCue('待機…', 0, true); else setCue('', 0); } }
  if (G.phase === 'countdown') {
    G.cd -= dt;
    const n = Math.ceil(G.cd);
    if (n !== G.lastCount && n > 0) { G.lastCount = n; setCue('' + n, 0); SFX.count(); }
    if (G.cd <= 0) beginRun();
    animTargets(dt); return;
  }
  if (G.phase !== 'running') return;
  G.t += dt;
  if(G.droneSpawnT>0)G.droneSpawnT=Math.max(0,G.droneSpawnT-dt);
  if (G.cool > 0) { G.cool -= dt; if (G.cool <= 0) { G.cool = 0; if (G.triggerHeld && weaponInfo().automatic && G.fireMode === 'auto') fire(); } }
  animTargets(dt);
  if (G.gameMode === 'zombie') { updateZombieMode(dt); return; } // AIM練習の標的・モード進行とは完全に分離
  const p = params();
  // 旧仕様では life 経過で標的を退場させていた。現在は撃破されるまで残す。
  for (const t of G.targets) {
    if (t.st !== 'out') moveTarget(t, dt);
  }
  if (C.mode === 'flick') {
    while(G.spawnQueued>0&&activeGroundTargets().length<p.max){if(spawnTarget({}))G.spawnQueued--;else break;}
  } else if (C.mode === 'tracking') {
    const trackingTargets=activeTargets().filter(t=>t.st==='on'&&t.trackHp!=null);
    if(trackingTargets.length)G.stats.trackTotal+=dt;
    const ray=screenRay(W/2,H/2,cameraOpts());
    // A target contributes HP damage and tracking time only while the actual
    // crosshair ray intersects its visible hit geometry.
    const aimed=trackingTargets.map(t=>trackingContact(t,cameraOpts(),ray)).filter(Boolean).sort((a,b)=>a.depth-b.depth)[0];
    if(aimed){
      const t=aimed.t,remainingHp=Math.max(0,t.trackHp);
      const scoredDt=Math.min(dt,remainingHp/TRACKING_DAMAGE_PER_SEC);
      G.stats.trackT+=scoredDt;
      t.trackHp=Math.max(0,remainingHp-scoredDt*TRACKING_DAMAGE_PER_SEC);
      if(t.trackHp<=1e-8){t.trackHp=0;G.stats.trackingKills++;killTarget(t);}
    }
    if(activeGroundTargets().length===0){
      G.trackSpawnT=Math.max(0,G.trackSpawnT-dt);
      if(G.trackSpawnT===0&&!spawnTarget({}))G.trackSpawnT=.25;
    }
  } else if (C.mode === 'reaction') {
    if (G.rs === 'gap' || G.rs === 'wait') {
      if (activeTargets().length === 0) {
        G.rWait -= dt;
        if (G.rs === 'gap' && G.rWait <= 0) { G.rs = 'wait'; G.rWait = rand(1.0, 2.6); setCue('待機…', 0, true); }
        // 2026-12-14: old reaction always spawned a ground board and the drone pool added a second target; choose one class for this round.
        else if (G.rs === 'wait' && G.rWait <= 0) { const drone=C.droneEnabled&&Math.random()<.5,t=spawnTarget(drone?{targetType:'drone'}:{}); if(t){G.rs = 'live'; G.cueT = G.t; G.rFirst = false; SFX.start(); setCue('撃て！', 0.5);}else G.rWait=.25; }
      }
    }
  } else if (C.mode === 'precision') {
    if (activeGroundTargets().length < p.max && G.spawnQueued > 0) { G.spawnT -= dt; if (G.spawnT <= 0) { if(spawnTarget({}))G.spawnQueued--; G.spawnT = 0.25; } }
  }
  const droneMax=clamp(Number(C.droneMax)||1,1,5);
  // Reaction rounds choose exactly one target class at the cue; the normal drone pool stays disabled in that mode.
  if(C.droneEnabled&&C.mode!=='reaction'&&G.droneSpawnT===0)while(activeDroneTargets().length<droneMax){if(!spawnTarget({targetType:'drone'}))break;}
  if (G.t >= G.limit) endSession();
}
function animTargets(dt) {
  for (const t of G.targets) {
    if (t.st === 'in') { t.a = Math.min(1, t.a + dt / ANIM); if (t.a >= 1) t.st = 'on'; }
    else if (t.st === 'out') t.a -= dt / ANIM;
  }
  G.targets = G.targets.filter(t => !(t.st === 'out' && t.a <= 0));
}
function addPop(x,y,text){const el=$('feedback');el.textContent=text;el.classList.remove('active');void el.offsetWidth;el.classList.add('active');}

/* ---- 射撃 ---- */
function fire() {
  if (G.phase !== 'running' || G.paused) return false;
  if(S.reload&&G.reloadT>0)return false;
  if(S.reload&&G.ammo<=0){startReload();updateHUD();return false;}
  if (G.cool > 0) return false; // 射撃間隔中のクリックは先行入力として保留しない
  G.cool = weaponCooldown();
  if(S.reload)G.ammo--; const st = G.stats, e = shotAim(), pellets=weaponInfo().pellets?Array.from({length:weaponInfo().pellets-1},shotAim).concat([e]):[e];
  // 射撃演出（反動は判定後に加える）
  const kick = () => { const w=weaponInfo(); G.rec=w.recoil; if(S.shake) G.shake=Math.min(2,w.recoil); if(S.flash) G.flash=1; SFX.shot(); };
  if (C.mode === 'reaction' && G.rs === 'wait') { st.fouls++; SFX.foul(); setCue('フライング', 0.8, true); kick(); return true; } // 合図前は無効射撃
  st.shots++;
  const shotCamera=cameraOpts(),targets=G.targets.filter(t=>t.st!=='out'&&!t.dead&&t.a>=.55&&t.world3d).map(t=>{
    const body=t.targetType==='drone'?null:humanRegions(t,shotCamera).find(q=>q.part==='body'),projection=t.targetType==='drone'?Aim3D.projectPoint(t.world3d.position,shotCamera):body;
    const x=body?body.x:tx(t),y=body?body.y:ty(t),radius=body?Math.max(body.sx,body.sy):curR(t);
    return Number.isFinite(x)&&Number.isFinite(y)&&projection&&Number.isFinite(projection.depth)&&projection.depth>.05
      ?{t,x,y,depth:projection.depth,radius}:null;
  }).filter(Boolean);
  // 2026-12-15: 旧地面標的は中心円1個で命中判定していたが、頭・胴体独立判定へ置換。
  // Each pellet stops at the nearest visible body part; drones retain their existing single-volume hit test.
  const hitRegions=[];
  for(const candidate of targets){
    if(candidate.t.targetType==='drone')hitRegions.push({...candidate,part:'drone',sx:candidate.radius,sy:candidate.radius});
    else for(const region of humanRegions(candidate.t,shotCamera))hitRegions.push({...candidate,...region});
  }
  const pelletContacts=[],pierce=G.gameMode==='zombie'&&!!G.Z&&!!ZombieMode.upLevel(G.Z,'g_pierce');
  for(const pellet of pellets){
    const ray=screenRay(pellet.x,pellet.y,shotCamera);
    if(!ray)continue;
    const forwardDepth=ray.direction.reduce((sum,v,i)=>sum+v*ray.forward[i],0);
    let first=null;const behind=new Map();
    for(const candidate of hitRegions){
      const nx=(pellet.x-candidate.x)/Math.max(1,candidate.sx),ny=(pellet.y-candidate.y)/Math.max(1,candidate.sy),q=Math.hypot(nx,ny);
      // 2026-12-15: 3Dレイ交差に加え、描画投影上の部位輪郭を必須条件にする。
      // 旧判定はレイ交差だけで採用し、別部位や低ポリゴン外周への誤命中を許していた。
      if(q>1)continue;
      let hitDepth;
      if(candidate.part==='drone'){
        // 2026-12-16: 直前の共通 q>1 guard で除外済み。ドローン専用 q>1 条件は重複して到達不能。
        hitDepth=candidate.depth;
      }else{
        const distance=rayEllipsoidDistance(ray,candidate);
        if(distance==null)continue;
        hitDepth=distance*forwardDepth;
      }
      const contact={...candidate,q,d:q*Math.min(candidate.sx,candidate.sy),hitDepth,pelletX:pellet.x,pelletY:pellet.y};
      if(!first||hitDepth<first.hitDepth||(hitDepth===first.hitDepth&&q<first.q))first=contact;
      if(pierce){const prev=behind.get(candidate.t);if(!prev||hitDepth<prev.hitDepth)behind.set(candidate.t,contact);}
    }
    // 貫通弾: 最初の敵に加えて、射線上の後ろの敵にも当てる
    if(first){pelletContacts.push(first);for(const c of behind.values())if(c.t!==first.t)pelletContacts.push(c);}
  }
  // Display-only tracer segments reuse the resolved pellet ray/depth; they never participate in scoring or hit tests.
  const tracerStart=Aim3D.muzzlePoint({...shotCamera,weapon:activeWeaponId(),ads:G.ads||0,kick:S.recoil?G.rec*S.recoilAmt:0,reload:G.reloadT>0?1-G.reloadT/G.reloadDuration:0,inspect:G.inspectT>0?Math.sin(Math.PI*(1-G.inspectT/1.4)):0}),tracerCount=weaponInfo().pellets?Math.min(3,pellets.length):1;
  for(const pellet of pellets.slice(0,tracerCount)){
    const contact=pelletContacts.find(c=>c.pelletX===pellet.x&&c.pelletY===pellet.y),depth=contact?contact.hitDepth:18;
    const end=Aim3D.pointFromScreen(pellet.x,pellet.y,Math.max(.5,depth),shotCamera);
    G.tracers.push({start:tracerStart.slice(),end,life:.35,maxLife:.35});
  }
  G.tracers.splice(0,Math.max(0,G.tracers.length-30));
  const hitTargets=[...new Map(pelletContacts.map(c=>[c.t.id,c])).values()];
  const hit=hitTargets[0]||null;
  if (C.mode === 'reaction' && G.rs === 'live' && !G.rFirst) { G.rFirst = true; st.rts.push(G.t - G.cueT); }
  if (C.mode === 'precision') { // 射撃位置を最も近い地上標的に対する相対位置として記録（命中/ミス双方）
    let best=null;
    for(const candidate of targets){if(candidate.t.targetType==='drone')continue;
      const d=Math.hypot(e.x-candidate.x,e.y-candidate.y);
      if(!best||d<best.d||(d===best.d&&candidate.depth<best.depth))best={...candidate,d};
    }
    if(best&&Number.isFinite(best.radius)&&best.radius>0){
      const dx=e.x-best.x,dy=e.y-best.y;
      if(Number.isFinite(dx)&&Number.isFinite(dy))st.impacts.push({dx:dx/best.radius,dy:dy/best.radius});
    }
  }
  if (hit) {
    // 2026-12-16: 命中確定済みの各標的につき一度だけ、実際の接触ワールド座標へ爆発演出を登録。命中判定・得点には関与しない。
    if(S.hitExplosion){for(const contact of hitTargets){const position=Aim3D.pointFromScreen(contact.pelletX,contact.pelletY,Math.max(.5,contact.hitDepth),shotCamera);if(position&&position.every(Number.isFinite))G.explosions.push({position,life:.9,maxLife:.9,radius:contact.t.targetType==='drone'?1.15:1.0});}G.explosions.splice(0,Math.max(0,G.explosions.length-8));}
    G.helmetBroke=false;
    const crit=G.gameMode==='zombie'&&!!G.Z&&applyZombieDamage(pelletContacts); // 3D射線の命中結果だけがダメージの根拠
    st.hits++; // 命中数は命中した弾数ではなく、命中した射撃回数。
    let firstZone=null;
    for(const contact of hitTargets){
      const t=contact.t,r=contact.radius,q=contact.d/r;
      if(t.targetType==='zombie'){if(contact.part==='head')st.headshots++;else st.bodyHits++;if(!firstZone)firstZone={zone:contact.part==='head'?'ヘッドショット':contact.part==='limb'?'四肢':'胴体',pts:0,zombie:true};for(const c of pelletContacts.filter(v=>v.t===t)){if(t.marks.length<8)t.marks.push({position:Aim3D.pointFromScreen(c.pelletX,c.pelletY,c.depth,shotCamera)});}continue;}
      if(t.targetType!=='drone'){if(contact.part==='head')st.headshots++;else st.bodyHits++;}
      const basePts=t.targetType==='drone'?(q<=.33?150:q<=.66?100:50):contact.part==='head'?HUMAN_TARGET.headScore:HUMAN_TARGET.bodyScore,pts=basePts+(t.targetType==='drone'?50:0);
      const zone=t.targetType==='drone'?(basePts===150?'中心':basePts===100?'有効':'外周'):(contact.part==='head'?'ヘッドショット':'胴体');
      if(!firstZone)firstZone={zone,pts};
      if(C.mode!=='tracking'||t.targetType==='drone')st.score+=pts;
      st.errPct.push(q*100);st.errPx.push(contact.d);
      // 2026-12-15: 旧標的面基準の2D着弾座標は人型の部位位置に合わないため、着弾をワールド座標で保存する。
      for(const c of pelletContacts.filter(v=>v.t===t))t.marks.push({position:Aim3D.pointFromScreen(c.pelletX,c.pelletY,c.depth,shotCamera)});
      if(C.mode==='flick'||C.mode==='precision')st.rts.push(G.t-t.born);
      if(C.mode!=='tracking'||t.targetType==='drone'){
        killTarget(t);
        if(C.mode==='reaction'){G.rs='gap';G.rWait=.6;}
      }
    }
    const message=firstZone.zombie?G.helmetBroke?'兜を破壊！':(crit?'クリティカル！ ':'')+firstZone.zone:C.mode==='tracking'&&hit.t.targetType!=='drone'?'命中（追従時間で加点）':firstZone.zone+' +'+firstZone.pts;
    addPop(e.x,e.y-14,message);SFX.hit();
  } else {
    st.misses++; addPop(e.x, e.y - 14, 'ミス'); SFX.impact();
  }
  kick(); updateHUD(); return true;
}

/* ---- 終了・集計・保存 ---- */
function summarize() {
  const s = G.stats, avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
  let group = null;
  const validImpacts = s.impacts.filter(i => i && Number.isFinite(i.dx) && Number.isFinite(i.dy));
  if (validImpacts.length >= 2) { const cx = avg(validImpacts.map(i => i.dx)), cy = avg(validImpacts.map(i => i.dy)); group = avg(validImpacts.map(i => Math.hypot(i.dx - cx, i.dy - cy))) * 100; }
  const score = s.score + (C.mode === 'tracking' ? Math.round(s.trackT * TRACKING_SCORE_PER_SEC) : 0);
  return {
    ts: new Date().toISOString(), key: condKey(C), mode: C.mode, diff: C.diff, time: Number(C.time), move: C.move, freq: C.freq, area: C.area || 'standard',
    shots: s.shots, hits: s.hits, misses: s.misses, acc: s.shots ? s.hits / s.shots * 100 : 0,
    avgRt: avg(s.rts), bestRt: s.rts.length ? Math.min(...s.rts) : null, avgErrPct: avg(s.errPct), avgErrPx: avg(s.errPx),
    score, fouls: s.fouls, headshots:s.headshots||0, bodyHits:s.bodyHits||0, trackT:s.trackT, trackPct: s.trackTotal ? s.trackT / s.trackTotal * 100 : null, trackingKills:s.trackingKills||0, group
  };
}
function endSession() {
  if (G.phase === 'result') return;
  G.phase = 'result'; G.triggerHeld=false;G.adsWanted=false;G.ads=0;stopLoop(); setCue('', 0); SFX.end();
  releaseLock();
  const r = summarize(); G.last = r;
  const h = loadHist(); const prev = [...h].reverse().find(x => x.key === r.key) || null; G.prev = prev;
  h.push(r); saveHist(h);
  $('hud').classList.add('hidden'); showResult(r, prev);
}
function quitToMenu() {
  G.phase = 'menu'; G.paused = false; G.Z = null; $('hud').classList.remove('zm'); $('zdmg').style.opacity = 0; $('zarrows').replaceChildren(); $('zwave').classList.remove('on'); $('zboss').classList.remove('on'); $('zup').classList.remove('on'); $('zfx').style.opacity = 0; hideZombieSkills(); G.powerFx=[]; G.inspectT=0; G.tracers=[]; G.explosions=[]; G.deathFx=[]; clearInput(); stopLoop(); setCue('', 0); resetZombieGear(); hideZombieWeather();
  releaseLock();
  if(document.fullscreenElement&&document.exitFullscreen){const fs=document.exitFullscreen();if(fs&&fs.catch)fs.catch(()=>{});}
  ['hud', 'pause', 'result', 'zresult', 'settings'].forEach(id => $(id).classList.add('hidden')); $('cue').classList.add('hidden');
  $('menu').classList.remove('hidden'); G.targets = []; refreshMenu(); render();
}

/* ---- ループ・一時停止 ---- */
function loop(ts) { raf = requestAnimationFrame(loop); const dt = Math.min(0.05, Math.max(0, (ts - lastTs) / 1000)); lastTs = ts; update(dt); render(); updateHUD(); }
function startLoop() { if (!raf) { lastTs = performance.now(); raf = requestAnimationFrame(loop); } }
function stopLoop() { if (raf) cancelAnimationFrame(raf); raf = 0; }
function pauseGame() {
  if (G.paused || (G.phase !== 'running' && G.phase !== 'countdown')) return;
  G.paused = true; G.inspectT=0; G.keys=Object.create(null); G.triggerHeld = false; G.adsWanted=false; G.ads=0; G.pausedAt = performance.now(); stopLoop(); releaseLock();
  $('pause').classList.remove('hidden'); render();
}
function resumeGame() {
  if (!G.paused) return; G.paused = false; $('pause').classList.add('hidden'); $('settings').classList.add('hidden');
  if (!zPicking()) requestLock(); requestFullscreen(); startLoop(); cv.focus();
}

/* ============ WebGL 3D rendering only ============ */
function updateCrosshair(){
  const active=G.phase==='running'||G.phase==='countdown',sniper=G.ads>.65&&activeWeaponId()==='sniper',shape=['cross','dot','circle','square'].includes(S.crossType)?S.crossType:'cross';
  const size=clamp(Number(S.crossSize)||10,4,24),thickness=clamp(Number(S.crossThickness)||2,1,6);
  $('crosshair').classList.toggle('hidden',!active);
  $('crosshair').dataset.shape=shape;
  $('scope').classList.toggle('active',active&&sniper);
  $('crosshair').style.color=S.crossColor;
  $('crosshair').style.setProperty('--size',size+'px');
  $('crosshair').style.setProperty('--arm',size+'px');
  $('crosshair').style.setProperty('--thickness',thickness+'px');
  $('crosshair').style.setProperty('--gap',Math.max(2,size*.3)+'px');
}
function render(){
  if(!Aim3D?.supported){updateCrosshair();return false;}
  const night=G.gameMode==='zombie';$('world3d').classList.toggle('night',night);$('world3d').classList.toggle('burnt',night&&ZC.map==='burnt');
  const cam=cameraOpts();
  const Zs=night?G.Z:null,stage=Zs?ZombieMode.weatherStage(Zs):1;
  if(Zs&&G.phase!=='menu'&&G.phase!=='gameOver')renderZombieWeather(stage);else hideZombieWeather();
  Aim3D.render({...cam,night,stage,grenades:Zs?Zs.thrown.map(g=>({position:g.p,fuse:g.t})):[],drills:Zs?Zs.drills.map(q=>({position:q.p,velocity:q.v})):[],drillAims:Zs?G.targets.filter(t=>t.boss&&!t.dead&&t.drillWind>0&&t.drillAim).map(t=>({from:t.world3d.position,to:t.drillAim,locked:t.drillWind<=ZombieMode.CFG.bossDrill.lock})):[],time:Zs?Zs.t:0,quality:S.quality||'standard',boundary:G.gameMode==='zombie'?yardBounds():areaBounds(),fence:G.gameMode==='zombie'&&G.Z?{hp:G.Z.fence?G.Z.fence.hp.map(h=>h/G.Z.fence.max):undefined,level:G.Z.fence?Math.min(4,Math.floor((G.Z.fence.max-ZombieMode.CFG.fenceHp)/ZombieMode.CFG.fenceReinforce)):0,breaks:G.targets.filter(t=>t.targetType==='zombie'&&t.state==='attack'&&!t.dead&&!t.breached).map(t=>[t.world3d.position[0],t.world3d.position[2]])}:null,weapon:activeWeaponId(),
    kick:S.recoil?G.rec*S.recoilAmt:0,flash:S.flash?G.flash:0,shake:S.shake?G.shake:0,
    explosions:S.hitExplosion?G.explosions:[],deathFx:S.deathEffect?G.deathFx:[],map:G.gameMode==='zombie'?ZC.map:'forest',
    ads:G.ads,reload:G.throwT>0?Math.min(1,G.throwT/.45):G.reloadT>0?1-G.reloadT/G.reloadDuration:0,
    inspect:G.inspectT>0?Math.sin(Math.PI*(1-G.inspectT/1.4)):0,tracers:G.tracers||[],
    targetColor:G.gameMode==='zombie'?'#5f7355':(C.targetColor||DEF_CFG.targetColor),
    // 2026-12-15: hitbox and renderer now consume the same target yaw; preserve drone path yaw as fallback.
  targets:G.targets.filter(t=>t.world3d).map(t=>({position:t.world3d.position,radius:t.world3d.radius,targetType:t.targetType,yaw:targetYaw(t),humanMotion:t.humanMotion,humanShape:HUMAN_TARGET,trackHp:t.trackHp,trackHpMax:t.trackHpMax,alpha:tScale(t),marks:t.marks,zombie:zombiePayload(t),frost:t.slowT>0})),powerFx:G.gameMode==='zombie'?G.powerFx:[]});
  updateCrosshair();return true;
}

/* ============ HUD ============ */
function pct(v) { return v == null ? '-' : v.toFixed(1) + '%'; }
function updateWeaponHUD() {
  $('hReady').textContent = G.reloadT>0 ? 'リロード '+G.reloadT.toFixed(1)+'s' : G.cool > 0 ? '射撃間隔' : (weaponInfo().automatic ? (G.fireMode === 'auto' ? 'AUTO' : 'SEMI') : 'SEMI');
  const rangeTarget=G.targets.find(t=>t.world3d&&Number.isFinite(tx(t)));$('hAmmo').textContent=(S.reload?'／ '+G.ammo+' / '+weaponInfo().mag:'／ 弾数無制限')+(rangeTarget?' ／ '+rangeTarget.world3d.distance.toFixed(0)+'m':'')+(G.ads>0.5?' ／ ADS':'');
  $('hControls').textContent='／ 視点 '+Math.round((viewYawDegrees()+360)%360)+'°・左長押し・右クリックADS・'+(S.reload?'Rリロード':'リロード無効')+'・V切替';
}
function updateHUD() {
  if (G.gameMode === 'zombie') { updateZombieHUD(); return; }
  const s = G.stats, sc = s.score + (C.mode === 'tracking' ? Math.round(s.trackT * TRACKING_SCORE_PER_SEC) : 0);
  $('hScore').textContent = sc; $('hHit').textContent = s.hits; $('hShots').textContent = s.shots;
  $('hAcc').textContent = s.shots ? (s.hits / s.shots * 100).toFixed(1) + '%' : '-';
  $('hShotStats').style.display=C.mode==='tracking'?'none':'';
  // 2026-12-14: 左上に追従HPを重ねていたHUD更新は無効化。標的上部の3Dバーを使用。
  const left = G.phase === 'countdown' ? G.limit : Math.max(0, G.limit - G.t); $('hTime').textContent = left.toFixed(1);
  updateWeaponHUD();
  $('hCfg').textContent = MODE_NAME[C.mode] + '／' + DIFF_NAME[C.diff] + '／' + MOVE_NAME[C.move] + '／範囲 標準／位置 X ' + (G.player.x-G.player.originX).toFixed(1) + 'm Z ' + (G.player.z-G.player.originZ).toFixed(1) + 'm／上限' + FREQ_NAME[C.freq] + '／' + C.time + '秒' + (C.mode === 'tracking' ? '／追従 ' + (s.trackTotal ? (s.trackT / s.trackTotal * 100).toFixed(0) + '%' : '-') : '') + (C.mode === 'reaction' ? '／フライング ' + s.fouls : '') + '／武器 ' + weaponInfo().name;
}

/* ============ FPS視点入力（ポインターロックと相対マウス移動） ============ */
G.lockWanted = false;
function requestLock() {
  const shouldLock = window.__aimTestMode ? !!S.lock : true;
  G.lockWanted = shouldLock;
  if (!shouldLock || !cv.requestPointerLock) { G.lockWanted = false; return; }
  const requestFallback = () => {
    try {
      const p = cv.requestPointerLock();
      if (p && p.catch) p.catch(() => { G.lockWanted = false; });
    } catch (e) { G.lockWanted = false; }
  };
  try {
    // Raw pointer input prevents OS mouse acceleration from changing turn speed at high speeds.
    const p = cv.requestPointerLock({ unadjustedMovement: true });
    if (p && p.catch) p.catch(requestFallback);
  } catch (e) { requestFallback(); }
}
function releaseLock() { G.lockWanted = false; if (document.pointerLockElement) { try { document.exitPointerLock(); } catch (e) { } } }
document.addEventListener('pointerlockchange', () => {
  if (document.pointerLockElement) G.skipMoves = 2;
  if (!document.pointerLockElement && G.lockWanted && (G.phase === 'running' || G.phase === 'countdown') && !G.paused) pauseGame();
});
document.addEventListener('pointerlockerror', () => { G.lockWanted = false; });
function mouseLookBy(dx,dy,sensitivity=1){
  if(!Number.isFinite(dx)||!Number.isFinite(dy))return;
  const L=lookLimits(),yawDelta=dx*S.sensX*sensitivity*.1,pitchDelta=dy*S.sensY*sensitivity*.1;
  G.view.x=wrapYawPan(G.view.x+yawDelta*pixelsPerDegree());
  G.view.y=clamp(G.view.y+pitchDelta*H/55,-L.up,L.down);
  G.aim.x=W/2;G.aim.y=H/2;
}
document.addEventListener('mousemove', e => {
  if (G.phase !== 'running' && G.phase !== 'countdown') return; if (G.paused || zPicking()) return;
  if (document.pointerLockElement === cv && G.skipMoves > 0) { G.skipMoves--; return; }
  const adsSens=G.adsWanted?(weaponInfo().adsFov<.4?.38:.65):1;
  mouseLookBy(e.movementX,e.movementY,adsSens);
});
cv.addEventListener('click',()=>{if((G.phase==='running'||G.phase==='countdown')&&!G.paused&&!zPicking()&&!document.pointerLockElement)requestLock();});
cv.addEventListener('mousedown', e => { if(e.button===2){e.preventDefault();G.adsWanted=true;return;} if (e.button !== 0) return; e.preventDefault(); audioInit(); if (G.phase === 'running' && !G.paused && !zPicking()) { G.triggerHeld = true; fire(); } });
document.addEventListener('mouseup', e => { if (e.button === 0) G.triggerHeld = false; if(e.button===2)G.adsWanted=false; });
function clearInput() { G.keys=Object.create(null); G.triggerHeld=false; G.adsWanted=false; }
window.addEventListener('blur', clearInput);
// マウスホイールで主武器と副武器を切り替える（1回の操作で何度も切り替わらないよう間隔を空ける）
document.addEventListener('wheel', e => {
  if (G.gameMode !== 'zombie' || G.phase !== 'running' || G.paused || zPicking() || !e.deltaY || performance.now() - (G.swapAt || 0) < 180) return;
  G.swapAt = performance.now(); switchWeapon(G.zSlot ? 0 : 1);
}, { passive: true });
cv.addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('keydown', e => {
  const key=e.key.toLowerCase();
  if(['w','a','s','d','shift','control','c',' '].includes(key) && (G.phase==='running'||G.phase==='countdown') && !G.paused && !zPicking()){G.keys[key===' '?'space':key]=true;if(key===' ')e.preventDefault();}
  if (e.key.toLowerCase() === 'v' && weaponInfo().automatic && !e.repeat) { G.fireMode = G.fireMode === 'auto' ? 'semi' : 'auto'; updateHUD(); }
  if (['1','2','3'].includes(key)&&!e.repeat&&G.gameMode==='zombie'){ // 選択中は強化・柵の選択、それ以外は武器切替
    if (zPicking()) { if (G.Z.offer) chooseZombieUpgrade(Number(key)-1); else chooseZombieFence(Number(key)-1); }
    else if (key !== '3') switchWeapon(Number(key)-1);
  }
  if (key==='f'&&!e.repeat&&G.gameMode==='zombie') rerollZombieOffer();
  if (key==='g'&&!e.repeat) throwZombieGrenade();
  if (key==='t'&&!e.repeat&&G.phase==='running'&&!G.paused){G.inspectT=1.4;e.preventDefault();}
  if (e.key.toLowerCase()==='r'&&!e.repeat&&G.phase==='running'&&!G.paused)startReload();
  if (e.key === 'Escape') {
    if (G.phase === 'running' || G.phase === 'countdown') { if (!G.paused) pauseGame(); else if ($('settings').classList.contains('hidden') && performance.now() - (G.pausedAt || 0) > 400) resumeGame(); }
  }
});
document.addEventListener('keyup', e => {const key=e.key.toLowerCase();G.keys[key===' '?'space':key]=false;});
document.addEventListener('visibilitychange', () => { if (document.hidden) { clearInput(); pauseGame(); } });
window.addEventListener('resize', resize);

/* ============ メニュー・設定・結果 ============ */
function refreshMenu() {
  document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('sel', b.dataset.mode === C.mode));
  $('selTime').value = C.time; $('selWeapon').value = C.weapon || 'assault'; $('selDiff').value = C.diff; $('selMove').value = C.move; $('selFreq').value = C.freq; $('selTargetColor').value = C.targetColor || DEF_CFG.targetColor;
  $('modeDesc').textContent = MODE_DESC[C.mode];
  refreshZombieMenu();
  const h = loadHist().filter(x => x.key === condKey(C));
  $('histInfo').innerHTML = h.length ? '記録 ' + h.length + ' 回 ／ 最高スコア <b>' + Math.max(...h.map(x => x.score)) + '</b> ／ 直近スコア <b>' + h[h.length - 1].score + '</b>（命中率 ' + h[h.length - 1].acc.toFixed(1) + '%）' : 'この条件の記録はまだありません。';
}
function refreshZombieMenu() {
  $('zSelWeapon').value = ZC.weapon; $('zSelSub').value = ZC.subWeapon; $('zSelDiff').value = ZC.difficulty; $('zSelAlive').value = String(ZC.maxAlive); $('zSelWave').value = String(ZC.maxWave); $('zSelMap').value = ZC.map; updZWaveNote(); updZDiffNote();
  const h = loadZombieHist();
  $('zHistInfo').innerHTML = h.length ? '記録 ' + h.length + ' 回 ／ 最長生存 <b>' + Math.max(...h.map(x => x.survival)).toFixed(1) + '</b> 秒 ／ 最高ウェーブ <b>' + Math.max(...h.map(x => x.wave)) + '</b> ／ 最多撃破 <b>' + Math.max(...h.map(x => x.kills)) + '</b>' : 'ゾンビモードの記録はまだありません。';
}
function setGameMode(mode) {
  G.gameMode = mode === 'zombie' ? 'zombie' : 'aim';
  document.querySelectorAll('#gameModes button').forEach(b => b.classList.toggle('sel', b.dataset.gamemode === G.gameMode));
  $('aimPanel').classList.toggle('hidden', G.gameMode === 'zombie'); $('zombiePanel').classList.toggle('hidden', G.gameMode !== 'zombie');
  refreshMenu(); render();
}
function setZombieCfg(k, v) { ZC = ZombieMode.sanitizeConfig({ ...ZC, [k]: k === 'maxAlive' || k === 'maxWave' ? Number(v) : v }); saveObj(ZombieMode.KEY_CONFIG, ZC); refreshZombieMenu(); }
function setCfg(k, v) {
  C[k] = k === 'time' ? Number(v) : k === 'freq' ? normalizedFreq(v, params().max) : v;
  saveObj(KEY_C, C); refreshMenu();
}
document.querySelectorAll('#modes button').forEach(b => b.addEventListener('click', () => setCfg('mode', b.dataset.mode)));
[['sDroneEnabled','droneEnabled','checked'],['sDroneMax','droneMax','value'],['sDroneMove','droneMove','value'],['sDronePattern','dronePattern','value']].forEach(([id,key,prop])=>{const el=$(id);el[prop]=C[key]??DEF_CFG[key];el.addEventListener('change',e=>{setCfg(key,prop==='checked'?e.target.checked:e.target.value);if(key==='droneEnabled'&&!C.droneEnabled)for(const t of activeDroneTargets())killTarget(t);if(key==='droneMax')for(const t of activeDroneTargets().slice(Number(C.droneMax)))killTarget(t);render();});});
['Time:time', 'Move:move', 'Freq:freq', 'Weapon:weapon'].forEach(s => { const [id, k] = s.split(':'); $('sel' + id).addEventListener('change', e => { setCfg(k, e.target.value); render(); updateHUD(); }); });
$('selTargetColor').addEventListener('input', e => { const value=/^#[0-9a-f]{6}$/i.test(e.target.value)?e.target.value:DEF_CFG.targetColor; setCfg('targetColor',value); render(); });
$('selDiff').addEventListener('change', e => { const p = PRESET[e.target.value]; C.diff = e.target.value; Object.assign(C, p); saveObj(KEY_C, C); refreshMenu(); });
$('btnStart').addEventListener('click', startSession);
document.querySelectorAll('#gameModes button').forEach(b => b.addEventListener('click', () => setGameMode(b.dataset.gamemode)));
[['zSelWeapon', 'weapon'], ['zSelSub', 'subWeapon'], ['zSelDiff', 'difficulty'], ['zSelAlive', 'maxAlive'], ['zSelWave', 'maxWave'], ['zSelMap', 'map']].forEach(([id, k]) => $(id).addEventListener('change', e => { setZombieCfg(k, e.target.value); render(); updateHUD(); }));
const ZWAVE_NOTE = { 3: '※ 3ウェーブ目の最終にBOSSが出現します。', 5: '※ 5ウェーブ目の最終にBOSSが出現します。', 7: '※ 7ウェーブ目の最終にBOSSが出現します。', 0: '※ 終わりなく続き、5ウェーブごとにBOSSが出現します。' };
function updZDiffNote() { $('zDiffNote').textContent = DIFF_NOTE[$('zSelDiff').value] || ''; }
$('zSelDiff').addEventListener('change', updZDiffNote);
function updZWaveNote() { $('zWaveNote').textContent = ZWAVE_NOTE[$('zSelWave').value] || ''; }
$('zSelWave').addEventListener('change', updZWaveNote);
updZWaveNote(); updZDiffNote();
$('btnZStart').addEventListener('click', startZombieSession);
$('btnZRetry').addEventListener('click', startZombieSession);
$('btnZMenu').addEventListener('click', quitToMenu);
$('btnZBack').addEventListener('click', () => setGameMode('aim'));
$('btnZSettings').addEventListener('click', () => { $('settings').classList.remove('hidden'); });
$('btnZReset').addEventListener('click', () => { G.confirmTarget = 'zombie'; $('confirmTitle').textContent = 'ゾンビ記録の削除'; $('confirmText').textContent = 'ゾンビモードの記録のみを削除します（AIM練習の記録は削除されません）。元に戻せません。'; $('confirm').classList.remove('hidden'); });
$('btnSettings').addEventListener('click', () => { $('settings').classList.remove('hidden'); });
(function(){ // 操作方法ガイド(2ページ)
  $('htUpgrades').innerHTML = ZombieMode.ALL_UPGRADES.map(u => '<tr><td>' + zIcon(u.id) + '</td><td><b>' + u.name + (u.rare ? '（レア）' : '') + '</b></td><td>' + u.desc + '</td><td>最大' + u.max + '回</td></tr>').join('');
  let pg = 1;
  const show = n => { pg = n; $('htP1').classList.toggle('hidden', n !== 1); $('htP2').classList.toggle('hidden', n !== 2); $('htPrev').classList.toggle('hidden', n !== 2); $('htNext').classList.toggle('hidden', n !== 1); $('htPage').textContent = n + ' / 2'; $('howto').scrollTop = 0; };
  $('btnHowTo').addEventListener('click', () => { show(1); $('howto').classList.remove('hidden'); });
  $('htNext').addEventListener('click', () => show(2));
  $('htPrev').addEventListener('click', () => show(1));
  $('htClose').addEventListener('click', () => $('howto').classList.add('hidden'));
})();
$('btnSettingsClose').addEventListener('click', () => { $('settings').classList.add('hidden'); if (G.paused) $('pause').classList.remove('hidden'); });
$('btnPauseSettings').addEventListener('click', () => { $('pause').classList.add('hidden'); $('settings').classList.remove('hidden'); });
$('btnResume').addEventListener('click', resumeGame);
$('btnQuit').addEventListener('click', quitToMenu);
$('btnRetry').addEventListener('click', startSession);
$('btnChange').addEventListener('click', quitToMenu);
$('btnMenu').addEventListener('click', quitToMenu);
$('btnReset').addEventListener('click', () => { G.confirmTarget = 'aim'; $('confirmTitle').textContent = '記録の削除'; $('confirmText').textContent = '保存されているすべての訓練記録を削除します。元に戻せません。'; $('confirm').classList.remove('hidden'); });
$('btnConfirmNo').addEventListener('click', () => $('confirm').classList.add('hidden'));
$('btnConfirmYes').addEventListener('click', () => { try { localStorage.removeItem(G.confirmTarget === 'zombie' ? ZombieMode.KEY_HISTORY : KEY_H); } catch (e) { } $('confirm').classList.add('hidden'); refreshMenu(); });
$('btnCsv').addEventListener('click', () => {
  const h = loadHist(), cols = ['ts', 'mode', 'diff', 'time', 'move', 'freq', 'area', 'shots', 'hits', 'headshots', 'bodyHits', 'misses', 'acc', 'avgRt', 'bestRt', 'avgErrPct', 'avgErrPx', 'score', 'fouls', 'trackPct', 'trackingKills', 'group'];
  const csv = '﻿' + cols.join(',') + '\n' + h.map(r => cols.map(c => r[c] == null ? '' : r[c]).join(',')).join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'aim-records.csv'; document.body.appendChild(a); a.click(); a.remove(); // ローカル保存のみ（外部送信なし）
});
// 設定スライダー等
const SBIND = [['sSensX', 'sensX', 'oSensX', v => v.toFixed(2)], ['sSensY', 'sensY', 'oSensY', v => v.toFixed(2)], ['sFov', 'fov', 'oFov', v => v + '°'], ['sRecoilAmt', 'recoilAmt', 'oRecoilAmt', v => v.toFixed(1)], ['sVol', 'volume', 'oVol', v => Math.round(v * 100) + '%'], ['sCrossSize', 'crossSize', 'oCrossSize', v => v + 'px'], ['sCrossThickness', 'crossThickness', 'oCrossThickness', v => v + 'px']];
SBIND.forEach(([id, key, out, fmt]) => { const el = $(id); el.value = S[key]; $(out).textContent = fmt(Number(S[key])); el.addEventListener('input', () => { const prev = S[key]; S[key] = Number(el.value); if (key === 'fov' && prev > 0) { G.view.x = G.view.x / (W / prev) * (W / S.fov); clampView(); } $(out).textContent = fmt(S[key]); saveObj(KEY_S, S); if (key === 'fov') render(); }); });
[['sReload', 'reload'], ['sRecoil', 'recoil'], ['sShake', 'shake'], ['sFlash', 'flash'], ['sHitExplosion', 'hitExplosion'], ['sDeathEffect', 'deathEffect'], ['sMute', 'mute']].forEach(([id, key]) => { const el = $(id); el.checked = !!S[key]; el.addEventListener('change', () => { S[key] = el.checked; if(key==='reload'&&!S.reload){G.reloadT=0;G.ammo=weaponInfo().mag;} saveObj(KEY_S, S); updateHUD(); }); });
$('sCrossColor').value = S.crossColor; $('sCrossColor').addEventListener('change', e => { S.crossColor = e.target.value; saveObj(KEY_S, S); });
$('sCrossType').value = ['cross','dot','circle','square'].includes(S.crossType) ? S.crossType : 'cross'; $('sCrossType').addEventListener('change', e => { S.crossType=e.target.value; saveObj(KEY_S,S); updateCrosshair(); });
$('sQuality').value = ['low','standard','high'].includes(S.quality) ? S.quality : 'standard'; $('sQuality').addEventListener('change', e => { S.quality=e.target.value; saveObj(KEY_S,S); render(); });

function fmtMs(v) { return v == null ? '-' : Math.round(v * 1000) + ' ms'; }
function delta(cur, prev, unit, lowerBetter, digits) {
  if (prev == null || cur == null) return '<td class="n">-</td>';
  const d = cur - prev, good = lowerBetter ? d < 0 : d > 0, arrow = d === 0 ? '±' : d > 0 ? '▲ +' : '▼ ';
  const val = unit === 'ms' ? Math.round(d * 1000) + ' ms' : d.toFixed(digits || 0) + (unit || '');
  return '<td class="n ' + (d === 0 ? '' : good ? 'pos' : 'neg') + '">' + arrow + val + (d === 0 ? '' : good ? '（改善）' : '') + '</td>';
}
function showResult(r, prev) {
  $('rCfg').textContent = '条件: ' + MODE_NAME[r.mode] + '／' + DIFF_NAME[r.diff] + '／' + MOVE_NAME[r.move] + '／範囲 標準／上限' + (FREQ_NAME[r.freq] || FREQ_NAME[{low:1,mid:2,high:3}[r.freq]]) + '／' + r.time + '秒';
  const rows = [['合計スコア', r.score, prev && prev.score, '', false, 0, String(r.score)]];
  if(r.mode==='tracking'){
    rows.push(['照準追従時間',r.trackT||0,prev&&prev.trackT,'秒',false,1,(r.trackT||0).toFixed(1)+'秒']);
    rows.push(['追従率', r.trackPct, prev && prev.trackPct, '%', false, 1, pct(r.trackPct)]);
    rows.push(['撃破標的数',r.trackingKills||0,prev&&prev.trackingKills,'',false,0,String(r.trackingKills||0)]);
  }else{
    rows.push(['命中数', r.hits, prev && prev.hits, '', false, 0, String(r.hits)]);
    if(r.headshots||r.bodyHits)rows.push(['ヘッドショット / 胴体命中',`${r.headshots||0} / ${r.bodyHits||0}`,null,'',false,0,`${r.headshots||0} / ${r.bodyHits||0}`]);
    rows.push(['射撃数', r.shots, null, '', false, 0, String(r.shots)]);
    rows.push(['ミス数', r.misses, prev && prev.misses, '', true, 0, String(r.misses)]);
    rows.push(['命中率', r.acc, prev && prev.acc, '%', false, 1, r.acc.toFixed(1) + '%']);
    rows.push(['平均反応時間', r.avgRt, prev && prev.avgRt, 'ms', true, 0, fmtMs(r.avgRt)]);
    rows.push(['最速反応時間', r.bestRt, prev && prev.bestRt, 'ms', true, 0, fmtMs(r.bestRt)]);
    rows.push(['平均命中誤差(標的半径比)', r.avgErrPct, prev && prev.avgErrPct, '%', true, 1, r.avgErrPct == null ? '-' : r.avgErrPct.toFixed(1) + '%（' + r.avgErrPx.toFixed(1) + ' px）']);
  }
  if (r.mode === 'reaction' || Number(r.fouls) > 0) rows.push(['フライング', r.fouls, prev && prev.fouls, '', true, 0, String(r.fouls)]);
  if (r.mode === 'precision') rows.push(['グルーピング(平均散布)', r.group, prev && prev.group, '%', true, 1, r.group == null ? '-' : r.group.toFixed(1) + '%']);
  $('rTable').innerHTML = '<tr><th>項目</th><th class="n">今回</th><th class="n">前回比（同条件）</th></tr>' + rows.map(x => '<tr><td>' + x[0] + '</td><td class="n"><b>' + x[6] + '</b></td>' + (prev ? delta(x[1], x[2], x[3], x[4], x[5]) : '<td class="n">-</td>') + '</tr>').join('');
  const adv = [];
  if (r.mode === 'tracking') {
    if(r.trackPct!=null&&r.trackPct<55)adv.push('追従率は '+r.trackPct.toFixed(0)+'% です。照準を標的の進行方向へ少し先行させて追いましょう。');
    else if(r.trackPct!=null)adv.push('安定して標的を追えています。さらに撃破数を伸ばすには、照準を標的の中央へ保ち続けましょう。');
  }else if (r.shots === 0) adv.push('射撃がありませんでした。標的が出たら、まず1発撃つところから始めましょう。');
  else {
    if (r.acc < 60) adv.push('命中率が ' + r.acc.toFixed(0) + '% です。速さより先に、照準を標的の内側に収めてから撃つことを意識しましょう。');
    if (r.avgErrPct != null && r.avgErrPct > 55) adv.push('着弾が外周寄りです（平均 ' + r.avgErrPct.toFixed(0) + '%）。感度を少し下げるか、標的手前で減速する練習が有効です。');
    if (r.avgRt != null && r.avgRt > 0.8 && r.mode !== 'precision') adv.push('平均反応時間は ' + Math.round(r.avgRt * 1000) + ' ms です。標的が出る位置を事前に予測せず、画面中央から素早く視線を動かす練習をしましょう。');
    if (r.mode === 'reaction' && r.fouls > 0) adv.push('フライングが ' + r.fouls + ' 回ありました。合図を見てから撃つ、という順序を保ちましょう。');
    if (r.mode === 'precision' && r.group != null && r.group > 40) adv.push('散布が標的半径の ' + r.group.toFixed(0) + '% あります。撃つたびに呼吸とリズムをそろえ、反動後は照準が戻ってから撃つと安定します。');
  }
  if (!adv.length) adv.push('大きな弱点は見当たりません。難易度や標的移動を一段階上げて挑戦してみましょう。');
  $('rAdvice').innerHTML = adv.map(a => '・' + a).join('<br>');
  $('result').classList.remove('hidden');
}

/* ============ 自動テスト用フック（読み取り中心） ============ */
window.__aim = {
  G, C, S, endSession, pauseGame, resumeGame, startSession, summarize, loadHist,
  ZombieMode, zombie: () => G.Z, zombieConfig: () => ZC,
  targets: () => G.targets.map(t => ({ id:t.id,x:tx(t),y:ty(t),r:curR(t),st:t.st,a:t.a,world3d:!!t.world3d,position:t.world3d?.position.slice() })),
  lookAt: lookAtScreen,
  state: () => ({ phase: G.phase, paused: G.paused, t: G.t, cd: G.cd, rs: G.rs, stats: G.stats, explosionCount:G.explosions.length, hitExplosionEnabled:!!S.hitExplosion, aim: { x: W / 2, y: H / 2 }, view: { ...G.view }, rec: G.rec, raf: !!raf, locked: !!document.pointerLockElement, cool: G.cool, limit: G.limit }),
  size: () => ({ W,H }),
  test: {
    loadObj, saveObj, saveHist, vol, tone, noise, audioInit, params,
    resize, spawnTarget, moveTarget, killTarget, beginRun, update, animTargets, fire,
    addPop, render, updateCrosshair, updateHUD, requestLock, requestFullscreen,
    releaseLock, refreshMenu, setCfg, fmtMs, delta, showResult, startLoop,
    stopLoop, loop, condKey, activeTargets, curR, tx, ty, pct, newStats, quitToMenu, setCue, weaponInfo, weaponCooldown, WEAPONS,
    lookLimits, clampView, mouseLookBy, LOOK, pixelsPerDegree, viewYawDegrees, humanRegions, screenRay, rayEllipsoidDistance, trackingContact, HUMAN_TARGET,
    startZombieSession, endZombieSession, chooseZombieUpgrade, chooseZombieFence, rerollZombieOffer, switchWeapon, throwZombieGrenade, updateZombieMode, applyZombieDamage, updateZombieHUD, showZombieResult, setGameMode, setZombieCfg, loadZombieHist, saveZombieHist, areaBounds, updatePlayer, activeWeaponId, zombieEnv, refreshZombieMenu,
    getAudio: () => AC, setAudio: value => { AC = value; }
  }
};

/* ============ 起動 ============ */
(function init() {
  if (!['flick', 'tracking', 'reaction', 'precision'].includes(C.mode)) C.mode = DEF_CFG.mode;
  if (!MOVE_AREA[C.area]) C.area = DEF_CFG.area;
  C.droneEnabled=typeof C.droneEnabled==='boolean'?C.droneEnabled:DEF_CFG.droneEnabled;
  C.droneMax=['1','2','3','4','5'].includes(String(C.droneMax))?String(C.droneMax):DEF_CFG.droneMax;
  if(!['free','pattern','random'].includes(C.droneMove))C.droneMove=DEF_CFG.droneMove;
  // 2026-12-15: 旧保存値v(縦移動)とr(ランダム)は、標的自身の動作を含む水平移動＋動作へ移行。
  if(C.move==='v'||C.move==='r'){C.move='hv';saveObj(KEY_C,C);}
  if(!['none','h','hv'].includes(C.move)){C.move=DEF_CFG.move;saveObj(KEY_C,C);}
  if(!['orbit','sweep'].includes(C.dronePattern))C.dronePattern=DEF_CFG.dronePattern;
  if(!/^#[0-9a-f]{6}$/i.test(String(C.targetColor||''))){C.targetColor=DEF_CFG.targetColor;saveObj(KEY_C,C);}
  $('sDroneEnabled').checked=C.droneEnabled;$('sDroneMax').value=C.droneMax;$('sDroneMove').value=C.droneMove;$('sDronePattern').value=C.dronePattern;
  C.freq = normalizedFreq(C.freq, DEF_CFG.freq);
  resize();refreshMenu();if(!window.Aim3D||!Aim3D.supported){$('graphicsError').classList.remove('hidden');$('btnStart').disabled=true;$('btnZStart').disabled=true;}else{$('btnStart').disabled=false;$('btnZStart').disabled=false;render();}
})();
</script>
<div id="fpsMeter" style="position:fixed;right:10px;bottom:46px;z-index:99999;padding:2px 8px;font:700 12px/1.6 monospace;color:#9f9;background:rgba(0,0,0,.55);border-radius:4px;pointer-events:none">FPS --</div>
<script>/* FPS表示(画面右下): 0.5秒ごとに更新 */(function(){const el=document.getElementById("fpsMeter");let f=0,t=performance.now();(function tick(){f++;const n=performance.now();if(n-t>=500){const v=f*1000/(n-t);el.textContent="FPS "+v.toFixed(0);el.style.color=v>=50?"#9f9":v>=30?"#fd6":"#f87";f=0;t=n;}requestAnimationFrame(tick);})();})();</script>
<!-- ミニゲーム。本体のスクリプトの後に読み込む（SFX と audioInit を使う） -->
<script src="./reflectGame.js"></script>
<script src="./iceGame.js"></script>
</body>
</html>
~~~~

## 付録B: `renderer3d.js`

~~~~js
(() => {
'use strict';
const canvas=document.getElementById('world3d'); if(!canvas)return;
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,depth:true});
if(!gl){window.Aim3D={supported:false,render(){},info(){return{supported:false}}};return;}
const V="attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute vec2 material;uniform mat4 mvp;uniform vec3 cameraPos;uniform vec3 mist;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;void main(){vec4 wp=vec4(p,1.0);gl_Position=mvp*wp;N=n;C=c;Material=material;W=p;F=material.x<0.0?0.0:clamp((length(p-cameraPos)-mist.x)/mist.y,0.0,mist.z);}";
const FP="#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";// 2026-12-21 頂点側(highp)とcameraPosの精度が食い違いリンク失敗→PBR無効になる環境があったため、フラグメントも可能ならhighpに統一
const F=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform float weaponPass;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform vec3 sunColor;uniform float lightGain;uniform sampler2D texGround;uniform sampler2D texGroundN;uniform sampler2D texRA;uniform sampler2D texBark;uniform sampler2D texBarkN;uniform sampler2D texDetail;uniform sampler2D texFacade;uniform float winGlow,facadeOn;float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),f.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),f.x),f.y);}vec3 triGround(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texGround,p.zy*s).rgb*w.x+texture2D(texGround,p.xz*s).rgb*w.y+texture2D(texGround,p.xy*s).rgb*w.z;}vec3 triDetail(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texDetail,p.zy*s).rgb*w.x+texture2D(texDetail,p.xz*s).rgb*w.y+texture2D(texDetail,p.xy*s).rgb*w.z;}vec3 triBark(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texBark,p.zy*s).rgb*w.x+texture2D(texBark,p.xz*s).rgb*w.y+texture2D(texBark,p.xy*s).rgb*w.z;}void main(){if(Material.y>2.5&&weaponPass<.5){vec3 ln=normalize(N);float lndl=max(dot(ln,normalize(sunDirection)),0.0);vec3 alb=C,lem=vec3(0.0),lgl=vec3(0.0);if(Material.y>8.0){vec3 lg=texture2D(texGround,W.xz*.46).rgb/vec3(.568,.529,.365);lg=mix(vec3(1.0),mix(vec3(dot(lg,vec3(.333333))),lg,.35),.85);alb=C*lg*.82;}else if(Material.y<6.5){float wm=facadeOn*step(abs(ln.y),.5);if(wm>.5){vec3 lf=texture2D(texFacade,(abs(ln.x)>abs(ln.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;alb=mix(C*(lf.r*2.0),vec3(.05,.065,.085)*(.6+lf.r*1.6),lf.g*.7);lgl=vec3(1.0,.72,.38)*lf.b*lf.g*winGlow*1.1;}}else{alb=C;lem=C*1.7;}vec3 lamb=mix(groundAmbient,skyAmbient,clamp(ln.y*.5+.5,0.0,1.0));vec3 lc=alb*(dot(lamb,vec3(.333333))+lndl*1.02*lightGain+sunColor.r*lndl*.10)+lem+lgl;vec3 lm=vec3(1.0)-exp(-lc*1.18);lm=pow(max(lm,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(lm,fog,F),1.0);return;}vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 viewDir=normalize(cameraPos-W);vec3 halfDir=normalize(light+viewDir);float ndl=max(dot(n,light),0.0);float ground=(1.0-smoothstep(.025,.48,W.y))*(1.0-weaponPass);float bark=smoothstep(.035,.13,C.r-C.g)*(1.0-ground);float foliage=smoothstep(.12,.32,C.g-C.r);float stone=smoothstep(.02,.10,C.r-C.b)*(1.0-ground-bark);float broad=noise(W.xz*.12),mid=noise(W.xz*.65),fine=noise(W.xz*3.7),grain=noise(W.xz*13.0);float earth=(broad-.5)*.32+(mid-.5)*.22+(fine-.5)*.12;vec3 groundAlbedo=triGround(W,n,.46);vec3 barkAlbedo=triBark(W,n,.34);vec3 groundN=texture2D(texGroundN,W.xz*.46).rgb*2.0-1.0;vec3 barkN=texture2D(texBarkN,W.xz*.34).rgb*2.0-1.0;vec3 detailN=normalize(mix(groundN,barkN,bark));n=normalize(n+detailN*.16*(ground+bark));ndl=max(dot(n,light),0.0);halfDir=normalize(light+viewDir);vec3 raG=texture2D(texRA,W.xz*.46).rgb;float roughG=raG.r;float roughB=texture2D(texRA,W.xz*.34).b;float ao=raG.g;vec3 dt=triDetail(W,n,1.6);vec3 proceduralGround=mix(vec3(.19,.23,.13),vec3(.35,.31,.22),broad);vec3 albedo=C*(.92+earth);vec3 gr=groundAlbedo/vec3(.568,.529,.365),br=barkAlbedo/vec3(.371,.336,.249);gr=mix(vec3(1.0),mix(vec3(dot(gr,vec3(.333333))),gr,.35),.85);br=mix(vec3(1.0),mix(vec3(dot(br,vec3(.333333))),br,.35),.85);albedo=mix(albedo,albedo*gr,ground*.96);albedo=mix(albedo,albedo*br,bark*.94);albedo=mix(albedo,albedo*vec3(.74,.79,.68),stone*.42);albedo*=1.0+(grain-.5)*.08*foliage;float burnt=(1.0-ground)*(1.0-bark)*(1.0-weaponPass)*(1.0-smoothstep(.075,.11,max(C.r,max(C.g,C.b))));albedo*=mix(1.0,dt.r*2.0,foliage*.85);albedo*=mix(1.0,dt.g*2.0,burnt*.9);albedo*=mix(1.0,dt.b*2.0,stone*.8);vec3 ft=vec3(0.0);if(facadeOn>.5&&Material.y>2.5&&Material.y<6.5)ft=texture2D(texFacade,(abs(N.x)>abs(N.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;vec3 glowAdd=vec3(0.0);float emF=step(6.5,Material.y)*(1.0-weaponPass),wallM=step(2.5,Material.y)*(1.0-step(6.5,Material.y))*(1.0-weaponPass)*facadeOn*step(abs(N.y),.5);albedo=mix(albedo,mix(C*(ft.r*2.0),vec3(.05,.065,.085)*(.6+ft.r*1.6),ft.g*.7),wallM);glowAdd+=vec3(1.0,.72,.38)*ft.b*ft.g*winGlow*1.1*wallM;albedo=mix(albedo,C,emF);glowAdd+=C*1.7*emF;albedo=mix(albedo,proceduralGround,ground*.06);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+ndl*1.02*lightGain;float metalness=mix(smoothstep(.36,.55,C.b)*(1.0-ground-bark)*.72,Material.y,weaponPass);float roughness=mix(mix(mix(.86,.28,metalness),mix(roughG,roughB,bark),max(ground,bark)),Material.x,weaponPass);float specPower=mix(7.0,76.0,1.0-roughness);float spec=pow(max(dot(n,halfDir),0.0),specPower)*mix(.018,.28,metalness)*ndl;float rim=pow(1.0-max(dot(n,viewDir),0.0),3.0)*.055*(1.0-ground);vec3 color=albedo*(diffuse+sunColor.r*ndl*.10)*mix(1.0,ao,ground*.48)+sunColor*(spec+rim)+emissive+glowAdd;vec3 mapped=vec3(1.0)-exp(-color*1.18);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
const F_LITE=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform float lightGain;uniform vec3 sunColor;void main(){vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+max(dot(n,light),0.0)*1.02*lightGain;vec3 color=C*diffuse+sunColor*max(dot(n,light),0.0)*.10+vec3((1.0-Material.x)*Material.y*.12)+emissive;vec3 mapped=vec3(1.0)-exp(-color*1.12);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
function sh(t,s){let x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
function program(fragment){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,V));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let pr,textured=true;try{pr=program(F);}catch(error){console.warn("PBR shader unavailable; keeping 3D with the compatibility shader:",error);textured=false;try{pr=program(F_LITE);}catch(fallbackError){console.error("WebGL 3D shader initialization failed:",fallbackError);window.Aim3D={supported:false,render(){},info(){return{supported:false,error:String(fallbackError)}}};return;}}gl.useProgram(pr);
const L={p:gl.getAttribLocation(pr,'p'),n:gl.getAttribLocation(pr,'n'),c:gl.getAttribLocation(pr,'c'),material:gl.getAttribLocation(pr,'material'),m:gl.getUniformLocation(pr,'mvp'),fog:gl.getUniformLocation(pr,'fog'),mist:gl.getUniformLocation(pr,'mist'),cameraPos:gl.getUniformLocation(pr,'cameraPos'),weaponPass:gl.getUniformLocation(pr,'weaponPass'),emissive:gl.getUniformLocation(pr,'emissive'),sunDirection:gl.getUniformLocation(pr,'sunDirection'),skyAmbient:gl.getUniformLocation(pr,'skyAmbient'),groundAmbient:gl.getUniformLocation(pr,'groundAmbient'),sunColor:gl.getUniformLocation(pr,'sunColor'),lightGain:gl.getUniformLocation(pr,'lightGain'),winGlow:gl.getUniformLocation(pr,'winGlow'),facadeOn:gl.getUniformLocation(pr,'facadeOn')};
function texture(path,unit,o={}){const t=gl.createTexture(),wrap=o.clamp?gl.CLAMP_TO_EDGE:gl.REPEAT,ph=o.ph==null?128:o.ph;gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([ph,ph,ph,255]));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);const img=new Image();img.onload=()=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);if(o.done)o.done();};img.src=path;return t;}
// テクスチャは assets/tex/tex_data.js(data URI)の軽量版。地面diff・地面nor・RA(粗さ/AOを1枚に統合)・樹皮diff・樹皮nor・細部(葉/焼けた幹/岩)・建物・空・炎。
const TEXSRC=f=>window.TEXDATA?.[f]||''; // data URIなので file:// で開いてもWebGLに使える
if(textured){for(const [name,file,unit] of [['texGround','ground_diff.jpg',0],['texGroundN','ground_nor.jpg',1],['texRA','ground_ra.png',2],['texBark','bark_diff.jpg',3],['texBarkN','bark_nor.jpg',4],['texDetail','detail.png',5]]){texture(TEXSRC(file),unit);gl.uniform1i(gl.getUniformLocation(pr,name),unit);}}gl.activeTexture(gl.TEXTURE0);
// 建物の壁面テクスチャ(facade.png)はユニット8。結合テクスチャユニットが9未満の環境では使わず、単色の壁にフォールバック。
let facadeOK=false;if(textured&&gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS)>8){texture(TEXSRC('facade.png'),8);gl.uniform1i(gl.getUniformLocation(pr,'texFacade'),8);facadeOK=true;gl.activeTexture(gl.TEXTURE0);}gl.uniform1f(L.facadeOn,facadeOK?1:0);
// 空(雲テクスチャ)と炎/煙/光だまり(スプライト)は別の小さなシェーダ。失敗しても本体(3D)は動かし、従来のCSS背景/無表示にフォールバックする。
function program2(vs,fs,attribs){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,vs));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fs));attribs.forEach((n,i)=>gl.bindAttribLocation(p,i,n));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let fxReady=false,sky=null,fx=null,skyBuf=null,fxBuf=null,SU={},FU={},lastMVP=null;
try{
 const PH="#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";
 sky=program2("attribute vec2 q;varying vec2 v;void main(){v=q;gl_Position=vec4(q,.9999,1.0);}",PH+"varying vec2 v;uniform vec3 camF,camR,camU,s0,s1,s2,cloudCol;uniform vec2 tanXY;uniform vec4 cloudP;uniform float mid,time;uniform vec3 wx,eye;uniform sampler2D tex;vec2 rot(vec2 p,float a){float c=cos(a),s=sin(a);return vec2(c*p.x-s*p.y,s*p.x+c*p.y);}void main(){vec3 d=normalize(camF+camR*(v.x*tanXY.x)+camU*(v.y*tanXY.y));float t=.5*(1.-clamp(asin(clamp(d.y,-1.,1.))/.37,-1.,1.));vec3 c=t<mid?mix(s0,s1,t/mid):mix(s1,s2,(t-mid)/(1.-mid));float hz=max(d.y,.025);vec2 wp=eye.xz+d.xz*(420./hz);vec2 uv=wp*cloudP.x*.0011+vec2(time*cloudP.y,time*cloudP.y*.37);uv+=(texture2D(tex,uv*.31+.5).rg-.5)*.22;vec3 ta=texture2D(tex,uv).rgb,tb=texture2D(tex,rot(uv,2.1)*vec2(.5,1.45)+.37).rgb,tc=texture2D(tex,rot(uv,4.2)*1.63+.71).rgb;float n=.46*dot(wx,ta)+.36*dot(wx,tb)+.18*dot(wx,tc);n=.45+(n-.45)*1.7;float dens=smoothstep(cloudP.z,cloudP.z+.42,n)*smoothstep(.0,.30,d.y);vec3 cc=cloudCol*mix(1.,.74,smoothstep(cloudP.z+.05,cloudP.z+.6,n));gl_FragColor=vec4(mix(c,cc,dens*cloudP.w),1.);}",['q']);
 fx=program2("attribute vec3 p;attribute vec2 u;attribute vec4 c;uniform mat4 mvp;varying vec2 U;varying vec4 C;void main(){U=u;C=c;gl_Position=mvp*vec4(p,1.0);}","precision mediump float;varying vec2 U;varying vec4 C;uniform sampler2D tex;uniform float mode,time;void main(){vec2 w=U;if(mode<.5)w.x+=sin(U.y*14.+time*7.+C.z*40.)*.006;float m=texture2D(tex,w).r;if(mode>2.5){vec2 q=(U-vec2(.5,0.))*vec2(2.,1.)-.5;float r=length(q)*2.;gl_FragColor=vec4(C.rgb*m*1.5,(1.-smoothstep(.95,1.,r))*C.w);return;}if(mode<.5){m*=C.x;vec3 c=mix(vec3(.98,.34,.05),vec3(1.,.6,.12),smoothstep(.22,.6,m));c=mix(c,vec3(1.,.86,.38),smoothstep(.6,.95,m));gl_FragColor=vec4(c*1.25,smoothstep(.03,.34,m)*C.w);}else gl_FragColor=vec4(C.rgb,m*C.w);}",['p','u','c']);
 for(const [n,pg] of [['camF',sky],['camR',sky],['camU',sky],['s0',sky],['s1',sky],['s2',sky],['cloudCol',sky],['tanXY',sky],['cloudP',sky],['mid',sky],["time",sky],["wx",sky],["eye",sky]])SU[n]=gl.getUniformLocation(pg,n);
 for(const n of ['mvp','mode','time'])FU[n]=gl.getUniformLocation(fx,n);
 gl.useProgram(sky);gl.uniform1i(gl.getUniformLocation(sky,'tex'),6);gl.useProgram(fx);gl.uniform1i(gl.getUniformLocation(fx,'tex'),7);gl.useProgram(pr);
 texture(TEXSRC('sky.png'),6,{ph:0});texture(TEXSRC('fx.png'),7,{clamp:true,ph:0,done:()=>{fxReady=true;}});gl.activeTexture(gl.TEXTURE0);
 skyBuf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
 fxBuf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferData(gl.ARRAY_BUFFER,1<<20,gl.DYNAMIC_DRAW);
}catch(error){console.warn("sky/fx shader unavailable; falling back to CSS sky and geometry-free effects:",error);sky=null;fx=null;gl.useProgram(pr);}
let a=[],blockers=[],activeMaterial=[.82,.04],weaponMotion=0,meta={trees:0,broadleaf:0,grass:0,rocks:0,rockFragments:0,foliageClusters:0,groundDetail:0,softShadowLayers:0,targetShadows:0,frostShells:0,powerFxDraws:0,lightingModel:'hemisphere-plus-directional',clouds:0,mountains:0,weaponParts:0,materialAttributes:2,muzzleFlash:true,hitExplosionDraws:0,tracerBufferCapacity:30};
// 2026-12-16: 30本分の固定Float32Arrayを再利用し、トレーサー表示中の毎フレームTypedArray生成を避ける。
const tracerBuffer=new Float32Array(30*6*11);
let targetFrame=null;
const P=(x,y,z)=>{if(!targetFrame){if(weaponMotion>0){const angle=weaponMotion*.52,ca=Math.cos(angle),sa=Math.sin(angle),px=x-.72,pz=z+1.15;return[.72+px*ca+pz*sa+weaponMotion*.10,y+weaponMotion*.10,-1.15-px*sa+pz*ca+weaponMotion*.12];}return[x,y,z];}const dx=x-targetFrame.x,dz=z-targetFrame.z,c=Math.cos(targetFrame.yaw),s=Math.sin(targetFrame.yaw);return[targetFrame.x+dx*c+dz*s,y,targetFrame.z-dx*s+dz*c];}, sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)};
function tri(A,B,C,col){let N=norm(cross(sub(B,A),sub(C,A)));for(let q of [A,B,C])a.push(...q,...N,...col,...activeMaterial);}
function quad(A,B,C,D,col){tri(A,B,C,col);tri(A,C,D,col);}
function targetColorFromHex(hex){const match=/^#([0-9a-f]{6})$/i.exec(String(hex||''));const value=match?match[1]:'687568';return [0,2,4].map(i=>parseInt(value.slice(i,i+2),16)/255);}
function box(x,y,z,w,h,d,c){let x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-d/2,z1=z+d/2;quad(P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),c);quad(P(x1,y0,z0),P(x0,y0,z0),P(x0,y1,z0),P(x1,y1,z0),c);quad(P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),c);quad(P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),c);quad(P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),c);quad(P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),c);}
function withMaterial(roughness,metalness,draw){const previous=activeMaterial;activeMaterial=[roughness,metalness];try{draw();}finally{activeMaterial=previous;}}
function matBox(x,y,z,w,h,d,c,roughness,metalness){withMaterial(roughness,metalness,()=>box(x,y,z,w,h,d,c));}
function matCyl(x,y,z,r,h,c,segments,roughness,metalness){withMaterial(roughness,metalness,()=>cyl(x,y,z,r,h,c,segments));}

// 2026-12-14: HP用の黒背景・水平ワールドバーは、背景なしのプレイヤー向きゲージに置換。
function billboardHpBar(x,y,z,r,hp,hpMax,scale,camera){if(hp==null||hpMax<=0)return;const ratio=Math.max(0,Math.min(1,hp/hpMax));if(ratio<=0)return;const width=r*2.5*scale,height=Math.max(.014,r*.16*scale),left=-width/2,right=left+width*ratio,up=camera.up,side=camera.right,point=(u,v)=>[x+side[0]*u+up[0]*v,y+side[1]*u+up[1]*v,z+side[2]*u+up[2]*v],color=[.10,.92,.12];quad(point(left,-height/2),point(right,-height/2),point(right,height/2),point(left,height/2),color);}
function cone(x,y,z,r,h,c){for(let i=0;i<20;i++){let t=i*Math.PI*2/20,u=(i+1)*Math.PI*2/20,shade=.9+.1*Math.sin(i*2.4);tri(P(x,y+h/2,z),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),c.map(v=>v*shade));}}
function ball(x,y,z,r,c,lat=9,lon=14){for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){let pt=(v,t)=>P(x+r*Math.cos(v)*Math.cos(t),y+r*Math.sin(v),z+r*Math.cos(v)*Math.sin(t)),v0=-Math.PI/2+j*Math.PI/lat,v1=v0+Math.PI/lat,t0=i*Math.PI*2/lon,t1=t0+Math.PI*2/lon;quad(pt(v0,t0),pt(v0,t1),pt(v1,t1),pt(v1,t0),c);}}
function ellipsoid(x,y,z,rx,ry,rz,c,lat=4,lon=7){for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){let pt=(v,t)=>P(x+rx*Math.cos(v)*Math.cos(t),y+ry*Math.sin(v),z+rz*Math.cos(v)*Math.sin(t)),v0=-Math.PI/2+j*Math.PI/lat,v1=v0+Math.PI/lat,t0=i*Math.PI*2/lon,t1=t0+Math.PI*2/lon;quad(pt(v0,t0),pt(v0,t1),pt(v1,t1),pt(v1,t0),c);}}
function blade(x,z,h,w,rot,col){const sx=Math.cos(rot)*w,sz=Math.sin(rot)*w,lean=Math.cos(rot+1.4)*h*.22,leanZ=Math.sin(rot+1.4)*h*.22,y=groundY(x,z)+.025;tri(P(x-sx,y,z-sz),P(x+lean,y+h,z+leanZ),P(x+sx,y,z+sz),col);}
function cyl(x,y,z,r,h,c){for(let i=0;i<10;i++){let t=i*Math.PI/5,u=(i+1)*Math.PI/5;quad(P(x+Math.cos(t)*r,y-h/2,z+Math.sin(t)*r),P(x+Math.cos(u)*r,y-h/2,z+Math.sin(u)*r),P(x+Math.cos(u)*r,y+h/2,z+Math.sin(u)*r),P(x+Math.cos(t)*r,y+h/2,z+Math.sin(t)*r),c);}}
function branch(ax,ay,az,bx,by,bz,r,c){const start=[ax,ay,az],end=[bx,by,bz],axis=norm(sub(end,start)),ref=Math.abs(axis[1])<.88?[0,1,0]:[1,0,0],u=norm(cross(axis,ref)),v=norm(cross(axis,u));for(let i=0;i<7;i++){const t=i*Math.PI*2/7,q=(i+1)*Math.PI*2/7,ring=(p,rad,a)=>P(p[0]+(u[0]*Math.cos(a)+v[0]*Math.sin(a))*rad,p[1]+(u[1]*Math.cos(a)+v[1]*Math.sin(a))*rad,p[2]+(u[2]*Math.cos(a)+v[2]*Math.sin(a))*rad);quad(ring(start,r,t),ring(start,r,q),ring(end,r*.22,q),ring(end,r*.22,t),c);}}
function cylZ(x,y,z,r,len,c){for(let i=0;i<12;i++){let t=i*Math.PI/6,u=(i+1)*Math.PI/6;quad(P(x+Math.cos(t)*r,y+Math.sin(t)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z-len),P(x+Math.cos(t)*r,y+Math.sin(t)*r,z-len),c);}}
function groundY(x,z){return-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);}
// 2026-12-16 15:16 JST: 旧2段の硬い接地影を4段の濃淡リングへ置換。影マップを使わず柔らかさを近似し、ブラウザ負荷を抑える。
function treeShadow(x,z,rx,rz){const radii=[1,.76,.48,.22,0],tones=[[.20,.22,.17],[.16,.18,.14],[.125,.145,.115],[.10,.12,.095]];for(let band=0;band<4;band++){const inner=radii[band+1],outer=radii[band],col=tones[band];for(let i=0;i<12;i++){const t=i*Math.PI/6,u=(i+1)*Math.PI/6,pt=(r,q)=>P(x+Math.cos(q)*rx*r,groundY(x+Math.cos(q)*rx*r,z+Math.sin(q)*rz*r)+.022,z+Math.sin(q)*rz*r);const a0=pt(inner,t),b=pt(outer,t),c=pt(outer,u),d=pt(inner,u);if(band===3){const center=P(x,groundY(x,z)+.022,z);tri(center,c,b,col);}else quad(a0,d,c,b,col);}}meta.softShadowLayers+=4;}

// 2026-12-21 焼野原マップ（ゾンビモード専用の2つ目の舞台）。森と同じバッファ内に別領域として一度だけ生成し、map切替で描画範囲を変える。
// 地面は灰色寄りの焦土で明るめ、遠景に焼けた幹・岩、周囲に燃え上がる炎（drawFires）を置いて敵の輪郭を見やすくする。乱数は固定シードで毎回同じ配置。
function seeded(seed){let s=seed>>>0;return()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
// 草原火災の炎: 燃え広がる「火線」(FRONTS: 長さ5〜14mに炎の舌を密に並べる)と、点在する小さな燃え残り(TUFTS)。位置は固定シード。
const FRONTS=(()=>{const r=seeded(20261221),list=[];for(let i=0;i<16;i++){const ang=i*2.399963+r()*.4,dist=i<6?12+r()*9:22+r()*40,len=5+r()*9,dir=r()*Math.PI,cx=Math.cos(ang)*dist,cz=7+Math.sin(ang)*dist,n=Math.round(len*3.4),tongues=[];for(let k=0;k<n;k++){const u=(k/(n-1)-.5)*len,env=1-Math.abs(u)/(len*.62);tongues.push({x:cx+Math.cos(dir)*u+(r()-.5)*.5,z:cz+Math.sin(dir)*u+(r()-.5)*.5,r:.16+r()*.2,h:(.8+r()*2.3)*(.45+.55*env),ph:r()*6.28,lean:(r()-.5)*.5});}list.push({x:cx,z:cz,len,dir,tongues});}return list;})();
const TUFTS=(()=>{const r=seeded(4242),list=[];for(let i=0;i<90;i++){const ang=r()*Math.PI*2,dist=8+r()*66,x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist;for(let k=0;k<3;k++)list.push({x:x+(r()-.5)*.7,z:z+(r()-.5)*.7,r:.08+r()*.1,h:.3+r()*.7,ph:r()*6.28,lean:(r()-.5)*.4});}return list;})();
// 2026-12-21 地面は「陣地まわり(x±36,z-30〜42)だけ3m格子、その外は12m格子」の段階分けに変更。以前は全域3m(約2.9万枚)で、森/焼野原/市街地の頂点の大半を占めていた。
// 細かい色むらは地面テクスチャ(texGround)が受け持つので、粗い格子でも見た目はほぼ変わらない。fn(中心x,中心z,格子幅)は色を返し、nullなら置かない。
function groundCells(fn){const emit=(x,z,s)=>{const c=fn(x+s/2,z-s/2,s);if(!c)return;quad(P(x,groundY(x,z),z),P(x+s,groundY(x+s,z),z),P(x+s,groundY(x+s,z-s),z-s),P(x,groundY(x,z-s),z-s),c);};
 for(let k=0;k<45;k++){const z=222-k*12;for(let i=0;i<40;i++){const x=-240+i*12;if(x>=-36&&x<36&&z<=42&&z>=-18)continue;emit(x,z,12);}}
 for(let z=42;z>-30;z-=3)for(let x=-36;x<36;x+=3)emit(x,z,3);}
function buildBurnt(){const r=seeded(777);
 groundCells((xc,zc,s)=>{const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),v=((ix*13+iz*7)%9)*.006,sc=(ix*5+iz*11)%7===0,base=[.26+v,.225+v,.20+v];return sc?(s>3?[base[0]*.7,base[1]*.7,base[2]*.7]:[.10+v,.085+v,.075+v]):base;});
 for(let i=0;i<70;i++){const ang=r()*Math.PI*2,dist=9+r()*78;let x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist;const h=1.2+r()*4.8,g=groundY(x,z);charTrunk(x,g,z,h,.12+r()*.1,r);
  if(i%2===0){branch(x,g+h*.7,z,x+(r()-.5)*1.4,g+h*.95,z+(r()-.5)*1.4,.035,[.06,.05,.045]);branch(x,g+h*.5,z,x+(r()-.5)*1.2,g+h*.75,z+(r()-.5)*1.2,.03,[.06,.05,.045]);}
  if(i%3===0)blockers.push({x,y:h*.5,z,r:.55});}
 for(let i=0;i<46;i++){const ang=r()*Math.PI*2,dist=8+r()*70,x=Math.cos(ang)*dist,z=7+Math.sin(ang)*dist,s=.25+r()*.7,sh=.8+r()*.3;rock(x,groundY(x,z)+s*.3,z,s*1.3,s*.6,s,[.2*sh,.19*sh,.18*sh],Math.random()*4e9);}
 for(const f of FRONTS){ellipsoid(f.x,groundY(f.x,f.z)+.04,f.z,f.len*.62,.05,2.2,[.045,.035,.03],2,12);}
}
// 2026-12-21 炎・煙・地面の照り返しは、テクスチャ(assets/tex/fx.png)付きの板ポリ(スプライト)へ移行。
// 旧: 炎の舌=6角形3段の立体(約36三角形/本)＋単色の円盤＋単色の煙の球 → 現行: 2三角形/本。色は旧パレット(黄橙の芯→橙→赤)を踏襲し、描画は加算寄りの半透明。
const FLAME_UV=[0,0,.25,1],SMOKE_UV=[.25,.5,.5,1],GLOW_UV=[.25,0,.5,.5],MOON_UV=[.5,0,1,1];
function fxQuad(arr,A,B,C,D,uv,c){const[u0,v0,u1,v1]=uv;for(const[pt,u,v]of[[A,u0,v0],[B,u1,v0],[C,u1,v1],[A,u0,v0],[C,u1,v1],[D,u0,v1]])arr.push(pt[0],pt[1],pt[2],u,v,c[0],c[1],c[2],c[3]);}
function drawFires(o){if(!fx||!fxReady||!lastMVP)return;const time=performance.now()/1000,t=time*.35,b=basis(o),ex=b.eye[0],ez=b.eye[2],R=b.right,U=b.up;meta.fires=0;
 const ok=(x,z,lim)=>{const dx=x-ex,dz=z-ez,d2=dx*dx+dz*dz;return d2<lim*lim&&(dx*b.forward[0]+dz*b.forward[2]>-8||d2<400);};
 const flame=[],smoke=[],glow=[];
 const tongue=q=>{const g=groundY(q.x,q.z),fl=1+.1*Math.sin(t*5+q.ph),h=q.h*.5*fl*1.3,w=q.r*4.6,lx=q.lean*.25+.05*Math.sin(t*2+q.ph),lz=.04*Math.sin(t*1.7+q.ph*1.3),tx=lx*h*.9,tz=lz*h*.9,rx=R[0]*w/2,rz=R[2]*w/2;
  fxQuad(flame,[q.x-rx,g,q.z-rz],[q.x+rx,g,q.z+rz],[q.x+rx*.8+tx,g+h,q.z+rz*.8+tz],[q.x-rx*.8+tx,g+h,q.z-rz*.8+tz],FLAME_UV,[.86+.14*Math.sin(q.ph*3),0,q.ph,.9]);meta.fires++;};
 for(const f of(curMap==="city"?cityFronts:FRONTS)){if(!ok(f.x,f.z,90))continue;const g=groundY(f.x,f.z)+.08,dx=Math.cos(f.dir)*f.len*.7,dz=Math.sin(f.dir)*f.len*.7,nx=-Math.sin(f.dir)*(f.w||2.2),nz=Math.cos(f.dir)*(f.w||2.2);
  fxQuad(glow,[f.x-dx-nx,g,f.z-dz-nz],[f.x+dx-nx,g,f.z+dz-nz],[f.x+dx+nx,g,f.z+dz+nz],[f.x-dx+nx,g,f.z-dz+nz],GLOW_UV,[1,.3,.05,.55]);
  for(let k=0;k<f.tongues.length;k+=3)tongue(f.tongues[k]);
  // 炎の上にたなびく黒煙（暗色の半透明スプライト）
  for(let k=0;k<(f.len<1?0:2);k++){const rise=4.2+k*2.2+.5*Math.sin(t*.7+k+f.x),s=(.8+k*.45)*2.4,x=f.x+Math.cos(f.dir)*(k-1.5)*1.4+Math.sin(t*.5+k)*.6,z=f.z+Math.sin(f.dir)*(k-1.5)*1.4,y=groundY(f.x,f.z)+rise,cx=[R[0]*s,R[1]*s,R[2]*s],cy=[U[0]*s,U[1]*s,U[2]*s];
   fxQuad(smoke,[x-cx[0]-cy[0],y-cx[1]-cy[1],z-cx[2]-cy[2]],[x+cx[0]-cy[0],y+cx[1]-cy[1],z+cx[2]-cy[2]],[x+cx[0]+cy[0],y+cx[1]+cy[1],z+cx[2]+cy[2]],[x-cx[0]+cy[0],y-cx[1]+cy[1],z-cx[2]+cy[2]],SMOKE_UV,[.055,.045,.04,.6]);}}
 if(curMap!=="city")for(let k=0;k<TUFTS.length;k+=2){const q=TUFTS[k];if(ok(q.x,q.z,55))tongue(q);}
 if(curMap==="city")for(const l of cityLamps){if(!ok(l.x,l.z,75))continue;const g=groundY(l.gx,l.gz)+.08,s=7.5,q=.9;fxQuad(glow,[l.gx-s,g,l.gz-s],[l.gx+s,g,l.gz-s],[l.gx+s,g,l.gz+s],[l.gx-s,g,l.gz+s],GLOW_UV,[1,.72,.38,.3]);fxQuad(glow,[l.x-(R[0]+U[0])*q,l.y-(R[1]+U[1])*q,l.z-(R[2]+U[2])*q],[l.x+(R[0]-U[0])*q,l.y+(R[1]-U[1])*q,l.z+(R[2]-U[2])*q],[l.x+(R[0]+U[0])*q,l.y+(R[1]+U[1])*q,l.z+(R[2]+U[2])*q],[l.x-(R[0]-U[0])*q,l.y-(R[1]-U[1])*q,l.z-(R[2]-U[2])*q],GLOW_UV,[1,.8,.5,.5]);}
 const ns=smoke.length/9,ng=glow.length/9,nf=flame.length/9,total=ns+ng+nf;if(!total)return;
 const data=new Float32Array(Math.min(total*9,(1<<20)/4));data.set(smoke.concat(glow,flame).slice(0,data.length));
 gl.useProgram(fx);gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferSubData(gl.ARRAY_BUFFER,0,data);
 for(const[loc,n,off]of[[0,3,0],[1,2,12],[2,4,20]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,36,off);}
 gl.uniformMatrix4fv(FU.mvp,false,lastMVP);gl.uniform1f(FU.time,time);gl.enable(gl.BLEND);gl.depthMask(false);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniform1f(FU.mode,1);if(ns)gl.drawArrays(gl.TRIANGLES,0,ns);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);if(ng)gl.drawArrays(gl.TRIANGLES,ns,ng);gl.uniform1f(FU.mode,0);if(nf)gl.drawArrays(gl.TRIANGLES,ns+ng,Math.min(nf,data.length/9-ns-ng));
 gl.depthMask(true);gl.disable(gl.BLEND);useMain();}
// 2026-12-21 撃破エフェクト「血しぶき」: 命中点から血滴が放物線で飛び散り、着地点に染みが残り、足元の血溜まりが広がる。染みと血溜まりは数秒残って縮んで消える。
// 位置は経過時間からの解析式(等加速度)で求めるため状態を持たない。設定でオフにできる(o.deathFxが空)。
function drawDeathFx(o){const list=Array.isArray(o.deathFx)?o.deathFx.slice(-10):[];meta.deathFxDraws=0;targetFrame=null;if(!list.length)return;const first=a.length;
 for(const e of list){const life=Math.max(0,Math.min(1,e.life/e.maxLife));if(life<=0)continue;const sec=(1-life)*e.maxLife,c=e.position,gy=groundY(c[0],c[2]),shrink=Math.min(1,life/.22);
  for(let i=0;i<30;i++){const ang=i*2.39996,cs=Math.cos(ang),sn=Math.sin(ang),up=1.4+(i%4)*.9,hv=.9+(i%6)*.55,tl=(up+Math.sqrt(up*up+19.6*Math.max(.05,c[1]-gy)))/9.8;
   if(sec<tl){const x=c[0]+cs*hv*sec,z=c[2]+sn*hv*sec,y=c[1]+up*sec-4.9*sec*sec,r=.022+(i%3)*.012;ball(x,y,z,r,[.5,.03,.04],3,5);branch(x,y,z,x-cs*hv*.035,y-(up-9.8*sec)*.035,z-sn*hv*.035,r*.7,[.4,.02,.03]);}
   else{const x=c[0]+cs*hv*tl,z=c[2]+sn*hv*tl,r=(.05+(i%4)*.025)*Math.min(1,(sec-tl)*8+.3)*shrink;ellipsoid(x,groundY(x,z)+.026+(i%5)*.002,z,r*1.5,.008,r,[.30,.015,.02],2,7);}}
  const pool=Math.min(1,Math.max(0,(sec-.25)/1.3))*shrink;if(pool>0)ellipsoid(c[0],gy+.02,c[2],.12+.8*pool,.008,.1+.55*pool,[.22,.01,.015],2,14);
  meta.deathFxDraws++;}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,.07,0,0);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}}
// 2026-12-22 ウェーブ間の強化の専用エフェクト。位置は経過時間からの解析式で求め、状態を持たない。
// blast=爆発弾(実際の爆風範囲まで広がる衝撃波と火柱) / drain=吸血(敵から自分へ飛ぶ赤い光球) / frost=氷結弾(飛び散る氷片) / phoenix=不死鳥(周囲の炎の柱と火の鳥の翼)
function fxRing(x,y,z,r,w,c,n=28){for(let i=0;i<n;i++){const a0=i*Math.PI*2/n,a1=(i+1)*Math.PI*2/n;branch(x+Math.cos(a0)*r,y,z+Math.sin(a0)*r,x+Math.cos(a1)*r,y,z+Math.sin(a1)*r,w,c);}}
const POWER_FX={
 blast:{glow:[.55,.2,.02],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),R=e.radius*Math.min(1,k*2.2),f=1-k;
  fxRing(x,y+.08,z,R,.09*f+.015,[1,.55,.08]);fxRing(x,y+.35,z,R*.7,.05*f+.01,[1,.85,.25]);
  for(let i=0;i<14;i++){const g=i*2.39996,d=R*(.25+(i%5)*.17),h=(.5+(i%3)*.45)*Math.sin(Math.PI*Math.min(1,k*1.3));if(h>.02)branch(x+Math.cos(g)*d,y,z+Math.sin(g)*d,x+Math.cos(g)*d*1.1,y+h,z+Math.sin(g)*d*1.1,.11*f+.01,i%2?[1,.3,.02]:[1,.65,.05]);}
  ball(x,y+.8,z,.7*f*f+.02,[1,.75,.2],7,10);}},
 drain:{glow:[.6,0,.05],draw(e,k){const s=e.position,t=e.to;
  for(let i=0;i<10;i++){const u=Math.max(0,Math.min(1,k*1.5-i*.05));if(u<=0||u>=1)continue;const g=i*2.39996,arc=Math.sin(Math.PI*u),q=u*u,p=[s[0]+(t[0]-s[0])*q+Math.cos(g)*arc*.6,s[1]+(t[1]-s[1])*q+arc*(.5+(i%3)*.25),s[2]+(t[2]-s[2])*q+Math.sin(g)*arc*.6];
   ball(p[0],p[1],p[2],.07*(1-u*.7),[1,.06,.14],4,6);}}},
 frost:{glow:[.12,.4,.6],draw(e,k){const[x,y,z]=e.position,f=1-k;
  for(let i=0;i<12;i++){const g=i*2.39996,d=.2+k*(.8+(i%3)*.25),h=((i%4)-1.5)*.28;branch(x+Math.cos(g)*d*.45,y+h*.5,z+Math.sin(g)*d*.45,x+Math.cos(g)*d,y+h,z+Math.sin(g)*d,.05*f+.006,i%2?[.55,.88,1]:[.92,.98,1]);}
  fxRing(x,groundY(x,z)+.06,z,.3+k*.9,.03*f+.006,[.5,.85,1],18);}},
 // 2026-12-24 手榴弾の爆発: 白い閃光→火球→地を走る衝撃波→飛び散る破片→黒煙と焦げ跡
 grenade:{glow:[.85,.34,.04],draw(e,k){const[x,py,z]=e.position,y=groundY(x,z),R=e.radius,f=1-k,burst=Math.min(1,k*5);
  ellipsoid(x,y+.015,z,R*.34,.012,R*.34,[.04,.03,.02],2,18);
  if(k<.12)ball(x,py+.4,z,R*.3*(1-k*5),[1,.98,.85],8,12);
  if(k<.55){const s=R*.3*burst*(1-k);ball(x,py+.5+k,z,s,[1,.38,.02],8,12);ball(x,py+.7+k*1.4,z,s*.65,[1,.8,.2],7,10);}
  fxRing(x,y+.08,z,R*Math.min(1,k*3.5),.16*f*f+.008,[1,.75,.25],40);fxRing(x,y+.45,z,R*.7*Math.min(1,k*3),.06*f*f+.004,[1,.95,.7],32);
  for(let i=0;i<26;i++){const g=i*2.39996,d=R*(.25+(i%6)*.15)*Math.min(1,k*2.4),h=Math.max(0,(1+(i%4)*.55)*Math.sin(Math.PI*Math.min(1,k*1.7))),ux=x+Math.cos(g)*d,uz=z+Math.sin(g)*d;
   if(k<.6)branch(ux,y+h,uz,ux+Math.cos(g)*.22*f,y+h+.12*f,uz+Math.sin(g)*.22*f,.035*f+.008,i%3?[1,.55,.04]:[1,.92,.4]);}}},
 grenadeSmoke:{glow:[0,0,0],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),R=e.radius,f=1-k;
  if(k>.15)for(let i=0;i<9;i++){const g=i*2.39996,d=R*.22*(.4+(i%3)*.4),rise=(k-.15)*(2.2+(i%3)*.8),s=(.16+(i%3)*.08)*Math.min(1,(k-.15)*5)*Math.min(1,f*2.4);if(s>.02)ball(x+Math.cos(g)*d,y+.35+rise,z+Math.sin(g)*d,s,[.11,.10,.09],5,8);}}},
 phoenix:{glow:[.65,.25,0],draw(e,k){const[x,,z]=e.position,y=groundY(x,z),f=1-k,rise=Math.min(1,k*3);
  fxRing(x,y+.1,z,1+k*7,.14*f+.02,[1,.6,.05],40);fxRing(x,y+.5,z,.8+k*4.5,.07*f+.012,[1,.9,.3],40);
  for(let i=0;i<18;i++){const g=i*Math.PI/9+k*2,d=2.6+(i%2)*.5,h=(1.4+(i%3)*.8)*rise*f;if(h>.03)branch(x+Math.cos(g)*d,y,z+Math.sin(g)*d,x+Math.cos(g+.25)*d*.92,y+h,z+Math.sin(g+.25)*d*.92,.16*f+.015,i%2?[1,.32,.02]:[1,.72,.08]);}
  for(let i=0;i<40;i++){const g=i*2.39996,d=.9+(i%7)*.45,h=((i*.137+k*1.6)%1)*3.6;ball(x+Math.cos(g+k*3)*d,y+h,z+Math.sin(g+k*3)*d,.045*f+.008,[1,.8,.2],3,5);}
  // 正面(復活した瞬間の向き)に立ち上がる火の鳥の翼
  const l=Math.hypot(e.forward[0],e.forward[2])||1,F=[e.forward[0]/l,0,e.forward[2]/l],R=[-F[2],0,F[0]];
  for(const sd of [-1,1])for(let i=0;i<7;i++){const a=.15+i*.2,len=(1.2+i*.28)*rise,bx=x+F[0]*4,bz=z+F[2]*4,by=y+1.4+k*1.6;
   branch(bx+R[0]*sd*.2,by,bz+R[2]*sd*.2,bx+R[0]*sd*(.2+Math.cos(a-.5)*len),by+Math.sin(a-.5)*len+.3,bz+R[2]*sd*(.2+Math.cos(a-.5)*len),.11*f+.01,i%2?[1,.45,.03]:[1,.78,.12]);}}}
};
function drawPowerFx(o){const list=Array.isArray(o.powerFx)?o.powerFx.slice(-24):[];meta.powerFxDraws=0;targetFrame=null;if(!list.length)return;const first=a.length;
 for(const e of list){const d=POWER_FX[e.type],k=1-Math.max(0,Math.min(1,e.life/e.maxLife));if(!d||k>=1)continue;
  d.draw(e,k);meta.powerFxDraws++;
  if(a.length>first){const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,d.glow[0],d.glow[1],d.glow[2]);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}}}
// 氷結中の敵の体にまとわりつく氷の結晶
function drawFrostShell(p){for(let i=0;i<9;i++){const g=i*2.39996,h=.2+(i%5)*.34,x=p[0]+Math.cos(g)*.3,z=p[2]+Math.sin(g)*.3,y=p[1]+h;branch(x,y,z,x+Math.cos(g)*.16,y+.2,z+Math.sin(g)*.16,.045,i%2?[.55,.88,1]:[.9,.97,1]);}
 fxRing(p[0],groundY(p[0],p[2])+.05,p[2],.55,.025,[.5,.85,1],16);}
// 2026-12-21 岩: 球をそのまま使わず、頂点を乱数でずらした角ばった多面体にし、面ごとに明るさを変える。上向きの面は苔色寄り。
function rock(x,y,z,sx,sy,sz,c,seed,lat=5,lon=8){const r=seeded(seed),rows=[];for(let j=0;j<=lat;j++){const v=-Math.PI/2+j*Math.PI/lat,row=[];for(let i=0;i<lon;i++){const t=i*Math.PI*2/lon,k=(j===0||j===lat)?1:.78+r()*.44;row.push(P(x+sx*k*Math.cos(v)*Math.cos(t),y+sy*k*Math.sin(v)*(j===0?.6:1),z+sz*k*Math.cos(v)*Math.sin(t)));}rows.push(row);}
 for(let j=0;j<lat;j++)for(let i=0;i<lon;i++){const n=(i+1)%lon,sh=.78+r()*.34,moss=j>=lat-2&&r()<.55;quad(rows[j][i],rows[j][n],rows[j+1][n],rows[j+1][i],moss?[c[0]*sh*.82,c[1]*sh*1.1,c[2]*sh*.8]:c.map(v=>v*sh));}}
// 2026-12-21 焼け残った幹: 根元が太く、先へ細くなり、折れた先端がギザギザの炭化した幹(旧: 単純な円筒=「筒」に見えた)。
function charTrunk(x,g,z,h,rad,r){const n=9,cols=[[.055,.047,.042],[.082,.066,.054],[.062,.052,.046]],prof=[[-.15,1.8],[.06,1.3],[.4,1],[.78,.8],[1,.6]],rings=prof.map(([t,s],k)=>{const row=[];for(let i=0;i<n;i++){const a=i*Math.PI*2/n,rr=rad*s*(.86+r()*.28);row.push(P(x+Math.cos(a)*rr+(k>2?(r()-.5)*rad*.3:0),g+h*t+(k===4?h*.1*(i%2?r():-r()*.4):0),z+Math.sin(a)*rr));}return row;});
 for(let k=0;k<4;k++)for(let i=0;i<n;i++)quad(rings[k][i],rings[k][(i+1)%n],rings[k+1][(i+1)%n],rings[k+1][i],cols[(i+k)%3]);
 const top=rings[4];for(let i=0;i<n;i++)tri(top[i],top[(i+1)%n],i%3===0?P(x,g+h*(1.05+r()*.08),z):P(x+(r()-.5)*rad*.5,g+h*(.96+r()*.05),z+(r()-.5)*rad*.5),[.05,.04,.035]);}
// 2026-12-21 市街地マップ（ゾンビモード専用の3つ目の舞台）。森・焼野原と同じバッファ内に一度だけ生成し、map切替で描画範囲を変える。
// 陣地中心(0,7)から半径CLEAR(34m)以内はスポーン範囲(14〜19m)を含めて建物・車を置かない(街灯・低い瓦礫・バリア・ドラム缶のみ)。建物・車はそれより遠い背景。
// 建物は「箱＋壁面テクスチャ(facade.png: 窓・外壁・夜に点灯する窓)」で表現し、軽さを優先。Material.y=5.0で壁面テクスチャ、7.0で自発光(街灯・テールランプ)を示す。
let cityFronts=[],cityLamps=[];
function buildCity(){const r=seeded(31337),CX=0,CZ=7,CLEAR=38,gy=groundY;
 const gq=(x0,z0,x1,z1,y,c)=>quad(P(x0,gy(x0,z0)+y,z0),P(x1,gy(x1,z0)+y,z0),P(x1,gy(x1,z1)+y,z1),P(x0,gy(x0,z1)+y,z1),c);
 const mkFront=(x,z,len,n,hmin,hr,rad,dir,w)=>{const tongues=[];for(let k=0;k<n;k++){const u=(k/Math.max(1,n-1)-.5)*len;tongues.push({x:x+Math.cos(dir)*u+(r()-.5)*rad,z:z+Math.sin(dir)*u+(r()-.5)*rad,r:.14+r()*.14,h:hmin+r()*hr,ph:r()*6.28,lean:(r()-.5)*.5});}cityFronts.push({x,z,len,dir,w:w||1.2,tongues});};
 // 地面(コンクリート/土)
  const gG=()=>{groundCells((xc,zc,s)=>{const d=Math.hypot(xc-CX,zc-CZ);if(d>155)return null;const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),v=((ix*13+iz*7)%9)*.006,dirt=s<4&&(ix*5+iz*11)%7===0,k=Math.min(1,Math.max(0,(d-CLEAR)/14));return dirt?[.16+v,.17+v,.14+v]:[.44+v-(.23*k),.43+v-(.225*k),.40+v-(.21*k)];});};
 // 道路: 60m間隔の格子。歩道(幅19)の上に車道(幅13)を重ねる
 const strip=(alongX,c0,hw,y,col,vary)=>{const t0=alongX?-240:-318,t1=alongX?240:222;for(let t=t0,i=0;t<t1;t+=12,i++){const cc=vary?col.map(q=>q+((i*7+Math.round(c0))%5)*.004):col;if(alongX)gq(t,c0-hw,t+12,c0+hw,y,cc);else gq(c0-hw,t,c0+hw,t+12,y,cc);}};
  const gS=()=>{for(let k=-4;k<=4;k++){strip(false,60*k,9.5,.09,[.46,.45,.42],true);}for(let k=-5;k<=3;k++){strip(true,CZ+60*k,9.5,.09,[.46,.45,.42],true);}};
  const gR=()=>{for(let k=-4;k<=4;k++){strip(false,60*k,6.5,.13,[.36,.365,.38],true);}for(let k=-5;k<=3;k++){strip(true,CZ+60*k,6.5,.13,[.36,.365,.38],true);}};
 // 路面標示: 中央の黄色破線と横断歩道
 const dash=(alongX,c0)=>{for(let t=-236;t<236;t+=6){const m=((t+1.5)%60+60)%60,off=Math.min(m,60-m);if(off<9)continue;if(alongX)gq(t,c0-.09,t+3,c0+.09,.22,[.72,.58,.14]);else gq(c0-.09,t,c0+.09,t+3,.22,[.72,.58,.14]);}};
  const gD=()=>{for(let k=-4;k<=4;k++)dash(false,60*k);for(let k=-5;k<=3;k++)dash(true,CZ+60*k);};
  const gX=()=>{for(let X=-60;X<=60;X+=60)for(let Z=CZ-60;Z<=CZ+60;Z+=60)for(const[dx,dz]of[[1,0],[-1,0],[0,1],[0,-1]])for(let s=0;s<9;s++){const p=-5.4+s*1.35,a=7.5,b=10.5,w=[.66,.65,.6];if(dx)gq(X+Math.min(dx*a,dx*b),Z+p-.3,X+Math.max(dx*a,dx*b),Z+p+.3,.22,w);else gq(X+p-.3,Z+Math.min(dz*a,dz*b),X+p+.3,Z+Math.max(dz*a,dz*b),.22,w);}};
 // マンホール
  const gM=()=>{for(let i=0;i<7;i++){const a=r()*6.28,d=10+r()*40,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d;if(Math.abs(x)<5.5||Math.abs(z-CZ)<5.5)ellipsoid(x,gy(x,z)+.2,z,.5,.015,.5,[.06,.06,.065],2,10);}};
 // 建物(背景): 壁面テクスチャ付きの箱。屋上にパラペット・室外機・タンク。CLEAR+2以内の区画は作らない
 const PAL=[[.55,.30,.24],[.62,.60,.56],[.66,.58,.45],[.34,.40,.46],[.46,.47,.50],[.50,.36,.30],[.58,.56,.50]];let nb=0;
 const tower=(cx,cz,w,d,h,col)=>{/* 窓が建物の端・屋上で切れないよう、幅/奥行を5m(窓1列)、高さを5.1m(1階)の整数倍に揃え、5mの格子に角を合わせる */
  w=Math.max(10,5*Math.round(w/5));d=Math.max(10,5*Math.round(d/5));h=5.1*Math.max(3,Math.round(h/5.1));cx=5*Math.round((cx-w/2)/5)+w/2;cz=5*Math.round((cz-d/2)/5)+d/2;const near=Math.hypot(cx-CX,cz-CZ)<135;
  withMaterial(.999,5.0,()=>box(cx,(h-1.5)/2,cz,w,h+1.5,d,col));withMaterial(.999,9.0,()=>box(cx,2.55,cz,w+.08,5.1,d+.08,[.11,.11,.12]));
  if(!near){box(cx,h+.2,cz,w+.2,.4,d+.2,[.2,.2,.2]);return;}
  box(cx,h+.06,cz,w+.2,.14,d+.2,[.13,.13,.13]);
  for(const[sx,sz,bw,bd]of[[0,d/2,w+.2,.35],[0,-d/2,w+.2,.35],[w/2,0,.35,d],[-w/2,0,.35,d]])box(cx+sx,h+.45,cz+sz,bw,.9,bd,[.26,.26,.25]);
  for(let q=0,n=1+Math.floor(r()*3);q<n;q++)box(cx+(r()-.5)*w*.6,h+1,cz+(r()-.5)*d*.6,1.2+r()*1.4,1.1,1+r()*1.2,[.46,.46,.45]);
  if(r()<.3){cyl(cx+(r()-.5)*w*.5,h+2.1,cz+(r()-.5)*d*.5,1.0,2.2,[.30,.22,.16]);}};
 for(let bi=-4;bi<=3;bi++)for(let bj=-5;bj<=3;bj++){const x0=60*bi+10.5,z0=CZ+60*bj+10.5,lots=[];
  // 各ブロック(60m角)に必ず1棟(25%は対角にもう1棟)だけ置き、街全体に均等に散らす。陣地に近すぎる区画は別の区画に回す
  for(let a=0;a<2;a++)for(let b=0;b<2;b++){const w=11+r()*6,d=11+r()*6,cx=x0+10+a*20+(r()-.5)*2.5,cz=z0+10+b*20+(r()-.5)*2.5,dist=Math.hypot(cx-CX,cz-CZ),h=10+r()*(dist>110?52:30),col=PAL[Math.floor(r()*PAL.length)],tall=r()<.2,ruin=r()<.25;
   const nx=Math.max(Math.abs(cx-CX)-w/2,0),nz=Math.max(Math.abs(cz-CZ)-d/2,0);lots.push({cx,cz,w,d,h,col,tall,ruin,ok:Math.hypot(nx,nz)>=CLEAR+5&&dist<135});}
  const s0=(((bi*3+bj*5)%4)+4)%4,order=[s0,s0^3,s0^1,s0^2];let want=1+(r()<.25?1:0);
  for(const i of order){if(want<=0)break;const l=lots[i];if(!l.ok)continue;want--;const{cx,cz,w,d,h,col}=l;
   tower(cx,cz,w,d,h,col);nb++;if(l.tall)tower(cx+(r()-.5)*w*.2,cz+(r()-.5)*d*.2,w*.55,d*.55,h+8+r()*14,col);
   if(l.ruin)for(let q=0;q<2;q++)rock(cx+(r()-.5)*w*.6,h+.5,cz+(r()-.5)*d*.6,1.8,.8,1.4,[.30,.29,.27],r()*4e9);}}
 meta.buildings=nb;
 // 車(背景): 箱の組み合わせ。陣地から42m以内には置かない。焼け焦げた車の一部は燃えている
 const CARC=[[.55,.10,.10],[.12,.20,.42],[.56,.56,.58],[.07,.07,.08],[.6,.5,.2],[.22,.3,.24],[.35,.36,.38],[.7,.68,.62]];let nc=0;
 const car=(x,z,yaw,col,type,burnt,light)=>{const g=groundY(x,z),L=type===2?10.5:type===1?5.2:4.4,Wd=type===2?2.5:type===1?2.0:1.8,H=type===2?2.7:1.9,c=burnt?[.07,.06,.055]:col,glass=burnt?[.05,.045,.04]:[.04,.055,.07],dark=[.03,.03,.035];
  targetFrame={x,y:0,z,yaw};
  if(type===0){box(x,g+.55,z,L,.7,Wd,c);box(x,g+.28,z,L-.1,.3,Wd-.05,dark);box(x-.25,g+1.12,z,2.3,.58,Wd-.22,c);box(x-.25,g+1.13,z,2.34,.36,Wd-.2,glass);}
  else{box(x,g+H/2+.35,z,L,H,Wd,c);box(x,g+H*.62+.35,z,L+.02,H*.3,Wd+.02,glass);box(x,g+.3,z,L-.1,.4,Wd-.05,dark);}
  for(const sx of type===2?[-3.4,3.2]:[-L*.32,L*.32]){cylZ(x+sx,g+.36,z+Wd/2+.02,.36,.26,[.03,.03,.03]);cylZ(x+sx,g+.36,z-Wd/2+.24,.36,.26,[.03,.03,.03]);}
  if(light&&!burnt)withMaterial(.999,7.0,()=>{for(const s of[-1,1])box(x-L/2,g+.62,z+s*Wd*.3,.05,.12,.3,[.55,.04,.03]);});
  targetFrame=null;nc++;if(burnt&&light)mkFront(x,z,L*.5,9,1.0,1.6,.8,yaw,1.5);};
 const lineCars=(alongX,c0)=>{for(let t=-230;t<230;t+=14+r()*16){if(r()<.55)continue;const lane=(r()<.5?-1:1)*(2+r()*1.4),x=alongX?t:c0+lane,z=alongX?c0+lane:t;if(Math.hypot(x-CX,z-CZ)<42||Math.hypot(x-CX,z-CZ)>135)continue;const m=((alongX?t:t-CZ)%60+60)%60,off=Math.min(m,60-m);if(off<9)continue;
   const ty=r(),type=ty<.1?2:ty<.28?1:0,burnt=r()<.22,yaw=(alongX?0:Math.PI/2)+(lane>0?Math.PI:0)+(r()<.25?(r()-.5)*.7:0);car(x,z,yaw,CARC[Math.floor(r()*CARC.length)],type,burnt,r()<.5);}};
 for(let k=-4;k<=4;k++)lineCars(false,60*k);for(let k=-5;k<=3;k++)lineCars(true,CZ+60*k);meta.cars=nc;
 // 街灯: 歩道沿い(遠景まで)と交差点の四隅。点灯するものは地面に光だまりが出る(drawFires)。低いので陣地の近くにも置く
 const lamp=(x,z,tx,tz,lit)=>{if(Math.hypot(x-CX,z-CZ)>135)return;const g=groundY(x,z),lean=(r()-.5)*.5,ex=x+lean,dl=Math.hypot(tx-x,tz-z)||1,ax=(tx-x)/dl,az=(tz-z)/dl,hx=ex+ax*1.7,hz=z+az*1.7;
  branch(x,g,z,ex,g+7.2,z,.1,[.10,.10,.11]);branch(ex,g+7.1,z,hx,g+7.0,hz,.05,[.10,.10,.11]);withMaterial(.999,lit?7.0:.6,()=>box(hx,g+6.93,hz,.7,.12,.35,lit?[.95,.78,.5]:[.2,.2,.21]));
  if(lit)cityLamps.push({x:hx,y:g+6.9,z:hz,gx:hx,gz:hz});if(Math.hypot(x-CX,z-CZ)<45)blockers.push({x,y:3,z,r:.3});};
 for(const sx of[-8.5,8.5])for(const sz of[-8.5,8.5])lamp(sx,CZ+sz,0,CZ,r()<.7);
 for(let k=-4;k<=4;k++)for(let t=-200;t<200;t+=45){for(const s of[-8,8]){const x=60*k+s,z=t+r()*6;if(Math.hypot(x-CX,z-CZ)>14)lamp(x,z,60*k,z,r()<.5);}}
 for(let k=-5;k<=3;k++)for(let t=-200;t<200;t+=45){for(const s of[-8,8]){const z=CZ+60*k+s,x=t+r()*6;if(Math.hypot(x-CX,z-CZ)>14)lamp(x,z,x,CZ+60*k,r()<.5);}}
 // 低い小物(陣地周辺にも置いてよい): 瓦礫・鉄筋・バリア・ドラム缶・コーン・ごみ箱
 for(let i=0;i<35;i++){const a=r()*6.28,d=9+r()*58,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,gyv=gy(x,z);
  for(let k=0,n=2+Math.floor(r()*3);k<n;k++){const s=.3+r()*.7,px=x+(r()-.5)*1.8,pz=z+(r()-.5)*1.8,sh=.8+r()*.4,brick=r()<.3;rock(px,gy(px,pz)+s*.3,pz,s*1.2,s*(r()<.4?.25:.55),s,brick?[.40*sh,.20*sh,.15*sh]:[.36*sh,.35*sh,.33*sh],r()*4e9,3,6);}
  if(r()<.3)for(let q=0;q<2;q++)branch(x,gyv+.25,z,x+(r()-.5)*1.1,gyv+.8+r()*.5,z+(r()-.5)*1.1,.012,[.25,.13,.07]);}
 for(let i=0;i<6;i++){const a=r()*6.28,d=10+r()*38,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);targetFrame={x,y:0,z,yaw:r()*6.28};box(x,g+.2,z,2.4,.4,.6,[.5,.5,.48]);box(x,g+.62,z,2.4,.42,.36,[.48,.48,.46]);targetFrame=null;blockers.push({x,y:.4,z,r:.9});}
 const DR=[[.45,.10,.08],[.10,.20,.40],[.20,.30,.15]];for(let i=0;i<6;i++){const a=r()*6.28,d=11+r()*30,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);cyl(x,g+.45,z,.3,.9,DR[i%3]);if(i<2)mkFront(x,z,.5,4,.9,.7,.2,0,.9);}
 for(let i=0;i<8;i++){const a=r()*6.28,d=9+r()*40,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d;cone(x,gy(x,z)+.25,z,.16,.5,[.9,.35,.05]);}
 for(let i=0;i<3;i++){const a=r()*6.28,d=22+r()*20,x=Math.cos(a)*d,z=CZ+Math.sin(a)*d,g=gy(x,z);box(x,g+.6,z,2,1.2,1.1,[.10,.20,.12]);box(x,g+1.25,z,2.05,.1,1.15,[.07,.13,.08]);}
 // 描画順: 上に重なる層(白線→車道→歩道)を先、地面を最後にして、手前の層で隠れる部分は深度テストで早く捨てる(重いシェーダの重ね塗りを避ける)
 withMaterial(.999,9.0,()=>{gM();gD();gX();gR();gS();gG();});
}
// 市街地を60m角のチャンクに並べ替え、描画時にカメラの視錐台外・遠方のチャンクを丸ごと省く(GPU負荷の大半を占める頂点処理の削減)。
let cityChunks=[];
function chunkCity(start){const T=a.slice(start*11),n=Math.floor(T.length/33),map=new Map(),S=60;
 for(let i=0;i<n;i++){const o=i*33,cx=(T[o]+T[o+11]+T[o+22])/3,cz=(T[o+2]+T[o+13]+T[o+24])/3,k=Math.floor(cx/S)+','+Math.floor(cz/S);let g=map.get(k);if(!g){g={t:[]};map.set(k,g);}g.t.push(i);}
 a.length=start*11;cityChunks=[];
 for(const g of map.values()){const s=a.length/11;let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
  for(const i of g.t){for(let j=0;j<33;j++)a.push(T[i*33+j]);for(let v=0;v<3;v++){const x=T[i*33+v*11],y=T[i*33+v*11+1],z=T[i*33+v*11+2];x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);z0=Math.min(z0,z);z1=Math.max(z1,z);}}
  cityChunks.push({s,e:a.length/11,x:(x0+x1)/2,y:(y0+y1)/2,z:(z0+z1)/2,r:Math.hypot(x1-x0,y1-y0,z1-z0)/2});}}
function drawCityChunks(m,eye){cityChunks.sort((p,q)=>Math.hypot(p.x-eye[0],p.z-eye[2])-Math.hypot(q.x-eye[0],q.z-eye[2]));const pl=[[m[3]+m[0],m[7]+m[4],m[11]+m[8],m[15]+m[12]],[m[3]-m[0],m[7]-m[4],m[11]-m[8],m[15]-m[12]],[m[3]+m[1],m[7]+m[5],m[11]+m[9],m[15]+m[13]],[m[3]-m[1],m[7]-m[5],m[11]-m[9],m[15]-m[13]],[m[3]+m[2],m[7]+m[6],m[11]+m[10],m[15]+m[14]],[m[3]-m[2],m[7]-m[6],m[11]-m[10],m[15]-m[14]]];
 for(const c of cityChunks){if(Math.hypot(c.x-eye[0],c.z-eye[2])-c.r>125)continue;let ok=true;for(const p of pl){const l=Math.hypot(p[0],p[1],p[2])||1;if((p[0]*c.x+p[1]*c.y+p[2]*c.z+p[3])/l<-c.r){ok=false;break;}}if(ok)gl.drawArrays(gl.TRIANGLES,c.s,c.e-c.s);}}
// 遠景(125mより先)の街並みは3Dをやめ、プレイヤーを囲む円筒に貼った1枚絵(canvasで生成した夜のビル群シルエット)で表現する。
// 3Dのビルは陣地近く(約135m以内)の約20棟だけ。絵は常にプレイヤーに追従するので無限遠の背景として見える。
let skyline=null,skyBuf2=null,skyN=0,SKL={};
function initSkyline(){try{if(gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS)<=9)return;
 const cv=document.createElement('canvas');cv.width=1024;cv.height=256;const c=cv.getContext('2d'),r=seeded(777);
 const layer=(n,wmin,wmax,hmin,hmax,col,litP,dim)=>{let x=-10;while(x<cv.width){const w=wmin+r()*(wmax-wmin),h=hmin+r()*(hmax-hmin);c.fillStyle=col;c.fillRect(x,cv.height-h,w,h);
   const cw=7,ch=9;for(let yy=cv.height-h+8;yy<cv.height-14;yy+=ch)for(let xx=x+4;xx<x+w-6;xx+=cw){const q=r();if(q<litP){c.fillStyle='rgba(255,205,120,'+(.55+r()*.4)+')';c.fillRect(xx,yy,3,4);}else if(q<litP+dim){c.fillStyle='rgba(70,76,100,.55)';c.fillRect(xx,yy,3,4);}}
   if(r()<.25){c.fillStyle=col;c.fillRect(x+w*.4,cv.height-h-10,3,10);}x+=w+(r()<.3?4+r()*10:0);}};
 layer(0,26,60,70,190,'rgb(38,36,50)',.04,.12);layer(0,22,52,50,150,'rgb(27,27,38)',.05,.14);layer(0,18,44,22,90,'rgb(18,18,26)',.06,.10);
 c.fillStyle='rgb(12,12,18)';c.fillRect(0,cv.height-6,cv.width,6);
 skyline=program2("attribute vec3 p;attribute vec2 u;uniform mat4 mvp;uniform vec3 off;varying vec2 U;void main(){U=u;gl_Position=mvp*vec4(p+off,1.0);}","precision mediump float;varying vec2 U;uniform sampler2D tex;uniform float lum;void main(){vec4 t=texture2D(tex,U);if(t.a<.5)discard;gl_FragColor=vec4(t.rgb*lum,1.0);}",['p','u']);
 for(const n of['mvp','off','lum'])SKL[n]=gl.getUniformLocation(skyline,n);gl.useProgram(skyline);gl.uniform1i(gl.getUniformLocation(skyline,'tex'),9);
 gl.activeTexture(gl.TEXTURE9);const tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tx);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cv);gl.generateMipmap(gl.TEXTURE_2D);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);
 const R=165,seg=48,H0=-12,H1=100,v=[];for(let i=0;i<seg;i++){const a0=i/seg*Math.PI*2,a1=(i+1)/seg*Math.PI*2,u0=i/seg*2,u1=(i+1)/seg*2,P0=[Math.sin(a0)*R,Math.cos(a0)*R],P1=[Math.sin(a1)*R,Math.cos(a1)*R];
  const A=[P0[0],H0,P0[1],u0,1],B=[P1[0],H0,P1[1],u1,1],C=[P1[0],H1,P1[1],u1,0],D=[P0[0],H1,P0[1],u0,0];v.push(...A,...B,...C,...A,...C,...D);}
 skyN=seg*6;skyBuf2=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf2);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);gl.useProgram(pr);
 }catch(e){console.warn('skyline unavailable',e);skyline=null;gl.useProgram(pr);}}
function drawSkyline(m,eye){if(!skyline)return;gl.useProgram(skyline);gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf2);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,20,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,2,gl.FLOAT,false,20,12);
 gl.uniformMatrix4fv(SKL.mvp,false,m);gl.uniform3f(SKL.off,eye[0],0,eye[2]);gl.uniform1f(SKL.lum,1.0);gl.drawArrays(gl.TRIANGLES,0,skyN);useMain();}
const seg={};let forestBlockers=[],burntBlockers=[],cityBlockers=[],curMap='forest',nightGain=.30;
function build(){
 // Extend the continuous ground plane around and behind the firing position.
 groundCells((xc,zc,s)=>{const ix=Math.floor((xc+240)/3),iz=Math.floor((222-zc)/3),path=Math.abs(xc-s/2+1.2*Math.sin(iz*.07));return path<Math.max(.6,5*(1-Math.abs(iz-75)/125))?[.34,.29,.20]:[.18+((ix*13+iz*7)%9)*.004,.23+((ix*7+iz*11)%8)*.004,.12+((ix*5+iz*3)%6)*.003];});
 seg.g1=a.length/11;for(let k=0;k<3;k++){let z=-75-k*34,old=P(-170,k*.35,z);for(let i=1;i<=75;i++){let x=-170+i*4.5,y=k*.35+Math.sin(i*.2+k)*3+Math.sin(i*.08+k)*5,n=P(x,y,z);tri(P(old[0],-1,z),old,n,[.29+k*.04,.36+k*.04,.30+k*.04]);old=n;}meta.mountains++;}
 seg.g2=a.length/11;for(let i=0;i<74;i++){let ang=Math.random()*Math.PI*2,dist=18+Math.random()*72,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=4+Math.random()*9,r=.9+Math.random()*1.3;treeShadow(x+r*.4,z-r*.25,r*1.75,r*1.35);blockers.push({x,y:h*.8,z,r:r*1.6+h*.16});cyl(x,h*.32,z,.17,h*.64,[.25,.18,.11]);for(let j=0;j<3;j++){const by=h*.28+j*h*.19,reach=r*(1.24-j*.24);cone(x+(Math.random()-.5)*.3,h*.4+j*h*.17,z,r*(1-j*.23),h*.58,[.16+Math.random()*.07,.29+Math.random()*.10,.16+Math.random()*.06]);
  }meta.trees++;}
 for(let i=0;i<30;i++){let ang=Math.random()*Math.PI*2,dist=24+Math.random()*58,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist,h=3.8+Math.random()*4.8;treeShadow(x+1,z-.7,3.4,2.8);blockers.push({x,y:h*.78,z,r:2.8});cyl(x,h*.34,z,.22,h*.68,[.28,.20,.12]);let y=h*.78;for(let k=0;k<5;k++){const t=k*Math.PI*2/5,ex=x+Math.cos(t)*1.7,ez=z+Math.sin(t)*1.7;branch(x,h*.36,z,ex,y-.3,ez,.075,[.28,.20,.13]);// 2026-12-21 主枝から細い小枝を2本ずつ出す
   }const foliageBase=[.24+Math.random()*.05,.34+Math.random()*.07,.17+Math.random()*.04];for(let leaf=0;leaf<12;leaf++){const angle=leaf*Math.PI*2/12+(Math.random()-.5)*.3,spread=.55+Math.random()*.55,lx=x+Math.cos(angle)*spread,lz=z+Math.sin(angle)*spread,ly=y+(Math.random()-.4)*.62,scale=.5+Math.random()*.2,leafColor=[foliageBase[0]*(.88+Math.random()*.22),foliageBase[1]*(.88+Math.random()*.20),foliageBase[2]*(.86+Math.random()*.24)];ellipsoid(lx,ly,lz,1.02*scale,.78*scale,.91*scale,leafColor,3,6);meta.foliageClusters++;}meta.broadleaf++;meta.trees++;}
 for(let i=0;i<76;i++){let ang=Math.random()*Math.PI*2,dist=10+Math.random()*74,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7) x+=(x<0?-1:1)*7;let s=.28+Math.random()*.8,y=groundY(x,z)+s*.34,c=[.28+Math.random()*.09,.27+Math.random()*.08,.22+Math.random()*.06];treeShadow(x+s*.25,z-s*.15,s*1.6,s*1.25);rock(x,y,z,s,s*.55,s*.72,c,Math.random()*4e9);for(let fragment=0;fragment<2;fragment++){const angle=fragment*Math.PI+Math.random()*.7,offset=s*(.48+Math.random()*.18),fx=x+Math.cos(angle)*offset,fz=z+Math.sin(angle)*offset,fs=s*(.24+Math.random()*.12);rock(fx,groundY(fx,fz)+fs*.34,fz,fs,fs*.48,fs*.72,c.map(v=>v*(.82+Math.random()*.18)),Math.random()*4e9,4,6);meta.rockFragments++;}meta.rocks+=36;}
 for(let i=0;i<250;i++){let ang=Math.random()*Math.PI*2,dist=9+Math.random()*48,x=Math.cos(ang)*dist,z=Math.sin(ang)*dist;if(Math.abs(x)<7)x+=(x<0?-1:1)*7;for(let j=0;j<7;j++)blade(x+(Math.random()-.5)*.55,z+(Math.random()-.5)*.55,.28+Math.random()*.72,.035+Math.random()*.06,Math.random()*Math.PI*2,[.12+Math.random()*.07,.22+Math.random()*.10,.10+Math.random()*.05]);meta.grass+=21;}
 for(let i=0;i<160;i++){const x=(Math.random()-.5)*110,z=20-Math.random()*205,size=.035+Math.random()*.075,shade=.72+Math.random()*.28;ellipsoid(x,groundY(x,z)+size*.55,z,size*1.5,size*.55,size,[.29*shade,.28*shade,.22*shade],2,5);meta.groundDetail++;}
 seg.c0=a.length/11;
 meta.clouds=sky?1:0;
 seg.c1=a.length/11;for(let i=0;i<9;i++){let x=(i-4)*5;box(x,.7,-24,.14,1.4,.14,[.42,.44,.38]);box(x,.16,-24,.9,.2,.5,[.32,.35,.30]);}
 seg.b0=a.length/11;forestBlockers=blockers.slice();buildBurnt();burntBlockers=blockers.slice(forestBlockers.length);blockers.length=forestBlockers.length;seg.y0=a.length/11;buildCity();chunkCity(seg.y0);cityBlockers=blockers.slice(forestBlockers.length);blockers.length=forestBlockers.length;
}
build();initSkyline();const env=a.length/11,buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
const stride=44,envData=new Float32Array(a);// 2026-12-16: 大型爆発の複数同時描画で一時頂点が増えるため、動的描画領域を1MBから8MBへ拡張。
gl.bufferData(gl.ARRAY_BUFFER,envData.byteLength+8388608,gl.DYNAMIC_DRAW);gl.bufferSubData(gl.ARRAY_BUFFER,0,envData);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);gl.enableVertexAttribArray(L.material);gl.vertexAttribPointer(L.material,2,gl.FLOAT,false,stride,36);
function useMain(){gl.useProgram(pr);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.enableVertexAttribArray(L.p);gl.vertexAttribPointer(L.p,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(L.n);gl.vertexAttribPointer(L.n,3,gl.FLOAT,false,stride,12);gl.enableVertexAttribArray(L.c);gl.vertexAttribPointer(L.c,3,gl.FLOAT,false,stride,24);gl.enableVertexAttribArray(L.material);gl.vertexAttribPointer(L.material,2,gl.FLOAT,false,stride,36);}
// 2026-12-21 空: 画面全体に1枚の板を描き、視線方向から色(旧CSSグラデーションと同じ色)と雲テクスチャを求める。立体の雲(約3.9万頂点)の代わり。
// 色の並びは旧CSS(#world3d の linear-gradient)と同一。視線の仰角0°=旧の画面中央、約21°上=旧の画面上端に対応させ、見た目の色を維持する。
const SKY={day:{s:[[.471,.725,.910],[.773,.886,.933],[.898,.906,.847]],mid:.62,cloud:[.98,.985,1],p:[.9,.004,.31,.97]},
 night:{s:[[.008,.016,.043],[.027,.063,.122],[.090,.137,.239]],mid:.45,cloud:[.16,.20,.34],p:[.9,.003,.51,.34]},
  city:{s:[[.012,.018,.045],[.06,.07,.12],[.26,.17,.15]],mid:.5,cloud:[.30,.22,.24],p:[.9,.004,.50,.42]},
 burnt:{s:[[.043,.020,.027],[.169,.055,.035],[.478,.208,.071]],mid:.5,cloud:[.50,.17,.08],p:[.9,.006,.47,.50]}};
// 2026-12-22 sky.png (R=clear, G=few clouds, B=cloudy) is sampled 3x with different rotation/scale so no tile repeat is visible. Weather: one of the 3 types is picked per page load.
const SKY_WX=(()=>{const q=/[?&]sky=([0-2])/.exec(location.search),i=q?+q[1]:Math.floor(Math.random()*3),w=[.2,.2,.2];w[i]=.6;return w;})();
// 2026-12-24 天候と時間(ゾンビモード)の段階 1〜5: 霧の色 / 霧の[開始距離, 広がり, 最大濃度] / 光の色味
const STAGE_FOG=[[.06,.085,.15],[.13,.15,.18],[.055,.075,.11],[.085,.095,.12],[.17,.018,.025]],STAGE_MIST=[[24,160,.82],[13,60,.86],[12,56,.86],[8,34,.9],[10,40,.88]],STAGE_LIGHT=[[1,1,1],[.9,.92,.95],[.74,.8,.92],[.6,.66,.8],[1.15,.48,.46]];
function drawSky(o,b,tanY,asp){if(!sky)return;const k=SKY[o.night?(o.map==='burnt'?'burnt':o.map==='city'?'city':'night'):'day'];
 gl.useProgram(sky);gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
 const st=o.night?Math.max(1,Math.min(5,o.stage|0)):1,m=[0,.45,.55,.85,.72][st-1],tone=c=>c.map((v,i)=>v*(1-m)+STAGE_FOG[st-1][i]*m);
 gl.uniform3fv(SU.camF,b.forward);gl.uniform3fv(SU.camR,b.right);gl.uniform3fv(SU.camU,b.up);gl.uniform3fv(SU.s0,tone(k.s[0]));gl.uniform3fv(SU.s1,tone(k.s[1]));gl.uniform3fv(SU.s2,tone(k.s[2]));gl.uniform3fv(SU.cloudCol,tone(k.cloud));gl.uniform4fv(SU.cloudP,k.p);gl.uniform2f(SU.tanXY,tanY*asp,tanY);gl.uniform1f(SU.mid,k.mid);gl.uniform3fv(SU.eye,b.eye);gl.uniform3fv(SU.wx,o.night?[.2,.4,.4]:SKY_WX);gl.uniform1f(SU.time,performance.now()/1000);
 gl.disable(gl.DEPTH_TEST);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.enable(gl.DEPTH_TEST);useMain();}
function persp(f,asp,n,far){let q=1/Math.tan(f/2),nf=1/(n-far);return[q/asp,0,0,0,0,q,0,0,0,0,(far+n)*nf,-1,0,0,2*far*n*nf,0];}
function view(eye,center,right){let z=norm(sub(eye,center)),x=right||norm(cross([0,1,0],z)),y=cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-x.reduce((s,v,i)=>s+v*eye[i],0),-y.reduce((s,v,i)=>s+v*eye[i],0),-z.reduce((s,v,i)=>s+v*eye[i],0),1];}
function mult(a,b){let o=Array(16);for(let r=0;r<4;r++)for(let c=0;c<4;c++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}
function basis(o={}){let ya=(o.yaw||0)*Math.PI/180,pi=(o.pitch||0)*Math.PI/180,forward=[Math.sin(ya)*Math.cos(pi),Math.sin(pi),-Math.cos(ya)*Math.cos(pi)],right=[Math.cos(ya),0,Math.sin(ya)],player=o.player||{};const up=norm(cross(right,forward));return{eye:[player.x||0,(player.height||1.7)+(player.jumpY||0),7+(player.z||0)],forward,right,up};}
function weaponViewmodelPose(o={}){
 const ads=Math.max(0,Math.min(1,o.ads||0)),type=o.weapon||'assault';
 const sightHeight={handgun:.155,shotgun:.135,sniper:.24,assault:.35,smg:.30}[type]??.35;
 const sightZ={handgun:-.10,shotgun:-1.30,sniper:-.55,assault:-.30,smg:-.18}[type]??-.30;
 // 2026-12-16 13:54 JST: cylZ()は開始Zから-Z方向へlen全長を延ばす仕様。半長として扱った旧暫定値を修正し、各モデルの実際の銃身終端に合わせる。
 const muzzleOffsetZ={handgun:-.72,shotgun:-1.80,sniper:-2.53,assault:-1.78,smg:-.70}[type]??-1.78;
 const muzzleOffsetY={handgun:.015,shotgun:.015,sniper:.025,assault:.02,smg:.015}[type]??.02;
 const reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32;
 // 2026-12-16 10:00 JST: ADS時に武器モデルがHUDクロスヘアと中央標的を隠す問題を修正。ADS量に応じてビューモデルのみ下げる。
 // 2026-12-16 14:42 JST: スナイパーの大型スコープがADS時に画面中央の標的を覆うため、スナイパーだけ追加で下げる。
 // 既存の共通下降量は維持し、スナイパーの光学照準器を中央視界から退避。HUD照準・カメラ・射線・命中判定は変更しない。
 const sniperClearanceDrop=type==='sniper'?.55*ads:0;
 const viewmodelDrop=.14*ads+sniperClearanceDrop;
 const x=1.02*(1-ads),y=-.78*(1-ads)-sightHeight*ads-reloadDip-viewmodelDrop,z=-2.1-(o.kick||0)*.08+.48*ads;
 return{x,y,z,type,ads,sightHeight,sightZ,viewmodelDrop,muzzleZ:z+muzzleOffsetZ,muzzleY:y+muzzleOffsetY};
}
function viewmodelWorldPoint(local,o={}){
 const b=basis(o),baseFov=o.baseFov||o.fov||90,currentFov=o.fov||baseFov;
 // The viewmodel keeps baseFov while the world camera narrows during ADS; compensate so projected muzzle coordinates remain registered to the rendered model.
 const screenScale=Math.tan(currentFov*Math.PI/360)/Math.tan(baseFov*Math.PI/360);
 return b.eye.map((value,index)=>value+b.right[index]*local[0]*screenScale+b.up[index]*local[1]*screenScale+b.forward[index]*(-local[2]));
}
function inspectionTransform(local,inspect){
 const amount=Math.max(0,Math.min(1,inspect||0));
 if(amount<=0)return local;
 const angle=amount*.52,ca=Math.cos(angle),sa=Math.sin(angle),px=local[0]-.72,pz=local[2]+1.15;
 return[.72+px*ca+pz*sa+amount*.10,local[1]+amount*.10,-1.15-px*sa+pz*ca+amount*.12];
}

function pointFromScreen(x,y,depth,o={}){let b=basis(o),w=o.width||innerWidth,h=o.height||innerHeight,t=Math.tan((o.fov||90)*Math.PI/360),nx=(x/w*2-1),ny=(1-y/h*2);return b.eye.map((v,i)=>v+b.forward[i]*depth+b.right[i]*nx*depth*t+b.up[i]*ny*depth*t*h/w);}
function projectPoint(point,o={}){let b=basis(o),rel=point.map((v,i)=>v-b.eye[i]),depth=rel.reduce((s,v,i)=>s+v*b.forward[i],0),w=o.width||innerWidth,h=o.height||innerHeight,t=Math.tan((o.fov||90)*Math.PI/360);if(depth<=.05)return{x:NaN,y:NaN,depth,visible:false};let rx=rel.reduce((s,v,i)=>s+v*b.right[i],0),uy=rel.reduce((s,v,i)=>s+v*b.up[i],0),x=w/2+rx/depth*w/(2*t),y=h/2-uy/depth*w/(2*t);return{x,y,depth,visible:x>=-100&&x<=w+100&&y>=-100&&y<=h+100};}
function isOccluded(point,o={}){const eye=basis(o).eye,d=point.map((v,i)=>v-eye[i]),len2=d.reduce((s,v)=>s+v*v,0);for(const q of blockers){const rel=[q.x-eye[0],q.y-eye[1],q.z-eye[2]],u=rel.reduce((s,v,i)=>s+v*d[i],0)/len2;if(u<=0||u>=.985)continue;const dx=rel.map((v,i)=>v-u*d[i]);if(dx.reduce((s,v)=>s+v*v,0)<q.r*q.r)return true;}return false;}
// 2026-12-21 夜空: 月と星はワールド固定方向（カメラ位置にのみ追従し、視点回転では動かない）。
const MOON_DIR=(()=>{const v=[-.40,.30,-.86],l=Math.hypot(...v);return v.map(x=>x/l);})();
let starVerts=null;
function skyDisc(out,c,right,up,r,col,seg){const cl=Math.hypot(...c),n=c.map(x=>-x/cl);// 法線は原点(観測者)向き。material.x<0 は空オブジェクト(フォグなし)
 for(let i=0;i<seg;i++){const t=i*2*Math.PI/seg,u=(i+1)*2*Math.PI/seg;out.push(c[0],c[1],c[2],n[0],n[1],n[2],col[0],col[1],col[2],-1,0);for(const k of [t,u]){const q=c.map((x,j)=>x+(right[j]*Math.cos(k)+up[j]*Math.sin(k))*r);out.push(q[0],q[1],q[2],n[0],n[1],n[2],col[0],col[1],col[2],-1,0);}}}
function skyBasis(d){let right=[-d[2],0,d[0]];const rl=Math.hypot(right[0],right[2]);right=[right[0]/rl,0,right[2]/rl];
 const cr=[right[1]*d[2]-right[2]*d[1],right[2]*d[0]-right[0]*d[2],right[0]*d[1]-right[1]*d[0]],ul=Math.hypot(...cr);return{right,up:cr.map(x=>x/ul)};}
function buildStars(){const out=[];let seed=20261221;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};let n=0;
 for(let i=0;i<260;i++){const az=rnd()*2*Math.PI,el=.04+Math.asin(rnd())*.98,h=Math.cos(el),d=[Math.cos(az)*h,Math.sin(el),Math.sin(az)*h],{right,up}=skyBasis(d);
  const size=.35+rnd()*rnd()*1.0,b=.55+rnd()*.45,tint=rnd()<.25?[.8,.88,1]:rnd()<.3?[1,.93,.8]:[1,1,1];
  skyDisc(out,d.map(x=>x*300),right,up,size,tint.map(x=>x*b),4);n++;}
 meta.stars=n;return new Float32Array(out);}
// 2026-12-21 月: クレーターと海(暗い模様)を描いた画像(fx.png右半分)を板に貼る。光輪は柔らかい光だまり画像を加算。
function drawMoon(mc,hc,right,up,stage=1){if(!fx||!fxReady||!lastMVP)return;const v=[],q=(c,r,uv,col)=>fxQuad(v,c.map((x,j)=>x-(right[j]+up[j])*r+0),c.map((x,j)=>x+(right[j]-up[j])*r),c.map((x,j)=>x+(right[j]+up[j])*r),c.map((x,j)=>x-(right[j]-up[j])*r),uv,col);
 if(stage===5){q(hc,70,GLOW_UV,[.75,.06,.04,.95]);q(mc,23,MOON_UV,[1.0,.2,.14,1]);}
 else{const veil=[1,.75,.4,.15][stage-1];q(hc,44,GLOW_UV,[.20,.26,.42,.85*veil]);q(mc,14,MOON_UV,[1.0,1.0,.92,veil]);}
 gl.useProgram(fx);gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferSubData(gl.ARRAY_BUFFER,0,new Float32Array(v));
 for(const[loc,n,off]of[[0,3,0],[1,2,12],[2,4,20]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,36,off);}
 gl.uniformMatrix4fv(FU.mvp,false,lastMVP);gl.uniform1f(FU.time,0);gl.enable(gl.BLEND);gl.depthMask(false);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.uniform1f(FU.mode,1);gl.drawArrays(gl.TRIANGLES,0,6);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniform1f(FU.mode,3);gl.drawArrays(gl.TRIANGLES,6,6);
 gl.depthMask(true);gl.disable(gl.BLEND);useMain();}
function drawNightSky(eye,stage=1){if(!starVerts)starVerts=buildStars();
 const mc=MOON_DIR.map((x,j)=>eye[j]+x*298),hc=MOON_DIR.map((x,j)=>eye[j]+x*306),{right,up}=skyBasis(MOON_DIR);// ハローは月より奥(306)に置き、同一平面のZファイティングを避ける
 const stars=Float32Array.from(starVerts);for(let i=0;i<stars.length;i+=11){stars[i]+=eye[0];stars[i+1]+=eye[1];stars[i+2]+=eye[2];}
 gl.enable(gl.DEPTH_TEST);let at=envData.byteLength;
 const draw=(f,em)=>{gl.bufferSubData(gl.ARRAY_BUFFER,at,f);gl.uniform3f(L.emissive,em[0],em[1],em[2]);gl.drawArrays(gl.TRIANGLES,at/stride,f.length/11);at+=f.byteLength;};
 gl.uniform1f(L.lightGain,0);// 空オブジェクトは月光の陰影を受けず、発光のみで描く
 const star=[1,.55,0,0,0][stage-1];draw(stars,[.55*star,.58*star,.72*star]);
 gl.uniform3f(L.emissive,0,0,0);gl.uniform1f(L.lightGain,nightGain);drawMoon(mc,hc,right,up,stage);meta.moon=true;meta.nightSky=true;}
// 2026-12-21 ゾンビの関節リグ。描画(drawZombie)と当たり判定(index.htmlのhumanRegions)が同じ姿勢計算を共有する。
// 座標は足元を原点とするローカル座標（+zが前方、+yが上）。yaw回転とワールド位置は呼び出し側で適用する。
function zombieRig(t){const z=t.zombie,v=z.variant,fade=Math.max(.015,Math.min(1,t.alpha)),s=v.build*fade,ph=z.walkPhase,run=z.runner?1:0,state=z.state;
 const fall=state==='dying'?Math.min(1,z.dyingT/z.dyingDuration):0,stag=state==='stun'?.9:z.stagger>0?Math.min(1,z.stagger/.18):0,att=state==='attack'?Math.sin(Math.PI*Math.min(1,z.stateT/z.attackLength)):0;
 const turn=Math.max(-1,Math.min(1,z.turnVel/3)),idle=(1-fall)*(1-Math.min(1,Math.abs(turn)*2)),sw=Math.sin(z.idleT*1.6),lean=.14+.16*run+.30*att-.30*stag+.035*sw*idle,amp=(.5+.3*run)*(1-fall),hipY=.95,cl=Math.cos(lean),sl=Math.sin(lean),th=-fall*Math.PI/2*.98,cf=Math.cos(th),sf=Math.sin(th);
 const fl=q=>[q[0],q[1]*cf-q[2]*sf+.13*fall,q[1]*sf+q[2]*cf],lt=(x,y,zz)=>{const dy=y-hipY;return[x+turn*.12*dy+.03*Math.sin(z.idleT*1.1)*idle*dy,hipY+dy*cl-zz*sl,dy*sl+zz*cl];};
 const U=(x,y,zz)=>fl(lt(x,y,zz)).map(c=>c*s),Lw=(x,y,zz)=>fl([x,y,zz]).map(c=>c*s);
 const dir=(a)=>[0,-Math.cos(a),Math.sin(a)],add=(A,B,k)=>[A[0]+B[0]*k,A[1]+B[1]*k,A[2]+B[2]*k];
 if(z.type==='crawler'){// 2026-12-24 這う敵: 胴を地面近くへ水平にし、肘を張った腕で這い進む。当たり判定も同じ姿勢を使う。
  const C=(x,y,zz)=>[x*s,y*(1-.6*fall)*s,zz*s],crawl=side=>Math.sin(ph+(side>0?0:Math.PI))*(1-fall),lunge=.16*att-.1*stag;
  const box3=(p0,p1,rx)=>({c:[(p0[0]+p1[0])/2,(p0[1]+p1[1])/2,(p0[2]+p1[2])/2],rx:rx*s,ry:Math.abs(p1[1]-p0[1])/2+.07*s,rz:Math.abs(p1[2]-p0[2])/2+.07*s});
  const arms=[-1,1].map(side=>{const k=crawl(side),sh=C(side*.24,.42,.36),el=C(side*.44,.30,.52+.14*k+lunge),ha=C(side*.36,.05+.1*Math.max(0,k),.76+.24*k+lunge);return{side,sh,el,ha,hit:box3(sh,ha,.11)};});
  const legs=[-1,1].map(side=>{const k=-crawl(side),hip=C(side*.12,.34,-.24),kn=C(side*.27,.15,-.54+.14*k),an=C(side*.22,.09,-.96+.1*k);return{side,hip,kn,an,foot:C(side*.22,.07,-1.06+.1*k),hit:box3(hip,an,.13)};});
  return{s,fall,head:{c:C(0,.56,.62+lunge),r:.125*s},torso:{c:C(0,.40,.12),rx:.23*s,ry:.17*s,rz:.38*s},pelvis:C(0,.36,-.24),neck:[C(0,.47,.42),C(0,.53,.56+lunge)],arms,legs};}
 const arms=[-1,1].map(side=>{const sh=[side*.26,1.43,0],a1=1.15+.22*att+.12*Math.sin(ph+(side>0?.8:2.4))*(1-fall)+.5*stag*-1,a2=a1+.35,el=add(sh,dir(a1),.30),ha=add(el,dir(a2),.28);el[0]+=side*.03;ha[0]+=side*.04;
  return{side,sh:U(...sh),el:U(...el),ha:U(...ha),hit:{c:U((sh[0]+ha[0])/2,(sh[1]+ha[1])/2,(sh[2]+ha[2])/2),rx:.10*s,ry:(Math.abs(ha[1]-sh[1])/2+.08)*s,rz:(Math.abs(ha[2]-sh[2])/2+.08)*s}};});
 const legs=[-1,1].map(side=>{const hip=[side*.10,hipY,0],sw=Math.sin(ph+(side>0?0:Math.PI)),a1=.55*amp*sw,flex=Math.max(0,Math.sin(ph+(side>0?0:Math.PI)+.8))*.9*amp*1.2,a2=a1-flex,kn=add(hip,dir(a1),.46),an=add(kn,dir(a2),.46);
  return{side,hip:Lw(...hip),kn:Lw(...kn),an:Lw(...an),foot:Lw(an[0],an[1]-.04,an[2]+.07),hit:{c:Lw((hip[0]+an[0])/2,(hip[1]+an[1])/2,(hip[2]+an[2])/2),rx:.11*s,ry:(Math.abs(an[1]-hip[1])/2+.06)*s,rz:(Math.abs(an[2]-hip[2])/2+.10)*s}};});
 return{s,fall,head:{c:U(0,1.62,.03),r:.115*s},torso:{c:U(0,1.20,0),rx:.21*s,ry:.31*s,rz:.13*s},pelvis:Lw(0,.95,0),neck:[U(0,1.46,.01),U(0,1.56,.025)],arms,legs};}
function zSeg(A,B,r0,r1,col){const d=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],len=Math.hypot(...d),u=d.map(x=>x/len),ref=Math.abs(u[1])<.9?[0,1,0]:[1,0,0],e0=cross(u,ref),l0=Math.hypot(...e0),e1=e0.map(x=>x/l0),e2=cross(u,e1);
 const ring=(C,r)=>Array.from({length:8},(_,i)=>{const a=i*Math.PI/4,cs=Math.cos(a)*r,sn=Math.sin(a)*r;return P(C[0]+e1[0]*cs+e2[0]*sn,C[1]+e1[1]*cs+e2[1]*sn,C[2]+e1[2]*cs+e2[2]*sn);}),R0=ring(A,r0),R1=ring(B,r1);
 for(let i=0;i<8;i++){const j=(i+1)%8;quad(R0[i],R0[j],R1[j],R1[i],col);}}
const ZLOD_DIST=22;// 2026-12-21 遠距離(22m超)・低品質ではゾンビの小ディテール(目・口・髪・血痕・顎)を省き、頂点数を削減する
const ZSKIN=[[.52,.60,.45],[.60,.60,.49],[.46,.55,.48],[.58,.52,.44]],ZSHIRT=[[.34,.14,.12],[.16,.23,.34],[.36,.34,.29],[.12,.27,.16],[.40,.28,.14],[.23,.23,.26]],ZPANTS=[[.12,.14,.21],[.21,.19,.14],[.09,.10,.11],[.25,.27,.33]];
function drawZombie(t,p,lod){const rig=zombieRig(t),v=t.zombie.variant,bp=t.zombie.boss|0,at=q=>[p[0]+q[0],p[1]+q[1],p[2]+q[2]],s=rig.s,
 BOSSC=bp?[[[.42,.44,.47],[.20,.21,.24],[.12,.12,.14]],[[.50,.30,.52],[.30,.12,.30],[.16,.08,.18]],[[.17,.12,.12],[.10,.06,.06],[.06,.04,.04]]][bp-1]:null,
 skin=bp?BOSSC[0]:ZSKIN[Math.floor(v.skin*4)%4],shirt=bp?BOSSC[1]:ZSHIRT[Math.floor(v.cloth*6)%6],pants=bp?BOSSC[2]:ZPANTS[Math.floor((v.cloth*37%1)*4)%4],skinDark=skin.map(x=>x*.72),shoe=[.07,.065,.06],blood=[.30,.03,.03];
 ellipsoid(p[0],groundY(p[0],p[2])+.024,p[2],.5*s,.012,.28*s,[.105,.12,.095],2,12);meta.targetShadows++;
 targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
 const E=(c,rx,ry,rz,col,la=6,lo=9)=>{const q=at(c);ellipsoid(q[0],q[1],q[2],rx*s,ry*s,rz*s,col,la,lo);};
 // 胴体・骨盤・首・頭
 E(rig.pelvis,.17,.11,.11,pants);
 {const q=at(rig.torso.c);ellipsoid(q[0],q[1],q[2],rig.torso.rx,rig.torso.ry,rig.torso.rz,shirt,lod?5:7,lod?7:10);
  if(!lod){ellipsoid(q[0]+(v.skin>.5?.07:-.08)*s,q[1]+.02*s,q[2]+.115*s,.07*s,.10*s,.025*s,blood,4,6);// 控えめな血痕
  ellipsoid(q[0],q[1]-.27*s,q[2]+.005*s,.19*s,.07*s,.115*s,pants.map(x=>x*1.15),4,8);}}// 裾の破れ/ベルト付近
 zSeg(at(rig.neck[0]),at(rig.neck[1]),.05*s,.045*s,skinDark);
 {const q=at(rig.head.c),r=rig.head.r;ball(q[0],q[1],q[2],r,skin,lod?5:8,lod?8:12);if(!lod){ellipsoid(q[0],q[1]-.035*s,q[2]+.03*s,.085*s,.07*s,.085*s,skinDark,4,8);// 顎
  ellipsoid(q[0],q[1]+.05*s,q[2]-.025*s,.115*s,.07*s,.105*s,[.07,.06,.05].map(x=>x*(.7+v.skin*.9)),4,8);// 髪(個体差)
  for(const sd of [-1,1])ball(q[0]+sd*.045*s,q[1]+.015*s,q[2]+.1*s,.017*s,[.95,.88,.42],4,6);// 濁った目
  ellipsoid(q[0],q[1]-.05*s,q[2]+.105*s,.04*s,.012*s,.012*s,[.06,.02,.02],3,6);}}// 口
 // 腕: 袖(上腕)→素肌の前腕→手
 for(const a of rig.arms){const sh=at(a.sh),el=at(a.el),ha=at(a.ha);ball(sh[0],sh[1],sh[2],.062*s,shirt,5,8);zSeg(sh,el,.052*s,.045*s,shirt);ball(el[0],el[1],el[2],.045*s,skin,4,6);zSeg(el,ha,.042*s,.034*s,skin);ellipsoid(ha[0],ha[1]-.01*s,ha[2]+.02*s,.04*s,.03*s,.06*s,skinDark,4,7);}
 // 脚: ズボン→（個体により）裸の下腿→靴
 for(const l of rig.legs){const hp=at(l.hip),kn=at(l.kn),an=at(l.an),ft=at(l.foot);ball(hp[0],hp[1],hp[2],.08*s,pants,5,8);zSeg(hp,kn,.078*s,.062*s,pants);ball(kn[0],kn[1],kn[2],.062*s,pants,4,6);zSeg(kn,an,.06*s,.045*s,v.cloth>.55?skinDark:pants);ellipsoid(ft[0],ft[1],ft[2],.055*s,.045*s,.13*s,shoe,4,8);}
 const kind=t.zombie.type;
 if(kind==='armored'){const T=at(rig.torso.c),H=at(rig.head.c),hr=rig.head.r,plate=[.36,.42,.30],rim=[.62,.64,.68];// 2026-12-24 装甲: 胸当て・肩当て・兜(頭への1発で脱げる)
  ellipsoid(T[0],T[1]+.02*s,T[2]+.085*s,.21*s,.25*s,.075*s,plate,5,8);ellipsoid(T[0],T[1]+.02*s,T[2]-.085*s,.2*s,.24*s,.07*s,plate,5,8);
  ellipsoid(T[0],T[1]+.06*s,T[2]+.158*s,.13*s,.022*s,.018*s,rim,3,6);ellipsoid(T[0],T[1]-.1*s,T[2]+.152*s,.13*s,.022*s,.018*s,rim,3,6);
  for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.03*s,q[1]+.03*s,q[2],.12*s,.08*s,.12*s,plate,4,7);}
  if(t.zombie.helmet){ellipsoid(H[0],H[1]+.035*s,H[2]-.005*s,hr*1.2,hr*.95,hr*1.18,plate,5,10);ellipsoid(H[0],H[1]+.005*s,H[2],hr*1.34,hr*.17,hr*1.3,rim,3,10);}}
 else if(kind==='bomber'){const T=at(rig.torso.c),pulse=1+.09*Math.sin(t.zombie.idleT*7),sac=[.62,.95,.12],hot=[1,.55,.05];// 2026-12-24 爆発型: 脈打つ腹の瘤と背中の膿疱
  ellipsoid(T[0],T[1]-.1*s,T[2]+.12*s,.23*s*pulse,.22*s*pulse,.19*s*pulse,sac,7,11);
  for(const [dx,dy,dz,r] of [[-.13,.02,.26,.055],[.11,-.16,.27,.065],[.04,.1,.24,.045],[-.16,.16,-.08,.085],[.14,.08,-.12,.075],[0,-.08,-.14,.07]])ball(T[0]+dx*s,T[1]+dy*s,T[2]+dz*s,r*s*pulse,hot,5,8);}
 if(bp){const T=at(rig.torso.c),H=at(rig.head.c),hr=rig.head.r,steel=[.55,.57,.62],bone=[.88,.84,.70],glow=[1,.45,.06],sp=(A,B,r0)=>zSeg(A,B,r0*s,.004*s,bone);
  if(bp===1){// ブルート: 鉄板の肩当て・胸当て・鉄兜
   for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.04*s,q[1]+.05*s,q[2],.15*s,.08*s,.14*s,steel,5,8);}
   ellipsoid(T[0],T[1]+.03*s,T[2]+.09*s,.2*s,.26*s,.07*s,[.38,.40,.44],5,8);ellipsoid(T[0],T[1]-.1*s,T[2]+.14*s,.12*s,.03*s,.03*s,[.7,.6,.2],3,6);
   ellipsoid(H[0],H[1]+.04*s,H[2]-.01*s,hr*1.12,hr*.8,hr*1.1,steel,5,9);zSeg([H[0],H[1]+.02*s,H[2]+hr*.9],[H[0],H[1]-.1*s,H[2]+hr*.95],.012*s,.012*s,[.1,.1,.1]);}
  else if(bp===2){// ミュータント: 紫の肌・背中と肩の骨棘・肥大した拳・寄生瘤
   for(const a of rig.arms){const q=at(a.sh),h=at(a.ha);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.16*s,q[1]+.26*s,q[2]-.05*s],.035);ellipsoid(h[0],h[1]-.02*s,h[2]+.03*s,.1*s,.09*s,.13*s,skin.map(x=>x*.85),5,8);}
   for(let i=0;i<4;i++)sp([T[0],T[1]+.2*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.27*s],.03);
   ellipsoid(T[0]-.12*s,T[1]+.05*s,T[2]+.1*s,.1*s,.09*s,.06*s,[.62,.2,.45],4,7);ellipsoid(H[0]+.07*s,H[1]+.02*s,H[2]+.06*s,.06*s,.06*s,.05*s,[.62,.2,.45],4,7);
   for(const sd of [-1,1])ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.026*s,[.9,.95,.3],4,6);}
  else{// バーサーカー: 黒焦げの肌・燃える亀裂・巨大な角・赤熱する目
   ellipsoid(T[0],T[1]-.02*s,T[2]+.1*s,.19*s,.23*s,.045*s,[.34,.38,.46],5,9);// 硬化した装甲板(防御上昇の目印)
   for(const a of rig.arms){const q=at(a.sh);ellipsoid(q[0]+a.side*.03*s,q[1]+.02*s,q[2],.13*s,.09*s,.13*s,[.4,.45,.54],4,7);}
   for(const sd of [-1,1]){ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.032*s,[1,.7,.15],4,6);}
   for(const a of rig.arms){const q=at(a.sh);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.18*s,q[1]+.3*s,q[2]-.06*s],.04);}
   for(let i=0;i<3;i++)sp([T[0],T[1]+.18*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.3*s],.035);
   for(const [dx,dy,rx,ry] of [[0,.1,.015,.2],[-.1,0,.012,.14],[.1,-.05,.012,.16],[0,-.15,.02,.1]])ellipsoid(T[0]+dx*s,T[1]+dy*s,T[2]+.125*s,rx*s,ry*s,.01*s,glow,3,6);
   ellipsoid(H[0],H[1]-.05*s,H[2]+.1*s,.05*s,.012*s,.012*s,glow,3,6);}
  // 頭の角(全形態)。予告中は赤熱して伸び、撃った直後は折れた根元だけになって生え直す。
  const wind=t.zombie.drillWind>0,grow=wind?1.25:Math.max(.12,1-(t.zombie.hornT||0)/1.8),size=(bp===3?1.25:1)*hr*2.1;
  for(const sd of [-1,1]){const base=[H[0]+sd*hr*.6,H[1]+hr*.65,H[2]],c=wind?[1,.42,.12]:bone,at2=(x,y,z)=>[base[0]+sd*x*size*grow,base[1]+y*size*grow,base[2]+z*size*grow];
   const A=at2(.55,.3,0),B=at2(.75,.78,.15),C=at2(.6,1.2,.42);zSeg(base,A,.075*s,.055*s,[.34,.24,.18]);zSeg(A,B,.055*s,.032*s,c);zSeg(B,C,.032*s,.004*s,c);meta.horns+=grow>.9?1:0;}}
 targetFrame=null;}
// 飛んでいく角: 頭の角と同じ反った形のまま、進行方向に対して横向きに回転する(正面からでも角の形が見える)。
// pt(x,y,d): x,y は角の形の平面、d は進行方向のずれ。
function flyingHorn(g,time){const p=g.position,v=g.velocity,l=Math.hypot(...v),u=v.map(x=>x/l),sl=Math.hypot(u[0],u[2]),e=[-u[2]/sl,0,u[0]/sl],n=[u[1]*e[2]-u[2]*e[1],u[2]*e[0]-u[0]*e[2],u[0]*e[1]-u[1]*e[0]];
 const pt=(x,y,d,w)=>{const c=Math.cos(w),s=Math.sin(w),a=x*c-y*s,b=x*s+y*c;return[p[0]+u[0]*d+e[0]*a+n[0]*b,p[1]+u[1]*d+e[1]*a+n[1]*b,p[2]+u[2]*d+e[2]*a+n[2]*b];};
 const path=[[-.45,-.55,0,.15],[.08,-.27,.04,.125],[.34,.17,.1,.085],[.28,.55,.18,.045],[.04,.78,.28,.004]],spin=time*13;
 for(let i=0;i<path.length-1;i++){const[x0,y0,d0,r0]=path[i],[x1,y1,d1,r1]=path[i+1];
  zSeg(pt(x0,y0,d0,spin),pt(x1,y1,d1,spin),r0,r1,i?[1,.97,.82]:[.62,.34,.2]);}
 for(const[x,y,d,r]of path.slice(1,4)){const q=pt(x,y,d,spin);ball(q[0],q[1],q[2],r*1.1,[.62,.34,.18],3,7);}// 節
 for(let i=1;i<=6;i++){const q=pt(Math.sin(i*2.4)*.16,Math.cos(i*1.7)*.16,-i*.45,spin);ball(q[0],q[1],q[2],.05-i*.006,[1,.45,.08],3,5);}// 火花の尾
}
// 2026-12-21 ゾンビモードの陣地小物（夜のみ・見た目専用で判定/遮蔽なし）: 陣地外周の木柵と、周囲の墓石。AIM練習(昼)では描かない。
function yardProps(o){const q=o.boundary,zo=7,x0=q.x0-.6,x1=q.x1+.6,z0=zo+q.z0-.6,z1=zo+q.z1+.6,wood=[.20,.15,.11],wood2=[.15,.11,.08],stone=[.30,.32,.36],moss=[.17,.24,.16];let n=0;
 const post=(x,z)=>{const g=groundY(x,z);box(x,g+.45,z,.09,.9,.09,wood);n++;};
 const rail=(ax,az,bx,bz)=>{const g=groundY((ax+bx)/2,(az+bz)/2),w=Math.abs(bx-ax)||.05,d=Math.abs(bz-az)||.05;for(const h of [.38,.72])box((ax+bx)/2,g+h,(az+bz)/2,w,.06,d,wood2);};
 for(let x=x0;x<=x1+1e-6;x+=1){post(x,z0);post(x,z1);}for(let z=z0+1;z<z1-1e-6;z+=1){post(x0,z);post(x1,z);}
 rail(x0,z0,x1,z0);rail(x0,z1,x1,z1);rail(x0,z0,x0,z1);rail(x1,z0,x1,z1);
 const cx=(q.x0+q.x1)/2,cz=zo+(q.z0+q.z1)/2;
 for(let i=0;i<16;i++){const ang=i*2.399963,rad=9.5+(i%5)*1.1,x=cx+Math.sin(ang)*rad,z=cz+Math.cos(ang)*rad,g=groundY(x,z),h=.55+.18*(i%3),w=.38+.06*(i%2);
  if(o.map==='city'){box(x,g+.3,z,1.1,.6,.4,[.46,.46,.44]);n++;}// 市街地は墓石の代わりにコンクリートブロック
  else{box(x,g+h/2,z,w,h,.1,i%4===0?moss:stone);ellipsoid(x,g+h,z,w/2,.11,.05,i%4===0?moss:stone,3,8);box(x,g+.04,z,w+.2,.08,.32,[.11,.12,.1]);n+=3;}}
 meta.yardProps=n;}
// 2026-12-21 木の柵: 陣地境界(青枠)の上に支柱と2段の横木を並べる。ゾンビが取り付いて攻撃している付近は横木が外れて垂れ下がる。
function drawFence(o){const q=o.boundary;if(!q)return;const zoff=7,x0=q.x0,x1=q.x1,z0=zoff+q.z0,z1=zoff+q.z1,brk=(o.fence&&o.fence.breaks)||[],col=[.33,.22,.12],dark=[.22,.14,.08],first=a.length,N=8,segs=[];
 // 2026-12-24 耐久値: hp は辺ごとの割合(0=x0 1=x1 2=z0 3=z1)。0で倒壊、半分未満で傷んだ横木が垂れる。level(0〜4) は補強の段階で、高いほど鉄で覆う。鉄板は耐久が減るほど剥がれる。
 const hp=(o.fence&&o.fence.hp)||[1,1,1,1],SIDE=[2,1,3,0],level=(o.fence&&o.fence.level)|0,iron=[.45,.47,.52],plate=[.62,.67,.76],rivet=[.94,.96,1];meta.fenceIron=0;meta.fenceBroken=hp.filter(v=>v<=0).length;
 const hit=(x,z)=>{for(const p of brk){const dx=p[0]-x,dz=p[1]-z;if(dx*dx+dz*dz<2.6)return true;}return false;},gy=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);
 for(const [ax,az,bx,bz] of [[x0,z0,x1,z0],[x1,z0,x1,z1],[x1,z1,x0,z1],[x0,z1,x0,z0]])for(let i=0;i<N;i++)segs.push([ax+(bx-ax)*i/N,az+(bz-az)*i/N,ax+(bx-ax)*(i+1)/N,az+(bz-az)*(i+1)/N]);
 for(let i=0;i<segs.length;i++){const [px,pz,nx,nz]=segs[i],g=gy(px,pz),g2=gy(nx,nz),mx=(px+nx)/2,mz=(pz+nz)/2,left=hp[SIDE[Math.floor(i/N)]];
  if(left<=0){// 倒壊: 折れた支柱と地面に散らばる横木
   cyl(px,g+.14,pz,.07,.28,dark);if(i%2===0)branch(px,g+.07,pz,nx+(nz-pz)*.5,g2+.06,nz-(nx-px)*.5,.045,dark);continue;}
  cyl(px,g+.55,pz,.07,1.1,col);
  if(level>0){// 1:支柱の鉄帯と鉄の横棒 2:下半分の鉄板 3:上段まで(中ほどに覗き穴) 4:上端に鉄の杭
   cyl(px,g+1.12,pz,.085,.08,iron);cyl(px,g+.2,pz,.088,.09,iron);branch(px,g+.75,pz,nx,g2+.75,nz,.03,iron);
   if(level>1&&((i%N)*3%N)/N<left){const w=Math.abs(nx-px)*.94||.06,d=Math.abs(nz-pz)*.94||.06,mg=(g+g2)/2,dx=(nz-pz)*.07,dz=(px-nx)*.07;meta.fenceIron++;
    box(mx+dx,mg+.3,mz+dz,w,.44,d,plate);
    if(level>2)box(mx+dx,mg+.83,mz+dz,w,.24,d,plate);
    for(const u of[-.3,.3]){const rx=mx+dx*1.6+(nx-px)*u,rz=mz+dz*1.6+(nz-pz)*u;ball(rx,mg+.46,rz,.025,rivet,3,5);ball(rx,mg+.14,rz,.025,rivet,3,5);}
    if(level>3)for(const u of[-.25,.25]){const sx=mx+dx+(nx-px)*u,sz=mz+dz+(nz-pz)*u;branch(sx,mg+.92,sz,sx+dx*1.5,mg+1.2,sz+dz*1.5,.028,rivet);}}}
  if(hit(mx,mz)||(left<.5&&i%3===1)){branch(px,g+.95,pz,nx,g2+.22,nz,.045,dark);branch(px,g+.55,pz,mx,g+.08,mz,.045,dark);}
  else{branch(px,g+.95,pz,nx,g2+.95,nz,.045,col);branch(px,g+.55,pz,nx,g2+.55,nz,.045,col);}}
 if(a.length>first){const data=new Float32Array(a.slice(first));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);a.length=first;}}
function drawBoundary(o){const q=o.boundary;if(!q)return;const zoff=7,pts=[[q.x0,zoff+q.z0],[q.x1,zoff+q.z0],[q.x1,zoff+q.z1],[q.x0,zoff+q.z1]],v=[];for(let i=0;i<4;i++){const p=pts[i],n=pts[(i+1)%4],h=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);for(const [x,z] of [p,n])v.push(x,h(x,z)+.09,z,0,1,0,.24,.95,1,.82,.04);}gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,new Float32Array(v));gl.enable(gl.DEPTH_TEST);gl.lineWidth(2);gl.drawArrays(gl.LINES,env,v.length/11);}
function drawTracers(o,cameraBasis){
 const traces=Array.isArray(o.tracers)?o.tracers:[];
 if(!traces.length)return;
 const first=a.length;
 let strongest=0;
 for(let ti=Math.max(0,traces.length-30);ti<traces.length;ti++){
  const trace=traces[ti];
  if(!trace||!Array.isArray(trace.start)||!Array.isArray(trace.end))continue;
  const life=Math.max(0,Math.min(1,(trace.life||0)/(trace.maxLife||.12)));
  if(life<=0)continue;
  strongest=Math.max(strongest,life);
  const direction=norm(sub(trace.end,trace.start));
  let side=cross(direction,cameraBasis.up),sideLength=Math.hypot(...side);
  side=sideLength<1e-5?cameraBasis.right:side.map(value=>value/sideLength);
  const width=.004+life*.007;
  const p0=trace.start.map((value,index)=>value+side[index]*width);
  const p1=trace.start.map((value,index)=>value-side[index]*width);
  const p2=trace.end.map((value,index)=>value-side[index]*width*.35);
  const p3=trace.end.map((value,index)=>value+side[index]*width*.35);
  withMaterial(.24,.03,()=>quad(p0,p1,p2,p3,[1,.76,.30]));
 }
 if(a.length>first){
  const count=a.length-first;
  for(let i=0;i<count;i++)tracerBuffer[i]=a[first+i];
  const data=tracerBuffer.subarray(0,count);
  gl.uniform3f(L.emissive,1.15*strongest,.62*strongest,.13*strongest);
  gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);
  gl.drawArrays(gl.TRIANGLES,env,data.length/11);
  gl.uniform3f(L.emissive,0,0,0);
  a.length=first;
 }
}

// 2026-12-16 16:xx JST: 命中時の視認性・爽快感を高めるため、旧小型火球演出を大規模3D爆発へ拡張。
function drawHitExplosions(o){
 const effects=Array.isArray(o.explosions)?o.explosions.slice(-8):[];meta.hitExplosionDraws=0;targetFrame=null;
 if(!effects.length)return;
 const first=a.length;let strength=0;
 for(const effect of effects){
  if(!effect||!Array.isArray(effect.position)||effect.position.length!==3)continue;
  const life=Math.max(0,Math.min(1,(effect.life||0)/(effect.maxLife||.9)));if(life<=0)continue;
  const progress=1-life,center=effect.position,base=Math.max(.55,effect.radius||1.0),radius=base*(.8+progress*4.2),fade=life;
  strength=Math.max(strength,fade);
  withMaterial(.34,.025,()=>{
   // 高温の中心火球と外側の橙色火炎層
   ball(center[0],center[1],center[2],radius*.34,[1,.19,.012],9,14);
   ball(center[0],center[1],center[2],radius*.22,[1,.48,.025],8,12);
   ball(center[0],center[1],center[2],radius*.105,[1,.91,.34],7,11);
   // 外周へ走る3層の衝撃波リング
   for(let ring=0;ring<3;ring++){
    const ringRadius=radius*(.72+ring*.19),ringY=center[1]+(ring-1)*radius*.10;
    for(let i=0;i<32;i++){
     const a0=i*Math.PI*2/32,a1=(i+1)*Math.PI*2/32;
     const p0=[center[0]+Math.cos(a0)*ringRadius,ringY,center[2]+Math.sin(a0)*ringRadius];
     const p1=[center[0]+Math.cos(a1)*ringRadius,ringY,center[2]+Math.sin(a1)*ringRadius];
     branch(p0[0],p0[1],p0[2],p1[0],p1[1],p1[2],Math.max(.012,base*.025*fade),ring===0?[1,.78,.20]:[1,.34,.035]);
    }
   }
   // 24方向へ飛び散る長い火花・燃焼片
   for(let i=0;i<24;i++){
    const y=1-2*(i+.5)/24,angle=i*2.39996323,h=Math.sqrt(Math.max(0,1-y*y)),dir=[Math.cos(angle)*h,y,Math.sin(angle)*h];
    const reach=radius*(.82+((i%5)*.16)),end=center.map((v,k)=>v+dir[k]*reach),start=center.map((v,k)=>v+dir[k]*radius*.16);
    branch(start[0],start[1],start[2],end[0],end[1],end[2],Math.max(.006,base*.035*fade),i%4===0?[1,1,.55]:i%3===0?[1,.72,.12]:[1,.30,.018]);
    const tip=center.map((v,k)=>v+dir[k]*reach*.92);
    ball(tip[0],tip[1],tip[2],Math.max(.025,base*.035*fade),[1,.62,.12],4,6);
   }
   // 上昇する複数の黒煙塊
   for(let i=0;i<9;i++){
    const angle=i*2.39996323+progress*.8,spread=radius*(.20+(i%3)*.12),x=center[0]+Math.cos(angle)*spread,z=center[2]+Math.sin(angle)*spread,y=center[1]+radius*(.24+progress*.55+(i%4)*.08);
    const smoke=base*(.13+progress*.11);
    ellipsoid(x,y,z,smoke*1.25,smoke*1.55,smoke,[.19,.19,.17],5,7);
   }
   // 地面方向へ広がる熱・土煙の輪
   for(let i=0;i<18;i++){
    const angle=i*Math.PI*2/18,dist=radius*(.48+progress*.16),x=center[0]+Math.cos(angle)*dist,z=center[2]+Math.sin(angle)*dist,y=center[1]-radius*.18;
    ellipsoid(x,y,z,base*.13,base*.075,base*.13,[.30,.22,.13],3,6);
   }
  });
  meta.hitExplosionDraws++;
 }
 if(a.length>first){
  const data=new Float32Array(a.slice(first));
  gl.uniform3f(L.emissive,4.8*strength,2.0*strength,.32*strength);
  gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);
  gl.uniform3f(L.emissive,0,0,0);a.length=first;
 }
}

function render(o){let q=o.quality||'standard',cap=q==='low'?1:q==='high'?2:1.5,d=Math.min(devicePixelRatio||1,cap),w=Math.floor(innerWidth*d),h=Math.floor(innerHeight*d);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);
 let b=basis(o),eye=b.eye,center=eye.map((v,i)=>v+b.forward[i]*20),fov=2*Math.atan(Math.tan((o.fov||68)*Math.PI/360)/(w/h)),m=mult(persp(fov,w/h,.1,420),view(eye,center,b.right));gl.uniformMatrix4fv(L.m,false,m);gl.uniform3f(L.cameraPos,eye[0],eye[1],eye[2]);meta.nightSky=!!o.night;const map=o.map==='burnt'?'burnt':o.map==='city'?'city':'forest';meta.map=map;if(map!==curMap){blockers.length=0;blockers.push(...(map==='burnt'?burntBlockers:map==='city'?cityBlockers:forestBlockers));curMap=map;}gl.uniform1f(L.winGlow,map==="city"&&o.night?1:0);if(facadeOK)gl.uniform1f(L.facadeOn,1);if(o.night){const tint=STAGE_LIGHT[Math.max(1,Math.min(5,o.stage|0))-1],LT=(loc,x,y,z)=>gl.uniform3f(loc,x*tint[0],y*tint[1],z*tint[2]);// 2026-12-21 ゾンビモード専用の夜間ライティング。月明かりは弱い方向光、環境光は青暗く、フォグは暗い夜色。
 gl.uniform3f(L.sunDirection,...MOON_DIR);LT(L.skyAmbient,.17,.21,.34);LT(L.groundAmbient,.075,.085,.12);LT(L.sunColor,.42,.52,.78);gl.uniform3f(L.fog,.06,.085,.15);nightGain=.30;
  if(map==='burnt'){LT(L.skyAmbient,.36,.28,.30);LT(L.groundAmbient,.22,.145,.11);LT(L.sunColor,.66,.52,.62);gl.uniform3f(L.fog,.17,.085,.055);nightGain=.52;}if(map==='city'){LT(L.skyAmbient,.50,.51,.64);LT(L.groundAmbient,.32,.31,.35);LT(L.sunColor,.58,.64,.88);gl.uniform3f(L.fog,.14,.12,.15);nightGain=.85;}// 焼野原: 炎の照り返しで明るく暖色
  gl.uniform1f(L.lightGain,nightGain);}
 else{gl.uniform3f(L.sunDirection,-.42,.88,.24);gl.uniform3f(L.skyAmbient,.48,.58,.72);gl.uniform3f(L.groundAmbient,.22,.20,.15);gl.uniform3f(L.sunColor,1.0,.91,.76);gl.uniform3f(L.fog,.62,.72,.78);gl.uniform1f(L.lightGain,1.0);}
 const stage=o.night?Math.max(1,Math.min(5,o.stage|0)):1,mist=STAGE_MIST[stage-1];meta.stage=stage;gl.uniform3f(L.mist,mist[0],mist[1],mist[2]);
 if(stage>1)gl.uniform3f(L.fog,...STAGE_FOG[stage-1]);
 gl.uniform1f(L.weaponPass,0);gl.uniform3f(L.emissive,0,0,0);
 lastMVP=m;drawSky(o,b,Math.tan(fov/2),w/h);if(map==="city")drawSkyline(m,eye);gl.bindBuffer(gl.ARRAY_BUFFER,buf);if(map==='burnt'){for(const[s,e]of[[seg.g1,seg.g2],[seg.c0,seg.c1],[seg.b0,seg.y0]])gl.drawArrays(gl.TRIANGLES,s,e-s);}else if(map==="city")drawCityChunks(m,eye);else gl.drawArrays(gl.TRIANGLES,0,seg.b0);drawBoundary(o);if(o.fence)drawFence(o);if(o.night)drawNightSky(eye,stage);
 // Heads and torsos are separate world-space meshes; local vertical dimensions are shared with humanRegions().
 meta.targetShadows=0;meta.frostShells=0;meta.yardProps=0;meta.zombieLod=0;meta.special=0;meta.grenades=0;meta.drills=0;meta.drillAims=0;meta.horns=0;
 a.length=0;if(o.night&&o.boundary)yardProps(o);for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,projection=projectPoint(p,o);if(!projection.visible)continue;if(t.targetType==='zombie'){drawZombie(t,p,projection.depth>ZLOD_DIST||o.quality==='low');if(t.zombie.type)meta.special++;if(t.frost){drawFrostShell(p);meta.frostShells++;}meta.zombieLod+=projection.depth>ZLOD_DIST||o.quality==='low'?1:0;continue;}const targetGround=groundY(p[0],p[2]);ellipsoid(p[0],targetGround+.024,p[2],r*.62,.012,r*.25,[.105,.12,.095],2,12);meta.targetShadows++;
   const shape=t.humanShape||{height:1.7,headCenter:.90,bodyCenter:.38,headRadius:.10,torsoWidth:.32,torsoHeight:.78,torsoDepth:.18,crouchHeadDrop:.22,crouchBodyDrop:.08,crouchTorsoShorten:.34},fade=Math.max(.015,Math.min(1,t.alpha??1)),motion=t.humanMotion||{},crouch=Math.max(0,Math.min(1,motion.crouchBlend||0)),offset=motion.offset||0,size=shape.height*fade,ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),headR=shape.headRadius*size,torsoW=shape.torsoWidth*size,torsoH=shape.torsoHeight*size*(1-shape.crouchTorsoShorten*crouch),torsoD=shape.torsoDepth*size,bodyY=p[1]+offset+size*(shape.bodyCenter-shape.crouchBodyDrop*crouch),headY=p[1]+offset+size*(shape.headCenter-shape.crouchHeadDrop*crouch);
    const selectedColor=targetColorFromHex(o.targetColor),bodyColor=selectedColor.map(v=>Math.min(1,v*.82)),headColor=selectedColor.map(v=>Math.min(1,v*1.45));
   targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // 2026-12-15: 地面型標的の固定グレー/緑色をユーザー選択色へ置換。旧固定色は body [0.34,0.38,0.35] / head [0.66,0.68,0.62]。
   ellipsoid(p[0],bodyY,p[2],torsoW*.5,torsoH*.5,torsoD*.5,bodyColor,7,10);
   ball(p[0],headY,p[2],headR,headColor,8,12);
   const shadowR=.42*r*fade;quad(P(p[0]-shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]-shadowR*.6),P(p[0]+shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]+shadowR*.6),[.12,.14,.11]);
   targetFrame=null;for(const hit of t.marks||[])if(hit.position)ball(hit.position[0],hit.position[1],hit.position[2],r*.045*fade,[.055,.06,.055],4,6);
   billboardHpBar(p[0],headY+headR*1.8,p[2],r,t.trackHp,t.trackHpMax,fade,b);targetFrame=null;}
 for(const t of o.targets||[]){if(t.targetType!=='drone')continue;const p=t.position,k=projectPoint(p,o);if(!k.visible)continue;const droneGround=groundY(p[0],p[2]);ellipsoid(p[0],droneGround+.024,p[2],(t.radius||.43)*.78,.012,(t.radius||.43)*.32,[.105,.12,.095],2,12);meta.targetShadows++;const fade=Math.max(.05,Math.min(1,t.alpha??1)),s=fade*(t.radius||.43)/.43;targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // A compact quadcopter body, four arms and raised rotor pods are ordinary world-space meshes.
   box(p[0],p[1],p[2],.48*s,.18*s,.34*s,[.19,.23,.24]);
   box(p[0],p[1]+.11*s,p[2],.22*s,.10*s,.24*s,[.36,.40,.39]);
   for(const side of [-1,1])for(const fore of [-1,1]){const x=p[0]+side*.29*s,z=p[2]+fore*.22*s;box((p[0]+x)/2,p[1]-.015*s,(p[2]+z)/2,.42*s,.055*s,.055*s,[.28,.32,.32]);cyl(x,p[1]+.085*s,z,.125*s,.05*s,[.15,.18,.18]);ellipsoid(x,p[1]+.15*s,z,.13*s,.014*s,.03*s,[.48,.54,.51],3,8);ball(x,p[1]-.02*s,z,.045*s,side===fore?[.94,.36,.12]:[.12,.72,.88],5,8);}
   box(p[0],p[1]-.16*s,p[2],.22*s,.045*s,.16*s,[.12,.15,.16]);billboardHpBar(p[0],p[1]+(t.radius||.43)*1.35*s,p[2],t.radius||.43,t.trackHp,t.trackHpMax,s,b);targetFrame=null;}
 for(const g of o.grenades||[]){const[x,y,z]=g.position;ellipsoid(x,y,z,.09,.11,.09,[.16,.24,.10],6,9);ball(x,y+.12,z,.035,[.6,.62,.66],4,6);if(Math.floor(g.fuse*10)%2===0)ball(x,y+.16,z,.04,[1,.12,.06],4,6);meta.grenades++;}
 // ボスの角ドリル: 予告中は地面に赤い線と角の光。狙いが固定されると線が明るくなる。
 for(const m of o.drillAims||[]){const f=m.from,c=m.locked?[1,.12,.08]:[.62,.10,.10];ball(f[0],f[1]+2.2,f[2],m.locked?.24:.16,[1,.45,.1],6,8);
  for(const to of m.to){const dx=to[0]-f[0],dz=to[2]-f[2],l=Math.hypot(dx,dz)||1,ux=dx/l,uz=dz/l,w=m.locked?.13:.07,y=to[1]-1.14,ex=to[0]+ux*2.5,ez=to[2]+uz*2.5;
   quad(P(f[0]-uz*w,y,f[2]+ux*w),P(f[0]+uz*w,y,f[2]-ux*w),P(ex+uz*w,y,ez-ux*w),P(ex-uz*w,y,ez+ux*w),c);meta.drillAims++;}}
 if((o.drills||[]).length){// 夜でも見えるように、角だけ自己発光させて別に描く
  const first=a.length;targetFrame=null;for(const g of o.drills){flyingHorn(g,o.time||0);meta.drills++;}
  const data=new Float32Array(a.slice(first));gl.uniform3f(L.emissive,.42,.34,.2);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,data);gl.drawArrays(gl.TRIANGLES,env,data.length/11);gl.uniform3f(L.emissive,0,0,0);a.length=first;}
 if(a.length){const td=new Float32Array(a);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,td);gl.drawArrays(gl.TRIANGLES,env,td.length/11);a.length=0;}if(map==="burnt"||map==="city")drawFires(o);drawHitExplosions(o);drawDeathFx(o);drawPowerFx(o);drawTracers(o,b);gl.clear(gl.DEPTH_BUFFER_BIT);
 // FPSのビューモデルはワールドカメラと分離し、旋回・上下視点移動でも画面右下に固定する
 const vmFov=2*Math.atan(Math.tan((o.baseFov||90)*Math.PI/360)/(w/h)),vm=mult(persp(vmFov,w/h,.1,420),view([0,0,0],[0,0,-1]));gl.uniformMatrix4fv(L.m,false,vm);gl.uniform3f(L.cameraPos,0,0,0);gl.uniform1f(L.weaponPass,1);
 weaponMotion=Math.max(0,Math.min(1,o.inspect||0));
 const pose=weaponViewmodelPose(o);let start=a.length,ads=pose.ads,type=pose.type,x=pose.x,y=pose.y,z=pose.z;
 const mat={rubber:{c:[.035,.045,.052],r:.92,m:.01},polymer:{c:[.12,.15,.17],r:.76,m:.03},coated:{c:[.19,.22,.25],r:.48,m:.38},steel:{c:[.48,.53,.58],r:.24,m:.92},wood:{c:[.25,.19,.12],r:.82,m:.02},glass:{c:[.10,.22,.29],r:.16,m:.04},brass:{c:[.56,.34,.13],r:.28,m:.78}};
 const B=(px,py,pz,w,h,d,k)=>matBox(px,py,pz,w,h,d,mat[k].c,mat[k].r,mat[k].m);
 const CY=(px,py,pz,r,h,k)=>matCyl(px,py,pz,r,h,mat[k].c,12,mat[k].r,mat[k].m);
 const TB=(px,py,pz,w,h,d,k,tilt)=>{const c=Math.cos(tilt),s=Math.sin(tilt),pt=[];for(const sx of[-1,1])for(const sy of[-1,1])for(const sz of[-1,1]){const yy=sy*h/2,zz=sz*d/2;pt.push(P(px+sx*w/2,py+yy*c-zz*s,pz+yy*s+zz*c));}
  withMaterial(mat[k].r,mat[k].m,()=>{for(const f of[[1,5,7,3],[4,0,2,6],[0,1,3,2],[5,4,6,7],[3,7,6,2],[0,4,5,1]])quad(pt[f[0]],pt[f[1]],pt[f[2]],pt[f[3]],mat[k].c);});};// 傾き付き箱(X軸まわり)
 const CT=(px,py,pz,r0,r1,len,k,sg=12)=>withMaterial(mat[k].r,mat[k].m,()=>{for(let i=0;i<sg;i++){const t=i*Math.PI*2/sg,u=(i+1)*Math.PI*2/sg;quad(P(px+Math.cos(t)*r0,py+Math.sin(t)*r0,pz),P(px+Math.cos(u)*r0,py+Math.sin(u)*r0,pz),P(px+Math.cos(u)*r1,py+Math.sin(u)*r1,pz-len),P(px+Math.cos(t)*r1,py+Math.sin(t)*r1,pz-len),mat[k].c);}});// 先細り円柱(+Zから-Zへ)
 // 2026-12-16: 既存の5カテゴリと配置・ADS位置を維持し、部位ごとにroughness/metalnessを明示。
 // 2026-12-21 武器の作り込み: 傾き箱(TB)・先細り円柱(CT)を追加し、レール歯・排莢口・トリガーガード・湾曲マガジン・ハンドガード等を再現。
 // 照準・銃口位置は従来どおり(銃身終端 handgun z-.72 / shotgun z-1.80 / sniper z-2.53 / assault z-1.78 / smg z-.70、照準器の高さも維持)。
 if(type==='handgun'){
   B(x,y+.075,z-.22,.17,.11,.54,'coated');B(x,y+.075,z-.50,.172,.112,.04,'steel');CT(x,y+.03,z-.49,.04,.036,.23,'steel',10);
   for(let i=0;i<5;i++){B(x-.087,y+.075,z+.02+i*.03,.008,.09,.012,'rubber');B(x+.087,y+.075,z+.02+i*.03,.008,.09,.012,'rubber');}
   B(x+.089,y+.085,z-.20,.01,.05,.13,'rubber');B(x-.03,y+.17,z+.0,.025,.045,.035,'steel');B(x+.03,y+.17,z+.0,.025,.045,.035,'steel');B(x,y+.17,z-.46,.02,.05,.03,'steel');
   B(x,y-.035,z-.14,.15,.075,.40,'polymer');B(x,y-.045,z-.33,.13,.02,.12,'steel');
   B(x,y-.095,z-.07,.035,.012,.20,'polymer');B(x,y-.125,z-.17,.035,.055,.012,'polymer');B(x,y-.10,z-.10,.014,.06,.016,'steel');
   TB(x,y-.22,z+.04,.13,.30,.18,'polymer',-.22);TB(x,y-.22,z+.135,.06,.30,.022,'rubber',-.22);TB(x,y-.375,z+.085,.145,.035,.19,'steel',-.22);
   B(x-.09,y+.0,z-.10,.012,.03,.05,'steel');B(x,y+.145,z+.12,.05,.02,.03,'coated');
 }else if(type==='shotgun'){
   B(x,y+.02,z-.42,.30,.19,.50,'coated');B(x+.155,y+.04,z-.40,.01,.06,.16,'rubber');B(x+.155,y-.03,z-.28,.01,.04,.10,'steel');
   CT(x,y+.04,z-.70,.045,.042,1.10,'steel',12);CT(x,y-.045,z-.70,.04,.04,1.0,'coated',10);CT(x,y-.045,z-1.70,.047,.047,.05,'steel',10);
   B(x,y+.088,z-1.25,.022,.012,1.1,'steel');CY(x,y+.105,z-1.74,.012,.035,'brass');B(x,y+.12,z-.30,.03,.04,.03,'steel');
   B(x,y-.04,z-.98,.15,.11,.42,'wood');for(let i=0;i<6;i++)B(x,y-.04,z-.82-i*.055,.158,.116,.014,'rubber');
   TB(x,y-.03,z+.22,.11,.22,.62,'wood',-.06);B(x,y-.04,z+.53,.09,.17,.03,'rubber');TB(x,y-.17,z-.14,.09,.24,.13,'wood',-.3);
   B(x,y-.10,z-.30,.035,.012,.18,'polymer');B(x,y-.115,z-.22,.014,.055,.016,'steel');B(x+.16,y+.03,z-.30,.05,.022,.07,'steel');
   for(let i=0;i<3;i++)CY(x-.16,y+.0,z-.2-i*.06,.016,.05,'brass');
 }else if(type==='sniper'){
   CT(x,y+.02,z-.05,.095,.095,.62,'coated',12);B(x,y-.15,z-.34,.12,.16,.22,'coated');B(x,y-.14,z-.34,.125,.03,.23,'steel');
   CT(x,y+.025,z-.62,.062,.036,1.91,'steel',12);CT(x,y+.025,z-2.30,.05,.05,.23,'steel',10);for(let i=0;i<3;i++){B(x,y+.07,z-2.12-i*.05,.07,.012,.02,'rubber');B(x,y-.02,z-2.12-i*.05,.07,.012,.02,'rubber');}
   TB(x,y-.03,z+.34,.14,.22,.78,'wood',-.07);B(x,y-.03,z-.88,.14,.10,.80,'wood');B(x,y-.04,z+.72,.12,.17,.03,'rubber');TB(x,y-.17,z+.0,.09,.22,.12,'wood',-.25);
   B(x,y-.10,z-.10,.035,.012,.18,'polymer');B(x,y-.115,z-.02,.014,.055,.016,'steel');
   B(x+.17,y+.03,z-.12,.20,.022,.024,'steel');B(x+.285,y+.03,z-.12,.06,.06,.06,'steel');
   B(x,y+.23,z-.46,.09,.12,.55,'rubber');CY(x,y+.24,z-.38,.125,.32,'rubber');CY(x,y+.24,z-.70,.105,.12,'steel');
   B(x,y-.26,z-.55,.045,.32,.06,'steel');B(x+.14,y-.26,z-.55,.045,.32,.06,'steel');
   CY(x,y+.24,z-.52,.115,.38,'coated');CY(x,y+.24,z-.86,.10,.055,'steel');CY(x,y+.24,z-.19,.11,.055,'steel');
   CY(x,y+.39,z-.55,.052,.12,'coated');CY(x,y+.24,z-.55,.074,.018,'glass');B(x,y+.12,z-.55,.24,.045,.36,'coated');
   B(x+.14,y+.27,z-.55,.06,.06,.06,'steel');B(x-.14,y+.27,z-.55,.06,.06,.06,'steel');
 }else if(type==='smg'){
   B(x,y,z-.08,.34,.19,.42,'coated');B(x,y+.10,z-.11,.29,.045,.34,'steel');B(x,y+.125,z-.15,.09,.015,.30,'steel');
   for(let i=0;i<8;i++)B(x,y+.136,z-.02-i*.04,.09,.01,.016,'rubber');
   CT(x,y+.0,z-.28,.095,.095,.36,'polymer',10);for(let i=0;i<4;i++){B(x-.098,y+.0,z-.33-i*.07,.008,.05,.04,'rubber');B(x+.098,y+.0,z-.33-i*.07,.008,.05,.04,'rubber');}
   CT(x,y+.02,z-.60,.03,.03,.10,'steel',10);B(x,y+.075,z-.62,.03,.06,.03,'steel');
   TB(x,y-.27,z-.34,.085,.34,.15,'coated',.18);B(x,y-.45,z-.28,.09,.02,.16,'polymer');
   TB(x,y-.2,z+.12,.10,.30,.15,'polymer',-.3);B(x,y-.115,z-.06,.03,.012,.2,'polymer');B(x,y-.12,z-.05,.014,.06,.016,'steel');
   B(x+.175,y+.04,z-.05,.01,.06,.14,'rubber');B(x-.1,y+.0,z+.4,.015,.015,.5,'steel');B(x+.1,y+.0,z+.4,.015,.015,.5,'steel');B(x,y-.04,z+.66,.2,.13,.016,'rubber');
   B(x,y+.19,z-.08,.13,.075,.17,'rubber');B(x,y+.30,z-.18,.18,.10,.16,'rubber');B(x,y+.30,z-.18,.12,.055,.12,'glass');B(x,y+.22,z-.12,.14,.035,.24,'coated');
   B(x+.18,y+.015,z-.05,.035,.05,.10,'brass');B(x,y+.06,z-.30,.04,.03,.06,'steel');
 }else{
   B(x,y-.01,z-.12,.30,.17,.46,'coated');B(x,y+.095,z-.16,.28,.10,.56,'coated');B(x+.145,y+.10,z-.14,.012,.05,.14,'rubber');
   B(x,y+.155,z-.22,.10,.018,.70,'steel');for(let i=0;i<14;i++)B(x,y+.168,z+.1-i*.05,.10,.012,.022,'rubber');
   B(x-.07,y+.20,z-.30,.04,.06,.16,'steel');B(x+.07,y+.20,z-.30,.04,.06,.16,'steel');B(x,y+.25,z-.30,.30,.035,.20,'rubber');
   B(x,y+.34,z-.30,.22,.12,.20,'coated');B(x,y+.35,z-.30,.15,.075,.12,'glass');B(x,y+.34,z-.18,.20,.10,.02,'rubber');
   CT(x,y+.02,z-.45,.09,.09,.62,'coated',8);for(let i=0;i<5;i++){B(x-.095,y+.02,z-.52-i*.1,.008,.05,.05,'rubber');B(x+.095,y+.02,z-.52-i*.1,.008,.05,.05,'rubber');}
   B(x,y-.055,z-.75,.05,.012,.35,'steel');
   CT(x,y+.02,z-1.07,.026,.026,.53,'steel',10);B(x,y+.075,z-1.42,.03,.09,.04,'steel');B(x,y+.04,z-1.12,.05,.05,.05,'coated');
   CT(x,y+.02,z-1.60,.036,.036,.18,'steel',10);for(let i=0;i<3;i++){B(x,y+.02,z-1.64-i*.045,.09,.012,.016,'rubber');B(x,y+.02,z-1.64-i*.045,.012,.09,.016,'rubber');}
   TB(x,y-.17,z+.06,.085,.26,.11,'polymer',-.35);B(x,y-.095,z-.08,.02,.012,.14,'polymer');B(x,y-.12,z-.14,.02,.05,.012,'polymer');B(x,y-.11,z-.03,.012,.06,.015,'steel');
   TB(x,y-.17,z-.32,.075,.2,.12,'coated',.12);TB(x,y-.35,z-.30,.075,.2,.125,'coated',.26);
   CT(x,y+.0,z+.55,.034,.034,.45,'coated',10);TB(x,y-.02,z+.36,.06,.13,.36,'polymer',-.1);B(x,y-.03,z+.55,.075,.15,.025,'polymer');
   B(x,y+.14,z+.1,.04,.03,.06,'steel');B(x+.16,y-.04,z-.2,.015,.04,.03,'steel');B(x-.16,y+.04,z-.05,.014,.05,.04,'steel');
   B(x+.20,y+.01,z-.22,.035,.05,.12,'brass');
 }
 const muzzleZ=pose.muzzleZ;
 meta.weaponParts=(a.length-start)/11;const gunData=new Float32Array(a.slice(start));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,gunData);gl.drawArrays(gl.TRIANGLES,env,gunData.length/11);a.length=start;
 const flash=Math.max(0,Math.min(1,o.flash||0));
 if(flash>.015){
   const flashStart=a.length,sz=.055+flash*.12;
   withMaterial(.22,.02,()=>{ball(x,pose.muzzleY,muzzleZ,sz,[1,.52,.12],6,9);cone(x,pose.muzzleY,muzzleZ-.055,sz*.62,.22+flash*.12,[1,.88,.42]);});
   const flashData=new Float32Array(a.slice(flashStart));
   gl.uniform3f(L.emissive,2.2*flash,1.05*flash,.22*flash);
   gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,flashData);gl.drawArrays(gl.TRIANGLES,env,flashData.length/11);
   gl.uniform3f(L.emissive,0,0,0);a.length=flashStart;
 }
 gl.uniform1f(L.weaponPass,0);weaponMotion=0;
}
// 2026-12-21 視線方向を基準にした水平方位角(rad)。0=正面、+は右。画面外の敵・被弾方向の矢印表示に使う。
function bearing(point,o){const b=basis(o),ya=(o.yaw||0)*Math.PI/180,rel=point.map((v,i)=>v-b.eye[i]);return Math.atan2(rel[0]*b.right[0]+rel[2]*b.right[2],rel[0]*Math.sin(ya)-rel[2]*Math.cos(ya));}
window.Aim3D={supported:true,render,zombieRig,bearing,pointFromScreen,projectPoint,isOccluded,isPlayerBlocked(x,z,r=.48){return blockers.some(q=>Math.hypot(x-q.x,z-q.z)<q.r+r);},cameraInfo(o={}){let b=basis(o);return{yaw:o.yaw||0,pitch:o.pitch||0,direction:b.forward,weaponAnchoredToView:true};},muzzlePoint(o={}){const pose=weaponViewmodelPose(o),local=inspectionTransform([pose.x,pose.muzzleY,pose.muzzleZ],o.inspect),alignment=1-pose.ads;return viewmodelWorldPoint([local[0]*alignment,local[1]*alignment,local[2]],o);},sightPoint(o={}){const pose=weaponViewmodelPose({...o,ads:1}),local=[pose.x,pose.y+pose.sightHeight,pose.z+pose.sightZ];return viewmodelWorldPoint(local,o);},info(){return{supported:true,renderer:'WebGL 3D',...meta,vertices:env,vertexStrideFloats:11,groundNearZ:4,groundFarZ:-318,groundHalfWidth:240};}};
})();
~~~~

## 付録C: `zombieMode.js`

~~~~js
/*
 * ゾンビモード ゲームロジック（描画・DOMから独立）。
 * 仕様: doc/AI-test_仕様書_v2.2_20261224.md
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
    // 2026-12-22 ウェーブ間の10秒休憩は廃止。強化を選ぶとすぐ次のウェーブが始まる。
    // 大群イベント: fromWave 以降のボスでないウェーブで、ノルマの半分が出現した時点に chance の確率で発生。警告の warn 秒後に一方向からまとまって出現。
    horde: Object.freeze({ chance: 0.35, fromWave: 2, base: 8, perWave: 1, max: 16, warn: 3, speed: 1.3, spread: 0.4 }),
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
    weaponDamage: Object.freeze({ handgun: 40, smg: 22, assault: 30, shotgun: 16, sniper: 150 }), // ゾンビモード専用の補正値（ペレット/発あたり）
    // 2026-12-24 ボスの動きの強化。添字は形態(1〜3)-1。
    bossKnockDistBy: Object.freeze([0, 4.6, 5.6]),   // その形態へ移るときに吹き飛ぶ距離
    bossWeave: Object.freeze([0, 0.95, 1.15]),       // 接近中に横へ振れる角度(rad)
    bossWeaveBoost: 1.25,                            // 横移動中の速度の上乗せ（詰め寄りが遅くなりすぎないように）
    bossRush: Object.freeze({ cd: 5, windup: 0.6, dur: 0.8, speed: 2.6, minGap: 1.5 }), // 第3形態の突進（溜めてから直進）
    bossGuard: 0.45,                                 // 第3形態で受けるダメージを減らす割合
    // ボスの角ドリル（柵を飛び越えてプレイヤーを直接狙う）。配列の添字は形態(1〜3)-1。
    // windup の間は予告線がプレイヤーを追い、残り lock 秒で狙いが固定される（そこから横移動・しゃがみで避ける）
    bossDrill: Object.freeze({ cd: Object.freeze([6, 4.5, 3.8]), speed: Object.freeze([12, 14, 16]), damage: Object.freeze([15, 20, 25]), count: Object.freeze([1, 1, 3]),
      windup: 0.9, lock: 0.35, spread: 1.6, radius: 0.45, regrow: 1.8, aimHeight: 1.2, fromHeight: 2.2, minRange: 2.5, range: 40 }),
    // 2026-12-24 柵の耐久値（4辺それぞれ）。壊れた辺からゾンビが陣地へ入り、プレイヤーを直接攻撃する。
    fenceHp: 120, fenceReinforce: 60, breachReach: 1.3,
    // 2026-12-24 手榴弾
    grenade: Object.freeze({ start: 2, perWave: 1, cap: 3, fuse: 1.5, speed: 9, lift: 3, gravity: 14, radius: 4, damage: 150 }),
    // 2026-12-24 特殊ゾンビ。from: 出始めるウェーブ、base/grow: 出現割合とウェーブごとの増分、max: 割合の上限
    types: Object.freeze({
      crawler: Object.freeze({ from: 2, base: 0.14, grow: 0.04, max: 0.25, speed: 1.2 }),
      armored: Object.freeze({ from: 2, base: 0.12, grow: 0.05, max: 0.3, speed: 0.8, damageMul: 2 / 3 }),
      bomber: Object.freeze({ from: 3, base: 0.1, grow: 0.04, max: 0.2, speed: 0.9, radius: 3, zombieDamage: 100, playerDamage: 25, fenceDamage: 60 })
    })
  });

  /* ---- 天候と時間（2026-12-24 追加）。ウェーブが進むほど不気味になる。 ---- */
  const STAGES = Object.freeze([
    Object.freeze({ time: '21:00', name: '静かな夜' }),
    Object.freeze({ time: '23:00', name: '霧が出てきた' }),
    Object.freeze({ time: '0:00', name: '冷たい雨' }),
    Object.freeze({ time: '2:00', name: '雷雨と濃霧' }),
    Object.freeze({ time: '3:33', name: '赤い月' })
  ]);
  const STAGE_BY_MAX = Object.freeze({ 3: Object.freeze([1, 3, 5]), 7: Object.freeze([1, 2, 2, 3, 4, 4, 5]) });
  function weatherStage(state) {
    const table = STAGE_BY_MAX[state.maxWave];
    return table ? table[Math.min(state.wave, table.length) - 1] : Math.min(STAGES.length, state.wave);
  }

  /* ---- ウェーブ間の強化（2026-12-22 追加）。ウェーブクリアごとに3択から1つ選ぶ。効果はそのプレイ中だけ有効。 ---- */
  const UPGRADES = Object.freeze([
    { id: 'power', name: '火力強化', max: 3, desc: '与えるダメージ +50%（2回取ると胴体1発で撃破）' },
    { id: 'slayer', name: 'ボスキラー', max: 3, desc: 'ボスへのダメージ +30%' },
    { id: 'crit', name: '急所狙い', max: 4, desc: 'クリティカル率 +15%（クリティカルはダメージ2倍）' },
    { id: 'vital', name: '体力増強', max: 4, desc: '最大HP +25' },
    { id: 'armor', name: '防弾ベスト', max: 4, desc: '受けるダメージ -12%' },
    { id: 'blast', name: '爆発弾', max: 2, desc: '撃破した敵が爆発し、周囲2.5mに50ダメージ（2回目は100）' },
    { id: 'drain', name: '吸血', max: 3, desc: '敵を撃破するたびにHPが3回復' },
    { id: 'frost', name: '氷結弾', max: 2, desc: '命中した敵の移動が2秒間30%遅くなる（2回目は50%。ボスは半分）' },
    { id: 'reload', name: '早業', max: 2, desc: 'リロード時間 -25%', needsReload: true },
    { id: 'mag', name: '大容量マガジン', max: 2, desc: '装弾数 +50%', needsReload: true },
    { id: 'phoenix', name: '不死鳥', max: 1, desc: 'HPが0になっても1回だけ半分のHPで復活し、周囲の敵を吹き飛ばす（直後の3秒は無敵）' }
  ].map(Object.freeze));
  /* ---- 金色のレアスキル（2026-12-24 追加）。3択の各枠が一定確率で置き換わる。各1回まで。 ---- */
  const RARES = Object.freeze([
    { id: 'g_overdrive', name: '暴走火力', desc: '与えるダメージ +100% と クリティカル率 +25%' },
    { id: 'g_fortress', name: '不落の要塞', desc: '最大HP +75 と 受けるダメージ -25%' },
    { id: 'g_absolute', name: '絶対零度爆破', desc: '命中した敵を70%減速し、撃破すると周囲に150ダメージの爆発' },
    { id: 'g_vampire', name: '血の饗宴', desc: '撃破するたびにHP+10 回復と 最大HP +25' },
    { id: 'g_arsenal', name: '無限の武器庫', desc: '装弾数2倍 と リロード時間 半分', needsReload: true },
    { id: 'g_bomber', name: '爆撃手', desc: '手榴弾の威力と範囲 1.5倍、持てる数と補充 +2' },
    { id: 'g_pierce', name: '貫通弾', desc: '弾が敵を貫通し、後ろの敵にも当たる' },
    { id: 'g_steel', name: '鋼鉄の柵', desc: '柵の耐久 +200 して全修理。柵を叩いた敵は25ダメージを受ける' }
  ].map(u => Object.freeze(Object.assign({ max: 1, rare: true }, u))));
  const ALL_UPGRADES = Object.freeze(UPGRADES.concat(RARES));
  const UP = Object.freeze({
    rareChance: 0.12, rerolls: 1,
    offerSize: 3, power: 0.5, slayer: 0.3, crit: 0.15, critMultiplier: 2, vital: 25, armor: 0.12,
    blastRadius: 2.5, blastDamage: 50, drain: 3, frost: Object.freeze([0, 0.3, 0.5]), frostTime: 2,
    reload: 0.25, mag: 0.5, reviveRatio: 0.5, reviveGuard: 3,
    reviveKnock: Object.freeze({ radius: 10, dist: 6, dur: 0.6, jump: 1.2, stun: 1.5 }) // 不死鳥の復活で敵を吹き飛ばす
  });
  const upLevel = (state, id) => (state.upgrades && state.upgrades[id]) || 0;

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
  const otherWeapon = id => (id === 'handgun' ? 'assault' : 'handgun'); // 副武器が主武器と重なった場合の代わり
  const ALIVE_CHOICES = Object.freeze([3, 5, 8]);
  const MAPS = Object.freeze({ forest: '暗闇の森', burnt: '焼野原', city: '市街地' });
  const WAVE_CHOICES = Object.freeze([3, 5, 7, 0]); // 最大ウェーブ。0=エンドレス（5ウェーブごとにボス）
  const DEFAULT_CONFIG = Object.freeze({ weapon: 'assault', subWeapon: 'handgun', difficulty: 'normal', maxAlive: 3, map: 'forest', maxWave: 5 });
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
      breakT: 0, clearedWave: 0,     // breakT>0 はウェーブクリア後の強化選択待ち
      horde: null, hordeRolled: false, waveExtra: 0, hordeAlertT: 0, hordeAngle: 0, // 大群イベント。waveExtra は大群ぶんのノルマ追加
      hordeChance: finite(o.hordeChance, CFG.horde.chance),
      damageCount: 0, damageTaken: 0,
      lastDamageT: -Infinity,
      spawnTimer: CFG.firstSpawnDelay,
      spawnBag: [],
      spawned: 0, nextId: 1,
      upgrades: {}, offer: null,     // offer: 選択待ちの強化ID配列（選ぶまで次のウェーブへ進まない）
      rerolls: UP.rerolls,           // 引き直しは1ゲームで1回
      fence: { hp: [CFG.fenceHp, CFG.fenceHp, CFG.fenceHp, CFG.fenceHp], max: CFG.fenceHp }, // 辺の順: 0=x0(西) 1=x1(東) 2=z0(北) 3=z1(南)
      fenceChoice: false,            // 強化の後の「柵の修理か補強」の選択待ち
      grenades: CFG.grenade.start, thrown: [], playerPos: null,
      drills: [],                    // 飛行中のボスの角ドリル
      noReload: !!o.noReload,        // リロード無効の設定では、リロード系の強化を出さない
      revivedT: 0,                   // 不死鳥で復活した直後の表示時間（秒）
      damageFlash: 0,                // HUD/被弾表現用（秒）
      hitDirs: []                    // 直近の被弾方向 [{x,z,life}]（矢印表示用）
    };
  }
  const waveQuota = wave => CFG.killsPerWave + CFG.waveGrowth * (Math.max(1, wave) - 1);
  function waveParams(state) {
    const wave = state.wave, d = DIFFICULTY[state.difficulty];
    return {
      // 2026-12-24 設定値は「開始時の数」。ウェーブごとに1体増える（旧: 設定値が上限で、3体設定だと最後まで3体）
      maxAlive: Math.min(CFG.hardMaxAlive, state.userMaxAlive + (wave - 1)),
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
  /* ---- 特殊ゾンビ: 装甲(兜が頭を1回防ぐ) / 爆発型 / 這う敵 ---- */
  function applyType(z, type) {
    const T = CFG.types[type];
    if (!T) return z;
    z.type = type; z.runner = false; z.speed = clamp(z.speed * T.speed, 0.3, CFG.maxSpeed);
    if (type === 'armored') z.helmet = 1;
    return z;
  }
  // 出現する種類を1回の乱数で決める。乱数が小さいほど通常のゾンビ。
  function rollType(state, rng) {
    let total = 0; const picks = [];
    for (const id of Object.keys(CFG.types)) {
      const T = CFG.types[id];
      if (state.wave < T.from) continue;
      total += Math.min(T.max, T.base + T.grow * (state.wave - T.from)); picks.push([id, total]);
    }
    const r = rng() - (1 - total);
    if (r <= 0) return null;
    return (picks.find(p => r <= p[1]) || picks[picks.length - 1])[0];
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
    Object.assign(z, { weaveDir: 1, weaveT: 1, rushCd: CFG.bossRush.cd * 0.5, windT: 0, rushT: 0, drillCd: CFG.bossDrill.cd[0] * 0.6, drillWind: 0, drillAim: null, hornT: 0 });
    return z;
  }
  function bossEnterPhase(z, phase, yard) {
    z.bossPhase = phase; z.state = 'stun'; z.stateT = 0; z.pendingIntrusion = false; z.inside = false;
    z.speed = CFG.bossSpeeds[phase - 1]; z.atkInterval = CFG.bossAtkInterval[phase - 1]; z.atkDamage = CFG.bossAtkDamage[phase - 1];
    const dx = z.world3d.position[0] - yard.cx, dz = z.world3d.position[2] - yard.cz, l = Math.hypot(dx, dz) || 1;
    // 陣地(柵)から離れる向きを基準に、55〜105°左右どちらかへ大きく横に吹き飛ばす（旧: 真後ろから15〜70°）
    const off = (55 + Math.random() * 50) * (Math.random() < 0.5 ? -1 : 1) * Math.PI / 180, a = Math.atan2(dz, dx) + off;
    z.kb = { dist: CFG.bossKnockDistBy[phase - 1], dur: 0.6, jump: 1.8, stun: CFG.bossStun }; z.kbT = z.kb.dur; z.kbDir = [Math.cos(a), Math.sin(a)];
    z.weaveDir = off < 0 ? -1 : 1; z.weaveT = 1; z.rushCd = CFG.bossRush.cd * 0.5; z.windT = 0; z.rushT = 0; z.drillWind = 0; z.drillAim = null; z.drillCd = CFG.bossDrill.cd[phase - 1] * 0.5;
    z.hopCd = CFG.bossHopCd[phase - 1] || Infinity; z.hopT = 0;
  }
  function pushOutOfFence(yard, fm, x, z) { // 柵の内側(陣地側)へ入り込んだ位置を、最も浅い辺の外へ押し戻す
    if (x > yard.x0 - fm && x < yard.x1 + fm && z > yard.z0 - fm && z < yard.z1 + fm) {
      const pen = [x - (yard.x0 - fm), (yard.x1 + fm) - x, z - (yard.z0 - fm), (yard.z1 + fm) - z], k = pen.indexOf(Math.min(...pen));
      if (k === 0) x = yard.x0 - fm; else if (k === 1) x = yard.x1 + fm; else if (k === 2) z = yard.z0 - fm; else z = yard.z1 + fm;
    }
    return [x, z];
  }

  // 不死鳥の復活: 陣地の近くにいる敵を外向きに吹き飛ばし、少し止める（ボスも対象）
  function reviveKnockback(yard, list) {
    const k = UP.reviveKnock;
    for (const z of list) {
      if (z.dead || z.st === 'out') continue;
      const dx = z.world3d.position[0] - yard.cx, dz = z.world3d.position[2] - yard.cz, l = Math.hypot(dx, dz);
      if (l > k.radius) continue;
      // 吹き飛んだ後は、柵に触れた時点ですぐ攻撃を再開できるようにする
      Object.assign(z, { state: 'stun', stateT: 0, pendingIntrusion: false, inside: false, breached: false, lastIntrusionT: -Infinity, hopT: 0, kb: k, kbT: k.dur, kbDir: l > 1e-6 ? [dx / l, dz / l] : [0, -1] });
    }
  }

  /* ---- 被弾 ---- */
  function damageFor(weaponId, part) {
    if (part === 'head') return CFG.zombieHp / CFG.headShotsToKill;
    if (part === 'body' && weaponId === 'sniper') return CFG.zombieHp; // 2026-12-24 スナイパーは胴体も1発
    if (part !== 'limb') return CFG.zombieHp / CFG.bodyShotsToKill;
    const base = CFG.weaponDamage[weaponId] != null ? CFG.weaponDamage[weaponId] : CFG.weaponDamage.assault;
    return base * CFG.limbMultiplier;
  }
  function damageZombie(state, z, amount, rng) {
    if (!z || z.dead || z.state === 'dying' || state.phase === 'gameOver') return { applied: 0, killed: false };
    const applied = Math.min(z.hp, Math.max(0, amount) * (z.boss && z.bossPhase === 3 ? 1 - CFG.bossGuard : 1)); // 最終形態は防御が上がる
    z.hp -= applied; if (!z.boss) z.stagger = CFG.staggerDuration; // ボスは被弾で怯まない（フェーズ移行時のみ停止）
    if (z.hp <= 1e-9) {
      z.hp = 0; z.dead = true; z.state = 'dying'; z.dyingT = 0; z.pendingIntrusion = false;
      state.kills++; state.waveKills++;
      const drain = UP.drain * upLevel(state, 'drain') + 10 * upLevel(state, 'g_vampire');
      if (drain) state.hp = Math.min(state.maxHp, state.hp + drain);
      if (z.boss) {
        if (state.maxWave > 0) { state.cleared = true; state.clearDelay = 1.6; } // 最終ウェーブのボス撃破でゲームクリア
        else if (state.breakT <= 0) { state.purgeMinions = true; clearWave(state, rng); } // エンドレス: ボス撃破でウェーブクリア→続行（残った取り巻きは倒れる）
        return { applied, killed: true };
      }
      if (!isBossWave(state, state.wave) && state.waveKills >= waveQuota(state.wave) + state.waveExtra && state.breakT <= 0) clearWave(state, rng);
      return { applied, killed: true };
    }
    if (z.boss) { // HP 2/3・1/3 を下回ったらフェーズ移行
      const f = z.hp / z.hpMax, np = f <= 1 / 3 ? 3 : f <= 2 / 3 ? 2 : 1;
      if (np > z.bossPhase) bossEnterPhase(z, np, state.yard);
    }
    return { applied, killed: false };
  }

  /* ---- 強化 ---- */
  const grenadeCap = state => CFG.grenade.cap + 2 * upLevel(state, 'g_bomber');
  // ウェーブクリア: HP全回復・手榴弾の補充・強化の3択・柵の選択
  function clearWave(state, rng) {
    state.breakT = 1; state.clearedWave = state.wave; state.hp = state.maxHp; state.drills = [];
    state.grenades = Math.min(grenadeCap(state), state.grenades + CFG.grenade.perWave + 2 * upLevel(state, 'g_bomber'));
    state.fenceChoice = !!state.fence;
    makeOffer(state, rng);
  }
  // exclude: 引き直し前の候補。残りが足りるうちは同じものを出さない。
  function makeOffer(state, rng, exclude) {
    const r = rng || Math.random, skip = exclude || [];
    const avail = u => upLevel(state, u.id) < u.max && !(u.needsReload && state.noReload);
    let pool = UPGRADES.filter(avail).map(u => u.id), rare = RARES.filter(avail).map(u => u.id);
    const fresh = pool.filter(id => !skip.includes(id));
    if (fresh.length >= UP.offerSize) pool = fresh;
    rare = rare.filter(id => !skip.includes(id));
    const pick = [];
    while (pool.length && pick.length < UP.offerSize) pick.push(pool.splice(Math.floor(r() * pool.length), 1)[0]);
    for (let i = 0; i < pick.length && rare.length; i++) if (r() > 1 - UP.rareChance) pick[i] = rare.splice(Math.floor(r() * rare.length), 1)[0];
    state.offer = pick.length ? pick : null; // 全部取り切ったら選択なし
  }
  /** 強化3択の引き直し（1ゲームで1回）。引き直せたら true。 */
  function reroll(state, rng) {
    if (!state.offer || !(state.rerolls > 0)) return false;
    state.rerolls--; makeOffer(state, rng, state.offer);
    return true;
  }
  /** 選択待ちの index 番目を取得する。取得した強化の定義を返す（選べなければ null）。 */
  function chooseUpgrade(state, index) {
    const id = state.offer && state.offer[index];
    if (!id) return null;
    state.upgrades[id] = upLevel(state, id) + 1;
    state.offer = null;
    const hpUp = id === 'vital' || id === 'g_vampire' ? UP.vital : id === 'g_fortress' ? 75 : 0;
    if (hpUp) { state.maxHp += hpUp; state.hp = state.maxHp; }
    if (id === 'g_steel' && state.fence) { state.fence.max += 200; state.fence.hp.fill(state.fence.max); }
    if (id === 'g_bomber') state.grenades = Math.min(grenadeCap(state), state.grenades + 2);
    return ALL_UPGRADES.find(u => u.id === id);
  }
  /** 強化の後に選ぶ。0=修理（全辺を全回復） / 1=補強（最大耐久を上げ、その分だけ回復。壊れた辺も立て直る） */
  function chooseFence(state, index) {
    if (state.offer || !state.fenceChoice || (index !== 0 && index !== 1)) return false;
    const f = state.fence;
    if (index === 0) f.hp.fill(f.max);
    else { f.max += CFG.fenceReinforce; f.hp = f.hp.map(h => Math.min(f.max, h + CFG.fenceReinforce)); }
    state.fenceChoice = false;
    return true;
  }
  function weaponStats(state, base) {
    const mag = upLevel(state, 'mag'), reload = upLevel(state, 'reload'), arsenal = upLevel(state, 'g_arsenal');
    if (!mag && !reload && !arsenal) return base;
    return Object.assign({}, base, { mag: Math.round(base.mag * (1 + UP.mag * mag) * (arsenal ? 2 : 1)), reload: base.reload * (1 - UP.reload * reload) * (arsenal ? 0.5 : 1) });
  }
  function hurtPlayer(state, amount) {
    if (state.breakT > 0 || state.cleared || state.phase === 'gameOver') return;
    const before = state.hp, armor = Math.min(0.75, UP.armor * upLevel(state, 'armor') + 0.25 * upLevel(state, 'g_fortress'));
    state.hp = clamp(state.hp - Math.round(amount * (1 - armor)), 0, state.maxHp);
    state.damageTaken += before - state.hp; state.damageCount++; state.damageFlash = 0.35;
  }
  /* 撃破の連鎖（爆発弾・爆発型ゾンビ）。killed へ倒れた敵を追加していく。 */
  function resolveDeaths(state, zombies, out, rng) {
    const B = CFG.types.bomber;
    const splash = (src, radius, damage) => {
      for (const o of zombies) {
        if (o.targetType !== 'zombie' || o.dead || o.st === 'out') continue;
        if (Math.hypot(o.world3d.position[0] - src[0], o.world3d.position[2] - src[2]) > radius) continue;
        if (damageZombie(state, o, damage, rng).killed) out.killed.push(o);
      }
    };
    for (let i = 0; i < out.killed.length; i++) { // 爆発で倒れた敵も爆発する（連鎖）
      const dead = out.killed[i], src = dead.world3d.position;
      const power = Math.max(UP.blastDamage * upLevel(state, 'blast'), 150 * upLevel(state, 'g_absolute'));
      if (power) { out.blasts.push([src[0], src[1], src[2]]); splash(src, UP.blastRadius, power); }
      if (dead.type === 'bomber') {
        out.bombs.push([src[0], src[1], src[2]]);
        splash(src, B.radius, B.zombieDamage);
        const p = state.playerPos;
        if (p && Math.hypot(p.x - src[0], p.z - src[2]) <= B.radius) { hurtPlayer(state, B.playerDamage); out.playerHit = [src[0], src[2]]; }
        if (state.fence && dead.inside && !dead.breached && dead.side != null) state.fence.hp[dead.side] = Math.max(0, state.fence.hp[dead.side] - B.fenceDamage);
      }
    }
  }
  /**
   * 射撃の命中1件を強化込みで適用する（爆発弾の連鎖を含む）。
   * 戻り値: { applied, killed: 今回倒れたゾンビの配列, crit, helmet: 兜を壊したか, blasts: 爆発した位置の配列, bombs: 爆発型が爆発した位置 }
   */
  const emptyHit = () => ({ applied: 0, killed: [], crit: false, helmet: false, blasts: [], bombs: [], playerHit: null });
  function shootZombie(state, zombies, z, part, weaponId, rng) {
    const r = rng || Math.random, out = emptyHit();
    if (!z || z.dead || z.state === 'dying' || state.phase === 'gameOver') return out;
    const frost = upLevel(state, 'frost'), slow = upLevel(state, 'g_absolute') ? 0.7 : UP.frost[frost];
    if (slow) { z.slowT = UP.frostTime; z.slowK = slow * (z.boss ? 0.5 : 1); }
    const pierceArmor = weaponId === 'sniper';
    if (z.helmet && part === 'head' && !pierceArmor) { z.helmet = 0; z.stagger = CFG.staggerDuration; out.helmet = true; return out; }
    let amount = damageFor(weaponId, part) * (1 + UP.power * upLevel(state, 'power') + upLevel(state, 'g_overdrive'));
    if (z.type === 'armored' && part !== 'head' && !pierceArmor) amount *= CFG.types.armored.damageMul;
    if (z.boss) amount *= 1 + UP.slayer * upLevel(state, 'slayer');
    const critChance = UP.crit * upLevel(state, 'crit') + 0.25 * upLevel(state, 'g_overdrive');
    if (critChance && r() < critChance) { amount *= UP.critMultiplier; out.crit = true; }
    const res = damageZombie(state, z, amount, r);
    out.applied = res.applied;
    if (res.killed) out.killed.push(z);
    resolveDeaths(state, zombies, out, r);
    return out;
  }

  /* ---- 手榴弾 ---- */
  /** origin から dir の向きへ投げる。投げられたら true。 */
  function throwGrenade(state, origin, dir) {
    const G = CFG.grenade;
    if (state.phase === 'gameOver' || state.breakT > 0 || !(state.grenades > 0)) return false;
    state.grenades--;
    state.thrown.push({ p: [origin[0], origin[1], origin[2]], v: [dir[0] * G.speed, dir[1] * G.speed + G.lift, dir[2] * G.speed], t: G.fuse });
    return true;
  }
  function stepGrenades(state, zombies, dt, env, out, rng) {
    const G = CFG.grenade, big = upLevel(state, 'g_bomber') ? 1.5 : 1;
    for (const g of state.thrown) {
      g.t -= dt; g.v[1] -= G.gravity * dt;
      for (let i = 0; i < 3; i++) g.p[i] += g.v[i] * dt;
      const floor = (env.groundY ? env.groundY(g.p[0], g.p[2]) : 0) + 0.08;
      if (g.p[1] < floor) { g.p[1] = floor; g.v[1] = Math.abs(g.v[1]) * 0.35; g.v[0] *= 0.45; g.v[2] *= 0.45; } // 地面で小さく弾む
      if (g.t > 0) continue;
      out.booms.push({ position: [g.p[0], g.p[1], g.p[2]], radius: G.radius * big });
      const hit = emptyHit();
      for (const z of zombies) {
        if (z.targetType !== 'zombie' || z.dead || z.st === 'out') continue;
        if (Math.hypot(z.world3d.position[0] - g.p[0], z.world3d.position[2] - g.p[2]) > G.radius * big) continue;
        z.helmet = 0;
        if (damageZombie(state, z, G.damage * big, rng).killed) hit.killed.push(z);
      }
      resolveDeaths(state, zombies, hit, rng);
      out.killed.push(...hit.killed); out.blasts.push(...hit.blasts); out.bombs.push(...hit.bombs);
      if (hit.playerHit) out.sources.push(hit.playerHit);
    }
    state.thrown = state.thrown.filter(g => g.t > 0);
  }

  /* ---- ボスの角ドリル ---- */
  // 予告 → 発射。狙いは予告の途中まで追い、固定した後は曲がらない。予告中は true（ボスは足を止める）。
  function aimDrill(state, z, dt, player, env, out) {
    const D = CFG.bossDrill, i = z.bossPhase - 1, pos = z.world3d.position, ground = (x, y) => (env.groundY ? env.groundY(x, y) : 0);
    z.hornT = Math.max(0, z.hornT - dt); // 撃った角が生え直すまで（見た目用）
    if (!(z.drillWind > 0)) {
      if ((z.drillCd -= dt) > 0 || z.windT > 0 || z.rushT > 0 || Math.hypot(player.x - pos[0], player.z - pos[2]) < D.minRange) return false;
      z.drillWind = D.windup; out.drillWarns++;
    }
    z.drillWind -= dt;
    if (z.drillWind > D.lock || !z.drillAim) { // 扇状に撃つ場合は、狙いの左右にずらす
      const dx = player.x - pos[0], dz = player.z - pos[2], l = Math.hypot(dx, dz) || 1, n = D.count[i];
      z.drillAim = Array.from({ length: n }, (_, k) => { const off = (k - (n - 1) / 2) * D.spread; return [player.x - dz / l * off, ground(player.x, player.z) + D.aimHeight, player.z + dx / l * off]; });
    }
    if (z.drillWind > 0) return true;
    const from = [pos[0], pos[1] + D.fromHeight, pos[2]];
    for (const to of z.drillAim) {
      const d = [to[0] - from[0], to[1] - from[1], to[2] - from[2]], l = Math.hypot(d[0], d[1], d[2]) || 1, v = D.speed[i] / l;
      state.drills.push({ p: from.slice(), v: [d[0] * v, d[1] * v, d[2] * v], from: from.slice(), damage: D.damage[i], travel: 0 });
    }
    out.drillShots++; z.drillAim = null; z.hornT = D.regrow; z.drillCd = D.cd[i] * (0.8 + Math.random() * 0.4);
    return false;
  }
  // 柵や敵はすり抜け、プレイヤーに当たったときだけダメージ。しゃがみ・ジャンプで高さがずれれば当たらない。
  function stepDrills(state, dt, player, env, out) {
    const D = CFG.bossDrill, feet = (env.groundY ? env.groundY(player.x, player.z) : 0) + (player.jumpY || 0), head = feet + (player.height || 1.7);
    state.drills = state.drills.filter(q => {
      const sx = q.v[0] * dt, sz = q.v[2] * dt, len = sx * sx + sz * sz;
      const u = len > 0 ? clamp(((player.x - q.p[0]) * sx + (player.z - q.p[2]) * sz) / len, 0, 1) : 0; // このフレームで最も近づく点
      const y = q.p[1] + q.v[1] * dt * u;
      if (Math.hypot(q.p[0] + sx * u - player.x, q.p[2] + sz * u - player.z) <= D.radius && y >= feet + 0.25 && y <= head - 0.1) {
        if (!(state.revivedT > 0)) { hurtPlayer(state, q.damage); out.sources.push([q.from[0], q.from[2]]); }
        return false;
      }
      for (let k = 0; k < 3; k++) q.p[k] += q.v[k] * dt;
      q.travel += Math.hypot(q.v[0], q.v[1], q.v[2]) * dt;
      return q.travel < D.range && q.p[1] > (env.groundY ? env.groundY(q.p[0], q.p[2]) : 0);
    });
  }

  /* ---- 更新 ---- */
  function turnToward(current, desired, maxStep) {
    let d = desired - current;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    return current + clamp(d, -maxStep, maxStep);
  }
  // (x, z) に最も近い柵の辺（0=x0 1=x1 2=z0 3=z1）
  function sideOf(yard, fm, x, z) {
    const pen = [x - (yard.x0 - fm), (yard.x1 + fm) - x, z - (yard.z0 - fm), (yard.z1 + fm) - z];
    return pen.indexOf(Math.min(...pen));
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
    // sources: 今回ダメージを与えたゾンビの[x,z]（被弾方向表示用） / fenceHits: 叩かれた辺 / breaks: 今回壊れた辺
    const out = { intrusions: 0, gameOverNow: false, revived: false, sources: [], fenceHits: [], breaks: [], booms: [], killed: [], blasts: [], bombs: [], drillWarns: 0, drillShots: 0 };
    const rng = env.rng || Math.random;
    if (state.phase === 'gameOver' || !(dt > 0)) return out;
    if (state.cleared) { // ボス撃破: 倒れる演出の後にクリア
      state.clearDelay -= dt;
      if (state.clearDelay <= 0) { state.phase = 'gameOver'; out.gameOverNow = true; return out; }
    }
    if (!(state.breakT > 0)) state.t += dt; // 強化の選択待ちは生存時間に含めない
    state.hordeAlertT = Math.max(0, state.hordeAlertT - dt);
    state.bannerT = Math.max(0, (state.bannerT || 0) - dt); // 新ウェーブ開始の大見出し表示時間
    state.revivedT = Math.max(0, state.revivedT - dt);
    if (state.breakT > 0 && !state.offer && !state.fenceChoice) { // 強化と柵を選んだら次のウェーブへ
      Object.assign(state, { breakT: 0, bannerT: 2.5, wave: state.wave + 1, waveKills: 0, waveSpawned: 0, bossSpawned: false, boss: null, spawnTimer: CFG.firstSpawnDelay, horde: null, hordeRolled: false, waveExtra: 0, hordeAlertT: 0 });
    }
    state.damageFlash = Math.max(0, state.damageFlash - dt);
    const yard = state.yard, now = state.t, list = zombies.filter(z => z.targetType === 'zombie');
    const player = env.player || { x: yard.cx, z: yard.cz }, fence = state.fence;
    state.playerPos = { x: player.x, z: player.z };
    if (state.thrown.length) stepGrenades(state, list, dt, env, out, rng);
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
      if (z.state === 'stun') { // ノックバック→停止。終わったら再接近（ボスの形態移行と、不死鳥の復活）
        const kb = z.kb || { dist: CFG.bossKnockDist, dur: CFG.bossKnockDur, jump: CFG.bossKnockJump, stun: CFG.bossStun };
        if (z.kbT > 0) {
          const kd = Math.min(dt, z.kbT), mv = kb.dist * kd / kb.dur;
          let nx = pos[0] + z.kbDir[0] * mv, nz = pos[2] + z.kbDir[1] * mv; z.kbT -= kd;
          if (env.isBlocked && env.isBlocked(nx, nz, CFG.zombieRadius)) { nx = pos[0]; nz = pos[2]; } // 障害物にはめり込まない
          [pos[0], pos[2]] = z.breached ? [nx, nz] : pushOutOfFence(yard, (z.collR || CFG.zombieRadius) + CFG.fenceMargin, nx, nz);
          if (z.breached && !insideYard(nx, nz, yard)) z.breached = false; // 外へ吹き飛んだら柵の外から出直し
          const u = 1 - z.kbT / kb.dur; // 弧を描いて吹き飛ぶ
          pos[1] = (env.groundY ? env.groundY(pos[0], pos[2]) : 0) + kb.jump * 4 * u * (1 - u);
          z.world3d.distance = Math.hypot(pos[0] - yard.cx, pos[2] - yard.cz);
        }
        z.humanMotion.crouchBlend = 0.25; z.idleT += dt;
        if (z.stateT >= kb.stun) { z.state = 'approach'; z.stateT = 0; z.humanMotion.crouchBlend = 0; pos[1] = env.groundY ? env.groundY(pos[0], pos[2]) : pos[1]; }
        continue;
      }
      if (z.boss && z.bossPhase >= 2 && !z.breached) { // 形態が進むと横ジャンプで間合いをずらす
        if (z.state === 'hop') {
          const fmH = (z.collR || CFG.zombieRadius) + CFG.fenceMargin, hd = CFG.bossHopDist[z.bossPhase - 1];
          z.hopT += dt; const u = Math.min(1, z.hopT / CFG.bossHopDur), mv = hd / CFG.bossHopDur * dt;
          [pos[0], pos[2]] = pushOutOfFence(yard, fmH, pos[0] + z.hopDir[0] * mv, pos[2] + z.hopDir[1] * mv);
          pos[1] = (env.groundY ? env.groundY(pos[0], pos[2]) : 0) + CFG.bossHopJump * 4 * u * (1 - u);
          z.world3d.distance = Math.hypot(pos[0] - yard.cx, pos[2] - yard.cz);
          z.inside = pos[0] > yard.x0 - fmH - 0.1 && pos[0] < yard.x1 + fmH + 0.1 && pos[2] > yard.z0 - fmH - 0.1 && pos[2] < yard.z1 + fmH + 0.1;
          z.walkPhase += mv / 1.25 * 2 * Math.PI; z.idleT += dt;
          if (u >= 1) { z.state = z.inside ? 'attack' : 'approach'; z.stateT = 0; z.hitDone = false; z.hopCd = z.bossPhase === 3 && !z.doubled && Math.random() < 0.5 ? 0.15 : CFG.bossHopCd[z.bossPhase - 1] * (0.8 + Math.random() * 0.4); z.doubled = z.hopCd < 0.2; // 最終形態は時々2連続で跳ぶ
           pos[1] = env.groundY ? env.groundY(pos[0], pos[2]) : pos[1]; }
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
      const aiming = z.boss && aimDrill(state, z, dt, player, env, out);
      // 目標：接近=陣地中心 / 攻撃=その場に停止してプレイヤーの方を向く。柵を越えた個体はプレイヤーを追う。
      const reach = (z.collR || CFG.zombieRadius) + CFG.breachReach - CFG.zombieRadius;
      if (z.breached) {
        const d = Math.hypot(player.x - pos[0], player.z - pos[2]);
        if (z.state === 'approach' && d <= reach) { z.state = 'attack'; z.stateT = 0; z.hitDone = false; }
        else if (z.state === 'attack' && d > reach + 0.5) { z.state = 'approach'; z.stateT = 0; z.pendingIntrusion = false; }
      } else if (fence && z.state === 'attack' && z.side != null && fence.hp[z.side] <= 0) { z.state = 'approach'; z.stateT = 0; z.inside = false; z.pendingIntrusion = false; } // 叩いていた柵が壊れた
      let tx = yard.cx, tz = yard.cz, speed = z.speed;
      if (z.breached) { tx = player.x; tz = player.z; }
      if (z.state === 'attack') { tx = player.x; tz = player.z; speed = 0; }
      let dx = tx - pos[0], dz = tz - pos[2];
      const dist = Math.hypot(dx, dz);
      const prevHeading = z.heading;
      if (dist > 1e-6) z.heading = turnToward(z.heading, Math.atan2(dx, dz), z.turnRate * dt);
      z.turnVel = (z.heading - prevHeading) / Math.max(dt, 1e-6); // 旋回速度(rad/s): 方向転換モーションに使う
      z.idleT += dt;
      z.slowT = Math.max(0, (z.slowT || 0) - dt);
      let step = speed * dt * (z.stagger > 0 ? 0.15 : 1) * (z.slowT > 0 ? 1 - z.slowK : 1);
      if (z.state === 'approach' && (dist < 1e-3 || (z.breached && dist <= reach * 0.8))) step = 0;
      let nx = pos[0], nz = pos[2];
      // ボス第2形態以降: 体は陣地へ向けたまま左右へ振れながら詰め寄る。第3形態は時々、溜めてから突進する。
      let veer = 0;
      if (z.boss && z.bossPhase >= 2 && z.state === 'approach' && !z.breached) {
        const gap = Math.max(Math.abs(pos[0] - yard.cx), Math.abs(pos[2] - yard.cz)) - (yard.x1 - yard.x0) / 2 - (z.collR || CFG.zombieRadius) - CFG.fenceMargin;
        const R = CFG.bossRush;
        if (z.bossPhase === 3 && z.windT <= 0 && z.rushT <= 0 && (z.rushCd -= dt) <= 0 && gap > R.minGap) { z.windT = R.windup; z.rushCd = R.cd * (0.8 + Math.random() * 0.5); }
        if (z.windT > 0) { z.windT -= dt; if (z.windT <= 0) z.rushT = R.dur; step = 0; z.humanMotion.crouchBlend = 0.55; }
        else if (z.rushT > 0) { z.rushT -= dt; step *= R.speed; z.humanMotion.crouchBlend = 0.2; }
        else {
          z.humanMotion.crouchBlend = 0;
          if ((z.weaveT -= dt) <= 0) { z.weaveDir = -z.weaveDir; z.weaveT = 0.7 + Math.random() * 0.9; }
          veer = z.weaveDir * CFG.bossWeave[z.bossPhase - 1] * clamp(gap / 2, 0, 1); // 柵の近くでは真っすぐ取り付く
          if (veer) step *= CFG.bossWeaveBoost;
        }
      }
      if (aiming) step = 0; // ドリルの予告中は足を止める
      if (step > 0) { const moved = moveWithAvoidance(z, z.heading + veer, step, env); if (moved) { nx = moved.x; nz = moved.z; } }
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
      if (!z.breached && nx > yard.x0 - fm && nx < yard.x1 + fm && nz > yard.z0 - fm && nz < yard.z1 + fm) {
        const k = sideOf(yard, fm, nx, nz);
        z.side = k;
        if (fence && fence.hp[k] <= 0) z.breached = true; // 壊れた辺は素通りできる
        else if (k === 0) nx = yard.x0 - fm; else if (k === 1) nx = yard.x1 + fm; else if (k === 2) nz = yard.z0 - fm; else nz = yard.z1 + fm;
      }
      z.walkPhase += Math.hypot(nx - pos[0], nz - pos[2]) / 1.25 * 2 * Math.PI; // 1歩幅(1.25m)で1周期: 移動量に同期させ足の滑りを防ぐ
      pos[0] = nx; pos[2] = nz; pos[1] = env.groundY ? env.groundY(nx, nz) : pos[1];
      z.yaw = z.heading;
      z.world3d.distance = Math.hypot(nx - yard.cx, nz - yard.cz);

      // 柵への取り付き検出：柵に到達した瞬間に攻撃開始（以降は攻撃周期ごとに1回ダメージ）
      const nowInside = nx > yard.x0 - fm - 0.1 && nx < yard.x1 + fm + 0.1 && nz > yard.z0 - fm - 0.1 && nz < yard.z1 + fm + 0.1;
      if (!z.breached && !z.inside && nowInside && z.state === 'approach' && now - z.lastIntrusionT >= CFG.reentryCooldown) { z.side = sideOf(yard, fm, nx, nz); z.state = 'attack'; z.stateT = 0; z.hitDone = false; } // 柵に触れたら攻撃モーション開始（ダメージはモーション終了時）
      z.inside = nowInside;

      // 状態遷移
      if (z.state === 'attack') {
        z.humanMotion.crouchBlend = 0.45 * Math.sin(Math.PI * clamp(z.stateT / z.attackLength, 0, 1)); // 攻撃動作（前傾）
        // 攻撃モーションが終わった瞬間に1回だけダメージ。以降は攻撃周期ごとに次のモーションを開始。
        if (!z.hitDone && z.stateT >= z.attackLength) { z.pendingIntrusion = true; z.hitDone = true; }
        else if (z.hitDone && z.stateT >= (z.atkInterval || CFG.reentryCooldown)) { z.stateT = 0; z.hitDone = false; }
      }
    }

    // 爆発型は攻撃の瞬間に自爆する / 柵の外の攻撃は柵の耐久を削る
    for (const z of list) {
      if (!z.pendingIntrusion || z.dead || z.st === 'out' || state.cleared) continue;
      const atFence = fence && !z.breached;
      if (z.type === 'bomber') {
        z.pendingIntrusion = false;
        const hit = emptyHit(), B = CFG.types.bomber;
        if (damageZombie(state, z, z.hp, rng).killed) hit.killed.push(z);
        z.inside = false; // 自爆分の柵ダメージはここで一度だけ与える
        resolveDeaths(state, list, hit, rng);
        if (atFence) {
          fence.hp[z.side] = Math.max(0, fence.hp[z.side] - B.fenceDamage); out.fenceHits.push(z.side);
          if (fence.hp[z.side] <= 0) out.breaks.push(z.side);
        } else if (!fence && !hit.playerHit) { hurtPlayer(state, B.playerDamage); hit.playerHit = [z.world3d.position[0], z.world3d.position[2]]; }
        if (hit.playerHit) out.sources.push(hit.playerHit);
        out.killed.push(...hit.killed); out.blasts.push(...hit.blasts); out.bombs.push(...hit.bombs);
      } else if (atFence) {
        z.pendingIntrusion = false; z.lastIntrusionT = now;
        const before = fence.hp[z.side];
        fence.hp[z.side] = Math.max(0, before - (z.atkDamage || CFG.intrusionDamage)); out.fenceHits.push(z.side);
        if (before > 0 && fence.hp[z.side] <= 0) out.breaks.push(z.side);
        if (upLevel(state, 'g_steel') && damageZombie(state, z, 25, rng).killed) { const hit = emptyHit(); hit.killed.push(z); resolveDeaths(state, list, hit, rng); out.killed.push(...hit.killed); out.blasts.push(...hit.blasts); out.bombs.push(...hit.bombs); }
      }
    }

    // 侵入ダメージの適用：1イベント1回、最小間隔と1フレーム上限で集中を防ぐ
    let applied = 0;
    for (const z of list) {
      if (!z.pendingIntrusion || z.dead || z.st === 'out' || state.cleared) { if (z.dead || state.cleared) z.pendingIntrusion = false; continue; }
      if (applied >= CFG.maxIntrusionsPerFrame || now - state.lastDamageT < CFG.damageInterval) break;
      z.pendingIntrusion = false; z.lastIntrusionT = now;
      state.lastDamageT = now; applied++; out.sources.push([z.world3d.position[0], z.world3d.position[2]]);
      hurtPlayer(state, z.atkDamage || CFG.intrusionDamage);
    }
    out.intrusions = applied;
    stepDrills(state, dt, player, env, out);
    if (state.hp <= 0 && upLevel(state, 'phoenix') && !state.revived) { // 不死鳥: 1回だけ復活し、直後は攻撃を受けない
      state.revived = true; state.hp = Math.round(state.maxHp * UP.reviveRatio); state.revivedT = 2.5;
      state.lastDamageT = now + UP.reviveGuard - CFG.damageInterval; out.revived = true;
      reviveKnockback(yard, list); state.drills = [];
    }
    if (state.hp <= 0 && state.phase !== 'gameOver') { state.phase = 'gameOver'; out.gameOverNow = true; }
    return out;
  }

  /* ---- 大群イベント ---- */
  function rollHorde(state, rng) {
    const H = CFG.horde;
    if (state.hordeRolled || state.wave < H.fromWave || isBossWave(state, state.wave) || state.waveSpawned < Math.ceil(waveQuota(state.wave) / 2)) return;
    state.hordeRolled = true; // 判定は1ウェーブに1回
    if (!(rng() < state.hordeChance)) return;
    const count = Math.min(H.max, H.base + H.perWave * state.wave);
    state.horde = { t: H.warn, left: count }; state.hordeAngle = rng() * 2 * Math.PI;
    state.waveExtra = count; state.hordeAlertT = H.warn + 3;
  }
  // 爆発弾が活きるように、狭い範囲へ固めて出す。置けなかった分は次のフレームで再試行する。
  function spawnHorde(state, zombies, env, rng) {
    const H = CFG.horde, placed = [];
    for (let attempt = 0; state.horde.left > 0 && attempt < 200; attempt++) {
      const angle = state.hordeAngle + (rng() - 0.5) * 2 * H.spread, radius = CFG.spawnRingMin + rng() * (CFG.spawnRingMax - CFG.spawnRingMin);
      const x = state.yard.cx + Math.cos(angle) * radius, z = state.yard.cz + Math.sin(angle) * radius;
      if (env.isBlocked && env.isBlocked(x, z, 0.8)) continue;
      if (attempt < 150 && placed.some(o => Math.hypot(o.world3d.position[0] - x, o.world3d.position[2] - z) < CFG.separationRadius)) continue;
      const q = makeZombie(state, { x, z }, rng, env.groundY);
      q.horde = true; q.runner = false; q.speed = clamp(H.speed * waveParams(state).speedScale, 0.3, CFG.maxSpeed); // 足並みを揃えて固まったまま来る
      zombies.push(q); placed.push(q); state.spawned++; state.horde.left--;
    }
    if (state.horde.left <= 0) state.horde = null;
  }

  /** スポーン管理。新規ゾンビは zombies 配列へ追加し、追加した個体を返す。 */
  function updateSpawning(state, zombies, dt, env, rng) {
    if (state.phase === 'gameOver') return null;
    if (!state.cleared && !(state.breakT > 0)) {
      rollHorde(state, rng);
      if (state.horde && (state.horde.t -= dt) <= 0) spawnHorde(state, zombies, env, rng);
    }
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
    else applyType(z, rollType(state, rng));
    zombies.push(z); state.spawned++; state.waveSpawned++;
    state.spawnTimer = bossWave ? (spawnBoss ? CFG.bossMinionInterval : Math.max(params.spawnInterval, CFG.bossMinionInterval)) : params.spawnInterval;
    return z;
  }

  /* ---- 保存データ（型・値を検証して不正値は既定値へ補正） ---- */
  function sanitizeConfig(raw) {
    const o = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
    const alive = Math.floor(finite(o.maxAlive, DEFAULT_CONFIG.maxAlive));
    const weapon = WEAPON_IDS.includes(o.weapon) ? o.weapon : DEFAULT_CONFIG.weapon;
    return {
      weapon,
      subWeapon: WEAPON_IDS.includes(o.subWeapon) && o.subWeapon !== weapon ? o.subWeapon : otherWeapon(weapon),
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
    CFG, UPGRADES, UP, upLevel, makeOffer, chooseUpgrade, weaponStats, shootZombie, DIFFICULTY, WEAPON_IDS, ALIVE_CHOICES, DEFAULT_CONFIG, KEY_CONFIG, KEY_HISTORY, HISTORY_LIMIT,
    MAPS, WAVE_CHOICES, isBossWave, waveQuota, makeBoss, yardRect, insideYard, createState, waveParams, pickSpawnPoint, makeZombie, damageFor, damageZombie,
    stepZombies, updateSpawning, aliveCount, sanitizeConfig, sanitizeRecord, sanitizeHistory, makeRecord,
    RARES, ALL_UPGRADES, STAGES, weatherStage, applyType, rollType, reroll, chooseFence, clearWave, throwGrenade, grenadeCap
  };
  root.ZombieMode = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
~~~~

## 付録D: `reflectGame.js`

~~~~js
/*
 * ミニゲーム「反射ゲーム」: 上から見た2Dの跳弾パズル。
 * 画面遷移: メニュー → ミニゲーム一覧 → ステージ選択 → プレイ。
 * 前半は描画・DOMに依存しないロジック（ReflectGame.simulate など）、後半が画面。
 */
/*
 * 仕様の要点
 *  - 全20ステージ。1ステージの弾は3発（AMMO）。1発でクリア=星3、2発=星2、3発=星1。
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

  /* ---- ステージ11以降: 特殊な壁・弾 ---- */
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
    {"bullet":"split","hint":"最終問題。分裂・返し・反転をすべて使う","guide":90,"player":[320,350],"walls":[["s",10,10,630,10],["s",630,10,630,390],["s",10,390,630,390],["c",10,10,10,390],["y",30,60,30,340],["c",150,130,150,270],["c",490,100,490,260],["x",260,130,390,130],["c",250,260,390,260]],"targets":[[390,208],[278,166],[124,124]],"civilians":[[442,268],[222,322]]}
  ]/*END*/;
  // ADVANCED は短い配列形式 [種類, x1, y1, x2, y2, move] で持っているので、ステージ1〜10と同じ形に直して追加する。
  // arc: 照準できる角度の範囲（度） / portals: ワープの出入口2点 / bullet: 弾の種類
  STAGES.push(...ADVANCED.map(a => Object.assign({}, a, {
    walls: a.walls.map(([type, x1, y1, x2, y2, move]) => ({ x1, y1, x2, y2, type, steel: type === 's', move }))
  })));

  // 答え: [角度(度), 撃つ時刻(秒・周期内), 前後の余裕(秒)]。時刻と余裕は動く壁があるステージだけ。全方向の総当たりで求めた値。
  const ANSWERS = [[303.7],[11.75],[321.65],[270],[205.85],[298.5],[307.2,1.51,0.21],[80.35],[306,2.98,0.4],[295.35],[36.2],[33.25],[292.2],[79.3],[293.65],[232.65],[285.15],[-23.7,0.62,0.82],[308.3],[353.65]];
  const LEVELS = [1,1,1,2,2,3,3,4,3,4, 4,2,2,5,4,3,3,4,4,5]; // 難易度(1〜5)。答えの角度の幅と仕掛けの数で決めた目安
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
  let cur = 0, showAnswer = false, demo = false, shots = 0, done = [], bullet = null, lastPath = null, lastBlasts = [], aim = -Math.PI / 2, clock = 0, last = 0, raf = 0, over = false;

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
    el('mgGrid').innerHTML = STAGES.map((_, i) => {
      const open = i === 0 || stars[i - 1] > 0 || stars[i] > 0;
      return '<button data-stage="' + i + '"' + (open ? '' : ' disabled') + ' aria-label="ステージ' + (i + 1) + (open ? ' 星' + stars[i] : ' 未開放') + '"><b>' + (open ? i + 1 : '🔒') + '</b><span class="mg-stars">' + starHtml(stars[i]) + '</span><small class="mg-lv' + STAGES[i].level + '">' + LEVEL_NAME[STAGES[i].level - 1] + '</small></button>';
    }).join('');
    el('mgTotal').textContent = '★ ' + stars.reduce((a, v) => a + v, 0) + ' / ' + STAGES.length * 3;
    show('miniStages');
  }
  // ステージを最初の状態にして描画ループを開始する。照準の初期値は最初の的の方向。
  function startStage(i) {
    showAnswer = false; demo = false; cur = i; shots = 0; done = []; bullet = null; lastPath = null; lastBlasts = []; over = false; clock = 0; last = 0;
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
~~~~

## 付録E: `iceGame.js`

~~~~js
/*
 * ミニゲーム「氷の床」: 箱の矢印ボタンを押して氷の上を滑らせ、ゴールまで運ぶパズル。
 * 画面遷移: メニュー → ミニゲーム一覧 → ステージ選択 → プレイ。
 * 前半は描画・DOMに依存しないロジック（IceGame.slide など）、後半が画面。
 */
/*
 * 仕様の要点
 *  - 全20ステージ。すべてのゴール(G)に箱(B)が同時に止まればクリア。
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

  const COLS = 10, ROWS = 7, CELL = 56, W = COLS * CELL, H = ROWS * CELL, EXTRA = 6, SPEED = 14, PAD_R = 12; // SPEED=毎秒のマス数 / PAD_R=矢印ボタンの半径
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
    {"map":["......O##.",".......#G.","...B...B.G","....#.#.v.",".......#.O","....v....G",".#...P..B."],"par":23,"answer":[[3,2,3],[7,2,3],[1,2,2],[1,5,3],[0,2,2],[0,4,1],[6,4,2],[0,5,0],[8,6,3],[6,6,0],[6,4,3],[0,4,0],[0,1,1],[0,0,2],[6,1,3],[0,6,0],[0,1,1],[6,1,2],[6,2,1],[0,2,1],[8,2,0],[7,6,0],[7,5,1]]}
  ]/*END*/;
  const HINTS = {
    0: '矢印を押すと、その向きに箱が滑ります', 1: '箱は壁にぶつかるまで止まりません', 2: '止まる場所を先に考えよう',
    3: '遠回りが近道になることも', 4: '1箱の総仕上げ', 5: '箱が2つ。全部のゴールを同時に埋めよう',
    6: '箱どうしはぶつかると止まります', 7: 'もう一方の箱を足場にする', 8: '一度ゴールから動かす手もある', 9: '2箱の総仕上げ',
    10: '白い雪のマスでは、箱が止まります', 11: '雪と相方の箱を使い分けよう', 12: '穴に落とすと失敗です',
    13: 'ペンギンに箱を当ててはいけない', 14: '穴と雪。止まる場所に注意', 15: '黄色の矢印で、滑る向きが変わります',
    16: '矢印の先に穴がないか確認しよう', 17: '箱が3つ。順番が大切', 18: '矢印・雪・ペンギンの合わせ技', 19: '最終問題。仕掛けを使いこなそう'
  };
  const LEVELS = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5]; // 難易度(1〜5)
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
  let cur = 0, boxes = [], history = [], anim = null, over = false, demo = null, wait = 0, hover = null, last = 0, raf = 0;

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
    el('igGrid').innerHTML = STAGES.map((s, i) => {
      const open = i === 0 || stars[i - 1] > 0 || stars[i] > 0;
      return '<button data-stage="' + i + '"' + (open ? '' : ' disabled') + ' aria-label="ステージ' + (i + 1) + (open ? ' 星' + stars[i] : ' 未開放') + '"><b>' + (open ? i + 1 : '🔒') + '</b><span class="mg-stars">' + starHtml(stars[i]) + '</span><small class="mg-lv' + s.level + '">' + LEVEL_NAME[s.level - 1] + '</small></button>';
    }).join('');
    el('igTotal').textContent = '★ ' + stars.reduce((a, v) => a + v, 0) + ' / ' + STAGES.length * 3;
    show('iceStages');
  }
  function startStage(i) {
    cur = i; boxes = startBoxes(STAGES[i]); history = []; anim = null; over = false; demo = null; hover = null; last = 0;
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
~~~~
