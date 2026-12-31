"""Public aggregates. Negative change means lower consumption."""
from statistics import mean, median, quantiles

from .curate_audits import ROOT, read, number
from .registry import summarize_card_telemetry

KEYS = ("steps", "tokens", "seconds", "usd")
START, END = "<!-- AUTO_METRICS_START -->", "<!-- AUTO_METRICS_END -->"


def changes(base, values):
    return {k: (100 * (v / base[k] - 1) if base[k] and v is not None else None)
            for k, v in values.items()}


def row(label, n, values, micro=False, **extra):
    scale = (1, 1000 if micro else 1, 1, 1)
    digits = (1, 1 if micro else 0, 1, 4)
    displayed = {k: None if values[k] is None else round(values[k] / s, d)
                 for k, s, d in zip(KEYS, scale, digits)}
    cells = {k: '—' if displayed[k] is None else f'{displayed[k]:,.{d}f}'
             for k, d in zip(KEYS, digits)}
    for k, prefix, suffix in [('usd', '$', ''), ('tokens', '', 'K' if micro else ''), ('seconds', '', 's')]:
        if displayed[k] is not None:
            cells[k] = prefix + cells[k] + suffix
    return dict(label=label, n=n, values=values, displayed=displayed, cells=cells, **extra)


def micro_rows():
    records = read(ROOT / "experiments/round1_mvp/results.json")["records"]
    rows = []
    for group, label in zip(("G0", "G1", "G2"), ("直接 Agent", "加定理库", "再加方法卡和快筛")):
        rs = [r for r in records if r["group"] == group]
        vals = dict(steps=mean(r['tokens']['steps'] for r in rs),
                    tokens=sum(r['tokens']['total_tokens'] for r in rs),
                    seconds=mean(r['elapsed_sec'] for r in rs),
                    usd=sum(r['tokens']['cost_usd'] for r in rs))
        r = row(group + " · " + label, len(rs), vals, True, group=group,
                passed=sum(r['verified']['passed'] is True for r in rs))
        r['savings'] = changes(rows[0]['displayed'], r['displayed']) if rows else {}
        r['raw_savings'] = changes(rows[0]['values'], vals) if rows else {}
        rows.append(r)
    return rows


def duration_fence(values):
    """Linear-interpolated quartiles of positive durations, as in the audit chart."""
    if not values:
        return 0
    q1, mid, q3 = quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
    fence = max(q3 + 3 * (q3 - q1), mid * 4, q3 * 2.5)
    return min(1200, fence) if q3 <= 400 else fence


def comparison(src):
    billing = read(src / 'token_usage.json')['opencode']['papers']
    groups = [[], []]
    for path in (src / 'runs').glob('*/result.json'):
        mp = path.with_name('meta.json')
        meta = read(mp) if mp.exists() else {}
        enabled = meta.get('method_loop_used', False)
        if type(enabled) is not bool:
            raise ValueError("Invalid method attribution")
        bill = billing.get(path.parent.name, {}) if meta.get('runner', 'opencode') == 'opencode' else {}
        sec = meta.get('elapsed_sec')
        estimated = False
        if sec is None and bill.get('first_ts') and bill.get('last_ts', 0) >= bill['first_ts']:
            sec = (bill['last_ts'] - bill['first_ts']) / 1000
            estimated = True
        groups[enabled].append((dict(steps=bill.get('steps'), tokens=bill.get('total_tokens'),
                                     seconds=sec, usd=bill.get('cost_usd')), estimated))
    positive = [number(v["seconds"]) for group in groups for v, _ in group
                if v["seconds"] is not None and number(v["seconds"]) > 0]
    fence = duration_fence(positive)
    real = []
    for label, items in zip(('基线组（未启用或无记录）', '方法库优化组（方法卡 + AST 防空跑）'), groups):
        samples = {k: [number(v[k]) for v, _ in items if v[k] is not None] for k in KEYS}
        durations = samples["seconds"]
        samples["seconds"] = [x for x in durations if 0 < x <= fence]
        vals = {k: mean(xs) if xs else None for k, xs in samples.items()}
        r = row(label, len(items), vals, coverage={k: len(v) for k, v in samples.items()},
                duration_outliers_excluded=sum(x > fence for x in durations),
                median_seconds=median(samples["seconds"]) if samples["seconds"] else None,
                duration_upper_fence=fence or None,
                ledger_time_count=sum(est and 0 < v["seconds"] <= fence for v, est in items))
        r['savings'] = changes(real[0]['values'], vals) if real else {}
        real.append(r)
    return dict(round1_mvp=micro_rows(), real_audit=real)


def markdown(data):
    lines = [START, '', '| 配置 | 内核通过 | 平均步数 | 总 Token | 秒/题 | 费用（USD） |',
             '|---|---:|---:|---:|---:|---:|']
    for section in ('round1_mvp', 'real_audit'):
        if section == 'real_audit':
            lines += ['', '百分比为相对 G0 的变化，按表中显示精度计算；未舍入值的变化见 [JSON](audits/optimization_comparison.json)。',
                      '', '### 真实论文的审计结果：接入方法库前后', '',
                      '| 配置 | 篇数 | 平均步数 | 篇均 Token | 篇均耗时（秒） | 篇均费用（USD） |',
                      '|---|---:|---:|---:|---:|---:|']
        for r in data[section]:
            count = str(r['n'])+' 篇' if r['n'] else '0 篇（待新版批次运行后自动填入）'
            if section == 'round1_mvp':
                count = f"{r['passed']}/{r['n']} ({100*r['passed']/r['n']:.0f}%)"
            cells = [r['label'], count]
            for k in KEYS:
                cell = r['cells'][k]
                pct = r['savings'].get(k)
                if pct is not None:
                    cell += f' ({pct:+.1f}%)'
                if r.get('group') == 'G2':
                    cell = '**' + cell + '**'
                cells.append(cell)
            lines.append('| ' + ' | '.join(cells) + ' |')
    lines += ['', '按有记录的篇目分别取均值；步数、Token、费用仅计 OpenCode。耗时优先采用实测，旧记录使用账本首末时间差。'
              '耗时均值排除非正值及超过全样本稳健上界的记录；各组剔除数、中位数和有效篇数见 JSON；两组差异不等于方法库的因果收益。']
    telemetry = summarize_card_telemetry()
    hits = sum(card["hits"] for card in telemetry["cards"])
    lines += ['', f"当前方法库的 `card-telemetry` 覆盖 **{telemetry['tracked_cards']}/{telemetry['total_cards']}"
              f"** 张证明卡，共 {hits} 次卡片命中。命中次数按卡片累计，不代表独立任务数。", '', END]
    return '\n'.join(lines)


def update_readme(s, data):
    if s.count(START) != 1 or s.count(END) != 1 or s.index(END) < s.index(START):
        raise ValueError("Invalid README metrics anchors")
    return s[:s.index(START)] + markdown(data) + s[s.index(END)+len(END):]
