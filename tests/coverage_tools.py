"""V8 カバレッジの集計ツール。

複数のブラウザコンテキストで取得した V8 の Precise Coverage を、
「バイト単位の和集合」で正しく統合する。

旧集計は (開始, 終了) オフセットが完全一致する範囲同士でしか最大値を取っていなかった。
V8 は親と同じ実行回数のブロックを出力しないため、別コンテキストで実行済みの範囲が
「未カバー」と誤判定されていた。ここでは各スクリプトの範囲を外側から内側へ塗り分け
（最も内側の範囲が優先）、コンテキスト間は OR で統合する。
"""
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# 状態値
UNDEFINED, UNCOVERED, COVERED = 0, 1, 2


def load_sources():
    """計測対象ソース(インライン script 本体と renderer3d.js)を返す。"""
    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as f:
        html = f.read()
    head, rest = html.split('<script>', 1)
    inline = rest.split('</script>', 1)[0]
    with open(os.path.join(ROOT, 'renderer3d.js'), encoding='utf-8') as f:
        renderer = f.read()
    # インライン script が始まる index.html 上の行番号(1 始まり)
    inline_base_line = head.count('\n') + 1
    return {'index.html': inline, 'renderer3d.js': renderer}, {'index.html': inline_base_line, 'renderer3d.js': 1}


def source_name(url):
    if url.endswith('renderer3d.js'):
        return 'renderer3d.js'
    if url.endswith('index.html'):
        return 'index.html'
    return None


def _paint(script, length):
    """1 つのスクリプトエントリを、最も内側の範囲が勝つ形で塗り分ける。"""
    flat = []
    for fn in script.get('functions', []):
        for r in fn.get('ranges', []):
            flat.append((r['startOffset'], r['endOffset'], r['count']))
    # 外側(開始が早く、終了が遅い)から先に塗る。同一範囲は元の順序(関数 → 内部ブロック)を保つ。
    flat.sort(key=lambda r: (r[0], -r[1]))
    state = bytearray(length)
    for start, end, count in flat:
        end = min(end, length)
        if end <= start:
            continue
        state[start:end] = bytes([COVERED if count > 0 else UNCOVERED]) * (end - start)
    return state, flat


def union_coverage(data, sources):
    """全スクリプトエントリの和集合カバレッジを返す。

    戻り値: (state, ranges)
      state[name]  : バイトごとの状態(0=範囲外, 1=未実行, 2=実行済み)
      ranges[name] : 出現した全ての (開始, 終了) の集合
    """
    state = {n: bytearray(len(s)) for n, s in sources.items()}
    ranges = {n: set() for n in sources}
    for script in data:
        name = source_name(script.get('url', ''))
        if name is None:
            continue
        painted, flat = _paint(script, len(sources[name]))
        merged = state[name]
        for i, v in enumerate(painted):
            if v > merged[i]:
                merged[i] = v
        for start, end, _ in flat:
            ranges[name].add((start, min(end, len(sources[name]))))
    return state, ranges


def resolve_exclusions(exclusions, sources):
    """除外定義を、ソース上のオフセット範囲へ解決する。

    定義は {'source', 'context', 'dead', 'reason'}。
      context : ソース内で一意に一致する文脈(周辺コード)
      dead    : context の中で到達しない部分(context 内で一意)
    範囲を最小限(dead の部分だけ)に絞ることで、他の未実行コードを隠さない。
    """
    resolved = []
    for ex in exclusions:
        src = sources[ex['source']]
        context, dead = ex['context'], ex['dead']
        if src.count(context) != 1:
            raise ValueError('除外定義の context が一意に特定できません(%d 件一致): %s | %r' % (src.count(context), ex['reason'], context[:70]))
        if context.count(dead) != 1:
            raise ValueError('除外定義の dead が context 内で一意ではありません(%d 件一致): %s | %r' % (context.count(dead), ex['reason'], dead))
        pos = src.index(context) + context.index(dead)
        resolved.append({**ex, 'start': pos, 'end': pos + len(dead)})
    return resolved


def analyze(data, exclusions=()):
    """カバレッジを集計して辞書で返す。"""
    sources, base_lines = load_sources()
    state, ranges = union_coverage(data, sources)
    resolved = resolve_exclusions(exclusions, sources)

    excluded = {n: bytearray(len(s)) for n, s in sources.items()}
    for ex in resolved:
        excluded[ex['source']][ex['start']:ex['end']] = b'\x01' * (ex['end'] - ex['start'])

    # 除外が実際に未実行コードを指しているか(実行済みコードを隠していないか)を確認する
    stale = []
    for ex in resolved:
        seg = state[ex['source']][ex['start']:ex['end']]
        if UNCOVERED not in seg:
            stale.append(ex)
        covered_bytes = sum(1 for v in seg if v == COVERED)
        ex['covered_bytes'] = covered_bytes

    # ブロック単位(範囲単位)の集計。範囲の先頭バイトが実行済みなら「カバー」。
    total = covered = 0
    excluded_blocks = 0
    uncovered_blocks = []
    for name in sources:
        for start, end in sorted(ranges[name]):
            if start >= len(sources[name]):
                continue
            if excluded[name][start]:
                excluded_blocks += 1
                continue
            total += 1
            if state[name][start] == COVERED:
                covered += 1
            else:
                uncovered_blocks.append((name, start, end))

    # バイト単位の未実行区間(連続領域)
    runs = []
    byte_total = byte_covered = 0
    for name, src in sources.items():
        st, ex = state[name], excluded[name]
        i, n = 0, len(src)
        while i < n:
            if st[i] == UNCOVERED and not ex[i]:
                j = i
                while j < n and st[j] == UNCOVERED and not ex[j]:
                    j += 1
                text = src[i:j]
                if text.strip():  # 空白だけの区間は実行対象ではない
                    line = base_lines[name] + src.count('\n', 0, i)
                    end_line = base_lines[name] + src.count('\n', 0, j)
                    runs.append((name, i, j, line, end_line, text))
                i = j
            else:
                i += 1
        for k in range(n):
            if st[k] and not ex[k] and src[k].strip():
                byte_total += 1
                if st[k] == COVERED:
                    byte_covered += 1

    pct = 100.0 * covered / total if total else 0.0
    return {
        'covered': covered, 'total': total, 'pct': pct,
        'byte_covered': byte_covered, 'byte_total': byte_total,
        'byte_pct': 100.0 * byte_covered / byte_total if byte_total else 0.0,
        'excluded_blocks': excluded_blocks,
        'uncovered_blocks': uncovered_blocks,
        'runs': runs,
        'stale_exclusions': stale,
        'exclusions': resolved,
    }


def print_report(result):
    print('JS V8 block/function coverage: %d/%d (%.2f%%)' % (result['covered'], result['total'], result['pct']), flush=True)
    print('JS V8 byte coverage (non-blank source chars): %d/%d (%.2f%%)' % (result['byte_covered'], result['byte_total'], result['byte_pct']), flush=True)
    print('EXCLUDED (到達不能コードとして集計対象外) blocks=%d definitions=%d' % (result['excluded_blocks'], len(result['exclusions'])), flush=True)
    for ex in result['exclusions']:
        print('  excluded %s [%d-%d] %s' % (ex['source'], ex['start'], ex['end'], ex['reason']), flush=True)
    print('UNCOVERED JS REGIONS (%d):' % len(result['runs']), flush=True)
    for name, a, b, line, end_line, text in result['runs']:
        one = ' '.join(text.split())
        if len(one) > 110:
            one = one[:107] + '...'
        print('  %s lines %d-%d offsets=%d-%d | %s' % (name, line, end_line, a, b, one), flush=True)
    for ex in result['stale_exclusions']:
        print('STALE_EXCLUSION (未実行コードを指していない): %s %s' % (ex['source'], ex['reason']), flush=True)
