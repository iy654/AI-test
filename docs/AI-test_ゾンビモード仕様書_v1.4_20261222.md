# AI-test 射撃訓練 ゾンビモード仕様書 v1.4（挙動再現版）

- 作成日: 2026-12-22
- 前版: `AI-test_ゾンビモード仕様書_v1.2_20261222.md`
- v1.3からの変更: 付録Bを最新の `renderer3d.js`（未使用コードの整理のみ、挙動は同じ）に更新
- v1.2からv1.3の変更: ボス戦で取り巻きが出るように修正（§8）。再現の基準を「同じ挙動」に変更（§0）
- 基準: `main` のコミット `f6d716b`（origin/main 取り込み後）＋ ボス取り巻きの修正
- 目的: **この1ファイルと §17 のバイナリ素材をAIに渡せば、同じ挙動のプログラムを作れること**

## 0. このファイルを読むAIへの指示（最初に読むこと）

1. **合格基準は「同じ挙動になること」**である。画面・操作・ルール・数値・敵の動き・描画の見た目・保存形式が現行と同じなら、ソースの字面が一致する必要はない。
2. **付録A〜Gは現行ソースの全文**である。同じ挙動にする最も確実な方法は、付録をそのままファイルに保存すること（コードを実行できる環境では、見出し `## 付録X: ファイルパス` の直後の `~~~~` で囲まれた範囲をスクリプトで抜き出す）。
3. 本文（§1〜§17）は付録の解説である。本文に書かれていない数値・形状・処理順は付録に従う。**本文と付録が食い違う場合も付録を正とする。**
4. 本文にある「現行の挙動（仕様として維持）」は、不自然に見えても直さないこと（§15）。
5. 作成後、§16 の受け入れ確認をすること。
6. テクスチャ画像はテキストから作れない。§17 の素材を指定パスに置くこと。

テストコード(`tests/`)、README、他の資料はこの仕様書の対象外。

## 1. 全体構成

ブラウザだけで動く一人称視点の射撃ゲーム。ビルドなし・外部ライブラリなし・外部通信なし。`index.html` を開けば動く（`file://` 可）。「AIM練習モード」と「ゾンビモード」を持ち、射撃・視点・移動・描画の土台は共通。

| パス | 内容 | 依存 |
|---|---|---|
| `index.html` | 画面(DOM/CSS)、入力、射撃判定、HUD、設定、保存、AIM練習ロジック、ゾンビ接続 | 下の3つ |
| `renderer3d.js` | WebGL 1 の独自3D描画、3マップの生成、ゾンビのリグと描画。`window.Aim3D` を公開 | `#world3d` canvas |
| `zombieMode.js` | ゾンビのルール（DOM・描画に非依存）。`window.ZombieMode` を公開（Node では `module.exports`） | なし |
| `assets/tex/*` | 軽量テクスチャと data URI 版 `tex_data.js` | — |

スクリプト読込順は **`tex_data.js` → `renderer3d.js` → `zombieMode.js` → `index.html` 内のインラインスクリプト**。

### 1.1 座標系
- ワールド: x=右、y=上、視点の初期前方は **−z**。
- プレイヤーの目の位置 = `(player.x, player.height + jumpY, 7 + player.z)`。
- 陣地中心はワールド `(0, 7)`。
- 地面の高さ `groundY(x,z) = -0.12 + 0.1·sin(0.12x + 0.04z) + 0.05·cos(0.24x − 0.07z)`。
- ゾンビのローカル座標は足元が原点、+z が前。`heading = atan2(dx, dz)`。

## 2. 画面と操作の流れ

### 2.1 画面
`#menu`（開始）／`#settings`／`#howto`（操作方法2ページ）／`#pause`／`#zresult`（ゾンビ結果）／`#confirm`（記録削除）／`#graphicsError`（WebGL不可。2D代替なし、開始ボタンを無効化）。

### 2.2 開始まで
1. メニュー上部の「ゾンビモード」を選ぶ（初期は AIM練習）。
2. 条件を選び「ゾンビモード開始」。
3. 状態を初期化し、ポインターロックと全画面化を試みる。
4. カウントダウン3秒（「3」「2」「1」＋各回ビープ）→「開始」(0.7秒)＋開始音。
5. カウントダウン中は視点操作のみ可。移動・射撃・敵の出現はしない。

`G.phase` は `menu → countdown → running → gameOver`。一時停止は `G.paused`。

### 2.3 開始設定

| 項目 | ID | 値（表示名） | 既定 |
|---|---|---|---|
| 武器 | `zSelWeapon` | handgun（ハンドガン）/ smg（サブマシンガン）/ assault（アサルトライフル）/ shotgun（ショットガン）/ sniper（スナイパーライフル） | assault |
| 難易度 | `zSelDiff` | slow（入門）/ easy（初級）/ normal（標準）/ hard（上級）/ extreme（激ムズ）/ insane（地獄） | normal |
| マップ | `zSelMap` | forest（暗闇の森）/ burnt（焼野原）/ city（市街地） | forest |
| 最大ウェーブ | `zSelWave` | 3 / 5 / 7 / 0（エンドレス） | 5 |
| 同時出現数 | `zSelAlive` | 3 / 5 / 8 | 3 |

難易度と最大ウェーブには選択欄の下に説明文を表示する（文言は `DIFF_NOTE`・`ZWAVE_NOTE`）。AIM練習の設定とは保存先が別。

## 3. 操作

| 入力 | 動作 |
|---|---|
| マウス移動 | 視点。yaw/pitch の変化量(度) = 移動量px × 感度 × ADS係数 × 0.1。左右は無限回転、上下は ±89° |
| 左クリック | 射撃。AUTO の連射武器は押し続けで連射 |
| 右クリック押下中 | ADS（0.12秒で移行）。ADS係数は武器の adsFov<0.4 なら 0.38、それ以外 0.65 |
| W A S D | 移動 5.2/秒（斜めは正規化） |
| Shift | 低速移動 3.0/秒。休憩中は1秒長押しでスキップ |
| Ctrl / C | しゃがみ。速度×0.48、目の高さ 1.7→1.1（`min(1, dt×12)` で追従） |
| Space | ジャンプ。初速5.5、重力15 |
| R | リロード（設定で有効時） |
| V | AUTO/SEMI 切替（連射武器のみ） |
| T | 武器を眺める（1.4秒） |
| Esc | 一時停止／再開（停止直後400msは再開しない） |

- ポインターロック解除、タブ非表示でも一時停止する。ウィンドウがフォーカスを失うと入力状態を解除。
- ロック取得直後の2回の mousemove は捨てる。`unadjustedMovement: true` を試し、失敗したら通常のロック。
- **ゾンビモードの移動範囲**: 陣地半径4から0.9内側。`x, z(プレイヤー座標) ∈ [−3.1, 3.1]`。境界で停止（クランプ）。障害物に当たる場合は、移動量の大きい軸から順に片軸ずつ試して滑らせる。

## 4. ルール定数（`ZombieMode.CFG`）

| キー | 値 | 意味 |
|---|---|---|
| maxHp | 100 | プレイヤーHP |
| intrusionDamage | 20 | 通常ゾンビの1撃 |
| yardSide | 8 | 陣地の一辺 |
| reentryCooldown | 2.0 | 通常ゾンビの攻撃周期(秒) |
| damageInterval | 0.25 | 被ダメージの最小間隔(秒) |
| maxIntrusionsPerFrame | 2 | 1フレームの適用上限 |
| spawnRingMin / Max | 14 / 19 | 出現距離 |
| spawnSectors | 8 | 出現方角の分割数 |
| firstSpawnDelay | 1.5 | 各ウェーブの最初の出現まで(秒) |
| startMaxAlive / hardMaxAlive | 3 / 12 | 同時出現の開始値／絶対上限 |
| killsPerWave / waveGrowth | 6 / 2 | ウェーブnの敵数 = 6 + 2(n−1) |
| waveBreak | 10 | ウェーブ間休憩(秒) |
| bossEvery / bossHp / bossHpGrowth | 5 / 1200 / 0.6 | §8 |
| bossScale / bossRadius | 1.9 / 0.85 | ボスの体格・衝突半径 |
| fenceMargin | 0.15 | 柵の外で止まる余白 |
| zombieHp | 100 | 通常ゾンビHP |
| headShotsToKill / bodyShotsToKill | 1 / 2 | 頭100・胴50ダメージ |
| limbMultiplier | 0.6 | 四肢の倍率 |
| attackDuration | 0.7 | 攻撃動作(秒) |
| dyingDuration | 0.5 | 倒れ込み(秒) |
| staggerDuration | 0.18 | 怯み(秒) |
| zombieRadius / separationRadius | 0.35 / 0.8 | 衝突半径／個体間の分離距離 |
| maxSpeed | 5.2 | 個体速度の上限 |

難易度係数（速度倍率 / 出現間隔倍率）: slow 0.6/1.5、easy 0.85/1.25、normal 1/1、hard 1.2/0.8、extreme 1.5/0.65、insane 1.9/0.5。

## 5. ウェーブ

ウェーブ番号 w（1始まり）のパラメータ:

- 同時出現上限 = `min(設定値, 12, 3 + (w−1))`
- 出現間隔 = `max(0.9, (3.2 − 0.25(w−1)) × 間隔倍率)` 秒
- 速度倍率 = `min(2.6, (1 + 0.06(w−1)) × 速度倍率)`
- 敵数（ノルマ） = `6 + 2(w−1)` → 6, 8, 10, 12, 14, 16, 18…

**ボスウェーブ**: 固定ウェーブ制は最終ウェーブのみ。エンドレスは5の倍数。

### 5.1 進行
1. 通常ウェーブは撃破数がノルマに達した瞬間に `breakT=10`、**HPを全回復**、`clearedWave` を記録。
2. 休憩中は出現なし、生存時間は進まない。
3. 画面中央に「WAVE n CLEAR」「HP全回復 ／ 次のウェーブまで s 秒」「[Shift長押しでスキップ]」を表示。
4. Shift を押している間 `skipHold += dt`、離すと `dt×2` で減少。1に達すると休憩終了。表示は「スキップ p%」。
5. 休憩終了で w+1、撃破数・出現数・ボス状態をリセット、`spawnTimer=1.5`、「WAVE n」(ボスは「BOSS 出現！」併記)を2.5秒表示。

## 6. 出現

- `spawnTimer` が0以下で判定。出現不可のときの再判定: 休憩・クリア・ノルマ出現済み 0.2秒、上限到達 0.2秒、位置なし 0.25秒。
- 方角: 0〜7 を Fisher–Yates でシャッフルした袋から1つずつ取り出し、空になったら再生成（偏り防止）。
- 角度 = `(sector + rng()) × 2π/8`、距離 = `14 + rng()×5`、位置 = 陣地中心 + `(cos, sin)×距離`。
- 陣地内、または障害物（半径0.8）に重なる位置は不採用。最大8回。
- プレイヤーの向きには依存しない。

### 6.1 個体の生成（`makeZombie`、`rng` の呼び出し順が重要）
| 順 | 属性 | 式 |
|---|---|---|
| 1 | runner | `rng() < min(0.4, 0.15 + 0.03(w−1))` |
| 2 | speed | `walk = (0.9 + rng()×0.5)×速度倍率`、runner は×1.9、`[0.3, 5.2]` に丸める |
| 3 | turnRate | `2.4 + rng()×1.6` rad/s |
| 4 | attackLength | `0.7×(0.85 + rng()×0.3)` |
| 5 | idleT | `rng()×10` |
| 6 | walkPhase | `rng()×2π` |
| 7〜9 | variant | skin=`rng()`、cloth=`rng()`、build=`0.92 + rng()×0.16` |

登場演出は `a` が0から0.14秒で1（`st: 'in'→'on'`）。

## 7. ゾンビの行動（`stepZombies`）

状態: `approach`（接近）→ `attack`（攻撃）／`hop`・`stun`（ボスのみ）／`dying`（倒れ込み）。

- **接近**: 陣地中心へ向く。旋回は `turnRate×dt` が上限。移動量 = `speed×dt`（怯み中は×0.15）。
- **障害物回避**: 進行方向に対し 0, +0.6, −0.6, +1.2, −1.2 rad の順で通れる向きを採用。全部塞がれていればそのフレームは動かない。経路探索なし。
- **分離**: 0.8未満の個体から `1 − d/0.8` の重みで離れる。変位の上限は `max(step, speed×dt)×0.6`。
- **柵**: 陣地を `半径+0.15`（通常0.5、ボス1.0）広げた矩形には入れない。入り込んだら最も浅い辺の外へ押し戻す。
- **攻撃開始**: 上の矩形の縁＋0.1に外→内で到達し、前回の攻撃から2.0秒以上なら `attack`。
- **攻撃**: その場で停止しプレイヤーを向く。`attackLength` 経過で1回だけダメージ予約、`atkInterval`（通常は2.0秒）経過で次の動作へ。倒すまで繰り返す。前傾 `crouchBlend = 0.45·sin(π·stateT/attackLength)`。
- **ダメージ適用**: 予約を順に処理。1フレーム2件まで、前回適用から0.25秒未満なら次フレームへ持ち越し。HPは0未満にならない。被弾フラッシュ0.35秒。
- **歩行位相**: `実移動距離 / 1.25 × 2π` を加算（足滑り防止）。
- **撃破**: `dying` へ。0.5秒で `st='out'`、その後0.14秒で消滅。倒れ込み中は分離の対象外。
- **ゲームオーバー**: HP 0 で `phase='gameOver'`（1回だけ）。

## 8. ボス

出現: ボスウェーブの最初の出現枠に1体。

### 8.1 取り巻き
- ボス出現後も通常ゾンビ（`makeZombie`、難易度の速度倍率あり）が出続ける。ノルマはない。
- 同時数はボスを含めて3体まで（`bossMinionCap`。開始設定の同時出現数には依存しない）。上限中は0.2秒ごとに再判定。
- ボス出現の5秒後から。以後の出現間隔は `max(出現間隔, 5)` 秒。
- 固定ウェーブ制: ボス撃破後は出現せず、残った取り巻きの攻撃も無効のままクリアになる。
- エンドレス: ボス撃破の次の更新で残った取り巻きも倒れる（撃破数には数えない。血しぶきも出ない）。その後は通常の休憩。

### 8.2 ボス本体

| | 第1形態 ブルート | 第2形態 ミュータント | 第3形態 バーサーカー |
|---|---|---|---|
| 条件 | HP > 2/3 | HP ≤ 2/3 | HP ≤ 1/3 |
| 接近速度 | 0.6 | 0.95 | 1.4 |
| 攻撃周期(秒) | 2.4 | 2.0 | 1.5 |
| 1撃ダメージ | 25 | 30 | 35 |
| 横ジャンプ間隔(秒) | なし | 3.6 | 2.2 |
| 横ジャンプ距離 | — | 2.8 | 3.8 |

- HP = `round(1200×(1 + 0.6×それまでのボス出現数))` → 1200, 1920, 2640…
- 旋回1.3、攻撃動作0.9秒、走らない、体格1.9。難易度の速度倍率は**適用されない**。
- 怯まない。
- **形態移行**: `stun` 1.0秒。最初の0.45秒で3.2後方へ弧を描いて吹き飛ぶ（高さ `1.4×4u(1−u)`）。方向は陣地中心から離れる向きを15〜70°左右どちらかにずらす。停止後 `approach`。
- **横ジャンプ**: `approach` か `attack` 中に間隔が来たら左右ランダムに0.55秒で跳ぶ（高さ1.0）。第3形態は前方成分0.5を加える。着地後の次回間隔は `基本値×(0.8〜1.2)`。
- **撃破**: 固定ウェーブ制は1.6秒後に **GAME CLEAR**。エンドレスは休憩に入りHP全回復して続行。
- HUD下部に「BOSS ／ 名前」とHPバー（33.3%・66.6%に区切り線）。

## 9. 射撃と当たり判定

### 9.1 武器

| 武器 | 射撃間隔(秒) | 装弾 | リロード(秒) | 拡散σ(度) | 弾数/射 | ADS FOV倍率 | 反動 | 連射 | 四肢ダメージ |
|---|---|---|---|---|---|---|---|---|---|
| handgun | 0.28 | 12 | 1.25 | 0.42 | 1 | 0.68 | 0.72 | × | 24 |
| smg | 0.065 | 30 | 1.55 | 0.58 | 1 | 0.72 | 1.35 | ○ | 13.2 |
| assault | 0.105 | 30 | 1.8 | 0.30 | 1 | 0.62 | 1.0 | ○ | 18 |
| shotgun | 0.82 | 6 | 2.1 | 1.6 | 8 | 0.76 | 1.9 | × | 9.6 |
| sniper | 1.05 | 5 | 2.25 | 0.12 | 1 | 0.34 | 2.2 | × | 90 |

予備弾は無限。弾切れで撃つと自動でリロード開始。実効拡散 = `σ×(1 − ADS量×0.82)`、各弾は Box–Muller の正規乱数で画面上にずらす。

### 9.2 判定
1. 対象は `a ≥ 0.55` で生きている敵。
2. 部位は頭（球）・胴・腕2・脚2（楕円体）。`zombieRig()` が返す姿勢を使うので**見た目と一致**する。
3. 各弾は「画面投影した部位の楕円内」かつ「3Dレイが楕円体と交差（頭半径×0.965、他は x,z×0.94・y×0.97）」の最も手前の1部位に当たる。
4. 1射につき同じ敵へは**最も重い部位（頭 > 胴 > 四肢）で1回だけ**ダメージ（ショットガンも同じ）。
5. 頭=100、胴=50、四肢=上表。通常ゾンビは頭1発・胴2発。ボスにも同じ値（頭100）。
6. 柵・木・建物は**弾を遮らない**。

### 9.3 射撃の演出
反動、画面揺れ、マズルフラッシュ、射撃音、トレーサー(0.35秒、ショットガンは3本まで、最大30本)、命中爆発(0.9秒、最大8個)、命中メッセージ（ヘッドショット／胴体／四肢／ミス）。撃破時はビープと血しぶき(4.5秒)。

## 10. HUD と表示

| 要素 | 内容 |
|---|---|
| `#zHud`（上中央） | HP「現在 / 100」とバー（40%以下で数値を赤）、WAVE、撃破、残り（休憩中0、ボスウェーブは「BOSS」）、残存、生存秒 |
| `#ready`（右下） | AUTO/SEMI/射撃間隔/リロード残秒、残弾、対象までの距離、視点角度 |
| `#fpsMeter`（右下の上） | FPS、0.5秒更新。50以上緑・30以上黄・未満赤 |
| `#crosshair` | 十字／ドット／〇／□。ADS量>0.65 の sniper はスコープ表示 |
| `#zdmg` | 被弾時の画面端の赤。不透明度 `damageFlash/0.35` |
| `#zarrows` | 画面外の敵の方向矢印。最大20個、中心から `min(W,H)×0.36`（被弾は×1.12） |
| `#zwave` | ウェーブ開始／クリアの大見出し |
| `#zboss` | ボスHP |

矢印: 通常は橙 `#ff9a2e`、攻撃中 `#ff2a1a`、不透明度 `clamp(1.15 − 中心距離/25, 0.35, 1)`。被弾方向は大きい赤を1.3秒（不透明度 `life/0.6`）。**焼野原だけ**水色 `#33e6ff`／紫 `#e04dff`／桃 `#ff4df0`。

## 11. 結果と保存

結果画面: タイトル（GAME CLEAR 黄 / GAME OVER 赤）、設定、到達ウェーブ、撃破数、生存時間、被ダメージ回数と合計、射撃数、命中率、生存時間の自己ベスト比較。ボタンは「もう一度プレイ」「モード選択へ戻る」。

| localStorage キー | 内容 |
|---|---|
| `aimtrainer.zombie.config.v1` | `{weapon,difficulty,maxAlive,map,maxWave}`。不正値は既定値へ |
| `aimtrainer.zombie.history.v1` | `{ts,weapon,difficulty,survival,wave,kills,damageCount,damageTaken,shots,hits,acc}` の配列、最大200件 |
| `aimtrainer.settings.v1` | 共通設定（下表） |

共通設定の既定: 感度X/Y 1（0.2〜3）、FOV 90（60〜120）、反動 有・強さ1（0.2〜2）、画面揺れ・フラッシュ・リロード・命中爆発・撃破エフェクト 有、音量0.6、ミュート無、照準 十字・色`#e8f06a`・サイズ10（4〜24）・太さ2（1〜6）、品質 standard。

## 12. 音（WebAudio 合成、音声ファイルなし）

| 音 | 合成 |
|---|---|
| 射撃 | ノイズ0.16s(音量0.55, HPF250) + 矩形波90Hz 0.12s |
| 命中 / 外れ | 正弦1300Hz 0.07s / ノイズ0.05s(HPF1500) |
| 開始 / カウント・撃破 | 正弦880Hz 0.35s / 正弦520Hz 0.12s |
| 被ダメージ | ノイズ0.18s + 鋸波110Hz 0.22s |
| ゲームオーバー | 鋸波 300→200→120Hz |

## 13. 描画（`renderer3d.js`）

### 13.1 共通
- WebGL 1。頂点は `位置3+法線3+色3+材質2`（11 float）。静的な環境は起動時に1回生成し、動く物は毎フレーム作り直して同じバッファの後ろへ書く。
- PBR風シェーダが失敗したら簡易シェーダ、それも失敗なら「3D描画を利用できません」。
- 描画解像度の DPR 上限: low 1 / standard 1.5 / high 2。
- 描画順: 空 → (市街地の遠景) → マップ → 陣地の境界線 → 陣地の柵 → 月・星 → 陣地小物・ゾンビ → 炎(焼野原・市街地) → 爆発 → 血しぶき → トレーサー → 深度クリア → 武器。

### 13.2 夜間ライティング（ゾンビモードのみ）
方向光は月の向き `(−0.40, 0.30, −0.86)` を正規化。

| マップ | skyAmbient | groundAmbient | sunColor | fog | lightGain |
|---|---|---|---|---|---|
| forest | .17,.21,.34 | .075,.085,.12 | .42,.52,.78 | .06,.085,.15 | 0.30 |
| burnt | .36,.28,.30 | .22,.145,.11 | .66,.52,.62 | .17,.085,.055 | 0.52 |
| city | .50,.51,.64 | .32,.31,.35 | .58,.64,.88 | .14,.12,.15 | 0.85 |

空は画面全体の板に3色グラデーション＋雲テクスチャ（色は `SKY` 定数）。月はテクスチャの板＋光輪、星260個（固定シード）。

### 13.3 マップ
| | 内容 | 配置の乱数 | 衝突物 |
|---|---|---|---|
| 暗闇の森 | 草地と土の小道、山並み、針葉樹74・広葉樹30、岩76、草250株、小石160 | `Math.random`（読込ごとに変わる） | 樹木 |
| 焼野原 | 焦土、焼けた幹70、岩46、火線16本と燃え残り90か所、黒煙 | 固定シード 777 / 20261221 / 4242 | 幹の3本に1本 |
| 市街地 | 60m格子の道路、ビル、車、街灯、瓦礫、バリア、ドラム缶、遠景の円筒シルエット | 固定シード 31337 | 近距離の街灯・バリア |

市街地は60m角のチャンクに分け、視錐台外と125m超を描かない。

### 13.4 陣地まわり
- 境界線: 陣地の縁（±4）に沿う発光線。
- 陣地の柵: 同じ縁に各辺8分割の支柱と2段の横木。攻撃中のゾンビが区間中点の近く（距離²<2.6）にいると横木が垂れ下がる（見た目のみ）。
- 外周の柵: さらに0.6外側に1m間隔の柱と2段の横木。
- その外に墓石16基（市街地はコンクリートブロック）。

### 13.5 ゾンビ
- 関節リグ: 頭・胴・骨盤・首・腕(肩–肘–手)・脚(腰–膝–足首)。うめき揺れ、旋回時の傾き、歩行／走行の手足の振り、攻撃の前傾、怯み、仰向けの倒れ込み。
- 色: 肌4種・服6種・ズボン4種を `variant` で選ぶ。
- 22m超または品質 low では目・口・髪・顎・血痕を省く。
- ボスの装備: ①鉄の肩当て・胸当て・兜 ②紫の肌・骨棘・巨大な拳・瘤 ③黒焦げの肌・赤熱する亀裂と目・角。

### 13.6 一人称の武器
ワールドとは別の投影で画面右下に描く。ADSで中央へ寄り、`0.14×ADS`（sniper はさらに `0.55×ADS`）下がる。リロード中は沈み込む。5種それぞれの箱・円柱の組み合わせは付録Bの `render()` を参照。

## 14. 1フレームの処理順
`dt = min(0.05, 経過秒)`。`update(dt)` → `render()` → `updateHUD()`。

`update`: プレイヤー移動 → ADS → リロード → 反動・揺れ・フラッシュ・演出の減衰 → （カウントダウン）→ 射撃間隔と自動連射 → 出現/消滅アニメ → `updateZombieMode`（スキップ判定 → `updateSpawning` → `stepZombies` → 音・被弾方向 → 終了判定）。

## 15. 現行の挙動（仕様として維持し、直さない）
1. 形態移行後のボスが前回の攻撃から2.0秒以内に柵へ戻ると、`inside` だけが真になり、次に縁から離れるまで攻撃を始めない（コード上は起こり得るが、戻る時間が長いので起きにくい）。
2. ボス撃破後の1.6秒は敵の攻撃が無効。
3. 記録にマップ・最大ウェーブ・同時出現数は保存しない（結果画面は現在の設定を表示）。
4. 休憩スキップのキーは Shift（コード内コメントの「スペース長押し」は古い）。
5. `waveForKills()` は公開されているが進行には使わない。
6. コメントアウトされた旧コードや、実装と合わないコメントも付録のとおり残す。

## 16. 受け入れ確認
1. `index.html` を直接開くとメニューが出て、コンソールにエラーがない。
2. 3マップ・5武器で開始できる。
3. 通常ゾンビは頭1発・胴2発で倒れる。
4. ウェーブ1は6体。クリアでHP100、10秒の休憩。
5. 最大ウェーブ3でウェーブ3にブルートが出て、撃破で GAME CLEAR。
6. ゾンビは柵の外で止まり、約0.6〜0.8秒後に最初のダメージ、以後2秒ごと。
7. HP 0 で GAME OVER、記録が1件増える。
8. ボス戦中に取り巻きが出て、ボスを含め同時3体を超えない。

ローカルサーバーで開く場合:

```powershell
powershell -ExecutionPolicy Bypass -File tools/serve.ps1
```

（`http://localhost:8123/`）

## 17. バイナリ素材（このファイルに含まれない）

元リポジトリから次のパスへコピーする。

| パス | バイト数 | SHA-256 |
|---|---|---|
| `assets/tex/bark_diff.jpg` | 17827 | `9f402fe2d9eae0e06534609816340d8c3b5ff633d8c4f80e3273b02539c80e56` |
| `assets/tex/bark_nor.jpg` | 20075 | `54e525a11a0d1d11e777a657e53029d484f3215a0dfdd0a4262b6c832f085f86` |
| `assets/tex/cloud.jpg` | 7116 | `69bf2d5f2a183c6c15fd79765a1cff697f7112f58368e898acef462602e28ebe` |
| `assets/tex/detail.png` | 42813 | `5f8e9eb129bfae6b1e68f60a983bdf41a1aff6914e7463892a5cfd0786d40f45` |
| `assets/tex/facade.png` | 82023 | `265e2620c7a4adc000b63c79b4b08ff73522bca186e805a8fe2e67040d3d5beb` |
| `assets/tex/fx.png` | 20206 | `5934d41ae61d8b4d6360bf33df9557b838ef11c50d44034118e6519999e62e71` |
| `assets/tex/ground_diff.jpg` | 69000 | `bce2708468029a41029d0f90c94d717bddb0e9778c96ae874f390bd18f3d3423` |
| `assets/tex/ground_nor.jpg` | 16107 | `eff0fa35f052024098e20ea9151a24ac65edc924b537183528a701c42ce2c79b` |
| `assets/tex/ground_ra.png` | 40197 | `b328207c5214c7618e9c41e79b8901361c9dba1901382a1ec2f06f1d4136e5e5` |
| `assets/tex/sky.png` | 481377 | `80640938283cc3371c639605da68c6b5d85172ae2fb813cf01b6b0ecaf8c7992` |
| `assets/tex/tex_data.js` | 1062751 | `b58993a46bcea262dfa6c8ad1d96c0c4f441c4fcb92483579067226394b757db` |

- `tex_data.js` は上の画像を data URI にまとめたもので、`file://` で開くために必要。
- 作り直す場合は Poly Haven の CC0 素材（Forest Ground 01 / Bark Brown 02、1K）を `assets/polyhaven/` に置き、付録の `gen_textures.ps1` → `gen_sky.ps1` の順に実行する。ただし環境が違うとバイト一致は保証できない。
- 素材がなくても起動するが、テクスチャと空の雲・炎が表示されず、同じ見た目にならない。

## 18. 参考: 付録の SHA-256

付録をそのまま保存した場合の照合用（合格基準は §0 の挙動一致であり、一致は必須ではない）。

| 付録 | パス | 行数 | SHA-256 |
|---|---|---|---|
| A | `zombieMode.js` | 443 | `67f1aecd12fb3f224a7613b0ad34080a0723d20b13189ee6f824c9f2824d09e6` |
| B | `renderer3d.js` | 675 | `d430e914afcd2a7cc6e8b62df4a7a235340de907527c6a2c72977eef102daaf4` |
| C | `index.html` | 1506 | `192185be25e9f3fcbfbdd441027532a183f23a83adbfeaeb9773579f7ac330fe` |
| D | `tools/serve.ps1` | 8 | `c782210a712b882abc928653fdcd174a52dd84839e8fe3b210b4f73101b95e5b` |
| E | `tools/gen_textures.ps1` | 104 | `00241d399788c6baf3a334f08e6ba063996358a0924879c669ddb00c4cea985c` |
| F | `tools/gen_sky.ps1` | 34 | `9f5b93b661539afd5e30ab1a61ccd23666d364549c8fad3ba740aa31a38739fd` |
| G | `.claude/launch.json` | 1 | `ab1e14e1afefb1b37f2571c9cb7bcebaf97b4d06f1bf6a1c17024660b769a64d` |

乱数（森の配置、出現、拡散、空の天気など）があるため、同じソースでも実行ごとの展開は変わる。

---

## 付録A: `zombieMode.js`

~~~~javascript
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
~~~~

## 付録B: `renderer3d.js`

~~~~javascript
(() => {
'use strict';
const canvas=document.getElementById('world3d'); if(!canvas)return;
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,depth:true});
if(!gl){window.Aim3D={supported:false,render(){},info(){return{supported:false}}};return;}
const V="attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute vec2 material;uniform mat4 mvp;uniform vec3 cameraPos;varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;void main(){vec4 wp=vec4(p,1.0);gl_Position=mvp*wp;N=n;C=c;Material=material;W=p;F=material.x<0.0?0.0:clamp((length(p-cameraPos)-24.0)/160.0,0.0,.82);}";
const FP="#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";// 2026-12-21 頂点側(highp)とcameraPosの精度が食い違いリンク失敗→PBR無効になる環境があったため、フラグメントも可能ならhighpに統一
const F=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform float weaponPass;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform vec3 sunColor;uniform float lightGain;uniform sampler2D texGround;uniform sampler2D texGroundN;uniform sampler2D texRA;uniform sampler2D texBark;uniform sampler2D texBarkN;uniform sampler2D texDetail;uniform sampler2D texFacade;uniform float winGlow,facadeOn;float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),f.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),f.x),f.y);}vec3 triGround(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texGround,p.zy*s).rgb*w.x+texture2D(texGround,p.xz*s).rgb*w.y+texture2D(texGround,p.xy*s).rgb*w.z;}vec3 triDetail(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texDetail,p.zy*s).rgb*w.x+texture2D(texDetail,p.xz*s).rgb*w.y+texture2D(texDetail,p.xy*s).rgb*w.z;}vec3 triBark(vec3 p,vec3 n,float s){vec3 w=pow(abs(n),vec3(4.0));w/=max(w.x+w.y+w.z,.001);return texture2D(texBark,p.zy*s).rgb*w.x+texture2D(texBark,p.xz*s).rgb*w.y+texture2D(texBark,p.xy*s).rgb*w.z;}void main(){if(Material.y>2.5&&weaponPass<.5){vec3 ln=normalize(N);float lndl=max(dot(ln,normalize(sunDirection)),0.0);vec3 alb=C,lem=vec3(0.0),lgl=vec3(0.0);if(Material.y>8.0){vec3 lg=texture2D(texGround,W.xz*.46).rgb/vec3(.568,.529,.365);lg=mix(vec3(1.0),mix(vec3(dot(lg,vec3(.333333))),lg,.35),.85);alb=C*lg*.82;}else if(Material.y<6.5){float wm=facadeOn*step(abs(ln.y),.5);if(wm>.5){vec3 lf=texture2D(texFacade,(abs(ln.x)>abs(ln.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;alb=mix(C*(lf.r*2.0),vec3(.05,.065,.085)*(.6+lf.r*1.6),lf.g*.7);lgl=vec3(1.0,.72,.38)*lf.b*lf.g*winGlow*1.1;}}else{alb=C;lem=C*1.7;}vec3 lamb=mix(groundAmbient,skyAmbient,clamp(ln.y*.5+.5,0.0,1.0));vec3 lc=alb*(dot(lamb,vec3(.333333))+lndl*1.02*lightGain+sunColor.r*lndl*.10)+lem+lgl;vec3 lm=vec3(1.0)-exp(-lc*1.18);lm=pow(max(lm,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(lm,fog,F),1.0);return;}vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 viewDir=normalize(cameraPos-W);vec3 halfDir=normalize(light+viewDir);float ndl=max(dot(n,light),0.0);float ground=(1.0-smoothstep(.025,.48,W.y))*(1.0-weaponPass);float bark=smoothstep(.035,.13,C.r-C.g)*(1.0-ground);float foliage=smoothstep(.12,.32,C.g-C.r);float stone=smoothstep(.02,.10,C.r-C.b)*(1.0-ground-bark);float broad=noise(W.xz*.12),mid=noise(W.xz*.65),fine=noise(W.xz*3.7),grain=noise(W.xz*13.0);float earth=(broad-.5)*.32+(mid-.5)*.22+(fine-.5)*.12;vec3 groundAlbedo=triGround(W,n,.46);vec3 barkAlbedo=triBark(W,n,.34);vec3 groundN=texture2D(texGroundN,W.xz*.46).rgb*2.0-1.0;vec3 barkN=texture2D(texBarkN,W.xz*.34).rgb*2.0-1.0;vec3 detailN=normalize(mix(groundN,barkN,bark));n=normalize(n+detailN*.16*(ground+bark));ndl=max(dot(n,light),0.0);halfDir=normalize(light+viewDir);vec3 raG=texture2D(texRA,W.xz*.46).rgb;float roughG=raG.r;float roughB=texture2D(texRA,W.xz*.34).b;float ao=raG.g;vec3 dt=triDetail(W,n,1.6);vec3 proceduralGround=mix(vec3(.19,.23,.13),vec3(.35,.31,.22),broad);vec3 albedo=C*(.92+earth);vec3 gr=groundAlbedo/vec3(.568,.529,.365),br=barkAlbedo/vec3(.371,.336,.249);gr=mix(vec3(1.0),mix(vec3(dot(gr,vec3(.333333))),gr,.35),.85);br=mix(vec3(1.0),mix(vec3(dot(br,vec3(.333333))),br,.35),.85);albedo=mix(albedo,albedo*gr,ground*.96);albedo=mix(albedo,albedo*br,bark*.94);albedo=mix(albedo,albedo*vec3(.74,.79,.68),stone*.42);albedo*=1.0+(grain-.5)*.08*foliage;float burnt=(1.0-ground)*(1.0-bark)*(1.0-weaponPass)*(1.0-smoothstep(.075,.11,max(C.r,max(C.g,C.b))));albedo*=mix(1.0,dt.r*2.0,foliage*.85);albedo*=mix(1.0,dt.g*2.0,burnt*.9);albedo*=mix(1.0,dt.b*2.0,stone*.8);vec3 ft=vec3(0.0);if(facadeOn>.5&&Material.y>2.5&&Material.y<6.5)ft=texture2D(texFacade,(abs(N.x)>abs(N.z)?vec2(W.z,W.y):vec2(W.x,W.y))*vec2(.05,.0245)).rgb;vec3 glowAdd=vec3(0.0);float emF=step(6.5,Material.y)*(1.0-weaponPass),wallM=step(2.5,Material.y)*(1.0-step(6.5,Material.y))*(1.0-weaponPass)*facadeOn*step(abs(N.y),.5);albedo=mix(albedo,mix(C*(ft.r*2.0),vec3(.05,.065,.085)*(.6+ft.r*1.6),ft.g*.7),wallM);glowAdd+=vec3(1.0,.72,.38)*ft.b*ft.g*winGlow*1.1*wallM;albedo=mix(albedo,C,emF);glowAdd+=C*1.7*emF;albedo=mix(albedo,proceduralGround,ground*.06);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+ndl*1.02*lightGain;float metalness=mix(smoothstep(.36,.55,C.b)*(1.0-ground-bark)*.72,Material.y,weaponPass);float roughness=mix(mix(mix(.86,.28,metalness),mix(roughG,roughB,bark),max(ground,bark)),Material.x,weaponPass);float specPower=mix(7.0,76.0,1.0-roughness);float spec=pow(max(dot(n,halfDir),0.0),specPower)*mix(.018,.28,metalness)*ndl;float rim=pow(1.0-max(dot(n,viewDir),0.0),3.0)*.055*(1.0-ground);vec3 color=albedo*(diffuse+sunColor.r*ndl*.10)*mix(1.0,ao,ground*.48)+sunColor*(spec+rim)+emissive+glowAdd;vec3 mapped=vec3(1.0)-exp(-color*1.18);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
const F_LITE=FP+"varying vec3 N;varying vec3 C;varying vec2 Material;varying float F;varying vec3 W;uniform vec3 fog;uniform vec3 cameraPos;uniform vec3 emissive;uniform vec3 sunDirection;uniform vec3 skyAmbient;uniform vec3 groundAmbient;uniform float lightGain;uniform vec3 sunColor;void main(){vec3 n=normalize(N);vec3 light=normalize(sunDirection);vec3 ambientLight=mix(groundAmbient,skyAmbient,clamp(n.y*.5+.5,0.0,1.0));float diffuse=dot(ambientLight,vec3(.333333))+max(dot(n,light),0.0)*1.02*lightGain;vec3 color=C*diffuse+sunColor*max(dot(n,light),0.0)*.10+vec3((1.0-Material.x)*Material.y*.12)+emissive;vec3 mapped=vec3(1.0)-exp(-color*1.12);mapped=pow(max(mapped,vec3(0.0)),vec3(.94));gl_FragColor=vec4(mix(mapped,fog,F),1.0);} ";
function sh(t,s){let x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
function program(fragment){const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,V));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
let pr,textured=true;try{pr=program(F);}catch(error){console.warn("PBR shader unavailable; keeping 3D with the compatibility shader:",error);textured=false;try{pr=program(F_LITE);}catch(fallbackError){console.error("WebGL 3D shader initialization failed:",fallbackError);window.Aim3D={supported:false,render(){},info(){return{supported:false,error:String(fallbackError)}}};return;}}gl.useProgram(pr);
const L={p:gl.getAttribLocation(pr,'p'),n:gl.getAttribLocation(pr,'n'),c:gl.getAttribLocation(pr,'c'),material:gl.getAttribLocation(pr,'material'),m:gl.getUniformLocation(pr,'mvp'),fog:gl.getUniformLocation(pr,'fog'),cameraPos:gl.getUniformLocation(pr,'cameraPos'),weaponPass:gl.getUniformLocation(pr,'weaponPass'),emissive:gl.getUniformLocation(pr,'emissive'),sunDirection:gl.getUniformLocation(pr,'sunDirection'),skyAmbient:gl.getUniformLocation(pr,'skyAmbient'),groundAmbient:gl.getUniformLocation(pr,'groundAmbient'),sunColor:gl.getUniformLocation(pr,'sunColor'),lightGain:gl.getUniformLocation(pr,'lightGain'),winGlow:gl.getUniformLocation(pr,'winGlow'),facadeOn:gl.getUniformLocation(pr,'facadeOn')};
function texture(path,unit,o={}){const t=gl.createTexture(),wrap=o.clamp?gl.CLAMP_TO_EDGE:gl.REPEAT,ph=o.ph==null?128:o.ph;gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([ph,ph,ph,255]));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);const img=new Image();img.onload=()=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);if(o.done)o.done();};img.src=path;return t;}
// 2026-12-21 テクスチャは assets/tex の軽量版(合計約0.2MB、生成: tools/gen_textures.ps1)。旧polyhaven 1K 7枚(約5MB)は読み込まない。
// 旧: texPaths/barkPaths(diff/nor/rough/ao 計7枚)。現行: 地面diff・地面nor・RA(粗さ/AOを1枚に統合)・樹皮diff・樹皮nor・細部(葉/焼けた幹/岩)の6枚。
const TEXDIR='./assets/tex/',TEXV='?v=20261221b',TEXSRC=f=>(window.TEXDATA&&window.TEXDATA[f])||TEXDIR+f+TEXV;// file://で開くと画像がcross-origin扱いでWebGLに使えないため、tex_data.js(data URI)を優先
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
let a=[],blockers=[],activeMaterial=[.82,.04],weaponMotion=0,meta={trees:0,broadleaf:0,grass:0,rocks:0,rockFragments:0,foliageClusters:0,groundDetail:0,softShadowLayers:0,targetShadows:0,lightingModel:'hemisphere-plus-directional',clouds:0,mountains:0,weaponParts:0,materialAttributes:2,muzzleFlash:true,hitExplosionDraws:0,tracerBufferCapacity:30};
// 2026-12-16: 30本分の固定Float32Arrayを再利用し、トレーサー表示中の毎フレームTypedArray生成を避ける。
const tracerBuffer=new Float32Array(30*6*11);
let targetFrame=null;
const P=(x,y,z)=>{if(!targetFrame){if(weaponMotion>0){const angle=weaponMotion*.52,ca=Math.cos(angle),sa=Math.sin(angle),px=x-.72,pz=z+1.15;return[.72+px*ca+pz*sa+weaponMotion*.10,y+weaponMotion*.10,-1.15-px*sa+pz*ca+weaponMotion*.12];}return[x,y,z];}const dx=x-targetFrame.x,dz=z-targetFrame.z,c=Math.cos(targetFrame.yaw),s=Math.sin(targetFrame.yaw);return[targetFrame.x+dx*c+dz*s,y,targetFrame.z-dx*s+dz*c];}, sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)};
function tri(A,B,C,col){let N=norm(cross(sub(B,A),sub(C,A)));for(let q of [A,B,C])a.push(...q,...N,...col,...activeMaterial);}
function quad(A,B,C,D,col){tri(A,B,C,col);tri(A,C,D,col);}
function targetColorFromHex(hex){const match=/^#([0-9a-f]{6})$/i.exec(String(hex||''));const value=match?match[1]:'687568';return [0,2,4].map(i=>parseInt(value.slice(i,i+2),16)/255);}
// 2026-12-15: 旧平板標的の円盤・2D着弾マーク専用。旧標的描画ブロックも無効化済みで現行の人型3D標的では参照されないため未使用ロジックとして保留。
/* function discXY(x,y,z,r,col){for(let i=0;i<32;i++){let t=i*Math.PI/16,u=(i+1)*Math.PI/16;tri(P(x,y,z),P(x+Math.cos(t)*r,y+Math.sin(t)*r,z),P(x+Math.cos(u)*r,y+Math.sin(u)*r,z),col);}} */
function box(x,y,z,w,h,d,c){let x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-d/2,z1=z+d/2;quad(P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),c);quad(P(x1,y0,z0),P(x0,y0,z0),P(x0,y1,z0),P(x1,y1,z0),c);quad(P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),c);quad(P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),c);quad(P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),c);quad(P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),c);}
function withMaterial(roughness,metalness,draw){const previous=activeMaterial;activeMaterial=[roughness,metalness];try{draw();}finally{activeMaterial=previous;}}
function matBox(x,y,z,w,h,d,c,roughness,metalness){withMaterial(roughness,metalness,()=>box(x,y,z,w,h,d,c));}
function matCyl(x,y,z,r,h,c,segments,roughness,metalness){withMaterial(roughness,metalness,()=>cyl(x,y,z,r,h,c,segments));}
// 2026-12-22 09:58 JST: 2026-12-21の武器モデル刷新(グラフィック面の向上)で唯一の呼び出し元CZ()が未使用になったためコメントアウト（GitHub Actionsエラー修正対応）。
// function matCylZ(x,y,z,r,len,c,roughness,metalness){withMaterial(roughness,metalness,()=>cylZ(x,y,z,r,len,c));}

// 2026-12-14: HP用の黒背景・水平ワールドバーは、背景なしのプレイヤー向きゲージに置換。
// function hpBar(x,y,z,r,hp,hpMax,scale=1,lift=1.55){const ratio=Math.max(0,Math.min(1,hp/hpMax));box(x,y+r*lift*scale,z,r*2.5*scale,r*.16*scale,r*.08*scale,[.055,.065,.055]);box(x,y,z,r*2.5*ratio*scale,r*.1*scale,r*.1*scale,[.1,.9,.1]);}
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
 seg.c0=a.length/11;// 2026-12-21 雲は空シェーダ(assets/tex/cloud.jpg)へ移行。旧: 球4個×13群の立体雲(約3.9万頂点)は廃止し、描画負荷と頂点数を削減。
 // 旧: for(let i=0;i<13;i++){let x=(Math.random()-.5)*130,y=18+Math.random()*13,z=-55-Math.random()*100;for(let j=0;j<4;j++)ball(x+(j-1.5)*2.4,y,z,2.6,[.80,.86,.9],9,14);meta.clouds++;}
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
function drawSky(o,b,tanY,asp){if(!sky)return;const k=SKY[o.night?(o.map==='burnt'?'burnt':o.map==='city'?'city':'night'):'day'];
 gl.useProgram(sky);gl.bindBuffer(gl.ARRAY_BUFFER,skyBuf);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
 gl.uniform3fv(SU.camF,b.forward);gl.uniform3fv(SU.camR,b.right);gl.uniform3fv(SU.camU,b.up);gl.uniform3fv(SU.s0,k.s[0]);gl.uniform3fv(SU.s1,k.s[1]);gl.uniform3fv(SU.s2,k.s[2]);gl.uniform3fv(SU.cloudCol,k.cloud);gl.uniform4fv(SU.cloudP,k.p);gl.uniform2f(SU.tanXY,tanY*asp,tanY);gl.uniform1f(SU.mid,k.mid);gl.uniform3fv(SU.eye,b.eye);gl.uniform3fv(SU.wx,o.night?[.2,.4,.4]:SKY_WX);gl.uniform1f(SU.time,performance.now()/1000);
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
 // 旧処理（ADS時の武器モデル下降なし）は上記理由で未使用化。照準・射線・命中判定は変更しない。
 // const x=1.02*(1-ads),y=-.78*(1-ads)-sightHeight*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads;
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
function drawMoon(mc,hc,right,up){if(!fx||!fxReady||!lastMVP)return;const v=[],q=(c,r,uv,col)=>fxQuad(v,c.map((x,j)=>x-(right[j]+up[j])*r+0),c.map((x,j)=>x+(right[j]-up[j])*r),c.map((x,j)=>x+(right[j]+up[j])*r),c.map((x,j)=>x-(right[j]-up[j])*r),uv,col);
 q(hc,44,GLOW_UV,[.20,.26,.42,.85]);q(mc,14,MOON_UV,[1.0,1.0,.92,1]);
 gl.useProgram(fx);gl.bindBuffer(gl.ARRAY_BUFFER,fxBuf);gl.bufferSubData(gl.ARRAY_BUFFER,0,new Float32Array(v));
 for(const[loc,n,off]of[[0,3,0],[1,2,12],[2,4,20]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,36,off);}
 gl.uniformMatrix4fv(FU.mvp,false,lastMVP);gl.uniform1f(FU.time,0);gl.enable(gl.BLEND);gl.depthMask(false);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.uniform1f(FU.mode,1);gl.drawArrays(gl.TRIANGLES,0,6);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniform1f(FU.mode,3);gl.drawArrays(gl.TRIANGLES,6,6);
 gl.depthMask(true);gl.disable(gl.BLEND);useMain();}
function drawNightSky(eye){if(!starVerts)starVerts=buildStars();
 const mc=MOON_DIR.map((x,j)=>eye[j]+x*298),hc=MOON_DIR.map((x,j)=>eye[j]+x*306),{right,up}=skyBasis(MOON_DIR);// ハローは月より奥(306)に置き、同一平面のZファイティングを避ける
 const stars=Float32Array.from(starVerts);for(let i=0;i<stars.length;i+=11){stars[i]+=eye[0];stars[i+1]+=eye[1];stars[i+2]+=eye[2];}
 const halo=[],moon=[];// 2026-12-21 月と光輪はテクスチャ付きの一枚絵(drawMoon)へ。旧: skyDisc 40角形の単色円盤。
 gl.enable(gl.DEPTH_TEST);let at=envData.byteLength;
 // 2026-12-22 09:58 JST: 2026-12-21の月・光輪のテクスチャ化(drawMoon)で通常配列を渡す呼び出しが無くなり、Float32Array変換は到達不能になったためコメントアウト（GitHub Actionsエラー修正対応）。
 // const f=arr instanceof Float32Array?arr:new Float32Array(arr);
 const draw=(f,em)=>{gl.bufferSubData(gl.ARRAY_BUFFER,at,f);gl.uniform3f(L.emissive,em[0],em[1],em[2]);gl.drawArrays(gl.TRIANGLES,at/stride,f.length/11);at+=f.byteLength;};
 gl.uniform1f(L.lightGain,0);// 空オブジェクトは月光の陰影を受けず、発光のみで描く
 draw(stars,[.55,.58,.72]);
 gl.uniform3f(L.emissive,0,0,0);gl.uniform1f(L.lightGain,nightGain);drawMoon(mc,hc,right,up);meta.moon=true;meta.nightSky=true;}
// 2026-12-21 ゾンビの関節リグ。描画(drawZombie)と当たり判定(index.htmlのhumanRegions)が同じ姿勢計算を共有する。
// 座標は足元を原点とするローカル座標（+zが前方、+yが上）。yaw回転とワールド位置は呼び出し側で適用する。
function zombieRig(t){const z=t.zombie,v=z.variant,fade=Math.max(.015,Math.min(1,t.alpha)),s=v.build*fade,ph=z.walkPhase,run=z.runner?1:0,state=z.state;
 const fall=state==='dying'?Math.min(1,z.dyingT/z.dyingDuration):0,stag=state==='stun'?.9:z.stagger>0?Math.min(1,z.stagger/.18):0,att=state==='attack'?Math.sin(Math.PI*Math.min(1,z.stateT/z.attackLength)):0;
 const turn=Math.max(-1,Math.min(1,z.turnVel/3)),idle=(1-fall)*(1-Math.min(1,Math.abs(turn)*2)),sw=Math.sin(z.idleT*1.6),lean=.14+.16*run+.30*att-.30*stag+.035*sw*idle,amp=(.5+.3*run)*(1-fall),hipY=.95,cl=Math.cos(lean),sl=Math.sin(lean),th=-fall*Math.PI/2*.98,cf=Math.cos(th),sf=Math.sin(th);
 const fl=q=>[q[0],q[1]*cf-q[2]*sf+.13*fall,q[1]*sf+q[2]*cf],lt=(x,y,zz)=>{const dy=y-hipY;return[x+turn*.12*dy+.03*Math.sin(z.idleT*1.1)*idle*dy,hipY+dy*cl-zz*sl,dy*sl+zz*cl];};
 const U=(x,y,zz)=>fl(lt(x,y,zz)).map(c=>c*s),Lw=(x,y,zz)=>fl([x,y,zz]).map(c=>c*s);
 const dir=(a)=>[0,-Math.cos(a),Math.sin(a)],add=(A,B,k)=>[A[0]+B[0]*k,A[1]+B[1]*k,A[2]+B[2]*k];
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
   for(const sd of [-1,1]){zSeg([H[0]+sd*hr*.5,H[1]+hr*.7,H[2]],[H[0]+sd*hr*1.5,H[1]+hr*1.5,H[2]-hr*.1],.05*s,.02*s,bone);zSeg([H[0]+sd*hr*1.5,H[1]+hr*1.5,H[2]-hr*.1],[H[0]+sd*hr*1.3,H[1]+hr*2.5,H[2]+hr*.3],.02*s,.004*s,bone);ball(H[0]+sd*.05*s,H[1]+.02*s,H[2]+hr*.88,.032*s,[1,.7,.15],4,6);}
   for(const a of rig.arms){const q=at(a.sh);sp([q[0]+a.side*.06*s,q[1]+.03*s,q[2]],[q[0]+a.side*.18*s,q[1]+.3*s,q[2]-.06*s],.04);}
   for(let i=0;i<3;i++)sp([T[0],T[1]+.18*s-i*.12*s,T[2]-.1*s],[T[0],T[1]+.3*s-i*.12*s,T[2]-.3*s],.035);
   for(const [dx,dy,rx,ry] of [[0,.1,.015,.2],[-.1,0,.012,.14],[.1,-.05,.012,.16],[0,-.15,.02,.1]])ellipsoid(T[0]+dx*s,T[1]+dy*s,T[2]+.125*s,rx*s,ry*s,.01*s,glow,3,6);
   ellipsoid(H[0],H[1]-.05*s,H[2]+.1*s,.05*s,.012*s,.012*s,glow,3,6);}}
 targetFrame=null;}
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
 const hit=(x,z)=>{for(const p of brk){const dx=p[0]-x,dz=p[1]-z;if(dx*dx+dz*dz<2.6)return true;}return false;},gy=(x,z)=>-.12+.1*Math.sin(x*.12+z*.04)+.05*Math.cos(x*.24-z*.07);
 for(const [ax,az,bx,bz] of [[x0,z0,x1,z0],[x1,z0,x1,z1],[x1,z1,x0,z1],[x0,z1,x0,z0]])for(let i=0;i<N;i++)segs.push([ax+(bx-ax)*i/N,az+(bz-az)*i/N,ax+(bx-ax)*(i+1)/N,az+(bz-az)*(i+1)/N]);
 for(const [px,pz,nx,nz] of segs){const g=gy(px,pz),g2=gy(nx,nz),mx=(px+nx)/2,mz=(pz+nz)/2;
  cyl(px,g+.55,pz,.07,1.1,col);
  if(hit(mx,mz)){branch(px,g+.95,pz,nx,g2+.22,nz,.045,dark);branch(px,g+.55,pz,mx,g+.08,mz,.045,dark);}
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
 let b=basis(o),eye=b.eye,center=eye.map((v,i)=>v+b.forward[i]*20),fov=2*Math.atan(Math.tan((o.fov||68)*Math.PI/360)/(w/h)),m=mult(persp(fov,w/h,.1,420),view(eye,center,b.right));gl.uniformMatrix4fv(L.m,false,m);gl.uniform3f(L.cameraPos,eye[0],eye[1],eye[2]);meta.nightSky=!!o.night;const map=o.map==='burnt'?'burnt':o.map==='city'?'city':'forest';meta.map=map;if(map!==curMap){blockers.length=0;blockers.push(...(map==='burnt'?burntBlockers:map==='city'?cityBlockers:forestBlockers));curMap=map;}gl.uniform1f(L.winGlow,map==="city"&&o.night?1:0);if(facadeOK)gl.uniform1f(L.facadeOn,1);if(o.night){// 2026-12-21 ゾンビモード専用の夜間ライティング。月明かりは弱い方向光、環境光は青暗く、フォグは暗い夜色。
 gl.uniform3f(L.sunDirection,...MOON_DIR);gl.uniform3f(L.skyAmbient,.17,.21,.34);gl.uniform3f(L.groundAmbient,.075,.085,.12);gl.uniform3f(L.sunColor,.42,.52,.78);gl.uniform3f(L.fog,.06,.085,.15);nightGain=.30;
  if(map==='burnt'){gl.uniform3f(L.skyAmbient,.36,.28,.30);gl.uniform3f(L.groundAmbient,.22,.145,.11);gl.uniform3f(L.sunColor,.66,.52,.62);gl.uniform3f(L.fog,.17,.085,.055);nightGain=.52;}if(map==='city'){gl.uniform3f(L.skyAmbient,.50,.51,.64);gl.uniform3f(L.groundAmbient,.32,.31,.35);gl.uniform3f(L.sunColor,.58,.64,.88);gl.uniform3f(L.fog,.14,.12,.15);nightGain=.85;}// 焼野原: 炎の照り返しで明るく暖色
  gl.uniform1f(L.lightGain,nightGain);}
 else{gl.uniform3f(L.sunDirection,-.42,.88,.24);gl.uniform3f(L.skyAmbient,.48,.58,.72);gl.uniform3f(L.groundAmbient,.22,.20,.15);gl.uniform3f(L.sunColor,1.0,.91,.76);gl.uniform3f(L.fog,.62,.72,.78);gl.uniform1f(L.lightGain,1.0);}
 gl.uniform1f(L.weaponPass,0);gl.uniform3f(L.emissive,0,0,0);
 lastMVP=m;drawSky(o,b,Math.tan(fov/2),w/h);if(map==="city")drawSkyline(m,eye);gl.bindBuffer(gl.ARRAY_BUFFER,buf);if(map==='burnt'){for(const[s,e]of[[seg.g1,seg.g2],[seg.c0,seg.c1],[seg.b0,seg.y0]])gl.drawArrays(gl.TRIANGLES,s,e-s);}else if(map==="city")drawCityChunks(m,eye);else gl.drawArrays(gl.TRIANGLES,0,seg.b0);drawBoundary(o);if(o.fence)drawFence(o);if(o.night)drawNightSky(eye);
 // 2026-12-15: 旧的平板標的・支柱・同心円描画は、人型3D標的への置換で不要。
 /*
 a.length=0;for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,k=projectPoint(p,o);if(!k.visible)continue;targetFrame={x:p[0],y:p[1],z:p[2],yaw:Math.atan2(basis(o).eye[0]-p[0],basis(o).eye[2]-p[2])};const ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),fade=Math.max(.015,Math.min(1,t.alpha??1)),hh=r*2.5*fade,ww=r*2.65*fade,by=p[1]-hh/2,shade=[.12,.13,.11],board=t.kind==='steel'?[.43,.46,.48]:[.48,.47,.39];quad(P(p[0]-r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]-r*.62*fade),P(p[0]+r*1.3*fade,ground+.018,p[2]),P(p[0],ground+.02,p[2]+r*.62*fade),shade);box(p[0],ground+(by-ground)/2,p[2],.075*fade,Math.max(.01,by-ground),.075*fade,[.24,.25,.23]);box(p[0],by+hh/2,p[2],ww,hh,.10*fade,board);box(p[0],ground+.09*fade,p[2],r*1.5*fade,.16*fade,r*.75*fade,[.27,.28,.25]);box(p[0]-ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);box(p[0]+ww*.38,by+hh*.52,p[2],.045*fade,hh*1.04,.07*fade,[.30,.31,.29]);
   for(const side of [-1,1]){let zz=p[2]+side*.056*fade;discXY(p[0],p[1],zz,r*.98*fade,[.18,.19,.17]);discXY(p[0],p[1],zz+side*.001*fade,r*.66*fade,[.69,.68,.59]);discXY(p[0],p[1],zz+side*.002*fade,r*.33*fade,[.16,.17,.15]);for(const hit of t.marks||[])discXY(p[0]+hit.dx*r*fade,p[1]+hit.dy*r*fade,zz+side*.004*fade,r*.055*fade,[.055,.06,.055]);}
   billboardHpBar(p[0],p[1]+r*1.55*fade,p[2],r,t.trackHp,t.trackHpMax,fade,b);
 targetFrame=null;}
 */
 // Heads and torsos are separate world-space meshes; local vertical dimensions are shared with humanRegions().
 meta.targetShadows=0;meta.yardProps=0;meta.zombieLod=0;
 a.length=0;if(o.night&&o.boundary)yardProps(o);for(const t of o.targets||[]){if(t.targetType==='drone')continue;const p=t.position,r=t.radius,projection=projectPoint(p,o);if(!projection.visible)continue;if(t.targetType==='zombie'){drawZombie(t,p,projection.depth>ZLOD_DIST||o.quality==='low');meta.zombieLod+=projection.depth>ZLOD_DIST||o.quality==='low'?1:0;continue;}const targetGround=groundY(p[0],p[2]);ellipsoid(p[0],targetGround+.024,p[2],r*.62,.012,r*.25,[.105,.12,.095],2,12);meta.targetShadows++;
   const shape=t.humanShape||{height:1.7,headCenter:.90,bodyCenter:.38,headRadius:.10,torsoWidth:.32,torsoHeight:.78,torsoDepth:.18,crouchHeadDrop:.22,crouchBodyDrop:.08,crouchTorsoShorten:.34},fade=Math.max(.015,Math.min(1,t.alpha??1)),motion=t.humanMotion||{},crouch=Math.max(0,Math.min(1,motion.crouchBlend||0)),offset=motion.offset||0,size=shape.height*fade,ground=-.12+.1*Math.sin(p[0]*.12+p[2]*.04)+.05*Math.cos(p[0]*.24-p[2]*.07),headR=shape.headRadius*size,torsoW=shape.torsoWidth*size,torsoH=shape.torsoHeight*size*(1-shape.crouchTorsoShorten*crouch),torsoD=shape.torsoDepth*size,bodyY=p[1]+offset+size*(shape.bodyCenter-shape.crouchBodyDrop*crouch),headY=p[1]+offset+size*(shape.headCenter-shape.crouchHeadDrop*crouch);
    const selectedColor=targetColorFromHex(o.targetColor),bodyColor=selectedColor.map(v=>Math.min(1,v*.82)),headColor=selectedColor.map(v=>Math.min(1,v*1.45));
   targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // 2026-12-15: 地面型標的の固定グレー/緑色をユーザー選択色へ置換。旧固定色は body [0.34,0.38,0.35] / head [0.66,0.68,0.62]。
   ellipsoid(p[0],bodyY,p[2],torsoW*.5,torsoH*.5,torsoD*.5,bodyColor,7,10);
   ball(p[0],headY,p[2],headR,headColor,8,12);
   const shadowR=.42*r*fade;quad(P(p[0]-shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]-shadowR*.6),P(p[0]+shadowR,ground+.025,p[2]),P(p[0],ground+.026,p[2]+shadowR*.6),[.12,.14,.11]);
   // 2026-12-15: 旧2D標的相対マーク描画はワールド座標の人型着弾へ置換。
   /* for(const hit of t.marks||[])discXY(p[0]+hit.dx*r*fade,p[1]+hit.dy*r*fade,p[2]+.03*r*fade,r*.045*fade,[.055,.06,.055]); */
   targetFrame=null;for(const hit of t.marks||[])if(hit.position)ball(hit.position[0],hit.position[1],hit.position[2],r*.045*fade,[.055,.06,.055],4,6);
   billboardHpBar(p[0],headY+headR*1.8,p[2],r,t.trackHp,t.trackHpMax,fade,b);targetFrame=null;}
 for(const t of o.targets||[]){if(t.targetType!=='drone')continue;const p=t.position,k=projectPoint(p,o);if(!k.visible)continue;const droneGround=groundY(p[0],p[2]);ellipsoid(p[0],droneGround+.024,p[2],(t.radius||.43)*.78,.012,(t.radius||.43)*.32,[.105,.12,.095],2,12);meta.targetShadows++;const fade=Math.max(.05,Math.min(1,t.alpha??1)),s=fade*(t.radius||.43)/.43;targetFrame={x:p[0],y:p[1],z:p[2],yaw:t.yaw||0};
   // A compact quadcopter body, four arms and raised rotor pods are ordinary world-space meshes.
   box(p[0],p[1],p[2],.48*s,.18*s,.34*s,[.19,.23,.24]);
   box(p[0],p[1]+.11*s,p[2],.22*s,.10*s,.24*s,[.36,.40,.39]);
   for(const side of [-1,1])for(const fore of [-1,1]){const x=p[0]+side*.29*s,z=p[2]+fore*.22*s;box((p[0]+x)/2,p[1]-.015*s,(p[2]+z)/2,.42*s,.055*s,.055*s,[.28,.32,.32]);cyl(x,p[1]+.085*s,z,.125*s,.05*s,[.15,.18,.18]);ellipsoid(x,p[1]+.15*s,z,.13*s,.014*s,.03*s,[.48,.54,.51],3,8);ball(x,p[1]-.02*s,z,.045*s,side===fore?[.94,.36,.12]:[.12,.72,.88],5,8);}
   box(p[0],p[1]-.16*s,p[2],.22*s,.045*s,.16*s,[.12,.15,.16]);billboardHpBar(p[0],p[1]+(t.radius||.43)*1.35*s,p[2],t.radius||.43,t.trackHp,t.trackHpMax,s,b);targetFrame=null;}
 if(a.length){const td=new Float32Array(a);gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,td);gl.drawArrays(gl.TRIANGLES,env,td.length/11);a.length=0;}if(map==="burnt"||map==="city")drawFires(o);drawHitExplosions(o);drawDeathFx(o);drawTracers(o,b);gl.clear(gl.DEPTH_BUFFER_BIT);
 // FPSのビューモデルはワールドカメラと分離し、旋回・上下視点移動でも画面右下に固定する
 const vmFov=2*Math.atan(Math.tan((o.baseFov||90)*Math.PI/360)/(w/h)),vm=mult(persp(vmFov,w/h,.1,420),view([0,0,0],[0,0,-1]));gl.uniformMatrix4fv(L.m,false,vm);gl.uniform3f(L.cameraPos,0,0,0);gl.uniform1f(L.weaponPass,1);
 weaponMotion=Math.max(0,Math.min(1,o.inspect||0));
 // 2026-12-16 13:52 JST: 旧siteX/siteY固定補正は照準器中心と不一致になり、ADS時に武器ごとの左右・上下ずれを発生させたため無効化。
 // 代替処理: weaponViewmodelPose()が各武器の実際のサイト中心からADS位置を算出する。
 /*
 let start=a.length,ads=o.ads||0,reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32,type=o.weapon||'assault',siteX={handgun:-.12,shotgun:0,sniper:0,assault:.18,smg:.19}[type]||0,siteY={handgun:.15,shotgun:.16,sniper:.24,assault:.23,smg:.19}[type]||.2;let x=1.02*(1-ads)-siteX*ads,y=-.78*(1-ads)-siteY*ads-.42*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads;
 */
 const pose=weaponViewmodelPose(o);let start=a.length,ads=pose.ads,type=pose.type,x=pose.x,y=pose.y,z=pose.z;
 const mat={rubber:{c:[.035,.045,.052],r:.92,m:.01},polymer:{c:[.12,.15,.17],r:.76,m:.03},coated:{c:[.19,.22,.25],r:.48,m:.38},steel:{c:[.48,.53,.58],r:.24,m:.92},wood:{c:[.25,.19,.12],r:.82,m:.02},glass:{c:[.10,.22,.29],r:.16,m:.04},brass:{c:[.56,.34,.13],r:.28,m:.78}};
 const B=(px,py,pz,w,h,d,k)=>matBox(px,py,pz,w,h,d,mat[k].c,mat[k].r,mat[k].m);
 // 2026-12-22 09:58 JST: 2026-12-21の武器モデル刷新で旧武器形状がコメントアウトされ、CZ()の呼び出しが無くなったためコメントアウト（GitHub Actionsエラー修正対応）。
 // const CZ=(px,py,pz,r,len,k)=>matCylZ(px,py,pz,r,len,mat[k].c,mat[k].r,mat[k].m);
 const CY=(px,py,pz,r,h,k)=>matCyl(px,py,pz,r,h,mat[k].c,12,mat[k].r,mat[k].m);
 const TB=(px,py,pz,w,h,d,k,tilt)=>{const c=Math.cos(tilt),s=Math.sin(tilt),pt=[];for(const sx of[-1,1])for(const sy of[-1,1])for(const sz of[-1,1]){const yy=sy*h/2,zz=sz*d/2;pt.push(P(px+sx*w/2,py+yy*c-zz*s,pz+yy*s+zz*c));}
  withMaterial(mat[k].r,mat[k].m,()=>{for(const f of[[1,5,7,3],[4,0,2,6],[0,1,3,2],[5,4,6,7],[3,7,6,2],[0,4,5,1]])quad(pt[f[0]],pt[f[1]],pt[f[2]],pt[f[3]],mat[k].c);});};// 傾き付き箱(X軸まわり)
 const CT=(px,py,pz,r0,r1,len,k,sg=12)=>withMaterial(mat[k].r,mat[k].m,()=>{for(let i=0;i<sg;i++){const t=i*Math.PI*2/sg,u=(i+1)*Math.PI*2/sg;quad(P(px+Math.cos(t)*r0,py+Math.sin(t)*r0,pz),P(px+Math.cos(u)*r0,py+Math.sin(u)*r0,pz),P(px+Math.cos(u)*r1,py+Math.sin(u)*r1,pz-len),P(px+Math.cos(t)*r1,py+Math.sin(t)*r1,pz-len),mat[k].c);}});// 先細り円柱(+Zから-Zへ)
 // 2026-12-16 13:10 JST: 旧簡易武器モデル群は、部位別roughness/metalness属性と武器固有ディテールを追加する対応で実行対象外。
 // 代替処理: 下記のmatBox/CZ/CYと武器カテゴリ別モデル定義。旧描画を復元する場合は新材質属性と頂点stride=11を維持すること。
 /*
 // 旧実装（コメントアウト保存）
 let start=a.length,ads=o.ads||0,reloadDip=Math.sin(Math.PI*Math.max(0,Math.min(1,o.reload||0)))*.32,type=o.weapon||'assault',siteX={handgun:-.12,shotgun:0,sniper:0,assault:.18,smg:.19}[type]||0,siteY={handgun:.15,shotgun:.16,sniper:.24,assault:.23,smg:.19}[type]||.2;let x=1.02*(1-ads)-siteX*ads,y=-.78*(1-ads)-siteY*ads-.42*ads-reloadDip,z=-2.1-(o.kick||0)*.08+.48*ads,metal=[.18,.21,.22],dark=[.06,.075,.08],steel=[.42,.46,.47],wood=[.25,.19,.12];
 // Five viewmodels use distinct receiver, barrel, stock, magazine and sight silhouettes.
 if(type==='handgun'){box(x,y,z-.18,.34,.18,.48,metal);box(x,y+.11,z-.2,.3,.045,.42,steel);box(x,y+.015,z-.55,.095,.09,.34,dark);box(x,y-.20,z+.02,.19,.32,.20,dark);box(x,y-.30,z+.03,.17,.07,.14,wood);box(x+.19,y-.08,z-.29,.045,.035,.15,dark);box(x-.12,y+.15,z-.12,.035,.04,.08,steel);box(x+.12,y+.16,z-.08,.045,.045,.16,steel);}
 else if(type==='shotgun'){box(x,y,z+.03,.38,.23,.55,wood);box(x,y+.02,z-.43,.31,.18,.35,metal);box(x,y+.04,z-.95,.18,.15,.78,steel);cylZ(x-.065,y+.015,z-.88,.052,.92,dark);cylZ(x+.065,y+.015,z-.88,.052,.92,dark);box(x,y-.12,z-.44,.30,.13,.35,wood);box(x,y-.22,z+.20,.22,.28,.22,dark);box(x,y+.16,z-.20,.055,.045,.18,steel);}
 else if(type==='sniper'){box(x,y,z+.20,.36,.22,.78,wood);box(x,y+.02,z-.38,.28,.17,.50,metal);cylZ(x,y+.025,z-1.15,.052,1.38,steel);box(x,y+.23,z-.46,.09,.12,.55,dark);cyl(x,y+.24,z-.38,.125,.32,dark,12);cyl(x,y+.24,z-.70,.105,.12,steel,12);box(x,y-.26,z-.55,.045,.32,.06,steel);box(x+.14,y-.26,z-.55,.045,.32,.06,steel);box(x,y-.12,z-.24,.17,.28,.16,dark);}
 else if(type==='smg'){box(x,y,z-.08,.34,.19,.42,metal);box(x,y+.10,z-.11,.29,.045,.34,steel);box(x,y+.015,z-.53,.105,.10,.34,dark);box(x,y-.20,z+.12,.20,.34,.18,dark);box(x,y-.24,z-.38,.15,.34,.15,dark);box(x,y+.19,z-.08,.13,.075,.17,dark);box(x,y-.10,z-.27,.19,.12,.21,steel);box(x-.19,y,z-.12,.045,.09,.30,steel);box(x+.19,y,z-.12,.045,.09,.30,steel);}
 else {box(x,y,z+.18,.36,.20,.68,wood);box(x,y,z-.25,.34,.20,.45,metal);box(x,y+.02,z-.68,.22,.15,.48,steel);cylZ(x,y+.02,z-1.02,.052,.76,dark);box(x,y-.28,z-.11,.19,.38,.19,dark);box(x,y+.18,z-.27,.18,.09,.23,dark);box(x,y+.23,z-.29,.11,.06,.19,steel);box(x,y-.13,z-.48,.18,.25,.13,dark);box(x,y-.02,z-.68,.30,.12,.22,wood);box(x-.19,y+.10,z-.24,.045,.07,.38,steel);box(x+.19,y+.10,z-.24,.045,.07,.38,steel);box(x,y+.24,z-.25,.08,.08,.34,dark);box(x,y+.29,z-.25,.045,.045,.26,steel);}
 meta.weaponParts=(a.length-start)/9;const gunData=new Float32Array(a.slice(start));gl.bufferSubData(gl.ARRAY_BUFFER,envData.byteLength,gunData);gl.drawArrays(gl.TRIANGLES,env,gunData.length/9);a.length=start;
 */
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
// if(type==='handgun'){
//   B(x,y,z-.18,.34,.18,.48,'coated');B(x,y+.11,z-.2,.30,.045,.42,'steel');B(x,y+.015,z-.55,.095,.09,.34,'steel');
//   B(x,y-.20,z+.02,.19,.32,.20,'polymer');B(x,y-.30,z+.03,.17,.07,.14,'rubber');
//   B(x+.19,y-.08,z-.29,.045,.035,.15,'rubber');B(x-.12,y+.15,z-.12,.035,.04,.08,'steel');B(x+.12,y+.16,z-.08,.045,.045,.16,'steel');
//   for(let i=0;i<5;i++)B(x-.105+i*.052,y+.135,z-.30,.012,.012,.11,'rubber');
//   B(x+.035,y+.142,z-.30,.075,.018,.11,'rubber');B(x,y-.105,z-.27,.12,.018,.16,'steel');
//   B(x-.085,y+.19,z-.10,.045,.055,.035,'coated');B(x+.085,y+.19,z-.10,.045,.055,.035,'coated');
// }else if(type==='shotgun'){
//   B(x,y,z+.03,.38,.23,.55,'wood');B(x,y+.02,z-.43,.31,.18,.35,'coated');B(x,y+.04,z-.95,.18,.15,.78,'steel');
//   CZ(x-.065,y+.015,z-.88,.052,.92,'steel');CZ(x+.065,y+.015,z-.88,.052,.92,'coated');
//   B(x,y-.12,z-.44,.30,.13,.35,'wood');B(x,y-.22,z+.20,.22,.28,.22,'rubber');B(x,y+.16,z-.20,.055,.045,.18,'steel');
//   for(let i=0;i<6;i++)B(x-.13+i*.052,y-.045,z-.48,.014,.105,.25,'rubber');
//   B(x,y+.04,z-.80,.22,.035,.07,'coated');CY(x,y+.135,z-1.30,.025,.055,'brass');
//   B(x,y+.18,z-.35,.11,.035,.10,'coated');
// }else if(type==='sniper'){
//   B(x,y,z+.20,.36,.22,.78,'wood');B(x,y+.02,z-.38,.28,.17,.50,'coated');CZ(x,y+.025,z-1.15,.052,1.38,'steel');
//   B(x,y+.23,z-.46,.09,.12,.55,'rubber');CY(x,y+.24,z-.38,.125,.32,'rubber');CY(x,y+.24,z-.70,.105,.12,'steel');
//   B(x,y-.26,z-.55,.045,.32,.06,'steel');B(x+.14,y-.26,z-.55,.045,.32,.06,'steel');B(x,y-.12,z-.24,.17,.28,.16,'polymer');
//   CY(x,y+.24,z-.52,.115,.38,'coated');CY(x,y+.24,z-.86,.10,.055,'steel');CY(x,y+.24,z-.19,.11,.055,'steel');
//   CY(x,y+.39,z-.55,.052,.12,'coated');CY(x,y+.24,z-.55,.074,.018,'glass');
//   B(x,y+.12,z-.55,.24,.045,.36,'coated');B(x+.20,y+.02,z-.31,.06,.06,.15,'steel');
//   B(x+.12,y-.10,z-.45,.045,.05,.16,'steel');
// }else if(type==='smg'){
//   B(x,y,z-.08,.34,.19,.42,'coated');B(x,y+.10,z-.11,.29,.045,.34,'steel');B(x,y+.015,z-.53,.105,.10,.34,'steel');
//   B(x,y-.20,z+.12,.20,.34,.18,'polymer');B(x,y-.24,z-.38,.15,.34,.15,'rubber');B(x,y+.19,z-.08,.13,.075,.17,'rubber');
//   B(x,y-.10,z-.27,.19,.12,.21,'coated');B(x-.19,y,z-.12,.045,.09,.30,'steel');B(x+.19,y,z-.12,.045,.09,.30,'steel');
//   for(let i=0;i<4;i++)B(x-.105+i*.07,y+.12,z-.16,.025,.018,.16,'rubber');
//   B(x,y-.31,z-.30,.10,.13,.10,'polymer');B(x,y+.22,z-.12,.14,.035,.24,'coated');
//   B(x,y+.30,z-.18,.18,.10,.16,'rubber');B(x,y+.30,z-.18,.12,.055,.12,'glass');
//   B(x+.18,y+.015,z-.05,.035,.05,.10,'brass'); // 独立セレクター部品
// }else{
//   B(x,y,z+.18,.36,.20,.68,'wood');B(x,y,z-.25,.34,.20,.45,'coated');B(x,y+.02,z-.68,.22,.15,.48,'steel');
//   CZ(x,y+.02,z-1.02,.052,.76,'steel');B(x,y-.28,z-.11,.19,.38,.19,'polymer');
//   B(x,y+.18,z-.27,.18,.09,.23,'rubber');B(x,y+.23,z-.29,.11,.06,.19,'steel');
//   B(x,y-.13,z-.48,.18,.25,.13,'rubber');B(x,y-.02,z-.68,.30,.12,.22,'wood');
//   B(x-.19,y+.10,z-.24,.045,.07,.38,'steel');B(x+.19,y+.10,z-.24,.045,.07,.38,'steel');
//   B(x,y+.24,z-.25,.08,.08,.34,'rubber');B(x,y+.29,z-.25,.045,.045,.26,'steel');
//   for(let i=0;i<7;i++)B(x-.15+i*.05,y+.18,z-.34,.018,.025,.16,'rubber');
//   B(x+.20,y+.01,z-.22,.035,.05,.12,'brass');B(x-.19,y+.04,z-.36,.045,.07,.12,'coated');
//   B(x,y+.34,z-.30,.22,.12,.20,'coated');B(x,y+.35,z-.30,.15,.075,.12,'glass');
//   B(x,y+.25,z-.30,.30,.035,.20,'rubber');
// }
 // 2026-12-16 13:52 JST: 旧固定銃口Zは実際の銃身終端と一致せず、武器ごとにトレーサー始点が浮いて見えたため無効化。
 // 代替処理: weaponViewmodelPose()の武器別銃身終端オフセットを使用。
 /* const muzzleZ=({handgun:z-.76,shotgun:z-1.83,sniper:z-2.53,smg:z-.90,assault:z-1.78})[type]??(z-1.78); */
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

## 付録C: `index.html`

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
/* 2026-12-14: 上部HUDの追従HP表示は不要との要望で無効化。HPバーは各標的の真上に表示する。 */
/* .trackStatus{display:none;align-items:center;gap:5px;color:#e8ecd0}.trackStatus.active{display:flex}.trackBar{display:inline-block;width:76px;height:7px;background:#34372c;border:1px solid #7c8068;border-radius:5px;overflow:hidden}.trackBar i{display:block;width:100%;height:100%;background:#91cf66;transition:width .08s linear} */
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
#zarrows.b i{background:#33e6ff}
#zarrows.b i.atk{background:#e04dff}
#zarrows.b i.dmg{background:#ff4df0}
#zdmg{position:fixed;inset:0;pointer-events:none;z-index:9;opacity:0;background:radial-gradient(circle at center,transparent 55%,rgba(200,20,10,.65) 100%)}
#hud.zm #hL,#hud.zm #hR,#hud.zm #hB{display:none}
#hud:not(.zm) #zHud{display:none}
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
  <div id="zHud" class="box"><div>HP <span id="zHpNum">100 / 100</span></div><div id="zHpBar"><div id="zHpFill"></div></div>
   <div class="zrow"><span>WAVE <b id="zWave">1</b></span><span>撃破 <b id="zKills">0</b></span><span>残り <b id="zRemain">0</b>体</span><span>残存 <b id="zAlive">0</b></span><span>生存 <b id="zTime">0.0</b>秒</span></div></div>
</div>
<div id="zdmg" aria-hidden="true"></div>
<div id="zarrows" aria-hidden="true"></div>
<div id="zboss" aria-hidden="true"><div class="zbN"></div><div class="zbBar"><i></i><b style="left:33.3%"></b><b style="left:66.6%"></b></div></div>
<div id="zwave" aria-live="polite"><div class="zwT">WAVE CLEAR</div><div class="zwS"></div></div>
<div id="cue" class="hidden"></div><div id="graphicsError" class="screen hidden" style="z-index:50"><div class="card" style="max-width:520px"><h1>3D描画を利用できません</h1><p class="note">この環境ではWebGL 3D描画を初期化できません。2D描画への切り替えは行わず、WebGL対応ブラウザ・GPU設定で再読み込みしてください。</p><div class="row"><button class="primary" onclick="location.reload()">再読み込み</button></div></div></div>

<div id="menu" class="screen">
 <div class="card">
  <h1>現代戦 AIMトレーナー</h1>
  <div class="sub">射撃訓練場でエイムを鍛える練習ツール ／ 記録はこのブラウザ内にのみ保存されます</div>
  <h2>ゲームモード</h2>
  <div class="gmodes" id="gameModes"><button data-gamemode="aim" class="sel">AIM練習モード</button><button data-gamemode="zombie">ゾンビモード</button></div>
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
   <label class="f">武器<select id="selWeapon"><!-- 2026-12-15: 武器選択を指定順に統一。武器ID・性能定義は変更しない。旧表示順は順序変更のため無効化。 --><option value="handgun">ハンドガン</option><option value="smg">サブマシンガン</option><option value="assault">アサルトライフル</option><option value="shotgun">ショットガン</option><option value="sniper">スナイパーライフル</option></select></label>
   <!-- 移動範囲は標準固定のため設定欄を削除 -->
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
    <label class="f">使用武器<select id="zSelWeapon"><option value="handgun">ハンドガン</option><option value="smg">サブマシンガン</option><option value="assault">アサルトライフル</option><option value="shotgun">ショットガン</option><option value="sniper">スナイパーライフル</option></select></label>
    <label class="f">難易度<select id="zSelDiff"><option value="slow">入門</option><option value="easy">初級</option><option value="normal">標準</option><option value="hard">上級</option><option value="extreme">激ムズ</option><option value="insane">地獄</option></select><span class="selnote" id="zDiffNote"></span></label>
    <label class="f">マップ<select id="zSelMap"><option value="forest">暗闇の森</option><option value="burnt">焼野原</option><option value="city">市街地</option></select></label>
    <label class="f">最大ウェーブ<select id="zSelWave"><option value="3">3</option><option value="5">5</option><option value="7">7</option><option value="0">エンドレス</option></select><span class="selnote" id="zWaveNote"></span></label>
    <label class="f">ゾンビ同時出現数<select id="zSelAlive"><option value="3">3体</option><option value="5">5体</option><option value="8">8体</option></select></label>
   </div>
   <div class="note">操作: マウスで360度視点、WASDで陣地内を移動、左クリック射撃、右クリックADS、Rリロード、Escで一時停止。</div>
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

<div id="settings" class="screen hidden">
 <div class="card">
  <h1>設定</h1>
  <div class="row" style="margin-top:6px"><button id="btnHowTo">📖 操作方法</button></div>
  <!-- 2026-12-14: ドローン設定はメインメニューへ移動。旧設定位置のUIは操作対象から外した理由を記録して保持。 -->
  <!--
  <h2>ドローン型標的（旧配置）</h2>
  <div class="chk"><input type="checkbox" id="sDroneEnabledLegacy"><label for="sDroneEnabledLegacy">ドローン標的を有効にする</label></div>
  <label>ドローン数<select><option>1体</option><option>2体</option><option>3体</option></select></label>
  <label>ドローン移動<select><option>自由形</option><option>一定移動型</option></select></label>
  -->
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
    <div class="ki"><span class="kb">Shift</span><p>低速移動（ゾンビモードの待機中は長押しでウェーブをスキップ）</p></div>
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
   <div class="note">夜の野外で中央の陣地を守る防衛サバイバルです。360度の外周からゾンビが迫り、陣地に入られるとHPが減ります。ウェーブをクリアするとHPが全回復し、ボスが登場するウェーブもあります。画面端の矢印で敵と被弾の方向を確認できます。HPが0でゲームオーバーです。</div>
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
function activeWeaponId(){ return G.gameMode==='zombie' ? ZC.weapon : (C.weapon||'assault'); }
function weaponInfo(){ return WEAPONS[activeWeaponId()] || WEAPONS.assault; }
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
  easy: { speed: 0.12, interval: 1.0, max: 2 },
  normal: { speed: 0.20, interval: 0.7, max: 3 },
  hard: { speed: 0.32, interval: 0.45, max: 4 }
};
// 地面型の移動標的は全モードで同じ速度帯を使用。ドローン(最低2.1)とは速度差を維持。
const GROUND_TARGET_SPEEDS = Object.freeze([1.4, 1.6, 1.8]);
// 2026-12-15: 旧サイズ選択のフィールド比は、プレイヤー相当の固定人型寸法へ置換。
/* const SIZER = { L: 0.075, M: 0.055, S: 0.038 }; */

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
  over() { tone(300, 0.35, 'sawtooth', 0.3); tone(200, 0.45, 'sawtooth', 0.3, 0.3); tone(120, 0.7, 'sawtooth', 0.3, 0.7); }
};

/* ============ 3D viewport and camera ============ */
const cv = $('cv');
let W=800,H=600;
function field(){return{x0:W*.08,x1:W*.92,y0:H*.19,y1:H*.58};}
function unitR(){return H*.62*Math.pow(90/clamp(S.fov,60,120),.9);}
const LOOK={yaw:180,up:89/55,down:89/55,soft:.2,targetYaw:45};
function pixelsPerDegree(){return W/clamp(S.fov,60,120);}
function viewYawDegrees(){return G.view.x/pixelsPerDegree();}
function lookLimits(){return{x:pixelsPerDegree()*LOOK.yaw,up:H*LOOK.up,down:H*LOOK.down};}

const G = { phase:'menu',gameMode:'aim',Z:null,deathFx:[],paused:false,aim:{x:400,y:300},view:{x:0,y:0},player:{x:0,z:0,height:1.7,jumpY:0,vy:0,grounded:true,originX:0,originZ:0},keys:Object.create(null),targets:[],tracers:[],explosions:[],inspectT:0,triggerHeld:false,fireMode:'auto',ads:0,ammo:30,reloadT:0 };
function resize(){
  const ow=W,oh=H;W=Math.max(320,window.innerWidth);H=Math.max(240,window.innerHeight);
  if(G.aim&&ow&&oh){G.aim.x=W/2;G.aim.y=H/2;G.view.x=(G.view.x||0)/ow*W;G.view.y=(G.view.y||0)/oh*H;}
  clampView();
  const world=$('world3d'),d=Math.min(window.devicePixelRatio||1,S.quality==='high'?2:1.5);
  world.width=Math.floor(W*d);world.height=Math.floor(H*d);
  if(typeof render==='function'&&G.phase!=='running'&&G.phase!=='countdown')render();
}

/* ============ ゲームロジック（描画と分離。dt基準で更新） ============ */
let TID = 0, raf = 0, lastTs = 0;
const ANIM = 0.14;           // 標的の出現・退場アニメーション秒
const TRACKING_HP = 100, TRACKING_DAMAGE_PER_SEC = 100, TRACKING_SCORE_PER_SEC = 50, TRACKING_RESPAWN_SEC = .35;
// 2026-12-15: 人型地面標的の寸法・得点・固有動作を一元管理する。
const HUMAN_TARGET = Object.freeze({height:1.7,headCenter:.90,bodyCenter:.38,headRadius:.10,torsoWidth:.32,torsoHeight:.78,torsoDepth:.18,crouchHeadDrop:.22,crouchBodyDrop:.08,crouchTorsoShorten:.34,headScore:200,bodyScore:100,jumpHeight:.85,jumpDuration:.9,crouchDuration:1.15,actionTransitionMin:.2,actionTransitionMax:.45,/* 2026-12-15: 従来の低確率抽選と長い棒立ち待機を廃止。jumpChance:.12,crouchChance:.12,actionIntervalMin:2.4,actionIntervalMax:4.2 */});
// 射撃間隔は選択中の武器ごとに変化する
function newStats() { return { shots: 0, hits: 0, headshots:0, bodyHits:0, misses: 0, score: 0, fouls: 0, expired: 0, rts: [], errPct: [], errPx: [], impacts: [], trackT: 0, trackTotal: 0, trackingKills: 0 }; }
Object.assign(G, { stats: newStats(), t: 0, cd: 3, cool: 0, rec: 0, recT: 0, shake: 0, flash: 0, spawnT: 0, trackSpawnT: 0, droneSpawnT: 0, rs: 'wait', rWait: 0, cueT: 0, rFirst: false, limit: 60, cueTimer: 0, lastSpawn: null });

function normalizedFreq(value, fallback) {
  const aliases = { low: '1', mid: '2', high: '3' };
  const n = Number(aliases[String(value)] || value);
  return Number.isInteger(n) && n >= 1 && n <= 5 ? String(n) : String(fallback);
}
function params() {
  const d = DIFFP[C.diff] || DIFFP.normal;
  // 2026-12-15: 旧モード別サイズ係数を廃止し、全モードで固定人型寸法を使う。
  /* let rn = (SIZER[C.size] || SIZER.M); if (C.mode === 'precision') rn *= 0.62; */
  const rn = .075;
  const limit = Number(normalizedFreq(C.freq, d.max));
  // 2026-12-14: 精密射撃は1標的ずつ完了する設計へ変更。旧 max:limit は複数標的を同時に出し、精度測定を混在させていた。
  return { speed: d.speed, interval: d.interval, max: C.mode === 'precision' ? 1 : limit, rn };
}
function rpx(t) { return t.rn * unitR() * 1.0; }                  // 標的の基準半径(px)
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
function zombiePayload(t){return t.targetType==='zombie'?{state:t.state,stateT:t.stateT,attackLength:t.attackLength,dyingT:t.dyingT,dyingDuration:ZombieMode.CFG.dyingDuration,stagger:t.stagger,turnVel:t.turnVel,idleT:t.idleT,runner:t.runner,walkPhase:t.walkPhase,variant:t.variant,boss:t.boss?t.bossPhase:0}:undefined;}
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
  // 2026-12-15: 旧fixture向けの中心円判定は、描画中の人型3D形状より広く命中するため廃止。
  // 旧判定（world3d.radiusを画面投影した円）は、humanMotion未設定時に見た目の胴体幅を超えていた。
  /*
  if(!t.humanMotion){const r=t.world3d.radius*Math.max(.015,Math.min(1,t.a??1)),projection=Aim3D.projectPoint(p,camera);if(!projection?.visible||projection.depth<=.05)return [];const radius=r*W/(2*Math.tan(camera.fov*Math.PI/360)*projection.depth);return [{part:'body',position:p,x:projection.x,y:projection.y,depth:projection.depth,sx:radius,sy:radius,radius,score:HUMAN_TARGET.bodyScore}];}
  */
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
// 2026-12-15: fullRは旧2D配置pickPos()のテスト用依存として残存。pickPos()を無効化する場合は、同関数とそのテストを同時に除去すること。
// 2026-12-15: 旧2D配置 pickPos() 専用の画面半径補正。旧配置処理と同時にコメントアウト。
/* function fullR(t) { return curR(t) / (t.targetType==='drone' ? (0.35 + 0.65 * tScale(t)) : Math.max(.015,tScale(t))); } */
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
// 可動範囲の端に近づくほど移動量を減らし（最小20%）、急に止まる印象を避ける。範囲の外へは出ない
function softStep(v, d, lo, hi) {
  const zone = (hi - lo) * LOOK.soft; let k = 1;
  if (d > 0 && v > hi - zone) k = clamp((hi - v) / zone, 0.2, 1); else if (d < 0 && v < lo + zone) k = clamp((v - lo) / zone, 0.2, 1);
  return clamp(v + d * k, lo, hi);
}
function lookBy(dx, dy, hard) {
  if (!isFinite(dx)) dx = 0; if (!isFinite(dy)) dy = 0;
  // Horizontal yaw is cyclic: crossing either rear-facing boundary continues
  // the turn instead of hitting an artificial stop at +/-180 degrees.
  G.view.x = wrapYawPan(G.view.x + dx);
  if (hard) G.view.y += dy; else G.view.y = softStep(G.view.y, dy, -lookLimits().up, lookLimits().down);
  clampView(); G.aim.x = W / 2; G.aim.y = H / 2;
}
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
// 標的の中心を照準（画面中央）に合わせられる画面座標の範囲。視点の可動範囲の外にある位置へは標的を出さない
function reachBox(m) {
  const f = field(), L = lookLimits(), vx = G.view.x, vy = G.view.y;
  const laneHalfPx = pixelsPerDegree() * LOOK.targetYaw;
  const laneX0 = W / 2 - laneHalfPx - vx, laneX1 = W / 2 + laneHalfPx - vx;
  const x0 = Math.max(f.x0 + m, W / 2 - vx - L.x, laneX0), x1 = Math.min(f.x1 - m, W / 2 - vx + L.x, laneX1);
  const y0 = Math.max(f.y0 + m, H / 2 - vy - L.up), y1 = Math.min(f.y1 - m, H / 2 - vy + L.down);
  return { x0, x1, y0, y1 };
}
function activeTargets() { return G.targets.filter(t => t.st !== 'out'); }
function activeGroundTargets() { return activeTargets().filter(t=>t.targetType!=='drone'); }
function activeDroneTargets() { return activeTargets().filter(t=>t.targetType==='drone'); }

// 2026-12-15: 旧2D画面座標ベースの標的配置。現行の spawnTarget() は pickWorldSpawn() で3Dワールド座標を生成するため、この旧処理をコメントアウト。
/*
function pickPos(rn) {
  const r = rn * unitR(), m = r * 1.25, f = reachBox(m);
  if (f.x1 < f.x0 || f.y1 < f.y0) return null;
  const act = activeTargets(), w = weaponInfo(), cam = cameraOpts();
  const focal = W / (2 * Math.tan(cam.fov * Math.PI / 360));
  // 2026-12-14 09:00 JST: 旧ロジックは移動標的の全移動範囲を予約し、新規標的の配置可能域を過度に狭めて上限数まで生成できないため廃止。
  // 旧 moveAxis/newHalfSpan と worldMove端点の全域予約は、現在位置だけでなく将来の軌道全体を占有扱いにしていた。
  const newRadius=HUMAN_TARGET.height*.5*focal/Math.max(.5,w.range[0]);
  const heightJitter=focal*.12/Math.max(.5,w.range[0]);
  const targetBounds = t => {
    const x = tx(t), y = ty(t), radius = fullR(t);
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(radius)) return null;
    return {x0:x-radius,x1:x+radius,y0:y-radius,y1:y+radius};
  };
  for (let i = 0; i < 80; i++) {
    const x = rand(f.x0, f.x1), y = rand(f.y0, f.y1), cx = x, cy = H * .52;
    const candidate = {
      // 2026-12-14 09:00 JST: 既存標的の現在位置とだけ比較する。移動軌道はワールド衝突判定で安全に折り返す。
      x0:cx-newRadius,
      x1:cx+newRadius,
      y0:cy-newRadius-heightJitter,
      y1:cy+newRadius+heightJitter
    };
    let ok = true;
    for (const t of act) {
      const bounds = targetBounds(t);
      if (!bounds) continue;
      if (candidate.x0 < bounds.x1 + 3 && candidate.x1 > bounds.x0 - 3 &&
          candidate.y0 < bounds.y1 + 3 && candidate.y1 > bounds.y0 - 3) { ok = false; break; }
    }
    if (ok && G.lastSpawn && Math.hypot(G.lastSpawn.x-x,G.lastSpawn.y-y)<r*3) ok=false;
    if (ok) { G.lastSpawn={x,y}; return {x,y}; }
  }
  if (act.length) return null;
  const x=rand(f.x0,f.x1), y=rand(f.y0,f.y1); G.lastSpawn={x,y}; return {x,y};
}
*/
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
// 2026-12-15: 縦方向の基準座標移動は、標的自身のジャンプ／しゃがみへ置換。
/* function verticalTargetBounds() { return {min:0,max:1.5}; }
function verticalTargetMove(point,direction,speed,extra={}) {
  const bounds=verticalTargetBounds(),origin=point.slice(),center=(bounds.min+bounds.max)/2;
  origin[1]=center;return {origin,axis:[0,1,0],offset:point[1]-center,direction,range:bounds.max-bounds.min,speed,...extra};
} */
function spawnTarget(opts) {
  const p = params();
  if(!Aim3D?.supported)return null;
  const isDrone=opts?.targetType==='drone';
  const selectedMove=!isDrone?C.move:'none';
  const droneSpeed=Math.max(2.1,p.speed*4);
  const t={id:++TID,targetType:isDrone?'drone':'ground',moveType:isDrone?null:selectedMove,trackHp:C.mode==='tracking'?TRACKING_HP:null,trackHpMax:C.mode==='tracking'?TRACKING_HP:null,rn:p.rn,kind:isDrone?'drone':(opts&&opts.kind)||({reaction:'steel',precision:'prec'}[C.mode]||'sil'),st:'in',a:0,born:G.t,life:Infinity,marks:[],ang:rand(0,Math.PI*2),phase:rand(0,6),spd:isDrone?droneSpeed:p.speed};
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
    // 2026-12-15: 旧縦移動は基準Yを上下させて浮遊していたため無効化。
    /* if(selectedMove==='v'||selectedMove==='hv')point[1]+=rand(verticalTargetBounds().min,verticalTargetBounds().max); */
      t.world3d={position:point,distance,radius:.35};
    if(C.mode==='tracking'){
      // 旧仕様: 視点yawに追従して移動軸を回転させていた。
      // const a=cam.yaw*Math.PI/180,ca=Math.cos(t.ang),sa=Math.sin(t.ang);
      // const axis=C.move==='h'?[Math.cos(a),0,Math.sin(a)]:C.move==='v'?[0,1,0]:[Math.cos(a)*ca,sa,Math.sin(a)*ca];
      // 2026-12-15: トラッキングの速度を通常の地面移動標的と共通化。ドローン最低速度(2.1)より低い速度帯を使用。
      // 旧トラッキング専用低速式は、他モードより遅くなる原因のため無効化。
      /* const trackingSpeed=Math.max(.25,p.speed*1.75); */
      const speedTier=Math.floor(Math.random()*GROUND_TARGET_SPEEDS.length);
      const trackingSpeed=GROUND_TARGET_SPEEDS[speedTier],axis=[1,0,0];
      const trackingRange=selectedMove==='none'?Math.min(8,distance*.3):targetMoveRange(point,selectedMove);
      t.worldMove={origin:point.slice(),axis,offset:0,direction:1,range:trackingRange,speed:trackingSpeed};
    } else if(selectedMove==='h'||selectedMove==='hv'){
      const speedTier=Math.floor(Math.random()*3),widthTier=Math.floor(Math.random()*3);
      // 旧仕様: 横移動をカメラyawに結び付け、射程距離から幅を決めていた。
      // const a=cam.yaw*Math.PI/180;
      // const oldAxis=C.move==='h'?[Math.cos(a),0,Math.sin(a)]:[0,1,0];
      // const oldRange=distance*.1*[4,5,6][widthTier];
      const direction=Math.random()<.5?-1:1,speed=GROUND_TARGET_SPEEDS[speedTier];
      t.worldMove={origin:point.slice(),axis:[1,0,0],offset:0,direction,range:targetMoveRange(point,selectedMove),widthTier,speed,speedTier};
    }
    }
  }
  // 2026-12-16: 全ての成功分岐で world3d を設定し、point 不成立は上段で return 済み。到達不能な防御分岐のため記録のみ残す。
  /* if(!t.world3d)return null; */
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
      // 2026-12-15: 旧共通easing値はジャンプ軌道としゃがみ補間を分けたため不要。
      /* const ease=q*q*(3-2*q); */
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
      /*
      let collision=false;
      for(const other of activeTargets()){
        if(other===t||other.st==='out'||!other.world3d)continue;
        const op=other.world3d.position,delta=Math.hypot(op[0]-t.world3d.position[0],op[1]-t.world3d.position[1],op[2]-t.world3d.position[2]);
        if(delta<(t.world3d.radius||.35)+(other.world3d.radius||.35)+.15){collision=true;break;}
      }
      if(collision){
        m.offset=oldOffset;m.direction=-oldDirection;
        for(let i=0;i<3;i++)t.world3d.position[i]=m.origin[i]+m.axis[i]*m.offset;
        t.world3d.distance=Math.hypot(t.world3d.position[0]-cam.player.x,t.world3d.position[2]-(7+cam.player.z));
        projected=Aim3D.projectPoint(t.world3d.position,cam);
      }
      */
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
  G.stats = newStats(); G.targets = []; G.tracers=[]; G.explosions=[]; G.deathFx=[]; G.inspectT=0; G.t = 0; G.cd = 3; G.cool = 0; G.triggerHeld = false; G.ads = 0; G.adsWanted = false; G.reloadT = 0; G.ammo = weaponInfo().mag; G.rec = 0; G.shake = 0; G.flash = 0; G.spawnT = 0; G.trackSpawnT=0; G.droneSpawnT=0; G.spawnQueued=0; G.lastSpawn = null;
  G.limit = Number(C.time) || 60; G.paused = false; G.phase = 'countdown'; G.rs = 'wait'; G.rWait = 0; G.cueTimer = 0; G.lastCount = 4;
  G.aim.x = W / 2; G.aim.y = H / 2; G.view.x = 0; G.view.y = 0;
  ['menu', 'settings', 'pause', 'result'].forEach(id => $(id).classList.add('hidden'));
  $('hud').classList.remove('hidden'); $('cue').classList.remove('hidden');
  if (typeof requestLock === 'function') requestLock();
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
  if (C.mode === 'tracking') { const t = spawnTarget({ pos: { x: W / 2, y: (field().y0 + field().y1) / 2 } }); if(t)t.kind = 'sil'; }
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
    player: { x: G.player.x, z: 7 + G.player.z }
  };
}
function startZombieSession() {
  audioInit();
  G.gameMode = 'zombie';
  G.keys = Object.create(null); G.player.x = G.player.originX = 0; G.player.z = G.player.originZ = 0; G.player.height = 1.7; G.player.jumpY = 0; G.player.vy = 0; G.player.grounded = true;
  G.stats = newStats(); G.targets = []; G.tracers = []; G.explosions = []; G.deathFx = []; G.inspectT = 0; G.t = 0; G.cd = 3; G.cool = 0; G.triggerHeld = false; G.ads = 0; G.adsWanted = false; G.reloadT = 0; G.ammo = weaponInfo().mag; G.rec = 0; G.shake = 0; G.flash = 0; G.spawnT = 0; G.trackSpawnT = 0; G.droneSpawnT = 0; G.spawnQueued = 0; G.lastSpawn = null;
  G.limit = Infinity; G.paused = false; G.phase = 'countdown'; G.rs = 'idle'; G.rWait = 0; G.cueTimer = 0; G.lastCount = 4;
  G.aim.x = W / 2; G.aim.y = H / 2; G.view.x = 0; G.view.y = 0;
  G.Z = ZombieMode.createState({ cx: G.player.originX, cz: 7 + G.player.originZ, difficulty: ZC.difficulty, maxAlive: ZC.maxAlive, maxWave: ZC.maxWave });
  ['menu', 'settings', 'pause', 'result', 'zresult'].forEach(id => $(id).classList.add('hidden'));
  $('hud').classList.add('zm'); $('hud').classList.remove('hidden'); $('cue').classList.remove('hidden'); $('zdmg').style.opacity = 0;
  if (typeof requestLock === 'function') requestLock();
  requestFullscreen();
  updateHUD(); startLoop(); cv.focus();
}
function updateZombieMode(dt) {
  const Zs = G.Z;
  if (!Zs || Zs.phase === 'gameOver' || G.phase !== 'running') return;
  const env = zombieEnv();
  // ウェーブ間の休憩: スペース長押し(1秒)でスキップ。離すと進捗は戻る。
  if (Zs.breakT > 0) {
    Zs.skipHold = G.keys.shift ? (Zs.skipHold || 0) + dt : Math.max(0, (Zs.skipHold || 0) - dt * 2);
    if (Zs.skipHold >= 1) { Zs.skipHold = 0; Zs.breakT = 1e-6; }
  } else Zs.skipHold = 0;
  ZombieMode.updateSpawning(Zs, G.targets, dt, env, Math.random);
  const r = ZombieMode.stepZombies(Zs, G.targets, dt, env);
  if (r.intrusions) { SFX.hurt(); G.shake = Math.max(G.shake, 1); for (const s of r.sources) Zs.hitDirs.push({ x: s[0], z: s[1], life: 1.3 }); }
  for (const h of Zs.hitDirs) h.life -= dt;
  Zs.hitDirs = Zs.hitDirs.filter(h => h.life > 0);
  if (r.gameOverNow) endZombieSession();
}
// 1発（ショットガンは全ペレット）につき、同じゾンビへは最も重い部位（頭>胴体>四肢）で1回だけダメージを与える。
const ZPART_RANK = { head: 3, body: 2, limb: 1 };
function applyZombieDamage(contacts) {
  const wid = activeWeaponId(), best = new Map();
  for (const c of contacts) {
    if (c.t.targetType !== 'zombie') continue;
    const cur = best.get(c.t);
    if (!cur || ZPART_RANK[c.part] > ZPART_RANK[cur]) best.set(c.t, c.part);
  }
  for (const [t, part] of best) {
    const res = ZombieMode.damageZombie(G.Z, t, ZombieMode.damageFor(wid, part));
    if (res.killed) { SFX.count(); G.deathFx.push({ position: [t.world3d.position[0], t.world3d.position[1] + 1, t.world3d.position[2]], life: 4.5, maxLife: 4.5 }); }
  }
}
function loadZombieHist() { try { return ZombieMode.sanitizeHistory(JSON.parse(localStorage.getItem(ZombieMode.KEY_HISTORY))); } catch (e) { return []; } }
function saveZombieHist(h) { try { localStorage.setItem(ZombieMode.KEY_HISTORY, JSON.stringify(h.slice(-ZombieMode.HISTORY_LIMIT))); } catch (e) { } }
function endZombieSession() {
  if (G.phase === 'gameOver') return; // 二重実行を防ぐ（状態遷移は一度だけ）
  G.phase = 'gameOver'; G.triggerHeld = false; G.adsWanted = false; G.ads = 0; stopLoop(); setCue('', 0); SFX.over();
  if (typeof releaseLock === 'function') releaseLock();
  const rec = ZombieMode.makeRecord(G.Z, G.stats, ZC); G.lastZ = rec;
  const h = loadZombieHist(), prevBest = h.length ? Math.max(...h.map(x => x.survival)) : null;
  h.push(rec); saveZombieHist(h);
  $('hud').classList.add('hidden'); $('zdmg').style.opacity = 0; $('zarrows').replaceChildren(); $('zwave').classList.remove('on'); $('zboss').classList.remove('on');
  showZombieResult(rec, prevBest);
}
const ZW_NAME = { handgun: 'ハンドガン', smg: 'サブマシンガン', assault: 'アサルトライフル', shotgun: 'ショットガン', sniper: 'スナイパーライフル' };
function showZombieResult(r, prevBest) {
  const cl = !!(G.Z && G.Z.cleared); $('zrTitle').textContent = cl ? 'GAME CLEAR' : 'GAME OVER'; $('zrTitle').style.color = cl ? '#ffe45e' : '#e0705a';
  $('zrCfg').textContent = 'マップ: ' + ZombieMode.MAPS[ZC.map] + '／武器: ' + ZW_NAME[r.weapon] /* weapon は sanitizeRecord で検証済みのため常にZW_NAMEに存在 */ + '／難易度: ' + DIFF_NAME[r.difficulty] + '／同時出現数: ' + ZC.maxAlive + '体／最大ウェーブ: ' + (ZC.maxWave ? ZC.maxWave : 'エンドレス');
  const rows = [['到達ウェーブ', r.wave], ['撃破数', r.kills], ['生存時間', r.survival.toFixed(1) + ' 秒'], ['被ダメージ', r.damageCount + ' 回 / 合計 ' + r.damageTaken.toFixed(0)], ['射撃数', r.shots], ['命中率', r.shots ? r.acc.toFixed(1) + '%' : '-']];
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
  for (const h of Zs.hitDirs) items.push({ b: Aim3D.bearing([h.x, 0, h.z], cam), cls: 'dmg', op: clamp(h.life / 0.6, 0, 1), big: true });
  while (host.children.length < Math.min(items.length, ZARROW_MAX)) host.appendChild(document.createElement('i'));
  for (let i = 0; i < host.children.length; i++) {
    const el = host.children[i], it = items[i];
    if (!it || i >= ZARROW_MAX) { el.style.display = 'none'; continue; }
    const r = R * (it.big ? 1.12 : 1);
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
  $('zRemain').textContent = Zs.breakT > 0 ? 0 : bossWv ? 'BOSS' : Math.max(0, ZombieMode.waveQuota(Zs.wave) - Zs.waveKills);
  { const bz = $('zboss'), B = Zs.boss, on = !!B && !B.dead && B.st !== 'out'; bz.classList.toggle('on', on);
    if (on) { bz.firstChild.textContent = 'BOSS ／ ' + ['ブルート', 'ミュータント', 'バーサーカー'][B.bossPhase - 1]; bz.lastChild.firstChild.style.width = (B.hp / B.hpMax * 100).toFixed(1) + '%'; } }
  $('zarrows').classList.toggle('b', ZC.map === 'burnt'); // 焼野原は炎と被らない水色/紫の矢印
  const wv = $('zwave'), br = Zs.breakT > 0, bn = !br && Zs.bannerT > 0; wv.classList.toggle('on', br || bn);
  if (bn) { wv.firstChild.textContent = 'WAVE ' + Zs.wave; wv.lastChild.textContent = bossWv ? 'BOSS 出現！' : ''; }
  if (br) { wv.firstChild.textContent = 'WAVE ' + Zs.clearedWave + ' CLEAR'; wv.lastChild.textContent = 'HP全回復 ／ 次のウェーブまで ' + Math.ceil(Zs.breakT) + ' 秒' + (Zs.skipHold > 0 ? '　スキップ ' + Math.min(100, Math.round(Zs.skipHold * 100)) + '%' : '　[Shift長押しでスキップ]'); }
  $('zWave').textContent = Zs.wave; $('zKills').textContent = Zs.kills; $('zAlive').textContent = ZombieMode.aliveCount(G.targets); $('zTime').textContent = Zs.t.toFixed(1);
  $('zdmg').style.opacity = Math.min(1, Zs.damageFlash / .35).toFixed(2); // 被弾時に画面端を赤く点滅
  updateWeaponHUD();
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
    // 2026-12-14: old tracking only accumulated aim time and never retired its target; replaced by HP, scoring, and a respawn cycle.
    // const t=G.targets[0]; G.stats.trackTotal+=dt; if(Math.hypot(e.x-tx(t),e.y-ty(t))<=curR(t))G.stats.trackT+=dt;
    const trackingTargets=activeTargets().filter(t=>t.st==='on'&&t.trackHp!=null);
    if(trackingTargets.length)G.stats.trackTotal+=dt;
    const ray=screenRay(W/2,H/2,cameraOpts());
    // A target contributes HP damage and tracking time only while the actual
    // crosshair ray intersects its visible hit geometry.
    const aimed=trackingTargets.map(t=>trackingContact(t,cameraOpts(),ray)).filter(Boolean).sort((a,b)=>a.depth-b.depth)[0];
    if(aimed){
      // 2026-12-16: trackingTargets() が trackHp!=null の対象だけを抽出し、同一同期処理内で変更されないため nullish fallback は到達不能。
      /* const remainingHp=Math.max(0,t.trackHp??TRACKING_HP); */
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
        // const t=spawnTarget({});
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
function addPop(x,y,text,cls){const el=$('feedback');el.textContent=text;el.classList.remove('active');el.className='feedback'+(cls?' '+cls:'');void el.offsetWidth;el.classList.add('active');}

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
  /*
  const pelletContacts=[];
  for(const pellet of pellets){
    let first=null;
    for(const candidate of targets){
      const d=Math.hypot(pellet.x-candidate.x,pellet.y-candidate.y);
      if(d<=candidate.radius&&(!first||candidate.depth<first.depth||(candidate.depth===first.depth&&d<first.d)))
        first={...candidate,d,pelletX:pellet.x,pelletY:pellet.y};
    }
    if(first)pelletContacts.push(first);
  }
  */
  // Each pellet stops at the nearest visible body part; drones retain their existing single-volume hit test.
  const hitRegions=[];
  for(const candidate of targets){
    if(candidate.t.targetType==='drone')hitRegions.push({...candidate,part:'drone',sx:candidate.radius,sy:candidate.radius});
    else for(const region of humanRegions(candidate.t,shotCamera))hitRegions.push({...candidate,...region});
  }
  const pelletContacts=[];
  for(const pellet of pellets){
    const ray=screenRay(pellet.x,pellet.y,shotCamera);
    if(!ray)continue;
    const forwardDepth=ray.direction.reduce((sum,v,i)=>sum+v*ray.forward[i],0);
    let first=null;
    for(const candidate of hitRegions){
      const nx=(pellet.x-candidate.x)/Math.max(1,candidate.sx),ny=(pellet.y-candidate.y)/Math.max(1,candidate.sy),q=Math.hypot(nx,ny);
      // 2026-12-15: 3Dレイ交差に加え、描画投影上の部位輪郭を必須条件にする。
      // 旧判定はレイ交差だけで採用し、別部位や低ポリゴン外周への誤命中を許していた。
      if(q>1)continue;
      let hitDepth;
      if(candidate.part==='drone'){
        // 2026-12-16: 直前の共通 q>1 guard で除外済み。ドローン専用 q>1 条件は重複して到達不能。
        /* if(q>1)continue; */
        hitDepth=candidate.depth;
      }else{
        const distance=rayEllipsoidDistance(ray,candidate);
        if(distance==null)continue;
        hitDepth=distance*forwardDepth;
      }
      if(!first||hitDepth<first.hitDepth||(hitDepth===first.hitDepth&&q<first.q))
        first={...candidate,q,d:q*Math.min(candidate.sx,candidate.sy),hitDepth,pelletX:pellet.x,pelletY:pellet.y};
    }
    if(first)pelletContacts.push(first);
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
    if(G.gameMode==='zombie'&&G.Z)applyZombieDamage(pelletContacts); // 3D射線の命中結果だけがダメージの根拠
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
      /* for(const c of pelletContacts.filter(v=>v.t===t))t.marks.push({dx:(c.pelletX-c.x)/r,dy:(c.pelletY-c.y)/r}); */
      for(const c of pelletContacts.filter(v=>v.t===t))t.marks.push({position:Aim3D.pointFromScreen(c.pelletX,c.pelletY,c.depth,shotCamera)});
      if(C.mode==='flick'||C.mode==='precision')st.rts.push(G.t-t.born);
      if(C.mode!=='tracking'||t.targetType==='drone'){
        killTarget(t);
        if(C.mode==='reaction'){G.rs='gap';G.rWait=.6;}
      }
    }
    const message=firstZone.zombie?firstZone.zone:C.mode==='tracking'&&hit.t.targetType!=='drone'?'命中（追従時間で加点）':firstZone.zone+' +'+firstZone.pts;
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
    score, fouls: s.fouls, expired: s.expired, headshots:s.headshots||0, bodyHits:s.bodyHits||0, trackT:s.trackT, trackPct: s.trackTotal ? s.trackT / s.trackTotal * 100 : null, trackingKills:s.trackingKills||0, group
  };
}
function endSession() {
  if (G.phase === 'result') return;
  G.phase = 'result'; G.triggerHeld=false;G.adsWanted=false;G.ads=0;stopLoop(); setCue('', 0); SFX.end();
  if (typeof releaseLock === 'function') releaseLock();
  const r = summarize(); G.last = r;
  const h = loadHist(); const prev = [...h].reverse().find(x => x.key === r.key) || null; G.prev = prev;
  h.push(r); saveHist(h);
  $('hud').classList.add('hidden'); showResult(r, prev);
}
function quitToMenu() {
  G.phase = 'menu'; G.paused = false; G.Z = null; $('hud').classList.remove('zm'); $('zdmg').style.opacity = 0; $('zarrows').replaceChildren(); $('zwave').classList.remove('on'); $('zboss').classList.remove('on'); G.inspectT=0; G.tracers=[]; G.explosions=[]; G.deathFx=[]; clearInput(); stopLoop(); setCue('', 0);
  if (typeof releaseLock === 'function') releaseLock();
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
  G.paused = true; G.inspectT=0; G.keys=Object.create(null); G.triggerHeld = false; G.adsWanted=false; G.ads=0; G.pausedAt = performance.now(); stopLoop(); if (typeof releaseLock === 'function') releaseLock();
  $('pause').classList.remove('hidden'); render();
}
function resumeGame() {
  if (!G.paused) return; G.paused = false; $('pause').classList.add('hidden'); $('settings').classList.add('hidden');
  if (typeof requestLock === 'function') requestLock(); requestFullscreen(); startLoop(); cv.focus();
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
  Aim3D.render({...cam,night,quality:S.quality||'standard',boundary:G.gameMode==='zombie'?yardBounds():areaBounds(),fence:G.gameMode==='zombie'&&G.Z?{breaks:G.targets.filter(t=>t.targetType==='zombie'&&t.state==='attack'&&!t.dead).map(t=>[t.world3d.position[0],t.world3d.position[2]])}:null,weapon:activeWeaponId(),
    kick:S.recoil?G.rec*S.recoilAmt:0,flash:S.flash?G.flash:0,shake:S.shake?G.shake:0,
    explosions:S.hitExplosion?G.explosions:[],deathFx:S.deathEffect?G.deathFx:[],map:G.gameMode==='zombie'?ZC.map:'forest',
    ads:G.ads,reload:G.reloadT>0?1-G.reloadT/G.reloadDuration:0,
    inspect:G.inspectT>0?Math.sin(Math.PI*(1-G.inspectT/1.4)):0,tracers:G.tracers||[],
    targetColor:G.gameMode==='zombie'?'#5f7355':(C.targetColor||DEF_CFG.targetColor),
    // 2026-12-15: hitbox and renderer now consume the same target yaw; preserve drone path yaw as fallback.
  targets:G.targets.filter(t=>t.world3d).map(t=>({position:t.world3d.position,radius:t.world3d.radius,kind:t.kind,targetType:t.targetType,yaw:targetYaw(t),humanMotion:t.humanMotion,humanShape:HUMAN_TARGET,trackHp:t.trackHp,trackHpMax:t.trackHpMax,alpha:tScale(t),marks:t.marks,zombie:zombiePayload(t)}))});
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
  // 2026-12-16 09:16 JST: 旧HUDの単一標的HP表示は複数標的・3D接触判定の現行表示設計で使用しないため停止。\n  // const trackTarget=activeTargets().find(t=>t.trackHp!=null); $('hTrackHp').textContent=trackTarget?Math.ceil(trackTarget.trackHp)+'%':'次の標的';
  const left = G.phase === 'countdown' ? G.limit : Math.max(0, G.limit - G.t); $('hTime').textContent = left.toFixed(1);
  updateWeaponHUD();
  $('hCfg').textContent = MODE_NAME[C.mode] + '／' + DIFF_NAME[C.diff] + '／' + MOVE_NAME[C.move] + '／範囲 ' + ({narrow:'狭',standard:'標準',wide:'広'}[C.area]||'標準') + '／位置 X ' + (G.player.x-G.player.originX).toFixed(1) + 'm Z ' + (G.player.z-G.player.originZ).toFixed(1) + 'm／上限' + FREQ_NAME[C.freq] + '／' + C.time + '秒' + (C.mode === 'tracking' ? '／追従 ' + (s.trackTotal ? (s.trackT / s.trackTotal * 100).toFixed(0) + '%' : '-') : '') + (C.mode === 'reaction' ? '／フライング ' + s.fouls : '') + '／武器 ' + weaponInfo().name;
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
  if (G.phase !== 'running' && G.phase !== 'countdown') return; if (G.paused) return;
  if (document.pointerLockElement === cv && G.skipMoves > 0) { G.skipMoves--; return; }
  const adsSens=G.adsWanted?(weaponInfo().adsFov<.4?.38:.65):1;
  mouseLookBy(e.movementX,e.movementY,adsSens);
});
cv.addEventListener('click',()=>{if((G.phase==='running'||G.phase==='countdown')&&!G.paused&&!document.pointerLockElement)requestLock();});
cv.addEventListener('mousedown', e => { if(e.button===2){e.preventDefault();G.adsWanted=true;return;} if (e.button !== 0) return; e.preventDefault(); audioInit(); if (G.phase === 'running' && !G.paused) { G.triggerHeld = true; fire(); } });
document.addEventListener('mouseup', e => { if (e.button === 0) G.triggerHeld = false; if(e.button===2)G.adsWanted=false; });
function clearInput() { G.keys=Object.create(null); G.triggerHeld=false; G.adsWanted=false; }
window.addEventListener('blur', clearInput);
cv.addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('keydown', e => {
  const key=e.key.toLowerCase();
  if(['w','a','s','d','shift','control','c',' '].includes(key) && (G.phase==='running'||G.phase==='countdown') && !G.paused){G.keys[key===' '?'space':key]=true;if(key===' ')e.preventDefault();}
  if (e.key.toLowerCase() === 'v' && weaponInfo().automatic && !e.repeat) { G.fireMode = G.fireMode === 'auto' ? 'semi' : 'auto'; updateHUD(); }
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
  $('zSelWeapon').value = ZC.weapon; $('zSelDiff').value = ZC.difficulty; $('zSelAlive').value = String(ZC.maxAlive); $('zSelWave').value = String(ZC.maxWave); $('zSelMap').value = ZC.map; updZWaveNote(); updZDiffNote();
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
[['zSelWeapon', 'weapon'], ['zSelDiff', 'difficulty'], ['zSelAlive', 'maxAlive'], ['zSelWave', 'maxWave'], ['zSelMap', 'map']].forEach(([id, k]) => $(id).addEventListener('change', e => { setZombieCfg(k, e.target.value); render(); updateHUD(); }));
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
  const h = loadHist(), cols = ['ts', 'mode', 'diff', 'time', 'move', 'freq', 'area', 'shots', 'hits', 'headshots', 'bodyHits', 'misses', 'acc', 'avgRt', 'bestRt', 'avgErrPct', 'avgErrPx', 'score', 'fouls', 'expired', 'trackPct', 'trackingKills', 'group'];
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
  $('rCfg').textContent = '条件: ' + MODE_NAME[r.mode] + '／' + DIFF_NAME[r.diff] + '／' + MOVE_NAME[r.move] + '／範囲 ' + ({narrow:'狭',standard:'標準',wide:'広'}[r.area]||'標準') + '／上限' + (FREQ_NAME[r.freq] || FREQ_NAME[{low:1,mid:2,high:3}[r.freq]]) + '／' + r.time + '秒';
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
    // 旧仕様の時間切れ標的統計行は、標的が自動消滅しなくなったため廃止。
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
    // 旧仕様の時間切れアドバイスは、標的の自動消滅を廃止したため無効化。
  }
  if (!adv.length) adv.push('大きな弱点は見当たりません。難易度や標的移動を一段階上げて挑戦してみましょう。');
  $('rAdvice').innerHTML = adv.map(a => '・' + a).join('<br>');
  $('result').classList.remove('hidden');
}

/* ============ 自動テスト用フック（読み取り中心） ============ */
window.__aim = {
  G, C, S, field, endSession, pauseGame, resumeGame, startSession, summarize, loadHist,
  ZombieMode, zombie: () => G.Z, zombieConfig: () => ZC,
  targets: () => G.targets.map(t => ({ id:t.id,x:tx(t),y:ty(t),r:curR(t),st:t.st,a:t.a,kind:t.kind,world3d:!!t.world3d,position:t.world3d?.position.slice() })),
  lookAt: lookAtScreen,
  state: () => ({ phase: G.phase, paused: G.paused, t: G.t, cd: G.cd, rs: G.rs, stats: G.stats, explosionCount:G.explosions.length, hitExplosionEnabled:!!S.hitExplosion, aim: { x: W / 2, y: H / 2 }, view: { ...G.view }, rec: G.rec, raf: !!raf, locked: !!document.pointerLockElement, cool: G.cool, limit: G.limit }),
  size: () => ({ W,H }),
  test: {
    loadObj, saveObj, saveHist, vol, tone, noise, audioInit, params,
    resize, spawnTarget, moveTarget, killTarget, beginRun, update, animTargets, fire,
    addPop, render, updateCrosshair, updateHUD, requestLock, requestFullscreen,
    releaseLock, refreshMenu, setCfg, fmtMs, delta, showResult, startLoop,
    stopLoop, loop, condKey, activeTargets, unitR, rpx, curR, tx, ty, pct, newStats, quitToMenu, setCue, weaponInfo, weaponCooldown, WEAPONS,
    lookLimits, clampView, reachBox, lookBy, mouseLookBy, softStep, LOOK, pixelsPerDegree, viewYawDegrees, humanRegions, screenRay, rayEllipsoidDistance, trackingContact, HUMAN_TARGET,
    startZombieSession, endZombieSession, updateZombieMode, applyZombieDamage, updateZombieHUD, showZombieResult, setGameMode, setZombieCfg, loadZombieHist, saveZombieHist, areaBounds, updatePlayer, activeWeaponId, zombieEnv, refreshZombieMenu,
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
<script>/* FPS表示(画面左上): 0.5秒ごとに更新 */(function(){const el=document.getElementById("fpsMeter");let f=0,t=performance.now();(function tick(){f++;const n=performance.now();if(n-t>=500){const v=f*1000/(n-t);el.textContent="FPS "+v.toFixed(0);el.style.color=v>=50?"#9f9":v>=30?"#fd6":"#f87";f=0;t=n;}requestAnimationFrame(tick);})();})();</script>
</body>
</html>
~~~~

## 付録D: `tools/serve.ps1`

~~~~powershell
# 動作確認用の簡易HTTPサーバ（localhost:8123）。 実行: powershell -ExecutionPolicy Bypass -File tools/serve.ps1
$root=Split-Path -Parent $PSScriptRoot
$l=New-Object System.Net.HttpListener; $l.Prefixes.Add('http://localhost:8123/'); $l.Start()
$mime=@{'.html'='text/html; charset=utf-8';'.js'='text/javascript; charset=utf-8';'.css'='text/css';'.jpg'='image/jpeg';'.png'='image/png';'.md'='text/plain; charset=utf-8'}
while($l.IsListening){ $c=$l.GetContext(); $p=$c.Request.Url.LocalPath; if($p -eq '/'){$p='/index.html'}
  $f=Join-Path $root ([Uri]::UnescapeDataString($p).TrimStart('/').Replace('/','\'))
  if(Test-Path $f -PathType Leaf){ $b=[IO.File]::ReadAllBytes($f); $e=[IO.Path]::GetExtension($f).ToLower(); $c.Response.ContentType=$(if($mime[$e]){$mime[$e]}else{'application/octet-stream'}); $c.Response.OutputStream.Write($b,0,$b.Length) } else { $c.Response.StatusCode=404 }
  $c.Response.Close() }
~~~~

## 付録E: `tools/gen_textures.ps1`

~~~~powershell
# 軽量テクスチャ生成スクリプト（Windows PowerShell 5.1 / 追加インストール不要）
# 実行: powershell -ExecutionPolicy Bypass -File tools/gen_textures.ps1
# 出力: assets/tex/*.jpg|png （合計 約0.5MB。元の polyhaven 1K画像 約5MB の代わりに使う）
#  - ground_diff/ground_nor/bark_diff/bark_nor : polyhaven 1K を縮小したもの（色は元のまま）
#  - ground_ra : R=地面roughness G=地面AO B=樹皮roughness を1枚にまとめた小画像
#  - detail    : R=葉の細部 G=焼けた幹のひび B=岩の粒  （平均0.5=明るさを変えない"乗算用"。シェーダで x2 して使う）
#  - cloud     : 空の雲の濃淡（タイル）  - fx : 炎/煙/光だまりの白黒マスク（シェーダで色を付ける）
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$src=Join-Path $root 'assets\polyhaven'; $out=Join-Path $root 'assets\tex'
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Drawing.Drawing2D; using System.Drawing.Imaging; using System.IO;
public static class TexGen {
  static uint Hs(int x,int y,int s){ unchecked{ uint h=(uint)(x*374761393+y*668265263+s*1274126177); h=(h^(h>>13))*1274126177u; h=h^(h>>16); return h; } }
  static float Rn(int x,int y,int s){ return (Hs(x,y,s)&0xFFFFFF)/16777215f; }
  static int Md(int a,int p){ int r=a%p; return r<0?r+p:r; }
  static float Sm(float t){ return t*t*(3-2*t); }
  public static float VN(float x,float y,int p,int s){ int x0=(int)Math.Floor(x),y0=(int)Math.Floor(y); float fx=Sm(x-x0),fy=Sm(y-y0);
    int xa=Md(x0,p),xb=Md(x0+1,p),ya=Md(y0,p),yb=Md(y0+1,p);
    float a=Rn(xa,ya,s),b=Rn(xb,ya,s),c=Rn(xa,yb,s),d=Rn(xb,yb,s); return (a+(b-a)*fx)+((c+(d-c)*fx)-(a+(b-a)*fx))*fy; }
  public static float FBM(float x,float y,int p,int oct,int s){ float a=.5f,sum=0,n=0; for(int o=0;o<oct;o++){ sum+=a*VN(x,y,p,s+o*7); n+=a; x*=2;y*=2;p*=2;a*=.5f;} return sum/n; }
  // periodic Worley f1,f2
  public static void Wor(float x,float y,int p,int s,out float f1,out float f2){ int cx=(int)Math.Floor(x),cy=(int)Math.Floor(y); f1=9;f2=9;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ int gx=cx+i,gy=cy+j; int mx=Md(gx,p),my=Md(gy,p); float px=gx+Rn(mx,my,s),py=gy+Rn(mx,my,s+91);
      float d=(float)Math.Sqrt((px-x)*(px-x)+(py-y)*(py-y)); if(d<f1){f2=f1;f1=d;} else if(d<f2){f2=d;} } }
  static float Cl(float v){ return v<0?0:(v>1?1:v); }
  static float SS(float a,float b,float x){ float t=Cl((x-a)/(b-a)); return t*t*(3-2*t); }
  static ImageCodecInfo Jpg(){ foreach(var c in ImageCodecInfo.GetImageEncoders()) if(c.MimeType=="image/jpeg") return c; return null; }
  public static void SaveJpg(Bitmap b,string path,long q){ var ep=new EncoderParameters(1); ep.Param[0]=new EncoderParameter(System.Drawing.Imaging.Encoder.Quality,q); b.Save(path,Jpg(),ep); }
  public static Bitmap Resize(string file,int size){ using(var im=new Bitmap(file)){ var r=new Bitmap(size,size,PixelFormat.Format24bppRgb);
    using(var g=Graphics.FromImage(r)){ g.InterpolationMode=InterpolationMode.HighQualityBicubic; g.PixelOffsetMode=PixelOffsetMode.HighQuality; g.SmoothingMode=SmoothingMode.HighQuality;
      var at=new ImageAttributes(); at.SetWrapMode(WrapMode.TileFlipXY); g.DrawImage(im,new Rectangle(0,0,size,size),0,0,im.Width,im.Height,GraphicsUnit.Pixel,at); } return r; } }
  public static void ResizeJpg(string file,string dst,int size,long q){ using(var r=Resize(file,size)){ SaveJpg(r,dst,q); } }
  // pack three gray images into RGB PNG
  public static void PackRGB(string fr,string fg,string fb,string dst,int size){ using(var r=Resize(fr,size)) using(var g=Resize(fg,size)) using(var b=Resize(fb,size)) using(var o=new Bitmap(size,size,PixelFormat.Format24bppRgb)){
    for(int y=0;y<size;y++)for(int x=0;x<size;x++) o.SetPixel(x,y,Color.FromArgb(r.GetPixel(x,y).R,g.GetPixel(x,y).G,b.GetPixel(x,y).B)); o.Save(dst,ImageFormat.Png); } }
  static Bitmap FromGray(float[] v,int w,int h){ var b=new Bitmap(w,h,PixelFormat.Format24bppRgb); for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int c=(int)Math.Round(Cl(v[y*w+x])*255); b.SetPixel(x,y,Color.FromArgb(c,c,c)); } return b; }
  public static void SaveGrayPng(float[] v,int w,int h,string path){ var b=new Bitmap(w,h,PixelFormat.Format8bppIndexed); var pal=b.Palette; for(int i=0;i<256;i++)pal.Entries[i]=Color.FromArgb(i,i,i); b.Palette=pal;
    var d=b.LockBits(new Rectangle(0,0,w,h),ImageLockMode.WriteOnly,PixelFormat.Format8bppIndexed); var row=new byte[w];
    for(int y=0;y<h;y++){ for(int x=0;x<w;x++)row[x]=(byte)Math.Round(Cl(v[y*w+x])*255); System.Runtime.InteropServices.Marshal.Copy(row,0,new IntPtr(d.Scan0.ToInt64()+(long)y*d.Stride),w); }
    b.UnlockBits(d); b.Save(path,ImageFormat.Png); b.Dispose(); }
  public static void SaveGrayJpg(float[] v,int w,int h,string path,long q){ using(var b=FromGray(v,w,h)) SaveJpg(b,path,q); }
  static void Norm(float[] v){ double m=0; foreach(var x in v)m+=x; m/=v.Length; float sh=(float)(.5-m); for(int i=0;i<v.Length;i++)v[i]=Cl(v[i]+sh); }
  // cloud: periodic FBM (raw density; threshold applied in shader)
  public static void Cloud(string path,int n){ var v=new float[n*n]; for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n; float a=FBM(u*4,w*4,4,6,11); v[y*n+x]=a; }
    float mn=1,mx=0; foreach(var x in v){ if(x<mn)mn=x; if(x>mx)mx=x; } for(int i=0;i<v.Length;i++)v[i]=(v[i]-mn)/(mx-mn); SaveGrayJpg(v,n,n,path,82); }
  // detail: R=leaf G=burnt trunk B=rock
  public static void Detail(string path,int n){ var R=new float[n*n]; var G=new float[n*n]; var B=new float[n*n];
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n; float f1,f2;
      Wor(u*14,w*14,14,5,out f1,out f2); float cell=Rn((int)Math.Floor(u*14),(int)Math.Floor(w*14),3); float edge=f2-f1;
      R[y*n+x]=.5f+(FBM(u*16,w*16,16,3,21)-.5f)*.55f+(cell-.5f)*.16f-(1-SS(0,.10f,edge))*.20f;
      Wor(u*7,w*7,7,9,out f1,out f2); edge=f2-f1;
      G[y*n+x]=.55f+(FBM(u*10,w*10,10,4,31)-.5f)*.55f-(1-SS(0,.09f,edge))*.40f;
      B[y*n+x]=.5f+(FBM(u*24,w*24,24,3,41)-.5f)*.7f+(Rn(x,y,77)-.5f)*.22f; }
    Norm(R);Norm(G);Norm(B);
    using(var o=new Bitmap(n,n,PixelFormat.Format24bppRgb)){ for(int y=0;y<n;y++)for(int x=0;x<n;x++){ int i=y*n+x; o.SetPixel(x,y,Color.FromArgb((int)(Cl(R[i])*255),(int)(Cl(G[i])*255),(int)(Cl(B[i])*255))); } o.Save(path,ImageFormat.Png); } }
  // fx atlas 128x128: left=flame(64x128) top-right=smoke(64x64) bottom-right=glow(64x64)
  public static void Fx(string path){ int W=256,H=128; var v=new float[W*H];
    for(int y=0;y<128;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f, h=1f-(y+.5f)/128f; // h: 0=base 1=tip
      float wob=(FBM(fx*2.5f,h*3f,64,3,5)-.5f)*.34f*h+(float)Math.Sin(h*6.5f)*.045f*h; float hw=.36f*(float)Math.Pow(1-h,.85)*(.62f+.38f*SS(0,.16f,h)); hw=Math.Max(hw,.004f);
      float d=Math.Abs(fx-.5f-wob)/hw; float core=1-SS(.15f,1f,d);
      float n=FBM(fx*3.2f,h*5.5f-0f,64,4,13); float m=core*(1.18f-.62f*h)+(n-.5f)*.62f*core*(.4f+h);
      m=Cl(m); // fade at borders
      m*=SS(0,.07f,fx)*SS(0,.07f,1-fx)*SS(0,.015f,1-h); v[y*W+x]=m; }
    for(int y=0;y<64;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f-.5f, fy=(y+.5f)/64f-.5f; float r=(float)Math.Sqrt(fx*fx+fy*fy)*2f; float n=FBM((x+.5f)/64f*3,(y+.5f)/64f*3,64,4,17);
      v[y*W+64+x]=Cl((1-SS(.15f,1f,r+(n-.5f)*.75f))*.95f)*SS(0,.06f,1-r); }
    for(int y=0;y<64;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f-.5f, fy=(y+.5f)/64f-.5f; float r=(float)Math.Sqrt(fx*fx+fy*fy)*2f; float t=Cl(1-r); v[(64+y)*W+64+x]=t*t; }
    for(int y=0;y<128;y++)for(int x=0;x<128;x++){ float fx=(x+.5f)/64f-1f, fy=(y+.5f)/64f-1f; float r=(float)Math.Sqrt(fx*fx+fy*fy); if(r>1f)continue;
      float mar=SS(.47f,.58f,FBM(x/128f*3,y/128f*3,64,5,51)); float val=.84f-.32f*mar+(FBM(x/128f*14,y/128f*14,64,3,61)-.5f)*.12f;
      for(int i=0;i<80;i++){ float cx=Rn(i,1,99)*1.8f-.9f, cy=Rn(i,2,99)*1.8f-.9f, q=Rn(i,3,99); float cr=.022f+q*q*.15f; float dx=fx-cx, dy=fy-cy, d=(float)Math.Sqrt(dx*dx+dy*dy);
        if(d<cr) val+=-.09f*(1-d/cr)+dx/cr*.05f; val+=.11f*(float)Math.Exp(-Math.Pow((d-cr)/(cr*.2f),2)); }
      val*=1f-.28f*r*r; v[y*W+128+x]=Cl(val); }
    SaveGrayPng(v,W,H,path); }
  // building facade 256x512 RGB PNG: R=wall luminance (mean .5, shader x2), G=window glass mask, B=lit-window mask. tile = 4 bays x 8 floors
  public static void Facade(string path){ int W=256,H=512; using(var bmp=new Bitmap(W,H,PixelFormat.Format24bppRgb)){
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){ float u=(x+.5f)/W, vv=1f-(y+.5f)/H; float fu=u*4f; int bay=(int)fu; float bu=fu-bay; float ff=vv*8f; int fl=(int)ff; float f=ff-fl;
      float R=.5f+(FBM(u*6,vv*12,6,3,71)-.5f)*.20f+(Rn(x,y,5)-.5f)*.03f; float g=0,lit=0;
      if(f<.08f) R-=.10f;
      bool inWin=bu>.2f&&bu<.8f&&f>.28f&&f<.82f, frame=bu>.16f&&bu<.84f&&f>.24f&&f<.86f&&!inWin;
      if(!inWin&&bu>.25f&&bu<.75f&&f<.28f&&f>.08f) R-=.07f*(1-f/.28f);
      if(frame) R=.72f;
      if(inWin){ g=1; R=.42f+(FBM(u*9,vv*18,9,2,81)-.5f)*.30f; if(Rn(bay,fl,123)<.14f) lit=1; if(Rn(bay,fl,321)<.12f) R*=.45f; if(Math.Abs(bu-.5f)<.012f){g=0;lit=0;R=.7f;} }
      bmp.SetPixel(x,y,Color.FromArgb((int)(Cl(R)*255),(int)(g*255),(int)(lit*255))); }
    bmp.Save(path,ImageFormat.Png); } }
}
'@
$j=[TexGen]
$g=Join-Path $src 'forrest_ground_01\forrest_ground_01_'; $b=Join-Path $src 'bark_brown_02\bark_brown_02_'
$j::ResizeJpg($g+'diff_1k.jpg',"$out\ground_diff.jpg",512,78)
$j::ResizeJpg($g+'nor_gl_1k.jpg',"$out\ground_nor.jpg",256,80)
$j::ResizeJpg($b+'diff_1k.jpg',"$out\bark_diff.jpg",256,78)
$j::ResizeJpg($b+'nor_gl_1k.jpg',"$out\bark_nor.jpg",256,80)
$j::PackRGB($g+'rough_1k.jpg',$g+'ao_1k.jpg',$b+'rough_1k.jpg',"$out\ground_ra.png",128)
$j::Detail("$out\detail.png",128)
$j::Cloud("$out\cloud.jpg",256)
$j::Fx("$out\fx.png")
$j::Facade("$out\facade.png")
Get-ChildItem $out | ForEach-Object { '{0,-18}{1,8:N1} KB' -f $_.Name,($_.Length/1KB) }
'total {0:N1} KB' -f ((Get-ChildItem $out | Measure-Object Length -Sum).Sum/1KB)
# file:// で開いてもテクスチャが読めるよう、全画像をdata URIにして1つのJSへまとめる（ブラウザは file:// 上の画像をWebGLに使うことを禁止するため）
$mimes=@{'.jpg'='image/jpeg';'.png'='image/png'}
$lines=Get-ChildItem $out -File | Where-Object { $mimes.ContainsKey($_.Extension) } | ForEach-Object { "'{0}':'data:{1};base64,{2}'" -f $_.Name,$mimes[$_.Extension],[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
[IO.File]::WriteAllText((Join-Path $out 'tex_data.js'),("window.TEXDATA={`n"+($lines -join ",`n")+"`n};`n"),(New-Object Text.UTF8Encoding $false))
~~~~

## 付録F: `tools/gen_sky.ps1`

~~~~powershell
# 空の雲テクスチャ生成（Windows PowerShell 5.1）  実行: powershell -ExecutionPolicy Bypass -File tools/gen_sky.ps1
# assets/tex/sky.png : R=快晴(薄い筋雲のみ) G=雲少し(まばらな積雲) B=雲あり(広く厚い雲)。いずれもタイル可能。
# シェーダで3枚を別々の角度・倍率で回転して重ねるため、同じ形の繰り返しが見えない。その後 tex_data.js を再生成する。
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot; $out=Join-Path $root 'assets\tex'
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Drawing.Imaging;
public static class Sky {
  static float H(int x,int y,int p,int seed){ unchecked{ x=((x%p)+p)%p; y=((y%p)+p)%p; int h=x*374761393+y*668265263+seed*1442695041; h=(h^(h>>13))*1274126177; h^=h>>16; return (h&0xFFFFFF)/(float)0x1000000; } }
  static float VN(float x,float y,int p,int s){ int xi=(int)Math.Floor(x),yi=(int)Math.Floor(y); float fx=x-xi,fy=y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy);
    float a=H(xi,yi,p,s),b=H(xi+1,yi,p,s),c=H(xi,yi+1,p,s),d=H(xi+1,yi+1,p,s); return a+(b-a)*fx+(c-a)*fy+(a-b-c+d)*fx*fy; }
  static float FBM(float u,float v,int baseP,int oct,float pers,int seed){ float sum=0,amp=1,tot=0; int p=baseP; for(int o=0;o<oct;o++){ sum+=amp*VN(u*p,v*p,p,seed+o*7); tot+=amp; amp*=pers; p*=2; } return sum/tot; }
  // rank-normalise, then give the top cov fraction values above 0.45 (clouds)
  static float[] Chan(int n,int baseP,int oct,float pers,int seed,float cov,float maxSlope,float warp){
    var v=new float[n*n];
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n;
      float du=(FBM(u,w,3,3,.5f,seed+100)-.5f)*warp, dw=(FBM(u,w,3,3,.5f,seed+200)-.5f)*warp; // low-frequency domain warp
      v[y*n+x]=FBM(u+du,w+dw,baseP,oct,pers,seed); }
    var s=(float[])v.Clone(); Array.Sort(s);
    var o=new float[n*n]; float slope=Math.Min(maxSlope,.42f/cov);
    for(int i=0;i<v.Length;i++){ int r=Array.BinarySearch(s,v[i]); if(r<0)r=~r; float q=(float)r/s.Length; float val=.45f+(q-(1-cov))*slope; o[i]=Math.Max(0f,Math.Min(1f,val)); }
    return o; }
  public static void Make(string path,int n){
    var R=Chan(n,3,6,.58f,11,.10f,2.6f,.10f);   // clear: thin wisps only
    var G=Chan(n,4,6,.56f,23,.32f,1.5f,.12f);   // few clouds
    var B=Chan(n,3,6,.54f,37,.72f,.62f,.12f);   // cloudy
    using(var bmp=new Bitmap(n,n,PixelFormat.Format24bppRgb)){ for(int y=0;y<n;y++)for(int x=0;x<n;x++){ int i=y*n+x; bmp.SetPixel(x,y,Color.FromArgb((int)(R[i]*255),(int)(G[i]*255),(int)(B[i]*255))); } bmp.Save(path,ImageFormat.Png); } }
}
'@
[Sky]::Make("$out\sky.png",512)
$mimes=@{'.jpg'='image/jpeg';'.png'='image/png'}
$lines=Get-ChildItem $out -File | Where-Object { $mimes.ContainsKey($_.Extension) } | ForEach-Object { "'{0}':'data:{1};base64,{2}'" -f $_.Name,$mimes[$_.Extension],[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
[IO.File]::WriteAllText((Join-Path $out 'tex_data.js'),("window.TEXDATA={`n"+($lines -join ",`n")+"`n};`n"),(New-Object Text.UTF8Encoding $false))
Get-ChildItem $out | ForEach-Object { '{0,-18}{1,8:N1} KB' -f $_.Name,($_.Length/1KB) }
~~~~

## 付録G: `.claude/launch.json`

~~~~json
{"version":"0.0.1","configurations":[{"name":"static","runtimeExecutable":"powershell","runtimeArgs":["-ExecutionPolicy","Bypass","-File","tools/serve.ps1"],"port":8123}]}
~~~~
