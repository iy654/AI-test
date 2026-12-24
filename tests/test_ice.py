"""ミニゲーム「氷の床」の回帰テスト。実行: python tests/test_ice.py"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

URL = (pathlib.Path(__file__).resolve().parent.parent / 'index.html').as_uri()
fails = []


def check(name, cond, info=''):
    print(('OK  ' if cond else 'NG  ') + name + ('' if cond else '  ' + str(info)))
    if not cond:
        fails.append(name)


# ページ内で幅優先探索して最短手数を求め直す
SOLVE = """() => IceGame.STAGES.map(s => {
  const key = b => b.map(p => p[0] + ',' + p[1]).sort().join(' ');
  let layer = [IceGame.startBoxes(s)];
  const seen = new Set([key(layer[0])]);
  for (let n = 1; layer.length && n <= s.par; n++) {
    const next = [];
    for (const boxes of layer) for (let i = 0; i < boxes.length; i++) for (let d = 0; d < 4; d++) {
      const r = IceGame.slide(s, boxes, i, d);
      if (r.fail || !r.moved || seen.has(key(r.boxes))) continue;
      if (IceGame.cleared(s, r.boxes)) return n;
      seen.add(key(r.boxes)); next.push(r.boxes);
    }
    layer = next;
  }
  return null;
})"""

REPLAY = """() => IceGame.STAGES.map(s => {
  let boxes = IceGame.startBoxes(s);
  for (const [x, y, d] of s.answer) {
    const r = IceGame.slide(s, boxes, boxes.findIndex(b => b[0] === x && b[1] === y), d);
    if (r.fail || !r.moved) return false;
    boxes = r.boxes;
  }
  return s.answer.length === s.par && IceGame.cleared(s, boxes);
})"""


def click_move(page, x, y, d):
    """(x,y) の箱の、向き d の矢印ボタンを押す。"""
    box = page.locator('#igCanvas').bounding_box()
    k = min(box['width'] / 560, box['height'] / 392)
    dx, dy = [(0, -1), (1, 0), (0, 1), (-1, 0)][d]
    px = (x + 0.5 + dx * 0.72) * 56
    py = (y + 0.5 + dy * 0.72) * 56
    page.mouse.click(box['x'] + (box['width'] - 560 * k) / 2 + px * k,
                     box['y'] + (box['height'] - 392 * k) / 2 + py * k)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 720})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)

    stages = page.evaluate('IceGame.STAGES')
    check('全40ステージ', len(stages) == 40, len(stages))
    check('盤面は10x7', all(len(s['map']) == 7 and all(len(r) == 10 for r in s['map']) for s in stages))
    check('箱とゴールが同数', all(''.join(s['map']).count('B') == ''.join(s['map']).count('G') > 0 for s in stages))
    levels = [s['level'] for s in stages]
    check('難易度はページ内で下がらず1〜5', all(levels[i:i + 20] == sorted(levels[i:i + 20]) for i in (0, 20)) and min(levels) == 1 and max(levels) == 5, levels)
    pars = page.evaluate(SOLVE)
    check('parは最短手数', pars == [s['par'] for s in stages], pars)
    replay = page.evaluate(REPLAY)
    check('答えで全ステージをクリアできる', all(replay), replay)

    got = page.evaluate('[0, 1, 2, 3, 4].map(n => IceGame.starsFor({par: 5}, 5 + n))')
    check('星の基準は+1手まで3、+3手まで2', got == [3, 3, 2, 2, 1], got)

    page.click('#btnMini')
    page.click('#mgOpenIce')
    check('ステージ1だけ開放', page.locator('#igGrid button:not(:disabled)').count() == 1)
    page.click('#igPageNext')
    check('2ページ目は21〜40', page.locator('#igGrid button').count() == 20 and page.locator('#igGrid button[data-stage="20"]').count() == 1)
    page.click('#igPagePrev')
    page.click('#igGrid button[data-stage="0"]')
    for x, y, d in stages[0]['answer']:
        click_move(page, x, y, d)
    page.wait_for_selector('#igResult:not(.hidden)')
    check('クリックでクリアできる', page.inner_text('#igResultTitle') == 'クリア！', page.inner_text('#igResultText'))
    check('星3を保存', page.evaluate("JSON.parse(localStorage.getItem(IceGame.KEY))[0]") == 3)
    page.click('#igNext')
    check('次のステージへ進む', 'ステージ 2' in page.inner_text('#igTitle'))
    x, y, d = stages[1]['answer'][0]
    click_move(page, x, y, d)
    page.wait_for_timeout(1500)
    page.keyboard.press('z')
    check('Zで1手戻る', page.inner_text('#igMoves').startswith('手数 0 '), page.inner_text('#igMoves'))
    page.click('#igAnswer')
    page.wait_for_function("document.getElementById('igMsg').textContent.includes('手本はここまで')", timeout=20000)
    check('手本では星が付かない', page.evaluate("JSON.parse(localStorage.getItem(IceGame.KEY))[1]") == 0)
    page.keyboard.press('Escape')
    check('Escでステージ選択へ', page.is_visible('#iceStages'))
    page.keyboard.press('Escape')
    check('Escで一覧へ', page.is_visible('#miniList') and not page.is_visible('#iceStages'))
    page.click('#mgOpenReflect')
    check('反射ゲームも開ける', page.is_visible('#miniStages') and not page.is_visible('#miniList'))
    check('JSエラーなし', not errors, errors)
    browser.close()

print('NG: %d' % len(fails) if fails else 'すべて成功')
sys.exit(1 if fails else 0)
