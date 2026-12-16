"""Browser-free checks for tests/v8_coverage.py (the multi-context V8 coverage merge).

The fixture is real ``Profiler.takePreciseCoverage`` output (Chrome 158) of this page,
executed in two separate browser contexts:

    function f(x){ if(x){ return 'early'; } return 'late'; }
    function g(x){ const y = x || 5; return x ? y : -y; }
    function h(x){ try { if(x) throw new Error('e'); return 1; } catch(e){ return 2; } }
    function never(){ return 42; }
    window.run = (mode) => { if(mode==='A'){ f(true); g(1); h(true);} else { f(false); g(0); h(false);} };

Context A runs run('A'); context B runs run('B').  Together they execute every block
except never(), which is the only block that may be reported as uncovered.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v8_coverage import legacy_merge, merge_precise_coverage  # noqa: E402


def _fn(name, *ranges):
    return {'functionName': name, 'ranges': [{'startOffset': a, 'endOffset': b, 'count': c} for a, b, c in ranges]}


CONTEXT_A = {'url': 'file:///probe.html', 'functions': [
    _fn('', (0, 474, 1)),
    _fn('f', (1, 57, 1), (40, 56, 0)),
    _fn('g', (104, 157, 1), (131, 135, 0), (150, 154, 0)),
    _fn('h', (192, 276, 1), (240, 253, 0)),
    _fn('never', (277, 307, 0)),
    _fn('window.run', (384, 472, 1), (436, 470, 0)),
]}
CONTEXT_B = {'url': 'file:///probe.html', 'functions': [
    _fn('', (0, 474, 1)),
    _fn('f', (1, 57, 1), (21, 40, 0)),
    _fn('g', (104, 157, 1), (146, 149, 0)),
    _fn('h', (192, 276, 1), (219, 240, 0), (253, 274, 0)),
    _fn('never', (277, 307, 0)),
    _fn('window.run', (384, 472, 1), (410, 436, 0)),
]}
LABEL = lambda script: 'probe.html' if script['url'].endswith('probe.html') else None  # noqa: E731


def run(check):
    scripts = [CONTEXT_A, CONTEXT_B]
    merged, names = merge_precise_coverage(scripts, LABEL)
    legacy, _ = legacy_merge(scripts, LABEL)
    uncovered = sorted(k for k, v in merged.items() if v == 0)
    legacy_uncovered = sorted(k for k, v in legacy.items() if v == 0)

    check('V8マージ: 別コンテキストが実行した範囲は未実行にならない（f/g/h/run）',
          not any(names[k] in ('f', 'g', 'h', 'window.run', '') for k in uncovered), uncovered)
    check('V8マージ: どのコンテキストも実行していない範囲（never）は未実行のまま残る',
          uncovered == [('probe.html', 277, 307)], uncovered)
    check('V8マージ: 旧max方式は実行済み範囲を未実行と誤判定する（修正前の挙動を再現）',
          ('probe.html', 40, 56) in legacy_uncovered and ('probe.html', 21, 40) in legacy_uncovered, legacy_uncovered)
    check('V8マージ: 実行回数0の範囲を片方のコンテキストだけが出力しても、もう一方が実行していれば実行済み',
          merged[('probe.html', 40, 56)] > 0 and merged[('probe.html', 21, 40)] > 0)

    only_a, _ = merge_precise_coverage([CONTEXT_A], LABEL)
    check('V8マージ: 単一コンテキストでは未実行側の範囲を実行済みにしない',
          only_a[('probe.html', 40, 56)] == 0 and only_a[('probe.html', 150, 154)] == 0 and only_a[('probe.html', 436, 470)] == 0)

    skipped, _ = merge_precise_coverage([{'url': 'https://example.com/other.js', 'functions': [_fn('x', (0, 5, 0))]}], LABEL)
    check('V8マージ: 計測対象外のスクリプトは集計に含めない', skipped == {})

    # A function that was never reported by a context must not be treated as executed by it.
    sparse_a = {'url': 'file:///probe.html', 'functions': [_fn('f', (1, 57, 0))]}
    sparse, _ = merge_precise_coverage([sparse_a], LABEL)
    check('V8マージ: 関数全体が未実行のコンテキストだけなら実行済みにならない', sparse[('probe.html', 1, 57)] == 0)


if __name__ == '__main__':
    results = []

    def _check(name, cond, info=''):
        results.append((name, bool(cond)))
        print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(info)) if (info != '' and not cond) else ''))

    run(_check)
    failed = [n for n, ok in results if not ok]
    print('%d/%d passed' % (len(results) - len(failed), len(results)))
    sys.exit(1 if failed else 0)
