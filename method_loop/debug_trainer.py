"""Project private artifact histories onto fixed public vocabularies."""
from collections import Counter
import io
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from jsonschema import validate
from . import cards, registry
from .sync_lock import acquire

RF = "review_fidelity_cards"
RATE_LIMIT = re.compile(r"rate limit reached|tokens per min|\bTPM\b|\b429\b|too many requests", re.I)


# Additional checks for a defect class observed on a rejected-to-approved trajectory.
REVISION_CHECK = {
    "isolated_arithmetic":"核对删去特定数值后，参数化结论是否仍有内容。",
    "missing_definitions":"沿结论逐层检查每个符号是否引用对应定义。",
    "quantifier_mismatch":"对照绑定顺序，分别检验最小指标和空域。",
    "incomplete_witness":"把同一个见证代回全部前提。",
    "skipped_core_theorems":"逐项勾对主定理各分支与声明列表。",
    "convention_drift":"在一个非对称例子上复核方向和符号。",
    "junk_values":"把退化输入代回前提，检查能否排除伪解。",
}


def _rows():
    return cards._read(cards.METHODS / (RF + ".json"))


def _rank(rows, text):
    text = text.casefold()
    return sorted(((sum(k.casefold() in text for k in row["keywords"]), row) for row in rows),
                  key=lambda pair: -pair[0])


def review_ids(issues):
    return [r["id"] for n, r in _rank(_rows(), str(issues)) if n]


def retrieve_debug_context(action, query_text, compiler_errors="", review_issues=""):
    query = " ".join(map(str, (query_text, compiler_errors, review_issues)))
    models = cards.retrieve_formalisation_cards(query)
    if not models and action == "formalise":
        pool = cards._read(cards.METHODS/(cards.FM+".json"))
        # Prefer a known model for this paper, otherwise a generic boundary check.
        models = sorted(pool,key=lambda r:(r["paper"] not in query,r["domain"]!="other",len(r["mathlib_symbols"]),r["id"]))[:1]
    ranked = _rank(_rows(), str(review_issues) if review_issues else query)
    fidelity = [r for n, r in ranked if n or action == "formalise"][:3]
    return dict(formalisation_cards=models,
                review_fidelity_cards=fidelity,
                error_fix_cards=cards.retrieve_error_fix_cards(query, str(compiler_errors)),
                method_cards=registry.retrieve_dual_entry(query,methods_file=cards.METHODS/"library.json")["methods"])


def train_debug_layer(submissions_dir, output_stats_path=None):
    root = Path(submissions_dir)
    if not root.is_dir():
        raise ValueError("Missing submissions directory")
    # Serialize updates to the shared public banks without writing to the source.
    with acquire(cards.METHODS.parent / ".training.lock", blocking=True):
        return _train(root, Path(output_stats_path) if output_stats_path else
                      cards.METHODS.parent / "audits" / "debug_layer_stats.json")


def _train(root, output):
    cards.backfill_from_submissions(root)
    registry.sync_card_telemetry_from_submissions(root, methods_file=cards.METHODS / "library.json")
    categories, coverage, diagnoses = Counter(), Counter(), Counter()
    stats = dict(samples=0, compiled=0, review_rejected=0, repaired_approved=0, submitted=0, rate_limit_failures=0)
    rules = _rows()
    confirmed_categories = set()
    queries = []
    for path in sorted(root.glob("*/meta.json")):
        meta = cards._read(path)
        ok = meta.get("compile_passed") is True
        stats["samples"] += 1
        stats["compiled"] += ok
        stats["submitted"] += meta.get("status") == "已提交"
        issues = list(meta.get("rejection_history", []))
        if meta.get("review_status") == "二审退回" and meta.get("review_issues"):
            issues.append(meta["review_issues"])
        if issues:
            stats["review_rejected"] += 1
            stats["repaired_approved"] += ok and meta.get("review_passed") is True
            labels = {r["category"] for n,r in _rank(rules,str(issues)) if n}
            categories.update(labels)
            if ok and meta.get("review_passed") is True:
                confirmed_categories.update(labels)
        log = path.with_name("runner.log")
        with log.open("rb") if log.exists() else io.BytesIO() as f:
            f.seek(max(0, f.seek(0, 2)-16384))
            tail = f.read().decode("utf8","replace")
        stats["rate_limit_failures"] += meta.get("status") == "失败" and bool(RATE_LIMIT.search(str(meta.get("errors"))+"\n"+tail))
        diagnostics = "\n".join(meta.get("compiler_diagnostics", [])) if ok else ""
        if ok and log.exists():
            # Only compiler-location diagnostics, not arbitrary prose in an agent transcript.
            with log.open(encoding="utf8", errors="replace") as f:
                for line in f:
                    if line.startswith("=====") and "独立二审" in line:
                        break
                    error = re.search(r"\.lean:\d+:\d+: error: (.*)",line)
                    if error:
                        diagnostics += "\n"+error[1][:500]
        diagnoses.update(cards._diagnoses(diagnostics))
        # Use the local task and its type vocabulary; only hit totals leave this process.
        query = [meta["target"]]
        lean = path.with_name("solution.lean")
        if lean.is_file():
            query += cards._terms(lean.read_text("utf-8-sig"), cards.SYMBOLS+cards.TACTICS)
        queries.append((meta["action"], " ".join(query), diagnostics, issues or ""))

    def update(rows):
        for row in rows:
            n = categories[row["category"]]
            check = REVISION_CHECK[row["category"]]
            strategy = row["fix_strategy"].removesuffix(check)
            if row["category"] in confirmed_categories:
                strategy = strategy.rstrip("。")+"。"+check
            if n != row["evidence_count"] or strategy != row["fix_strategy"]:
                row.update(evidence_count=n, fix_strategy=strategy, verified_at=cards._now())
        cards._public(rows)
    cards.edit_library(cards.METHODS/(RF+".json"), RF+"_schema", update)

    def errors(rows):
        for (category, signature), n in sorted(diagnoses.items()):
            ident = "EF-HISTORY-"+signature.replace(" ", "-").upper()
            old = next((r for r in rows if r["id"]==ident), None)
            card = dict(id=ident, category=category, error_signature=signature, hit_count=n,
                        fix_pattern=("在锁定依赖的工程中运行 lake env lean，并核对导入模块。" if category=="import_missing" else cards.ADVICE[category]), keywords=[category,signature], verified_at=cards._now())
            if old and dict(old,verified_at=card["verified_at"]) == card:
                continue
            cards._public(card)
            if old:
                old.update(card)
            else:
                rows.append(card)
    cards.edit_library(cards.METHODS/(cards.EF+".json"),cards.EF+"_schema", errors)
    for query in queries:
        coverage.update(k for k,v in retrieve_debug_context(*query).items() if v)
    sizes = cards.card_stats()
    stats.update(**sizes, compile_pass_rate=stats["compiled"]/max(1,stats["samples"]),
                 review_categories={r["category"]:categories[r["category"]] for r in rules},
                 retrieval_hits={key:coverage[key] for key in sizes})
    validate(stats, cards._read(cards.ROOT/"methods/debug_layer_stats_schema.json"))
    cards._public(stats)
    output.parent.mkdir(exist_ok=True, parents=True)
    with acquire(cards.METHODS.parent/".sync.lock", blocking=True):
        with NamedTemporaryFile(dir=output.parent,delete=False) as f:
            f.write((json.dumps(stats,ensure_ascii=False,indent=2)+"\n").encode())
        Path(f.name).replace(output)
    return stats

