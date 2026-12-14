import json
from test_aim import check


def run(b, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # Camera/crosshair interaction, including cases not covered by the original suite.
    ctx, p, errs, reqs = new_page(
        b, cfg={'mode': 'flick', 'time': 8, 'diff': 'normal', 'size': 'M', 'move': 'none', 'freq': 'mid'},
        settings={'lock': False}
    )
    s = st(p)
    check('追加: 初期照準は画面中央', s['aim']['x'] == 640 and s['aim']['y'] == 360)
    check('追加: 初期視点オフセットはゼロ', s['view']['x'] == 0 and s['view']['y'] == 0)
    check('追加: システムカーソルを非表示にする', p.locator('#cv').evaluate("(e)=>getComputedStyle(e).cursor") == 'none')

    check('追加: 訓練開始', start(p))
    p.mouse.move(640, 360)
    p.mouse.move(660, 380)
    s = st(p)
    check('追加: マウス移動で視点オフセットが変化', abs(s['view']['x']) + abs(s['view']['y']) > 0, s['view'])
    check('追加: マウス移動後も照準座標は画面中央', abs(s['aim']['x'] - 640) < .01 and abs(s['aim']['y'] - 360) < .01, s['aim'])

    # 2026-12-14 09:00 JST: 左右360度旋回は現行仕様。旧来の狭い視界上限ではなく、yaw周回範囲と上下89度制限・有限値を検証する。
    p.evaluate('G.view.x = 0; G.view.y = 0; __aim.lookAt(1000000, 1000000)')
    s = st(p)
    check('追加: 360度視点を維持し、上下視点は約89度で制限され極端な入力でも数値が破綻しない',
          all(__import__('math').isfinite(s['view'][axis]) for axis in ('x','y')) and
          abs(s['view']['x']) <= 2560 + 1e-6 and
          -720 * 89 / 55 - 1e-6 <= s['view']['y'] <= 720 * 89 / 55 + 1e-6, s['view'])
    check('追加: 大きく視点を動かしてもWebGL 3Dキャンバスが維持される', p.evaluate("() => Aim3D.supported && document.getElementById('world3d').width > 0 && !(document.getElementById('cv') instanceof HTMLCanvasElement)"))

    # Align a live target with the fixed center crosshair, then click away from it.
    p.evaluate('G.view.x = 0; G.view.y = 0')
    t = wait_target(p, 5)
    check('追加: カメラ試験用の標的が出現', t is not None)
    if t:
        p.evaluate('([x,y]) => __aim.lookAt(x,y)', [t['x'], t['y']])
        aligned = [q for q in tg(p) if q['id'] == t['id']]
        if aligned:
            q = aligned[0]
            check('追加: 視点操作で標的が中央に一致', abs(q['x'] - 640) < 2 and abs(q['y'] - 360) < 2, q)
            before = st(p)['stats']['hits']
            shoot(p)
            check('追加: カーソル位置ではなく中央クロスヘアで命中判定', st(p)['stats']['hits'] == before + 1, st(p)['stats'])
        else:
            check('追加: 視点操作で標的が中央に一致', False, '標的が視点操作中に消失')
            check('追加: カーソル位置ではなく中央クロスヘアで命中判定', False, '標的が視点操作中に消失')

    p.wait_for_timeout(180)
    shots = st(p)['stats']['shots']
    p.evaluate("() => document.querySelector('#cv').dispatchEvent(new MouseEvent('mousedown', {button:2, bubbles:true, cancelable:true}))")
    check('追加: 右クリックでは射撃しない', st(p)['stats']['shots'] == shots)

    # A resize must scale the camera offset and preserve the center reticle.
    p.evaluate('__aim.lookAt(900, 500)')
    old_size = p.evaluate('__aim.size()')
    old_view = st(p)['view']
    resize_ok = False
    try:
        p.set_viewport_size({'width': 900, 'height': 560})
        p.wait_for_timeout(120)
        resize_ok = True
    except Exception as e:
        check('追加: CI環境でのリサイズ要求を処理できる', False, str(e))
    new_size = p.evaluate('__aim.size()')
    new_view = st(p)['view']
    if resize_ok:
        check('追加: リサイズで視点オフセットの比率を維持', abs(new_view['x'] / new_size['W'] - old_view['x'] / old_size['W']) < .01 and abs(new_view['y'] / new_size['H'] - old_view['y'] / old_size['H']) < .01, (old_view, new_view))
        check('追加: リサイズ後も照準は画面中央', abs(st(p)['aim']['x'] - new_size['W'] / 2) < .01 and abs(st(p)['aim']['y'] - new_size['H'] / 2) < .01)
    else:
        check('追加: リサイズで視点オフセットの比率を維持', False, 'viewport resize unavailable')
        check('追加: リサイズ後も照準は画面中央', abs(st(p)['aim']['x'] - new_size['W'] / 2) < .01 and abs(st(p)['aim']['y'] - new_size['H'] / 2) < .01)
    try:
        p.set_viewport_size({'width': 1280, 'height': 720})
    except Exception:
        pass

    # Pointer-lock failure must leave the non-lock camera path available.
    p.evaluate("document.dispatchEvent(new Event('pointerlockerror'))")
    check('追加: ポインターロック失敗イベントで例外が発生しない', not errs, errs)
    close_ctx(ctx)

    # Defensive storage parsing and safe no-shot result handling.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False})
    p.evaluate("""() => {
      localStorage.setItem('aimtrainer.settings.v1', '{broken');
      localStorage.setItem('aimtrainer.config.v1', '{broken');
      localStorage.setItem('aimtrainer.history.v1', '{broken');
    }""")
    p.reload()
    check('追加: 壊れたlocalStorage JSONから初期値で復旧', p.evaluate("S.sensX === 1 && C.mode === 'flick' && __aim.loadHist().length === 0"), p.evaluate("({sensX:S.sensX,mode:C.mode,hist:__aim.loadHist()})"))
    check('追加: 壊れた保存データでも画面エラーなし', not errs, errs)
    p.evaluate('__aim.startSession(); __aim.endSession(); __aim.endSession()')
    r = p.evaluate('G.last')
    check('追加: 0発終了時の命中率は0で平均値はnull', r['shots'] == 0 and r['acc'] == 0 and r['avgRt'] is None and r['avgErrPx'] is None, r)
    check('追加: 終了処理を2回呼んでも履歴は重複しない', len(p.evaluate('__aim.loadHist()')) == 1, len(p.evaluate('__aim.loadHist()')))
    close_ctx(ctx)

    # History retention is capped at 500 entries.
    ctx, p, errs, reqs = new_page(b, settings={'lock': False})
    p.evaluate("""() => {
      localStorage.setItem('aimtrainer.history.v1', JSON.stringify(
        Array.from({length: 500}, (_, i) => ({key: 'old-' + i, score: i, acc: 50}))
      ));
      __aim.startSession();
      __aim.endSession();
    }""")
    check('追加: 履歴保存件数は最大500件', len(p.evaluate('__aim.loadHist()')) == 500, len(p.evaluate('__aim.loadHist()')))
    check('追加: 履歴上限到達後も最新記録を保持', p.evaluate("__aim.loadHist().slice(-1)[0].key === G.last.key"))
    check('追加: 履歴上限処理で実行時エラーなし', not errs, errs)
    close_ctx(ctx)
