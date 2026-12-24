"""ミニゲーム「順番おぼえ射撃」の回帰テスト。実行: python tests/test_seq.py"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

URL = (pathlib.Path(__file__).resolve().parent.parent / 'index.html').as_uri()
fails = []


def check(name, cond, info=''):
    print(('OK  ' if cond else 'NG  ') + name + ('' if cond else '  ' + str(info)))
    if not cond:
        fails.append(name)


def state(page):
    return page.evaluate('SeqGame.state()')


def wait_input(page):
    page.wait_for_function("SeqGame.state().phase === 'input'", timeout=90000)


def shoot(page, i):
    """的 i に照準を合わせて左クリックする。"""
    page.mouse.move(640, 360)  # 先にマウスを置く。あとで動くと視点がずれる
    # 端の的を向いたままだと反対側の端の的が画面外になり、狙えない。毎回正面に戻してから狙う。
    page.evaluate('i => { __aim.G.view.x = 0; __aim.G.view.y = 0; const t = __aim.targets()[i]; __aim.lookAt(t.x, t.y); }', i)
    page.mouse.click(640, 360)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 720})
    # テストではマウスを固定しない（固定の解除が一時停止になるため）
    page.add_init_script('window.__aimTestMode = true')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)

    stages = page.evaluate('SeqGame.STAGES')
    check('全20ステージ', len(stages) == 20, len(stages))
    goals = [s['goal'] for s in stages]
    check('覚える数は減らない', goals == sorted(goals), goals)
    check('星はミス0回で3、3回で0', page.evaluate('[0, 1, 2, 3].map(SeqGame.starsFor)') == [3, 2, 1, 0])

    page.click('#btnMini')
    page.click('#mgOpenSeq')
    check('ステージ1だけ開放', page.locator('#sqGrid button:not(:disabled)').count() == 1)
    page.click('#sqGrid button[data-stage="0"]')
    wait_input(page)
    check('的は6体', len(page.evaluate('__aim.targets()')) == 6)

    # 端から端へ続けて狙っても、指定した的に照準が合う
    for i in (0, 5, 0):
        shoot_aim = page.evaluate('''i => { __aim.G.view.x = 0; __aim.G.view.y = 0; const t = __aim.targets()[i]; __aim.lookAt(t.x, t.y);
          const hit = __aim.test.trackingContact(__aim.G.targets[i]); return !!hit; }''', i)
        check('端の的%dに照準が合う' % i, shoot_aim)

    # 1回まちがえると同じ順番をもう一度見る
    seq = state(page)['seq']
    shoot(page, (seq[0] + 1) % 6)
    check('まちがいを数える', state(page)['miss'] == 1, state(page))
    wait_input(page)
    check('同じ順番を見せ直す', state(page)['seq'] == seq and state(page)['pos'] == 0)

    while state(page)['phase'] != 'over':
        wait_input(page)
        s = state(page)
        for i in s['seq']:
            shoot(page, i)
    check('順番どおり撃つとクリア', page.inner_text('#sqResultTitle') == 'クリア！', page.inner_text('#sqResultText'))
    check('ミス1回は星2', page.evaluate('JSON.parse(localStorage.getItem(SeqGame.KEY))[0]') == 2)

    page.click('#sqNext')
    check('次のステージへ進む', state(page)['stage'] == 1)
    page.keyboard.press('Escape')
    check('Escで一時停止', page.is_visible('#sqPause') and state(page)['paused'])
    page.click('#sqQuit')
    check('ステージ選択へ戻る', page.is_visible('#sqStages') and not page.is_visible('#menu'))
    check('ステージ2が開放', page.locator('#sqGrid button:not(:disabled)').count() == 2)
    page.keyboard.press('Escape')
    check('Escで一覧へ', page.is_visible('#miniList') and not page.is_visible('#sqStages'))
    page.click('#mgBackMenu')
    page.click('#btnStart')
    check('本体の訓練を開始できる', page.evaluate('__aim.state().phase') == 'countdown')
    check('JSエラーなし', not errors, errors)
    browser.close()

print('NG: %d' % len(fails) if fails else 'すべて成功')
sys.exit(1 if fails else 0)
