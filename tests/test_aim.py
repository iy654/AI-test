import atexit, json, os, sys, time, math
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
from v8_coverage import legacy_merge, merge_precise_coverage

# 2026-12-16: file://ではlocalStorageの永続性が保証されないため、実ブラウザ同様のHTTP localhost配信で回帰テストする。
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
_HTTP_SERVER = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=_REPO_ROOT))
Thread(target=_HTTP_SERVER.serve_forever, daemon=True).start()
# atexitは後登録から実行されるため、先にshutdown、続いてsocket closeとなる。
atexit.register(_HTTP_SERVER.server_close)
atexit.register(_HTTP_SERVER.shutdown)
URL = f'http://127.0.0.1:{_HTTP_SERVER.server_port}/index.html'
RESULTS = []
COVERAGE_DATA = []
COVERAGE_SESSIONS = {}
COVERAGE_CONTEXTS = {}
COVERAGE_ERRORS = []
COVERAGE_REPORT_ERRORS = []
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
    COVERAGE_CONTEXTS[id(ctx)] = ctx
    errs, reqs = [], []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console.error: ' + m.text) if m.type == 'error' else None)
    page.on('request', lambda r: reqs.append(r.url))
    s = {'lock': False, 'volume': 0}
    s.update(settings or {})
    c = {'mode': 'flick', 'time': 8, 'diff': 'normal', 'move': 'none', 'freq': 'mid', 'droneEnabled': False}
    c.update(cfg or {})
    # 2026-12-16 16:13 JST: file://用のwindow.name初期値ガードはHTTP localhost移行で不要。旧方式は再利用しない理由を残してコメントアウト。
    # page.add_init_script("window.__aimTestMode = true; if (window.name !== '__aim_test_seeded') { localStorage.setItem('aimtrainer.settings.v1', %s); localStorage.setItem('aimtrainer.config.v1', %s); localStorage.setItem('aimtrainer.drone-visible-v2','1'); window.name='__aim_test_seeded'; }" % (json.dumps(json.dumps(s)), json.dumps(json.dumps(c))))
    # 2026-12-16: sessionStorageで初期値投入を一度に限定し、HTTP localhost上のlocalStorage実データを再読込後も検証する。
    page.add_init_script("window.__aimTestMode = true; if (sessionStorage.getItem('__aim_test_seeded') !== '1') { localStorage.setItem('aimtrainer.settings.v1', %s); localStorage.setItem('aimtrainer.config.v1', %s); localStorage.setItem('aimtrainer.drone-visible-v2','1'); sessionStorage.setItem('__aim_test_seeded','1'); }" % (json.dumps(json.dumps(s)), json.dumps(json.dumps(c))))
    if init_script: page.add_init_script(init_script)
    # Keep test-only helpers available after page.reload(); the helper resolves
    # game functions at call time, after the application scripts have loaded.
    page.add_init_script("""(() => {
      window.__make3DTestTarget = (x,y,rn,extra={}) => {
        const cam=cameraOpts(),distance=20,position=Aim3D.pointFromScreen(x,y,distance,cam);
        const focal=W/(2*Math.tan(cam.fov*Math.PI/360));
        const {worldMove,...props}=extra||{};
        // 2026-12-15: test target coordinates represent the visible torso center, matching the aiming helper.
        // The renderer's world3d.position is the ground/foot anchor, so offset it below the requested torso center.
        position[1]-=HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter;
        const target={id:++TID,rn,kind:'sil',st:'on',a:1,marks:[],born:G.t,life:1000,
          world3d:{position,distance,radius:Math.max(.03,rpx({rn})*distance/focal)},
          humanMotion:{mode:'normal',elapsed:0,duration:0,offset:0,crouchBlend:0,nextAt:99},...props};
        if(worldMove)target.worldMove={origin:position.slice(),axis:[1,0,0],offset:0,direction:1,range:2,speed:1,...worldMove};
        return target;
      };
    })();""")
    page.goto(URL)
    return ctx, page, errs, reqs

def close_ctx(ctx):
    cdp = COVERAGE_SESSIONS.pop(id(ctx), None)
    COVERAGE_CONTEXTS.pop(id(ctx), None)
    if cdp:
        try:
            COVERAGE_DATA.extend(cdp.send('Profiler.takePreciseCoverage').get('result', []))
            cdp.send('Profiler.stopPreciseCoverage')
        except Exception as e:
            COVERAGE_ERRORS.append(str(e))
            print('COVERAGE_CAPTURE_WARNING:', str(e), flush=True)
        try: cdp.detach()
        except Exception: pass
    ctx.close()

def coverage_label(script):
    url = script.get('url', '')
    if url.endswith('renderer3d.js'):
        return 'renderer3d.js'
    if url.endswith('index.html'):
        return 'index.html'
    return None

def coverage_report():
    # 2026-12-16: 複数ブラウザコンテキストのV8ブロックカバレッジは、V8の継承規則（親と同じ実行回数の
    # 子範囲は出力されない）に従って結合する。旧方式（出力された範囲のmax）は、別コンテキストで
    # 実行済みの範囲を未実行と誤判定していた。詳細・検証は tests/v8_coverage.py と
    # tests/test_v8_coverage_merge.py。計測対象の除外や閾値の変更は行っていない。
    ranges, names = merge_precise_coverage(COVERAGE_DATA, coverage_label)
    legacy_ranges, _ = legacy_merge(COVERAGE_DATA, coverage_label)
    legacy_covered = sum(1 for count in legacy_ranges.values() if count > 0)
    print('JS V8 legacy max-merge (参考・実行済み範囲を未実行と誤判定する旧方式): %d/%d (%.2f%%)' % (
        legacy_covered, len(legacy_ranges), 100.0 * legacy_covered / len(legacy_ranges) if legacy_ranges else 0.0), flush=True)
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
        COVERAGE_REPORT_ERRORS.append(str(e))
        print('COVERAGE_DETAIL_WARNING:', str(e), flush=True)
    return pct

def st(page): return page.evaluate('__aim.state()')
def tg(page): return page.evaluate('__aim.targets()')
# 2026-12-16: CIのソフトウェアWebGL描画負荷でrequestAnimationFrameが間引かれ、
# 実時間待機だけではゲーム内時計が進まず、開始/終了/モードのテストが誤って失敗していた。
# テスト時はアプリ本体のupdate(dt)を固定刻みで進め、実時間やGPU描画速度に依存しない。
def advance_game(page, seconds, step=0.05):
    page.evaluate("""([seconds,step]) => {
      let remaining=seconds;
      while(remaining>1e-9){
        const dt=Math.min(step,remaining);
        __aim.test.update(dt);
        remaining-=dt;
      }
      __aim.test.updateHUD();
    }""", [seconds,step])

def wait_phase(page, ph, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        reached = page.evaluate("""(phase) => {
          if(G.phase===phase)return true;
          for(let i=0;i<5;i++){
            __aim.test.update(.05);
            if(G.phase===phase)return true;
          }
          __aim.test.updateHUD();
          return G.phase===phase;
        }""", ph)
        if reached: return True
        page.wait_for_timeout(10)
    return st(page)['phase'] == ph

def wait_target(page, timeout=6):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = page.evaluate("""() => {
          if(G.targets.some(t=>t.st==='on'))return true;
          for(let i=0;i<5;i++){
            __aim.test.update(.05);
            if(G.targets.some(t=>t.st==='on'))return true;
          }
          __aim.test.updateHUD();
          return G.targets.some(t=>t.st==='on');
        }""")
        if found:
            ts = [t for t in tg(page) if t['st'] == 'on']
            if ts:return ts[0]
        page.wait_for_timeout(10)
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

# 2026-12-15: 1モジュール内の予期しない例外で後続モジュールを止めず、失敗を最後に一括報告する。
def run_module(name, fn):
    before = set(COVERAGE_CONTEXTS)
    try:
        fn()
    except Exception as e:
        detail = '%s: %s' % (type(e).__name__, e)
        print('MODULE ERROR: %s | %s' % (name, detail), flush=True)
        check('モジュール実行例外: ' + name, False, detail)
    finally:
        # Keep coverage from contexts opened before an exception, then close only
        # contexts owned by this module so later suites can execute independently.
        for key, ctx in list(COVERAGE_CONTEXTS.items()):
            if key not in before:
                close_ctx(ctx)

def run(playwright_browser):
    b = playwright_browser

    # ---- 1. 初期画面・開始遷移 ----
    ctx, p, errs, reqs = new_page(b)
    s = st(p)
    check('初期画面はメニュー表示でゲーム未開始', s['phase'] == 'menu' and p.is_visible('#menu') and not s['raf'])
    p.click('#btnSettings')
    check('設定に命中時爆発のON/OFF項目があり初期値はON', p.is_visible('#sHitExplosion') and p.is_checked('#sHitExplosion'))
    p.uncheck('#sHitExplosion')
    check('爆発OFF設定がブラウザ保存へ反映される', p.evaluate("JSON.parse(localStorage.getItem('aimtrainer.settings.v1')).hitExplosion") is False)
    p.check('#sHitExplosion')
    check('爆発ONへ戻せる', p.is_checked('#sHitExplosion'))
    p.click('#btnSettingsClose')
    check('初期画面にサイズ選択がなく、ほかの訓練条件を選べる', all(p.is_visible(i) for i in ['#modes', '#selTime', '#selMove', '#selFreq', '#selDiff']) and p.locator('#selSize').count() == 0)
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
    # 2026-12-15: 胴体命中テストは選択した標的だけを残し、別標的の頭部を誤って採点しない。
    if t:
        # 2026-12-16: ランダム生成位置が視野外になるケースで照準/射撃テストが不安定にならないよう、
        # 生成した実標的を中央20mの3D座標へ固定し、射撃判定だけを決定的に検証する。
        p.evaluate("""(id) => {
          G.targets = G.targets.filter(q => q.id === id);
          const q=G.targets[0],cam=cameraOpts(),point=Aim3D.pointFromScreen(W/2,H/2,20,cam);
          point[1]-=HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter;
          q.world3d.position=point;q.world3d.distance=20;
        }""", t['id'])
        t = [q for q in tg(p) if q['id'] == t['id']][0]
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
    check('人型標的の胴体中心射撃で命中し100点', s['hits'] == 1 and s['score'] - sc0 == 100, (s['hits'], s['score']))
    check('射撃演出: 命中判定とは独立して弾道トレーサーを生成する',
          p.evaluate('G.tracers.length>0'),p.evaluate('G.tracers.length'))
    tracerOrigins=p.evaluate("""() => {
      const names=['handgun','shotgun','sniper','assault','smg'],out={};
      for(const weapon of names){
        const cam={...cameraOpts(),weapon,ads:0};
        const p=Aim3D.projectPoint(Aim3D.muzzlePoint(cam),cam);
        out[weapon]={x:p.x,y:p.y,depth:p.depth};
      }
      return {centerX:W/2,weapons:out};
    }""")
    check('射撃演出: 武器別の銃口位置が射撃カメラ上に投影できる',
          all(q['x']>tracerOrigins['centerX'] and q['depth']>0 for q in tracerOrigins['weapons'].values()),tracerOrigins)
    poseBranches=p.evaluate("""() => {
      const saved={stats:G.stats,targets:G.targets,tracers:G.tracers,phase:G.phase,paused:G.paused,
        cool:G.cool,reloadT:G.reloadT,reloadDuration:G.reloadDuration,ads:G.ads,inspectT:G.inspectT,
        ammo:G.ammo,rec:G.rec,shake:G.shake,flash:G.flash,triggerHeld:G.triggerHeld,
        recoil:S.recoil,reload:S.reload,weapon:C.weapon,mode:C.mode};
      try{
        G.stats=newStats();G.targets=[];G.tracers=[];G.phase='running';G.paused=false;G.cool=0;
        G.reloadT=.5;G.reloadDuration=1;G.ads=.5;G.inspectT=.7;G.ammo=30;G.rec=.3;
        G.shake=0;G.flash=0;G.triggerHeld=false;S.recoil=true;S.reload=false;C.weapon='';C.mode='flick';
        const defaultWeapon=weaponInfo()===WEAPONS.assault,fired=fire(),trace=G.tracers[0];
        return {defaultWeapon,fired,created:!!trace,finite:!!trace&&[...trace.start,...trace.end].every(Number.isFinite)};
      }finally{
        G.stats=saved.stats;G.targets=saved.targets;G.tracers=saved.tracers;G.phase=saved.phase;G.paused=saved.paused;
        G.cool=saved.cool;G.reloadT=saved.reloadT;G.reloadDuration=saved.reloadDuration;G.ads=saved.ads;
        G.inspectT=saved.inspectT;G.ammo=saved.ammo;G.rec=saved.rec;G.shake=saved.shake;G.flash=saved.flash;
        G.triggerHeld=saved.triggerHeld;S.recoil=saved.recoil;S.reload=saved.reload;C.weapon=saved.weapon;C.mode=saved.mode;
      }
    }""")
    check('射撃演出: 反動・リロード中・武器確認中の各表示分岐も銃口位置へ反映する',
          poseBranches['defaultWeapon'] and poseBranches['fired'] and poseBranches['created'] and poseBranches['finite'],poseBranches)
    check('命中位置と標的中心の距離が記録される', len(s['errPx']) == 1 and s['errPx'][0] < 12, s['errPx'])
    hitState=st(p)
    check('命中時に実接触位置の3D爆発エフェクトが生成される', hitState.get('explosionCount',0)>0 and hitState.get('hitExplosionEnabled') is True, hitState)
    check('命中演出は照準判定後の得点・命中数を変更しない', s['hits']==1 and s['score']>0, {'hits':s['hits'],'score':s['score']})
    explosionRender=p.evaluate("""() => {const previous=G.explosions;G.explosions=[{position:[0,1,-12],life:.55,maxLife:.9,radius:1.0}];render();const draws=Aim3D.info().hitExplosionDraws;G.explosions=previous;return draws;}""")
    check('WebGLが命中爆発の3Dメッシュを描画する', explosionRender==1, explosionRender)
    disabledShot=p.evaluate("""() => {const saved={targets:G.targets,stats:G.stats,phase:G.phase,paused:G.paused,cool:G.cool,view:{...G.view},explosions:G.explosions,tracers:G.tracers,ammo:G.ammo,rec:G.rec,shake:G.shake,flash:G.flash,ads:G.ads,reloadT:G.reloadT,reloadDuration:G.reloadDuration,inspectT:G.inspectT,triggerHeld:G.triggerHeld,enabled:S.hitExplosion,mode:C.mode,weapon:C.weapon};try{G.targets=[];G.stats=newStats();G.phase='running';G.paused=false;G.cool=0;G.view.x=0;G.view.y=0;G.explosions=[];G.tracers=[];G.ads=0;G.reloadT=0;G.inspectT=0;G.triggerHeld=false;G.ammo=30;S.hitExplosion=false;C.mode='flick';C.weapon='sniper';const t=__make3DTestTarget(W/2,H/2,.08);G.targets=[t];const fired=fire();return {fired,hits:G.stats.hits,explosions:G.explosions.length};}finally{G.targets=saved.targets;G.stats=saved.stats;G.phase=saved.phase;G.paused=saved.paused;G.cool=saved.cool;G.view=saved.view;G.explosions=saved.explosions;G.tracers=saved.tracers;G.ammo=saved.ammo;G.rec=saved.rec;G.shake=saved.shake;G.flash=saved.flash;G.ads=saved.ads;G.reloadT=saved.reloadT;G.reloadDuration=saved.reloadDuration;G.inspectT=saved.inspectT;G.triggerHeld=saved.triggerHeld;S.hitExplosion=saved.enabled;C.mode=saved.mode;C.weapon=saved.weapon;}}""")
    check('爆発OFFでは命中しても爆発を生成しない', disabledShot['fired'] and disabledShot['hits']==1 and disabledShot['explosions']==0, disabledShot)
    p.wait_for_timeout(250)
    check('命中した標的が退場する', all(q['id'] != t['id'] for q in tg(p)))
    # 人型標的の頭部は胴体と独立して判定し、現行仕様の200点を加算する。
    t = p.evaluate("""() => {
      G.targets=[]; G.view.x=0; G.view.y=0; G.lastSpawn=null; G.cool=0;
      const q=__aim.test.spawnTarget({});
      if(q){q.st='on';q.a=1;}
      return q ? {id:q.id,head:humanRegions(q)[0]} : null;
    }""")
    check('人型標的の頭部領域を取得できる', t is not None and t['head']['part']=='head', t)
    if t:
        aim_at(p, t['head']['x'], t['head']['y'])
        sc0 = st(p)['stats']['score']; p.wait_for_timeout(120); p.evaluate('G.cool = 0')
        shoot(p)
        d = st(p)['stats']['score'] - sc0
        check('人型標的の頭部射撃で200点', d == 200, {'score':d,'head':t['head']})
    # ミス
    p.wait_for_timeout(150)
    sh0 = st(p)['stats']; aim_at(p, 30, 700); shoot(p)
    s = st(p)['stats']
    check('標的外はミスとして記録', s['misses'] == sh0['misses'] + 1 and s['shots'] == sh0['shots'] + 1 and s['score'] == sh0['score'])
    # 2026-12-15: 外周試験は足元アンカーでなく、描画される胴体中心と実際の胴体半幅を基準にする。
    p.evaluate("""() => {
      G.view.x=0; G.view.y=0; clampView();
      G.reloadT=0; G.cool=0; G.ammo=weaponInfo().mag; G.triggerHeld=false;
      const q=__make3DTestTarget(W/2,H/2,.055),cam=cameraOpts(),distance=q.world3d.distance;
      const body=humanRegions(q,cam).find(v=>v.part==='body');
      const desired={x:W/2+1.25*body.sx,y:H/2};
      const bodyCenter=Aim3D.pointFromScreen(desired.x,desired.y,distance,cam);
      bodyCenter[1]-=HUMAN_TARGET.height*HUMAN_TARGET.bodyCenter;
      q.world3d.position=bodyCenter; G.targets=[q]; window.__edgeTargetId=q.id;
    }""")
    ratio = p.evaluate("""() => {
      const q=G.targets.find(v=>v.id===window.__edgeTargetId);
      if(!q)return null;
      const body=humanRegions(q,cameraOpts()).find(v=>v.part==='body');
      const rendered={x:tx(q),y:ty(q)};
      return {ratio:Math.hypot(rendered.x-W/2,rendered.y-H/2)/body.sx,
              finite:Number.isFinite(rendered.x)&&Number.isFinite(rendered.y)};
    }""")
    m0 = st(p)['stats']['misses']
    p.evaluate('G.cool = 0')
    shoot(p)
    check('見た目の胴体輪郭の外側(1.25倍)はミス=描画と当たり判定が一致',
          ratio is not None and ratio['finite'] and ratio['ratio'] > 1.2 and st(p)['stats']['misses'] == m0 + 1,
          {'projection':ratio,'stats':st(p)['stats']})
    # ---- 人型3Dメッシュに沿った当たり判定（正面/斜め・近距離/遠距離） ----
    hitbox_probe = p.evaluate("""() => {
      const cases=[], player=cameraOpts().player||{};
      for(const yaw of [0,60]) for(const distance of [10,40]){
        const cam={...cameraOpts(),yaw,pitch:0};
        const info=Aim3D.cameraInfo(cam),eye=[player.x||0,(player.height||1.7)+(player.jumpY||0),7+(player.z||0)];
        const center=eye.map((v,i)=>v+info.direction[i]*distance);
        const right=[Math.cos(yaw*Math.PI/180),0,Math.sin(yaw*Math.PI/180)];
        const body={part:'body',position:center,rx:.16,ry:.39,rz:.09,yaw:0};
        const head={part:'head',position:center,radius:.10,yaw:0};
        const project=(point)=>Aim3D.projectPoint(point,cam);
        const rayAt=(point)=>{const q=project(point);return screenRay(q.x,q.y,cam);};
        const bodyCenterHit=rayEllipsoidDistance(rayAt(center),body);
        const bodyHalf=Math.sqrt((body.rx*Math.cos(yaw*Math.PI/180))**2+(body.rz*Math.sin(yaw*Math.PI/180))**2);
        const bodyOutside=center.map((v,i)=>v+right[i]*bodyHalf*1.12);
        const bodyOutsideHit=rayEllipsoidDistance(rayAt(bodyOutside),body);
        const headOutside=center.map((v,i)=>v+right[i]*head.radius*1.12);
        const headOutsideHit=rayEllipsoidDistance(rayAt(headOutside),head);
        const focal=W/(2*Math.tan(cam.fov*Math.PI/360));
        const legacyBodyHalf=body.rx*focal/distance,actualBodyHalf=bodyHalf*focal/distance;
        cases.push({yaw,distance,bodyCenterHit,bodyOutsideHit,headOutsideHit,
          legacyWouldAcceptOutside:yaw===60&&bodyHalf*1.12<legacyBodyHalf,
          actualNarrower:actualBodyHalf<legacyBodyHalf});
      }
      const noMotionPosition=Aim3D.pointFromScreen(W/2,H/2,20,cameraOpts());
      const noMotion={world3d:{position:noMotionPosition,distance:20,radius:3},a:1};
      return {cases,legacyNoMotionParts:humanRegions(noMotion).map(q=>q.part)};
    }""")
    check('人型3Dの頭・胴体判定が正面/斜め・近距離/遠距離で輪郭外へはみ出さない',
      len(hitbox_probe['cases']) == 4 and all(q['bodyCenterHit'] > 0 and q['bodyOutsideHit'] is None and q['headOutsideHit'] is None for q in hitbox_probe['cases']),
      hitbox_probe)
    oblique_cases = [q for q in hitbox_probe['cases'] if q['yaw'] == 60]
    check('斜め視点では実際の胴体横幅が旧画面楕円より縮小し、旧判定が拾う外側を除外する',
      len(oblique_cases) == 2 and all(q['legacyWouldAcceptOutside'] and q['actualNarrower'] and q['bodyOutsideHit'] is None for q in oblique_cases),
      oblique_cases)
    check('humanMotion未設定の標的も旧中心円ではなく頭・胴体の形状判定を使う',
      hitbox_probe['legacyNoMotionParts'] == ['head','body'], hitbox_probe['legacyNoMotionParts'])

    # 2026-12-14 09:00 JST: 射撃間隔中の入力は保留せず無視する仕様。先行入力を期待していた旧検証を置換。
    p.wait_for_timeout(200)
    sh0 = st(p)['stats']['shots']; aim_at(p, 30, 700)
    shoot(p); shoot(p)
    p.wait_for_timeout(80)
    check('射撃間隔中の2回目入力は受け付けず、先行入力として保留しない',
          st(p)['stats']['shots'] == sh0 + 1, st(p)['stats']['shots'] - sh0)
    # 反動
    p.wait_for_timeout(300)
    shoot(p)
    r0 = st(p)['rec']
    # 2026-12-16: 低FPSのCIで実時間sleepに依存せず、ゲーム内400msを固定刻みで進めて反動回復を検証する。
    advance_game(p, 0.4)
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
      const t = __aim.test.spawnTarget({pos:{x:W/2,y:H*.38},life:20}); t.st='on'; t.a=1; t.born=G.t;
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
    # 2026-12-16: 結果未生成時のNone参照で後続検証が例外終了しないよう、
    # セッション終了そのものを先に判定し、結果未生成自体を明示的な失敗として記録する。
    check('結果データが生成される', r is not None, r)
    check('命中+ミス=射撃数、命中率が正しい',
          r is not None and r['hits'] + r['misses'] == r['shots'] and
          (r['shots'] == 0 and r['acc'] == 0 or r['shots'] > 0 and abs(r['acc'] - r['hits'] / r['shots'] * 100) < 1e-6),
          r if r is not None else 'G.last is None')
    check('リザルトに主要項目が表示される',
          p.is_visible('#result') and all(k in p.inner_text('#rTable') for k in ['合計スコア', '命中数', '射撃数', '命中率', '平均反応時間', '平均命中誤差']))
    check('ループ停止(終了時にアニメーションループ停止)', not st(p)['raf'])
    check('履歴がlocalStorageに保存される', len(p.evaluate('__aim.loadHist()')) == 1)
    p.click('#btnRetry')
    check('再挑戦で再び開始', st(p)['phase'] == 'countdown' and not p.is_visible('#result'))
    check('2回目も正常にrunningへ', wait_phase(p, 'running', 12))
    check('2回目で標的が出現し統計がリセットされる', wait_target(p) is not None and st(p)['stats']['shots'] == 0)
    check('Escで中止→メニューへ戻れる', (p.keyboard.press('Escape') or True) and (p.click('#btnQuit') or True) and st(p)['phase'] == 'menu' and p.is_visible('#menu'))
    check('エラー・外部通信なし(1)', not errs and all(u.startswith('http://127.0.0.1:') or u.startswith('data:') or u.startswith('blob:') for u in reqs), (errs, [u for u in reqs if not u.startswith('file:')]))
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
        import test_drone
        import test_zombie
        import test_zombie_extras
        import test_coverage_paths
        import test_coverage_expansion
        import test_coverage_residual
        import test_coverage_complete
        import test_v8_coverage_merge
        # Browser-free unit checks of the coverage measurement itself (tests/v8_coverage.py).
        if which in ('all', 'coverage'): run_module('v8-coverage-merge', lambda: test_v8_coverage_merge.run(check))
        if which in ('all', 'core'): run_module('core', lambda: run(b))
        if which in ('all', 'modes'): run_module('modes', lambda: test_modes.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'edge'): run_module('edge', lambda: test_edge_cases.run(b, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'view'): run_module('view', lambda: test_view.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'internal'): run_module('internal', lambda: test_internal.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'drone'): run_module('drone', lambda: test_drone.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'zombie'): run_module('zombie', lambda: test_zombie.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'zombie'): run_module('zombie-extras', lambda: test_zombie_extras.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'coverage'): run_module('coverage-paths', lambda: test_coverage_paths.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'coverage'): run_module('coverage-expansion', lambda: test_coverage_expansion.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'coverage'): run_module('coverage-residual', lambda: test_coverage_residual.run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot))
        if which in ('all', 'coverage'): run_module('coverage-complete', lambda: test_coverage_complete.run(b, check, new_page, close_ctx))
        # Test modules must close their own contexts; the cleanup below is only a safety net.
        leaked_contexts = list(COVERAGE_CONTEXTS.values())
        check('各テストモジュールがブラウザコンテキストを明示的に閉じる', not leaked_contexts, len(leaked_contexts))
        # Preserve V8 data even when a future test accidentally leaks a context.
        for remaining_ctx in leaked_contexts:
            close_ctx(remaining_ctx)
        coverage_pct = coverage_report()
        check('V8カバレッジ計測セッションをすべて回収', not COVERAGE_ERRORS and not COVERAGE_SESSIONS,
              {'captureErrors': COVERAGE_ERRORS, 'openSessions': len(COVERAGE_SESSIONS)})
        check('V8 JavaScriptブロック／関数カバレッジ100%必須', abs(coverage_pct - 100.0) < 1e-9 and not COVERAGE_REPORT_ERRORS,
              {'coverage': coverage_pct, 'required': 100.0, 'reportErrors': COVERAGE_REPORT_ERRORS})
        b.close()
    bad = [r for r in RESULTS if not r[1]]
    print('\n===== %d/%d passed =====' % (len(RESULTS) - len(bad), len(RESULTS)))
    for r in bad: print('FAILED:', r[0], r[2])
    sys.exit(1 if bad else 0)
