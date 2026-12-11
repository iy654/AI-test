# 現代戦 AIMトレーナー

ブラウザだけで動く、射撃訓練場風のエイム練習ツール（単一HTMLファイル）。

- 起動: `index.html` をブラウザで開く
- モード: フリック / トラッキング / 反応速度 / 精密射撃
- 記録はブラウザ内(localStorage)のみに保存。外部送信なし。CSV出力可
- 視点: 水平360度を見回せる。標的出現レーンは正面左右各45度。照準は常に画面中央に固定
- 武器操作: アサルト/SMGは左クリック長押しで連射、Vでセミ/フル切替。右クリックADS、Rでリロード。標的は武器ごとの距離レンジで3D配置
- 背景: 空・地平線・遠景の山/林・目印（塔・旗・鉄塔・格納庫・柱）・遠近のある地面を世界座標で描画。画像の繰り返しを使わないため継ぎ目が出ない
- テスト: `pip install playwright && python tests/test_aim.py all`（149項目。視点・背景のみは `python tests/test_aim.py view`）
- 最新要件: [viewpoint_and_environment_improvements_v2.md](viewpoint_and_environment_improvements_v2.md)
- 旧要件: [docs/viewpoint_and_environment_improvements.md](docs/viewpoint_and_environment_improvements.md)
