# 現代戦 AIMトレーナー

ブラウザだけで動く、射撃訓練場風のエイム練習ツール（単一HTMLファイル）。

- 起動: `index.html` をブラウザで開く
- モード: フリック / トラッキング / 反応速度 / 精密射撃
- 記録はブラウザ内(localStorage)のみに保存。外部送信なし。CSV出力可
- 視点: FPS方式の相対マウス入力で水平360度（左右各180度）を連続旋回し、上下は真上・真下の直前（±89度）まで向ける。標的出現レーンは正面左右各45度。照準は常に画面中央に固定
- 移動: WASD、Spaceでジャンプ、Ctrl/Cでしゃがみ、Shiftで低速移動。移動範囲は狭い/標準/広いから選択でき、床面のシアン線が境界を示す
- 武器操作: アサルト/SMGは左クリック長押しで連射、Vでセミ/フル切替。右クリックADS、Rでリロード。標的は武器ごとの距離レンジで3D配置
- 描画: 独自WebGLで連続した3D地面・山並み・枝メッシュ付き針葉樹/広葉樹・草・岩・雲・訓練設備・立体標的・武器を描画。Poly HavenのCC0 Forest Ground 01 / Bark Brown 02の1Kアルベド・法線・粗さマップ（地面はAOも）を空間投影で適用。太陽光/環境光、接地影、距離フォグを使用。素材一覧: [ASSET_SOURCES.md](assets/polyhaven/ASSET_SOURCES.md)
- 品質: 設定から軽量/標準/高品質を選択（描画解像度を調整）
- 写実品質の現状と、目標画質に届かない理由・必要な移行作業: [グラフィック品質ギャップ](docs/graphics_realism_gap.md)
- テスト: `pip install playwright && python tests/test_aim.py all`（179項目。視点・背景のみは `python tests/test_aim.py view`）
- カバレッジ: `all` 実行時にV8カバレッジを全ブラウザコンテキストのバイト単位の和集合で集計し、ブロック・ソース全文字とも100%でなければ失敗（実測 978/978ブロック）。本体プログラムは変更せず、実操作・環境異常で到達できる分岐は [tests/test_coverage_gaps.py](tests/test_coverage_gaps.py) で実行する。実際には通らないデッドロジック（呼び出し元のない旧視点ヘルパー、内部で起こり得ない防御分岐など）は理由付きで [tests/coverage_exclusions.py](tests/coverage_exclusions.py) に登録して集計対象外にしている。集計は [tests/coverage_tools.py](tests/coverage_tools.py)
- 統合要件: [Box上のAI-test Aim Lab操作性・リアルFPSグラフィック統合要件 v2.0](https://account.box.com/file/2646666231676)
- 旧環境改善要件: [viewpoint_and_environment_improvements_v2.md](viewpoint_and_environment_improvements_v2.md)
- 旧要件: [docs/viewpoint_and_environment_improvements.md](docs/viewpoint_and_environment_improvements.md)
