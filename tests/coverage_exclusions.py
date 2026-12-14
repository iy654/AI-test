"""カバレッジ集計から除外する「実装上到達しないコード」の一覧(コメントアウト相当)。

方針:
  * 本体プログラム(index.html / renderer3d.js)は一切変更しない。
  * 実際のプログラムが通ることのないデッドロジックは、テストで無理に実行せず
    ここに理由付きで登録して集計対象外にする(リポジトリ方針: 到達不能な処理を
    カバレッジ目的で呼び出さない)。
  * 実操作・環境異常(キー入力、WebGL非対応、保存失敗、全画面失敗など)で到達できる
    コードはここに登録せず、必ずテストで実行する。
  * 各定義は context(ソース内で一意の文脈)と dead(context 内の到達しない部分)で
    範囲を最小限に絞る。未実行コードを指さない定義は集計時に STALE として失敗する。

除外理由の分類:
  [A] 標的は必ず world3d を持って生成され、標的が存在する時点で Aim3D.projectPoint は
      必ず存在する(WebGL 非対応時は標的を生成しない)。この防御分岐へは到達しない。
  [B] lookBy / softStep は本番の呼び出し元がない旧相対視点ヘルパー
      (実入力は mouseLookBy を使用)。テスト用フックからのみ呼べる廃止コード。
  [C] 値が常に真値になる箇所のフォールバック(|| 既定値、?? 既定値)。
"""

REASON_A = '[A] 標的は必ずworld3dを持つ/標的存在時はAim3D.projectPointが必ず存在するため防御分岐に到達しない'
REASON_B = '[B] softStepの呼び出し元はlookByのみで、lookByに本番の呼び出し元がない(実入力はmouseLookBy)'

EXCLUSIONS = [
    # ---- [A] 標的のworld3d / Aim3D 存在チェック ----
    {'source': 'index.html', 'context': 'function curR(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;', 'dead': 'return NaN;', 'reason': 'curR: ' + REASON_A},
    {'source': 'index.html', 'context': 'function tx(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;', 'dead': 'return NaN;', 'reason': 'tx: ' + REASON_A},
    {'source': 'index.html', 'context': 'function ty(t){if(!t.world3d||!Aim3D?.projectPoint)return NaN;', 'dead': 'return NaN;', 'reason': 'ty: ' + REASON_A},
    {'source': 'index.html', 'context': 'if(!t.world3d||!Aim3D?.supported)return;', 'dead': 'return;', 'reason': 'moveTarget: ' + REASON_A},
    {'source': 'index.html', 'context': 'if(!t.world3d)return null;', 'dead': 'return null;',
     'reason': 'spawnTarget末尾: 直前のブロックで必ずworld3dを設定済み(未設定ならその前にreturn済み)のため到達しない'},

    # ---- [B] 旧相対視点ヘルパー softStep(lookBy専用) ----
    {'source': 'index.html', 'context': 'if (d > 0 && v > hi - zone) k = clamp((hi - v) / zone, 0.2, 1);', 'dead': 'k = clamp((hi - v) / zone, 0.2, 1);', 'reason': 'softStep上端: ' + REASON_B},
    {'source': 'index.html', 'context': 'else if (d < 0 && v < lo + zone) k = clamp((v - lo) / zone, 0.2, 1);', 'dead': '&& v < lo + zone', 'reason': 'softStep下端条件: ' + REASON_B},
    {'source': 'index.html', 'context': 'else if (d < 0 && v < lo + zone) k = clamp((v - lo) / zone, 0.2, 1);', 'dead': 'k = clamp((v - lo) / zone, 0.2, 1);', 'reason': 'softStep下端: ' + REASON_B},

    # ---- [C] 常に真値になる箇所のフォールバック ----
    {'source': 'index.html', 'context': 'player = o.player || {};', 'dead': '|| {}',
     'reason': '[C] cameraOpts()は常にplayer(G.player)を返す'},
    {'source': 'index.html', 'context': '((player.height || 1.7) + (player.jumpY || 0))', 'dead': '|| 1.7',
     'reason': '[C] G.player.heightは1.1〜1.7で常に真値(0にならない)'},
    {'source': 'index.html', 'context': '(t.world3d.radius||.35)', 'dead': '||.35',
     'reason': '[C] world3d.radiusは生成時に常に正の値'},
    {'source': 'index.html', 'context': '(other.world3d.radius||.35)', 'dead': '||.35',
     'reason': '[C] world3d.radiusは生成時に常に正の値'},
    {'source': 'index.html', 'context': "el.className='feedback'+(cls?' '+cls:'')", 'dead': "?' '+cls",
     'reason': '[C] addPopの呼び出し元はいずれもcls(第4引数)を渡さない'},
    {'source': 'index.html', 'context': 'for(const c of contacts.length?contacts:[hit])', 'dead': ':[hit]',
     'reason': '[C] hitは必ずpelletContactsに含まれるためcontactsは空にならない'},
    {'source': 'index.html', 'context': 'dx:((c.x??e.x)-tx(t))/r', 'dead': '??e.x',
     'reason': '[C] 接触点c.xはpellet.x(数値)で常にnullish以外'},
    {'source': 'index.html', 'context': 'dy:((c.y??e.y)-ty(t))/r', 'dead': '??e.y',
     'reason': '[C] 接触点c.yはpellet.y(数値)で常にnullish以外'},
    {'source': 'index.html', 'context': 'performance.now() - (G.pausedAt || 0) > 400', 'dead': '|| 0',
     'reason': '[C] G.pausedAtはpauseGameが必ず設定してから一時停止状態になる'},
]
