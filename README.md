# 現代戦 AIMトレーナー

ブラウザだけで動く、射撃訓練場風のエイム練習ツール（単一HTMLファイル）。

- 起動: `index.html` をブラウザで開く
- モード: フリック / トラッキング / 反応速度 / 精密射撃
- 記録はブラウザ内(localStorage)のみに保存。外部送信なし。CSV出力可
- テスト: `pip install playwright && python tests/test_aim.py all`（71項目）
