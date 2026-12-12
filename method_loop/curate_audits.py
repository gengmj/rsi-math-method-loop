"""Build public projections of a private audit workspace. Never execute input scripts."""
import argparse
import csv
import io
import json
import math
import re
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DESK = "https://raw.githubusercontent.com/lizaixi01/paper-audit-desk/4860a17d5d3ac6025fc7b03c2f8641b391db4171"
ISSUE = re.compile(r"https://github\.com/lizaixi01/paper-audit-desk/issues/[1-9]\d*")
PRIVATE = re.compile(r"(?i)(?<![a-z])[a-z]:[\\/]|/(?:home|Users)/[^/\s]+|"
                     r"\borg-[a-zA-Z0-9_-]{8,}|(?:organization[_ -]?id|org[_ -]?id)\s*[\"\x27]?\s*[:=]\s*[\"\x27]?[a-z0-9_-]{6,}|"
                     r"(?:gh[pousr]_|github_pat_|sk-)[\w-]{16,}|"
                     r"(?:authorization\s*:\s*bearer|cookie\s*:|api[_-]?key\s*[:=])\s*['\"]?[\w+/=.%-]{8,}")
TOPICS = ("code", "seq", "graph", "nt", "alg", "other")
STATUS = ("pass", "fail", "untestable")
METRICS = ("steps", "total_tokens", "input_tokens", "output_tokens", "reasoning_tokens",
           "cache_read_tokens", "cache_write_tokens")
# Editorial abstractions; support counts below refer to matching kit papers, not failures.
PATTERNS = {
    "code": ("枚举码字并重建重量分布", "码字|重量|码重", "从生成关系构造去重后的码字，逐字计数非零坐标，再比较整个重量直方图。", "先固定域、维数和零字口径；不要把二元加法的抵消规律搬到非二元域。"),
    "seq": ("逐位计算周期统计", "序列|周期|移位", "先直接生成一个完整周期，再逐移位计算相关量，与推导值逐项比较。", "明确起始下标为 0 还是 1，以及末项是否与首项重复。"),
    "graph": ("从定义枚举小图", "枚举|图", "按顶点数构造小图，过滤假设后直接数目标结构，与公式独立对照。", "标记有向性、连通性和孤立点；不满足前提的图不得作为证据。"),
    "nt": ("在有限模型中直接重算", "枚举|有限|模", "按定义列出剩余类或有限环元素，逐项比较集合及其基数。", "区分整数等式与同余；运用除法前检查分母可逆。"),
    "alg": ("用穷举校准算法输出", "枚举|算法|实例", "在可穷举的输入上独立求可行解或最优值，与算法输出比对。", "单列空输入、最小规模与并列最优；小例通过不认证渐近复杂度。"),
    "other": ("用独立定义验证有限实例", "实例|计算|枚举", "把可计算条件拆成谓词，按原定义重算，并保存实际比较次数。", "AST 先筛空脚本；只有触发有效比较的实例才计入，结构检查不代替数学核验。"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid ledger or metadata number")
    return value


def metrics(row, keys):
    return {k: number(row[k]) for k in keys}


def patterns(kit, topics):
    cards = []
    for topic, (name, cue, procedure, boundary) in PATTERNS.items():
        rows = [x for x in kit if x["topic"] == topic and x["paper"] in topics]
        hits = sum(any(re.search(cue, str(e.get(k, ""))) for e in x["examples"]
                       for k in ("technique", "procedure", "boundary")) for x in rows)
        if not hits:
            raise ValueError("No kit support for " + topic)
        cards.append(dict(topic=topic, name=name, procedure=procedure, boundary=boundary,
                          corpus_papers=sum(t == topic for t in topics.values()),
                          kit_papers=len(rows), matching_kit_papers=hits))
    props = dict(topic={"enum": list(TOPICS)})
    for k in ("name", "procedure", "boundary"):
        props[k] = {"type": "string", "minLength": 1}
    for k in ("corpus_papers", "kit_papers", "matching_kit_papers"):
        props[k] = {"type": "integer", "minimum": 1}
    schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "array",
              "minItems": 6, "maxItems": 6, "items": {"type": "object", "properties": props,
              "required": list(props), "additionalProperties": False}}
    return cards, schema


def project(src, tasks):
    state = read(src / "state.json")["papers"]
    usage = read(src / "token_usage.json")
    kit = read(src / "paper-audit-method-kit/methods/library.json")["methods"]
    manifest, passed, ledger, topics = [], [], [], {}
    withheld = set()
    for file in sorted((src / "runs").glob("*/result.json")):
        result = read(file)
        pid = result["paper"]
        if pid != file.parent.name or not re.fullmatch(r"\d{4}\.\d{4,5}", pid):
            raise ValueError("Invalid paper identifier")
        state_row = state.get(pid, {})
        meta_file = file.with_name("meta.json")
        meta = read(meta_file) if meta_file.exists() else {}
        if meta and meta["paper"] != pid:
            raise ValueError("Mismatched run metadata")
        topic = state_row.get("topic") or tasks.get(pid, {}).get("topic") or "unknown"
        if topic not in (*TOPICS, "unknown"):
            raise ValueError("Invalid topic")
        topics[pid] = topic
        url = state_row.get("submit_url") or meta.get("submit_url") or None
        if url and not ISSUE.fullmatch(url):
            raise ValueError("Invalid submission link")
        claims = result["claims"]
        counts = Counter(c["status"] for c in claims)
        if not counts or counts.keys() - set(STATUS):
            raise ValueError("Invalid claim status")
        restricted = bool(counts["fail"])
        for claim in claims:
            if claim["status"] == "fail":
                for field in ("counterexample", "quote", "script"):
                    fragment = claim.get(field)
                    if isinstance(fragment, str) and len(fragment.strip()) >= 24:
                        withheld.add(fragment.strip())
        key = f"A{len(manifest)+1:03d}"
        row = dict(record=key, topic=topic, claim_counts={s: counts[s] for s in STATUS},
                   submit_url=url)
        if restricted:
            row["evidence_level"] = "clue_pending_lean_l0_l1"
        else:
            state_status = state_row.get("status", "unknown")
            if state_status not in ("submitted", "submit_rejected", "failed", "unknown", "skipped", "claimed"):
                raise ValueError("Unrecognized submission state")
            row["status"] = state_status
            level = "pass_verified" if counts["pass"] and meta.get("validation_passed") else (
                "pass_reported" if counts["pass"] else "untestable")
            citations = state_row.get("citations")
            if citations is None:
                citations = tasks.get(pid, {}).get("citations")
            row.update(paper=pid, title=result["title"], citations=None if citations is None else number(citations),
                       evidence_level=level)
        manifest.append(row)
        for n, claim in enumerate(claims, 1):
            if claim["status"] != "pass" or meta.get("validation_passed") is not True:
                continue
            item = dict(record=key, ordinal=n, status="pass", local_validation=meta.get("validation_passed"))
            if not restricted:
                item.update(paper=pid, label=claim["label"])
                if counts["pass"] == len(claims) and meta.get("validation_passed") is True:
                    item.update(instances_tested=claim["instances_tested"], script=claim["script"])
            passed.append(item)
        billed = usage["opencode"]["papers"].get(pid)
        if billed is not None:
            ledger.append(dict(record=key, **metrics(billed, ("sessions", *METRICS, "cost_usd"))))
        if not restricted:
            row.update(tokens=billed["total_tokens"] if billed else None,
                       cost_usd=billed["cost_usd"] if billed else None)
    # The live ledger includes jobs that have not produced any result yet.
    # Keep every billed session without inventing a manifest entry or disclosing a paper.
    pending = sorted(usage["opencode"]["papers"].keys() - topics.keys())
    for i, pid in enumerate(pending, 1):
        ledger.append(dict(record=f"P{i:03d}", **metrics(usage["opencode"]["papers"][pid],
                                                        ("sessions", *METRICS, "cost_usd"))))
    oc = metrics(usage["opencode"]["summary"], ("paper_count", "sessions", *METRICS, "cost_usd"))
    agy = metrics(usage["agy"]["summary"], ("conversations", "steps", "total_tokens", "input_tokens",
                                            "cache_read_tokens", "output_tokens"))
    # Verify all engines in the private dashboard while keeping the public
    # projection scoped to OpenCode + AGY.
    source_total = metrics(usage["combined"], (*METRICS, "opencode_cost_usd"))
    extra = [metrics(usage[name]["summary"], METRICS)
             for name in ("opencode_lean", "workbuddy", "codex") if name in usage]
    extra_oc_cost = (metrics(usage["opencode_lean"]["summary"], ("cost_usd",))["cost_usd"]
                     if "opencode_lean" in usage else 0.0)
    combined = {k: oc[k] + agy.get(k, 0) for k in METRICS}
    combined["opencode_cost_usd"] = oc["cost_usd"]
    if oc["paper_count"] != len(ledger) or any(
        not math.isclose(sum(r[k] for r in ledger), oc[k], abs_tol=0.000001)
        for k in ledger[0] if k != "record"
    ) or any(
        source_total[k] != combined[k] + sum(e[k] for e in extra) for k in METRICS
    ) or not math.isclose(
        source_total["opencode_cost_usd"], oc["cost_usd"] + extra_oc_cost, abs_tol=0.000001
    ):
        raise ValueError("Ledger totals do not reconcile")
    cards, schema = patterns(kit, topics)
    output = {"audits/manifest.json": manifest, "audits/verified_pass_claims.json": passed,
            "audits/token_cost_summary.json": dict(opencode=oc, agy=dict(**agy, cost_usd=None),
                                                  combined=combined, papers=ledger),
            "methods/audit_patterns.json": cards, "methods/audit_patterns_schema.json": schema}
    public = "\n".join(strings(output))
    if any(fragment in public for fragment in withheld):
        raise ValueError("Withheld claim content overlaps the public projection")
    return output


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def render(data):
    for name, obj in data.items():
        if any(PRIVATE.search(s) for s in strings(obj)):
            raise ValueError("Private material detected in " + name)
    files = {p: (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
             for p, obj in data.items()}
    rows = data["audits/token_cost_summary.json"]["papers"]
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    files["audits/token_cost_summary.csv"] = buf.getvalue().encode("utf-8-sig")
    return files


def curated_files(source, offline):
    cached = next((p for p in (source / "data/tasks.json", source / "tasks.json")
                   if p.exists()), None)
    tasks = []
    if cached:
        tasks = read(cached)
    elif not offline:
        try:
            with urlopen(DESK + "/data/tasks.json", timeout=15) as response:
                tasks = json.load(response)
        except OSError:
            pass  # Missing topics remain unknown.
    return render(project(source, {r["id"]: r for r in tasks}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--offline", action="store_true", help="Use only cached tasks metadata")
    args = parser.parse_args()
    files = curated_files(args.source_dir, args.offline)
    for name, content in files.items():
        target = ROOT / name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(content)
    print(f"Generated {len(files)} public files.")


if __name__ == "__main__":
    main()

