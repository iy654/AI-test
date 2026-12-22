# 現代戦 AIMトレーナー

ブラウザだけで動く、射撃訓練場風のエイム練習ツール（単一HTMLファイル）。

- 起動: `index.html` をブラウザで開く
- モード: フリック / トラッキング / 反応速度 / 精密射撃
- ミニゲーム「反射ゲーム」: 上から見た2Dの跳弾パズル（全20ステージ、使った弾数で星1〜3。11以降は返し板・反転板・ワープ・貫通弾・分裂弾・爆発弾）。実装は `reflectGame.js`
- ミニゲーム「氷の床」: 箱のまわりの矢印を押して氷の上を滑らせ、ゴールへ運ぶパズル（全20ステージ、最短手数+1手以内なら星3。6以降は箱が複数、11以降は雪・穴・ペンギン・矢印）。実装は `iceGame.js`、テストは `python tests/test_ice.py`
- トラッキング: 地面標的とドローンに標的真上のHPバーを表示。照準を1秒維持すると撃破・次標的へ移行。追従率と撃破数を集計。精密射撃は標的を1体ずつ出現
- 反応速度: ドローン有効時は地面標的かドローンのどちらか1体だけを各ラウンドで出現
- 記録はブラウザ内(localStorage)のみに保存。外部送信なし。CSV出力可
- 視点: FPS方式の相対マウス入力で水平360度（左右各180度）を連続旋回し、上下は真上・真下の直前（±89度）まで向ける。標的出現レーンは正面左右各45度。照準は常に画面中央に固定
- 移動: WASD、Spaceでジャンプ、Ctrl/Cでしゃがみ、Shiftで低速移動。移動範囲は狭い/標準/広いから選択でき、床面のシアン線が境界を示す
- 武器操作: アサルト/SMGは左クリック長押しで連射、Vでセミ/フル切替。右クリックADS、Rでリロード。標的は武器ごとの距離レンジで3D配置
- 標的: 地面標的に加え、設定からドローン標的を有効化可能。同時数・自由形/一定移動型・経路を個別設定し、空中移動と撃破ボーナスを適用
- 描画: 独自WebGLで連続した3D地面・山並み・枝メッシュ付き針葉樹/広葉樹・草・岩・雲・訓練設備・立体標的・武器を描画。標的命中時は接触位置に大型火球・3層衝撃波・24方向の火花・上昇煙・土煙を組み合わせた派手な3D爆発を表示し、設定からON/OFF可能。Poly HavenのCC0 Forest Ground 01 / Bark Brown 02の1Kアルベド・法線・粗さマップ（地面はAOも）を空間投影で適用。太陽光/環境光、接地影、距離フォグを使用。素材一覧: [ASSET_SOURCES.md](assets/polyhaven/ASSET_SOURCES.md)
- 品質: 設定から軽量/標準/高品質を選択（描画解像度を調整）
- 写実品質の現状と、目標画質に届かない理由・必要な移行作業: [グラフィック品質ギャップ](docs/graphics_realism_gap.md)
- テスト: `pip install playwright && python tests/test_aim.py all`（149項目。視点・背景のみは `python tests/test_aim.py view`）
- 統合要件: [Box上のAI-test Aim Lab操作性・リアルFPSグラフィック統合要件 v2.0](https://account.box.com/file/2646666231676)
- 旧環境改善要件: [viewpoint_and_environment_improvements_v2.md](viewpoint_and_environment_improvements_v2.md)
- 旧要件: [docs/viewpoint_and_environment_improvements.md](docs/viewpoint_and_environment_improvements.md)
