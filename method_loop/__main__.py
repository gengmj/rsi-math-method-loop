"""Query, train and verify the public Lean audit memory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import debug_trainer, registry, sync_and_push
from .memory_exporter import ROOT, export_agent_skill


def query(action, text, error):
    ctx = debug_trainer.retrieve_debug_context(action, text, compiler_errors=error)
    theorems = registry.retrieve_dual_entry(" ".join((text, error)).strip())["theorems"]
    fields = {
        "method_cards": ("id", "name", "core_transformation", "required_hypotheses", "failure_conditions"),
        "formalisation_cards": ("id", "modeling_patterns", "mathlib_symbols"),
        "review_fidelity_cards": ("id", "rule", "fix_strategy", "evidence_count"),
        "error_fix_cards": ("id", "error_signature", "fix_pattern"),
    }
    return {"theorems": [{"full_name": t["full_name"], "signature": t["signature"]} for t in theorems],
            **{k: [{f: r[f] for f in fs} for r in ctx[k]] for k, fs in fields.items()}}


def markdown(result):
    titles = ("公共 Lean 声明", "证明方法与边界", "建模模式", "语义二审", "报错修复")
    labels = {"required_hypotheses": "前提", "failure_conditions": "失效边界"}
    sections = []
    for title, rows in zip(titles, result.values()):
        lines = ["## " + title]
        for row in rows:
            (_, name), *parts = row.items()
            details = []
            for key, value in parts:
                if value or value == 0:
                    text = "；".join(value) if isinstance(value, list) else str(value)
                    details.append(f"{labels[key]}：{text}" if key in labels else text)
            lines.append(f"- `{name}`：" + " · ".join(details))
        sections.append("\n".join(lines if rows else [*lines, "无匹配"]))
    return "\n\n".join(sections)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("query")
    q.add_argument("--action", required=True, choices=("formalise", "review", "prove", "refute"))
    q.add_argument("--query", required=True)
    q.add_argument("--error", default="")
    q.add_argument("--format", choices=("md", "json"), default="md")
    sub.add_parser("ingest").add_argument("--submissions-dir", required=True, type=Path)
    sub.add_parser("verify")
    sub.add_parser("export-skill")
    sub.add_parser("corpus-check")
    sub.add_parser("corpus-stats").add_argument("--format", choices=("json", "md"), default="json")
    ct = sub.add_parser("card-telemetry")
    ct.add_argument("--format", choices=("json", "md"), default="json")
    sync = sub.add_parser("sync")
    sync.add_argument("--source-dir", required=True)
    sync.add_argument("--offline", action="store_true")
    sync.add_argument("--push", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "query":
        result = query(args.action, args.query, args.error)
        print(json.dumps(result, ensure_ascii=False) if args.format == "json" else markdown(result))
    elif args.cmd in ("corpus-check", "corpus-stats"):
        from .corpus_builder import markdown_summary, summarize_corpus, validate_corpus
        if args.cmd == "corpus-check":
            result = validate_corpus()
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            result = summarize_corpus()
            print(markdown_summary(result) if args.format == "md" else
                  json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "card-telemetry":
        summary = registry.summarize_card_telemetry()
        if args.format == "md":
            lines = [
                f"方法卡总数：{summary['total_cards']}（已记账：{summary['tracked_cards']}）",
                "",
                "| ID | 状态 | 命中 | 通过 | 失败 | 均值 Token Δ | 哨兵退化 | Utility |",
                "|---|---|---:|---:|---:|---:|---:|---:|",
            ]
            for c in summary["cards"]:
                lines.append(
                    f"| `{c['id']}` | {c['status']} | {c['hits']} | {c['pass_with_card']} | "
                    f"{c['fail_with_card']} | {c['avg_token_delta']:.1f} | {c['sentinel_hurt']} | {c['utility']:+.4f} |"
                )
            print("\n".join(lines))
        else:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.cmd == "verify":
        return subprocess.call([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT)
    elif args.cmd == "sync":
        return sync_and_push.main(["--source-dir", args.source_dir] +
                                  [f for f, on in (("--offline", args.offline), ("--push", args.push)) if on])
    else:
        if args.cmd == "ingest":
            debug_trainer.train_debug_layer(args.submissions_dir)
        export_agent_skill()
        print("已刷新 knowledge/catalog.json 与 skills/lean-audit-memory/SKILL.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
