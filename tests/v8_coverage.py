"""Merge Chrome DevTools precise (block) coverage taken from several browser contexts.

Why this module exists
----------------------
V8 block coverage only *emits* a nested range when its execution count differs from the
count of the range that encloses it.  A range that is executed exactly as often as its
parent is simply omitted from the report.

The suite runs many independent browser contexts.  If context A takes the "early return"
side of a branch, V8 reports the other side as an explicit range with ``count == 0``.  If
context B takes the other side, that same range is *absent* from B's report (it inherits
the parent's non-zero count).  A plain ``max(count)`` over the ranges that happen to be
present therefore keeps the 0 from context A and wrongly reports code that B executed as
uncovered.

``merge_precise_coverage`` resolves every range in every context with V8's inheritance
rule (an absent range has the count of the innermost enclosing range of the same
function) before taking the maximum across contexts.  It never ignores, excludes or
rewrites any range: a range is covered only if some context really executed it.
``legacy_merge`` keeps the previous behaviour for side-by-side reporting.
"""


def _function_key(label, function):
    first = function['ranges'][0]
    return (label, first['startOffset'], first['endOffset'])


def legacy_merge(scripts, label_of):
    """Previous behaviour: maximum count over the ranges that are present."""
    ranges, names = {}, {}
    for script in scripts:
        label = label_of(script)
        if label is None:
            continue
        for function in script.get('functions', []):
            for r in function.get('ranges', []):
                key = (label, r['startOffset'], r['endOffset'])
                ranges[key] = max(r['count'], ranges.get(key, 0))
                names[key] = function.get('functionName') or '<anonymous>'
    return ranges, names


def _effective_count(entries, start, end):
    """Count of range (start, end) inside one function report, applying V8 inheritance."""
    exact = None
    enclosing = None
    for a, b, count in entries:
        if a == start and b == end:
            exact = count if exact is None else max(exact, count)
        elif a <= start and b >= end and (enclosing is None or (b - a) < (enclosing[1] - enclosing[0])):
            enclosing = (a, b, count)
    if exact is not None:
        return exact
    return enclosing[2] if enclosing else 0


def merge_precise_coverage(scripts, label_of):
    """Return ({(label, start, end): count}, {(label, start, end): function name}).

    ``scripts`` is the concatenated ``result`` of ``Profiler.takePreciseCoverage`` from every
    context; ``label_of(script)`` returns the source label or ``None`` to skip a script.
    """
    names = {}
    known = {}      # function key -> set of (start, end) seen in any context
    contexts = []   # one {function key: [(start, end, count), ...]} per reported script
    for script in scripts:
        label = label_of(script)
        if label is None:
            continue
        per_function = {}
        for function in script.get('functions', []):
            if not function.get('ranges'):
                continue
            fkey = _function_key(label, function)
            entries = [(r['startOffset'], r['endOffset'], r['count']) for r in function['ranges']]
            per_function.setdefault(fkey, []).extend(entries)
            known.setdefault(fkey, set()).update((a, b) for a, b, _ in entries)
            for a, b, _ in entries:
                names[(label, a, b)] = function.get('functionName') or '<anonymous>'
        contexts.append(per_function)
    ranges = {}
    for fkey, spans in known.items():
        for start, end in spans:
            best = 0
            for per_function in contexts:
                entries = per_function.get(fkey)
                if entries is not None:
                    best = max(best, _effective_count(entries, start, end))
            key = (fkey[0], start, end)
            ranges[key] = max(best, ranges.get(key, 0))
    return ranges, names
