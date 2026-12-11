"""Validate public pairs, source anchors and real Lean kernel evidence locally."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import subprocess

from jsonschema import Draft202012Validator
from . import cards, registry
from .curate_audits import PRIVATE, read, strings

ROOT = registry.REPO_ROOT
PAIRS = "corpus/nl_lean_pairs.json"
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
STAT_FIELDS = ("semantic_status", "source_layer", "domain", "drift_categories", "label_authority")


def summarize_corpus(rows=None, root=ROOT):
    """Deterministic counts; this summary does not certify compilation or semantics."""
    rows = read(Path(root) / PAIRS) if rows is None else rows
    result = {"total": len(rows)}
    for field in STAT_FIELDS:
        counts = Counter(v for r in rows for v in
                         (r[field] if field == "drift_categories" else [r[field]]))
        if field == "semantic_status":
            counts.update({s: 0 for s in ("equivalent", "drifted", "inconclusive")})
        result[field] = dict(sorted(counts.items()))
    return result


def check_public(rows, source):
    """Reuse the public privacy regex and withheld 24-character window boundary."""
    values = list(strings(rows))
    if any(PRIVATE.search(s) for s in values):
        raise ValueError("Private material in paired corpus")
    windows = {s[i:i+24] for s in values for i in range(len(s)-23)}
    for path in (Path(source) / "runs").glob("*/result.json"):
        for claim in read(path).get("claims", []):
            if claim.get("status") == "fail":
                for key in ("quote", "counterexample", "script"):
                    text = claim.get(key) or ""
                    if any(text[i:i+24] in windows for i in range(len(text)-23)):
                        raise ValueError("Private claim overlap in paired corpus")


def _lean(root, source):
    run = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=Path(root)/"lean",
                         input=source, encoding="utf8", capture_output=True, timeout=90)
    if run.returncode or re.search(r"\b(sorry|admit|error)\b", run.stdout + run.stderr):
        # Compiler diagnostics may contain local paths; do not republish them.
        raise ValueError("Lean kernel check failed; inspect the fragment locally")
    return run.stdout


def _axioms(report, names):
    for name in names:
        if "'" + name + "'" not in report:
            raise ValueError("Missing Lean kernel report for " + name)
    for deps in re.findall(r"depends on axioms: \[(.*?)\]", report, re.S):
        if set(re.split(r",\s*", deps)) - AXIOMS:
            raise ValueError("Unapproved Lean axiom dependency")


def check_probe(row, root=ROOT):
    """Compile one isolated teaching fragment; never add declarations to MethodLoop."""
    code = cards._code(row["lean_code"])
    # These are repository-authored teaching fragments, not a Lean sandbox. Keep
    # metaprogramming, custom axioms and compiler directives out of this format.
    if (re.search(r"\b(sorry|admit|axiom|constant|opaque|unsafe|partial|import|set_option|"
                  r"syntax|macro|elab|run_elab|initialize|builtin_initialize)\b|#", code)
            or "MethodLoop" in code
            or not re.fullmatch(r"\s*namespace CorpusProbe\s+.*\s+end CorpusProbe\s*", code, re.S)
            or len(re.findall(r"\bnamespace\b", code)) != 1
            or not re.search(r"\btheorem probe\b", code)):
        raise ValueError("Unsupported or unfinished probe: " + row["id"])
    report = _lean(root, row["lean_code"] + "\n#print axioms CorpusProbe.probe\n")
    _axioms(report, ["CorpusProbe.probe"])
    return {"id": row["id"], "returncode": 0, "axioms_checked": True}


def validate_corpus(root=ROOT, rows=None, compile_lean=True, source=None):
    """Check schema, disclosure, family splits, exact anchors, and kernel evidence.

    compile_lean=False is only a structural check for deterministic export. The
    corpus-check CLI and acceptance tests always use the default full check.
    """
    root = Path(root)
    rows = read(root / PAIRS) if rows is None else rows
    schema = read(root / "corpus/schema.json")
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(rows)
    check_public(rows, source or os.getenv("AUDIT_SYNC_SOURCE") or root.parent)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate pair ID")
    families = defaultdict(set)
    index = {t["full_name"]: t for t in registry.index_lean_theorems(root/"lean/MethodLoop")}
    anchors = []
    categories = {r["category"] for r in read(root/"methods/review_fidelity_cards.json")}
    for row in rows:
        families[row["family_id"]].add(row["seen_status"])
        if set(row["drift_categories"]) - categories:
            raise ValueError("Unknown drift category")
        if re.search(r"\b(sorry|admit|axiom)\b", cards._code(row["lean_code"])):
            raise ValueError("Unfinished or axiomatic pair: " + row["id"])
        if row["source_layer"] == "method_loop_kernel_seed":
            anchor = row["lean_module"]
            decl = index.get(anchor["full_name"])
            if (not decl or decl["kind"] != "theorem" or decl["module"] != anchor["module"]
                    or row["lean_code"] != decl["signature"]):
                raise ValueError("Mismatched Lean source anchor: " + row["id"])
            anchors.append(anchor["full_name"])
        elif row["compiled"] and row["source_layer"] != "deidentified_drift_probe":
            raise ValueError("No compilation evidence adapter for " + row["id"])
    if any(len(states) != 1 for states in families.values()):
        raise ValueError("Family leakage between seed and holdout")
    if len(set(anchors)) != len(anchors):
        raise ValueError("Duplicate Lean seed anchor")
    if set(anchors) != {n for n, d in index.items() if d["kind"] == "theorem"}:
        raise ValueError("Kernel seed pool must cover all public core theorems")
    covered = {c for r in rows if r["semantic_status"] == "drifted" and r["compiled"]
               and r["source_layer"] == "deidentified_drift_probe" for c in r["drift_categories"]}
    if covered != categories:
        raise ValueError("Incomplete seven-category drift gate")
    probes = []
    if compile_lean:
        version = subprocess.check_output(["lake", "env", "lean", "--version"],
                                          cwd=root/"lean", encoding="utf8", timeout=60)
        if not re.search(r"\bversion 4\.36\.0\b", version):
            raise ValueError("Expected Lean v4.36.0")
        subprocess.run(["lake", "build"], cwd=root/"lean", check=True, timeout=240,
                       capture_output=True)
        report = _lean(root, "import MethodLoop\n" + "\n".join("#print axioms " + n for n in anchors))
        _axioms(report, anchors)
        for row in rows:
            if row["source_layer"] == "deidentified_drift_probe" and row["compiled"]:
                probes.append(check_probe(row, root))
    return {"summary": summarize_corpus(rows), "kernel_checked": compile_lean,
            "seed_anchors_checked": len(anchors), "probe_checks": probes}


def markdown_summary(summary):
    lines = [f"配对语料总数：{summary['total']}"]
    for field in STAT_FIELDS:
        lines += ["", "## " + field, "", "| 标签 | 数量 |", "|---|---:|"]
        lines += [f"| {key} | {n} |" for key, n in summary[field].items()]
    return "\n".join(lines)
