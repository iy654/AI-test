import json, sys, time, math
from playwright.sync_api import sync_playwright

URL = 'file://' + __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html')) + ''
RESULTS = []
COVERAGE_DATA = []
COVERAGE_SESSIONS = {}
def check(name, cond, info=''):
    RESULTS.append((name, bool(cond), info))
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(info)) if info != '' else ''), flush=True)

def new_page(browser, cfg=None, settings=None, vp=(1280, 720), init_script=None):
    ctx = browser.new_context(viewport={'width': vp[0], 'height': vp[1]})
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send('Profiler.enable')
    cdp.send('Profiler.startPreciseCoverage', {'callCount': True, 'detailed': True})
    COVERAGE_SESSIONS[id(ctx)] = cdp
    errs, reqs = [], []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console.error: ' + m.text) if m.type == 'error' else None)
    page.on('request', lambda r: reqs.append(r.url))
    s = {'lock': False, 'volume': 0}
    s.update(settings or {})
    c = {'mode': 'flick', 'time': 8, 'diff': 'normal', 'size': 'M', 'move': 'none', 'freq': 'mid'}
    c.update(cfg or {})
    page.add_init_script("window.__aimTestMode = true; if (window.name !== '__aim_test_seeded') { localStorage.setItem('aimtrainer.settings.v1', %s); localStorage.setItem('aimtrainer.config.v1', %s); window.name = '__aim_test_seeded'; }" % (json.dumps(json.dumps(s)), json.dumps(json.dumps(c))))
    if init_script: page.add_init_script(init_script)
    # Keep test-only helpers available after page.reload(); the helper resolves
    # game functions at call time, after the application scripts have loaded.
    page.add_init_script("""(() => {
      window.__make3DTestTarget = (x,y,rn,extra={}) => {
        const cam=cameraOpts(),distance=20,position=Aim3D.pointFromScreen(x,y,distance,cam);
        const focal=W/(2*Math.tan(cam.fov*Math.PI/360));
        const {worldMove,...props}=extra||{};
        const target={id:++TID,rn,kind:'sil',st:'on',a:1,marks:[],born:G.t,life:1000,
          world3d:{position,distance,radius:Math.max(.03,rpx({rn})*distance/focal)},...props};
        if(worldMove)target.worldMove={origin:position.slice(),axis:[1,0,0],offset:0,direction:1,range:2,speed:1,...worldMove};
        return target;
      };
    })();""")
    page.goto(URL)
    page.evaluate("""() => {
      const normalize=t=>{
        if(!t||typeof t!=='object')return t;
        const cam=cameraOpts();
        if(!t.world3d&&Number.isFinite(t.nx)&&Number.isFinite(t.ny)){
          const x=t.nx*W-G.view.x,y=t.ny*H-G.view.y,distance=20;
          const position=Aim3D.pointFromScreen(x,y,distance,cam),focal=W/(2*Math.tan(cam.fov*Math.PI/360));
          const radiusPx=Number.isFinite(t.rn)?rpx(t):12;
          t.world3d={position,distance,radius:Math.max(.03,radiusPx*distance/focal)};
        }else if(t.world3d){
          if(!Number.isFinite(t.world3d.distance))t.world3d.distance=Math.hypot(t.world3d.position[0]-G.player.x,t.world3d.position[2]-(7+G.player.z));
          if(!Number.isFinite(t.world3d.radius)){const focal=W/(2*Math.tan(cam.fov*Math.PI/360));t.world3d.radius=Math.max(.03,(Number.isFinite(t.rn)?rpx(t):12)*t.world3d.distance/focal);}
        }
        if(t.world3d&&!t.worldMove&&(t.vx||t.vy)){
          const vertical=C.move==='v'||(!t.vx&&t.vy),yaw=cam.yaw*Math.PI/180;
          const angle=Number.isFinite(t.ang)?t.ang:0,axis=vertical?[0,1,0]:C.mode==='tracking'?[Math.cos(yaw)*Math.cos(angle),Math.sin(angle),Math.sin(yaw)*Math.cos(angle)]:[Math.cos(yaw),0,Math.sin(yaw)];
          const speed=C.mode==='tracking'?(t.spd||.1)*Math.min(W,H):Math.max(.25,Math.abs(vertical?t.vy:t.vx)*Math.min(W,H));
          t.worldMove={origin:t.world3d.position.slice(),axis,offset:0,direction:(t.vx||t.vy)<0?-1:1,range:Math.max(.6,t.world3d.distance*.4),speed};
        }
        return t;
      };
      const wrap=values=>new Proxy(values.map(normalize),{set(array,key,value){array[key]=key==='length'?value:Array.isArray(value)?wrap(value):normalize(value);return true;}});
      let targets=G.targets;
      Object.defineProperty(G,'targets',{configurable:true,get:()=>targets,set:value=>{targets=wrap(value||[]);}});
      targets=wrap(targets);
      window.__make3DTestTarget=(x,y,rn,extra={})=>{
        const cam=cameraOpts(),distance=20,position=Aim3D.pointFromScreen(x,y,distance,cam);
        const focal=W/(2*Math.tan(cam.fov*Math.PI/360));
        const {worldMove,...props}=extra||{};
        const target={id:++TID,rn,kind:'sil',st:'on',a:1,marks:[],born:G.t,life:1000,
          world3d:{position,distance,radius:Math.max(.03,rpx({rn})*distance/focal)},...props};
        if(worldMove)target.worldMove={origin:position.slice(),axis:[1,0,0],offset:0,direction:1,range:2,speed:1,...worldMove};
        return target;
      };
    }""")
    return ctx, page, errs, reqs

def close_ctx(ctx):
    cdp = COVERAGE_SESSIONS.pop(id(ctx), None)
    if cdp:
        try:
            COVERAGE_DATA.extend(cdp.send('Profiler.takePreciseCoverage').get('result', []))
            cdp.send('Profiler.stopPreciseCoverage')
        except Exception as e:
            print('COVERAGE_CAPTURE_WARNING:', str(e), flush=True)
        try: cdp.detach()
        except Exception: pass
    ctx.close()

def coverage_report():
    ranges, names = {}, {}
    for script in COVERAGE_DATA:
        url = script.get('url', '')
        if not (url.endswith('index.html') or url.endswith('renderer3d.js')):
            continue
        source_name = 'renderer3d.js' if url.endswith('renderer3d.js') else 'index.html'
        for fn in script.get('functions', []):
            for r in fn.get('ranges', []):
                key = (source_name, r['startOffset'], r['endOffset'])
                ranges[key] = max(r['count'], ranges.get(key, 0))
                names[key] = fn.get('functionName') or '<anonymous>'
    total = len(ranges)
    covered = sum(1 for count in ranges.values() if count > 0)
    pct = 100.0 * covered / total if total else 0.0
    print('JS V8 block/function coverage: %d/%d (%.2f%%)' % (covered, total, pct), flush=True)
    try:
        root = __import__('os').path.dirname(__file__)
        index_html = open(__import__('os').path.join(root, '..', 'index.html'), encoding='utf-8').read()
        sources = {
            'index.html': index_html.split('<script>', 1)[1].split('</script>', 1)[0],
            'renderer3d.js': open(__import__('os').path.join(root, '..', 'renderer3d.js'), encoding='utf-8').read()
        }
        uncovered = sorted((name, a, b, names[(name, a, b)]) for (name, a, b), count in ranges.items() if count == 0)
        print('UNCOVERED JS BLOCKS (%d):' % len(uncovered), flush=True)
        for name, a, b, fn_name in uncovered:
            source = sources[name]
            line = source.count('\n', 0, a) + 1
            end_line = source.count('\n', 0, b) + 1
            print('  %s lines %d-%d function=%s offsets=%d-%d' % (name, line, end_line, fn_name, a, b), flush=True)
    except Exception as e:
        print('COVERAGE_DETAIL_WARNING:', str(e), flush=True)
    return pct

def st(page): return page.evaluate('__aim.state()')
def tg(page): return page.evaluate('__aim.targets()')
def wait_phase(page, ph, timeout=15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if st(page)['phase'] == ph: return True
        page.wait_for_timeout(50)
    return False
def wait_target(page, timeout=6):
    t0 = time.time()
    while time.time() - t0 < timeout:
        ts = [t for t in tg(page) if t['st'] == 'on']
        if ts: return ts[0]
        page.wait_for_timeout(30)
    return None
def aim_at(page, x, y):
    # カーソル座標ではなく、視点を動かして指定した画面座標を中央へ移す
    page.evaluate('([x,y]) => __aim.lookAt(x,y)', [x,y])

def shoot(page, button=0):
    # クリック位置へのカーソル移動自体が視点を動かすため、照準中央で押下・解放を行う。
    # テストでは拡散乱数を一時的に0にして、命中ゾーンを決定的に検証する。
    page.evaluate("""(button) => {
      const cv = document.querySelector('#cv'), w = __aim.test.WEAPONS[__aim.C.weapon] || __aim.test.WEAPONS.assault;
      const spread = w.spread;
      if (button === 0) w.spread = 0;
      cv.dispatchEvent(new MouseEvent('mousedown', {button, bubbles:true, cancelable:true}));
      document.dispatchEvent(new MouseEvent('mouseup', {button, bubbles:true, cancelable:true}));
      w.spread = spread;
    }""", button)

def start(page):
    page.click('#btnStart')
    return wait_phase(page, 'running', 12)

def run(playwright_browser):
    b = playwright_browser

    # ---- 1. 初期画面・開始遷移 ----
    ctx, p, errs, reqs = new_page(b)
    s = st(p)
    check('初期画面はメニュー表示でゲーム未開始', s['phase'] == 'menu' and p.is_visible('#menu') and not s['raf'])
    check('初期画面で訓練条件(モード/時間/サイズ/移動/頻度/難易度)の選択肢がある', all(p.is_visible(i) for i in ['#modes', '#selTime', '#selSize', '#selMove', '#selFreq', '#selDiff']))
    p.click('#btnStart')
    s = st(p)
    check('開始ボタンでカウントダウンに遷移しメニュー非表示', s['phase'] == 'countdown' and not p.is_visible('#menu') and p.is_visible('#hud'))
    check('訓練中に設定条件がHUDに表示される', '標準' in p.inner_text('#hCfg') and 'フリック' in p.inner_text('#hCfg'), p.inner_text('#hCfg'))
    # 開始合図前は射撃入力が無効
    aim_at(p, 640, 300); shoot(p)
    check('カウントダウン中の射撃は無効', st(p)['stats']['shots'] == 0)
    check('カウント後にrunningへ', wait_phase(p, 'running', 20))

    # ---- 2. 照準=マウス位置、命中判定、得点 ----
    t = wait_target(p)
    check('標的が出現する', t is not None)
    fld = p.evaluate('__aim.field()')
    aim_at(p, t['x'], t['y'])
    a = st(p)['aim']
    check('視点移動後もクロスヘアは画面中央に固定', abs(a['x'] - 640) <= 0.01 and abs(a['y'] - 360) <= 0.01, a)
    t2 = [q for q in tg(p) if q['id'] == t['id']][0]
    check('視点移動で標的がクロスヘア中央へ移動する', abs(t2['x'] - 640) <= 2 and abs(t2['y'] - 360) <= 2, t2)
    aim_at(p, t2['x'], t2['y'])
    sc0 = st(p)['stats']['score']
    shoot(p)
    s = st(p)['stats']
    check('中心射撃で命中し150点', s['hits'] == 1 and s['score'] - sc0 == 150, (s['hits'], s['score']))
    check('命中位置と標的中心の距離が記録される', len(s['errPx']) == 1 and s['errPx'][0] < 12, s['errPx'])
    p.wait_for_timeout(250)
    check('命中した標的が退場する', all(q['id'] != t['id'] for q in tg(p)))
    # 外周ゾーンの判定: 中央に単独標的を置き、視点限界や別標的の影響を除いて半径0.8倍を撃つ
    t = p.evaluate("""() => {
      G.targets=[]; G.view.x=0; G.view.y=0; G.lastSpawn=null; G.cool=0;
      const q=__aim.test.spawnTarget({pos:{x:W/2,y:H*.38},life:20});
      if(q){q.st='on';q.a=1;q.vx=0;q.vy=0;}
      return q ? __aim.targets()[0] : null;
    }""")
    aim_at(p, t['x'] + t['r'] * 0.8, t['y'])
    ratio = p.evaluate('(id) => { const q = __aim.targets().find(v => v.id === id); return q ? Math.hypot(q.x - W/2, q.y - H/2) / q.r : null; }', t['id'])
    sc0 = st(p)['stats']['score']; p.wait_for_timeout(120); p.evaluate('G.cool = 0')
    shoot(p)
    d = st(p)['stats']['score'] - sc0
    check('外周付近(r*0.8)で50点(ゾーン判定)', d == 50, {'score':d,'actualRadiusRatio':ratio})
    # ミス
    p.wait_for_timeout(150)
    sh0 = st(p)['stats']; aim_at(p, 30, 700); shoot(p)
    s = st(p)['stats']
    check('標的外はミスとして記録', s['misses'] == sh0['misses'] + 1 and s['shots'] == sh0['shots'] + 1 and s['score'] == sh0['score'])
    # 縁ぎりぎり外側(r*1.15)はミス。視点操作の精度と hitbox の検証を分離し、3D標的の投影位置を直接決定する。
    p.wait_for_timeout(150)
    t = wait_target(p)
    if t:
        p.wait_for_timeout(200); t = [q for q in tg(p) if q['id'] == t['id']]
        if t:
            t = t[0]
            m0 = st(p)['stats']['misses']
            ratio = p.evaluate("""(id) => {
              const q=G.targets.find(v=>v.id===id); if(!q)return null;
              const r=curR(q), cam=cameraOpts();
              if(q.world3d&&window.Aim3D&&Aim3D.projectPoint){
                const p=q.world3d.position, player=cam.player||{};
                const dx=p[0]-(player.x||0), dy=p[1]-((player.height||1.7)+(player.jumpY||0)), dz=p[2]-(7+(player.z||0));
                const bearing=Math.atan2(dx,-dz), pitch=Math.atan2(dy,Math.hypot(dx,dz));
                const focal=W/(2*Math.tan(cam.fov*Math.PI/360)), delta=Math.atan(1.15*r/focal);
                G.view.x=(bearing+delta)*180/Math.PI*pixelsPerDegree();
                G.view.y=-pitch*H/55;
              } else {
                G.view.x=q.nx*W-(W/2-1.15*r);
                G.view.y=q.ny*H-H/2;
              }
              clampView();
              const x=tx(q),y=ty(q);
              return Math.hypot(x-W/2,y-H/2)/r;
            }""", t['id'])
            p.evaluate('G.cool = 0')
            shoot(p)
            check('見た目の縁の外側(1.15r)はミス=見た目と当たり判定が一致', ratio is not None and ratio > 1.1 and st(p)['stats']['misses'] == m0 + 1, {'ratio':ratio,'stats':st(p)['stats']})
    # 連打で入力を取りこぼさない
    p.wait_for_timeout(200)
    sh0 = st(p)['stats']['shots']; aim_at(p, 30, 700)
    shoot(p); shoot(p)
    p.wait_for_timeout(300)
    check('極短間隔の連打でも2発とも処理される(先行入力)', st(p)['stats']['shots'] == sh0 + 2, st(p)['stats']['shots'] - sh0)
    # 反動
    p.wait_for_timeout(300)
    shoot(p)
    r0 = st(p)['rec']
    p.wait_for_timeout(400)
    r1 = st(p)['rec']
    check('反動は発射直後に発生し一定時間で戻る', r0 > 0.5 and r1 == 0, (r0, r1))
    # ---- 3. 一時停止 ----
    t_before = st(p)['t']; tg_before = tg(p)
    p.keyboard.press('Escape')
    s = st(p)
    check('Escで一時停止メニュー表示・ループ停止', s['paused'] and p.is_visible('#pause') and not s['raf'])
    p.wait_for_timeout(1200)
    s2 = st(p)
    check('一時停止中はゲーム時間が進まない', abs(s2['t'] - s['t']) < 1e-6, (s['t'], s2['t']))
    sh = s2['stats']['shots']; shoot(p)
    check('一時停止中は射撃入力が無効', st(p)['stats']['shots'] == sh)
    p.click('#btnResume')
    p.wait_for_timeout(300)
    s3 = st(p)
    check('再開後に時間が進み始める', (not s3['paused']) and s3['t'] > s2['t'] and s3['raf'])
    # タブ非表示で自動一時停止
    p.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'))")
    check('タブ非表示で自動一時停止', st(p)['paused'])
    p.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false})")
    p.click('#btnResume')
    # ---- 4. 画面サイズ変更・リサイズ後の安定命中 ----
    # Pointer lock/fullscreen can leave Chromium's native window maximized on CI.
    # Release browser-level modes before asking Playwright to resize the viewport.
    p.evaluate("() => { if (document.pointerLockElement) document.exitPointerLock(); if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen(); }")
    sz0 = p.evaluate('__aim.size()')
    try:
        p.set_viewport_size({'width': 900, 'height': 560})
        p.wait_for_timeout(200)
        sz1 = p.evaluate('__aim.size()')
        check('リサイズ後も画面サイズが更新される', sz1['W'] == 900 and sz1['H'] == 560, (sz0, sz1))
    except Exception as e:
        # Preserve the remaining regression and coverage run even if the CI host
        # refuses a native-window resize; report the resize check as failed.
        check('リサイズ後も画面サイズが更新される', False, 'viewport resize unavailable: ' + str(e))
        sz1 = sz0
    p.evaluate("""() => {
      G.targets = []; G.view.x = 0; G.view.y = 0; G.cool = 0; C.mode = 'flick'; C.move = 'none';
      const t = __aim.test.spawnTarget({pos:{x:W/2,y:H*.38},life:20}); t.st='on'; t.a=1; t.vx=0; t.vy=0; t.born=G.t;
    }""")
    tt = wait_target(p, 2)
    if tt:
        aim_at(p, tt['x'], tt['y']); p.evaluate('G.cool = 0')
        h0 = st(p)['stats']['hits']; shoot(p)
        check('リサイズ後も照準と当たり判定が一致(命中)', st(p)['stats']['hits'] == h0 + 1, st(p)['stats'])
    else:
        check('リサイズ後も照準と当たり判定が一致(命中)', False, 'テスト標的を生成できない')
    p.set_viewport_size({'width': 1280, 'height': 720})
    # ---- 5. 終了→リザルト→再挑戦 ----
    check('制限時間で終了しリザルト表示', wait_phase(p, 'result', 15) and p.is_visible('#result'))
    r = p.evaluate('G.last')
    check('命中+ミス=射撃数、命中率が正しい', r['hits'] + r['misses'] == r['shots'] and abs(r['acc'] - r['hits'] / r['shots'] * 100) < 1e-6, (r['hits'], r['misses'], r['shots'], r['acc']))
    check('リザルトに主要項目が表示される', all(k in p.inner_text('#rTable') for k in ['合計スコア', '命中数', '射撃数', '命中率', '平均反応時間', '平均命中誤差']))
    check('ループ停止(終了時にアニメーションループ停止)', not st(p)['raf'])
    check('履歴がlocalStorageに保存される', len(p.evaluate('__aim.loadHist()')) == 1)
    p.click('#btnRetry')
    check('再挑戦で再び開始', st(p)['phase'] == 'countdown' and not p.is_visible('#result'))
    check('2回目も正常にrunningへ', wait_phase(p, 'running', 12))
    check('2回目で標的が出現し統計がリセットされる', wait_target(p) is not None and st(p)['stats']['shots'] == 0)
    check('Escで中止→メニューへ戻れる', (p.keyboard.press('Escape') or True) and (p.click('#btnQuit') or True) and st(p)['phase'] == 'menu' and p.is_visible('#menu'))
    check('エラー・外部通信なし(1)', not errs and all(u.startswith('file:') or u.startswith('data:') or u.startswith('blob:') for u in reqs), (errs, [u for u in reqs if not u.startswith('file:')]))
    close_ctx(ctx)

    # WebGL-unavailable fallback is a supported runtime path and must remain error-free.
    fallback_script = """(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function(type, ...args) {
        if (type === 'webgl' || type === 'experimental-webgl') return null;
        return original.call(this, type, ...args);
      };
    })();"""
    ctx, p, errs, reqs = new_page(b, init_script=fallback_script)
    info = p.evaluate("Aim3D.info()")
    p.evaluate("Aim3D.render({quality:'standard',targets:[]})")
    check('WebGL非対応環境では2Dへ切り替えず3D開始を停止する', info.get('supported') is False and p.evaluate("typeof Aim3D.render === 'function'"))
    check('WebGL非対応フォールバックで実行時エラーなし', not errs, errs)
    close_ctx(ctx)
    return

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=['--autoplay-policy=no-user-gesture-required'])
        which = sys.argv[1] if len(sys.argv) > 1 else 'all'
        import test_modes
        import test_edge_cases
        import test_internal
        import test_view
        if which in ('all', 'core'): run(b)
        if which in ('all', 'modes'): test_modes.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot)
        if which in ('all', 'edge'): test_edge_cases.run(b, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot)
        if which in ('all', 'view'): test_view.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot)
        if which in ('all', 'internal'): test_internal.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot)
        coverage_report()
        b.close()
    bad = [r for r in RESULTS if not r[1]]
    print('\n===== %d/%d passed =====' % (len(RESULTS) - len(bad), len(RESULTS)))
    for r in bad: print('FAILED:', r[0], r[2])
    sys.exit(1 if bad else 0)
