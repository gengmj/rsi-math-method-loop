"""Query, train and verify the public Lean audit memory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import registry
from .registry import REPO_ROOT as ROOT


class _JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"error": "parameter_or_environment", "summary": message}, ensure_ascii=False))
        self.exit(2)


def query(action, text, error):
    from . import debug_trainer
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
    argv = sys.argv[1:] if argv is None else argv
    parser_class = (_JsonArgumentParser if argv and argv[0] in ("diag", "fail-synth", "package-check")
                    else argparse.ArgumentParser)
    parser = parser_class(description=__doc__)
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
    sub.add_parser("confidence-eval").add_argument("--format", choices=("json", "md"), default="json")
    sub.add_parser("corpus-stats").add_argument("--format", choices=("json", "md"), default="json")
    diag = sub.add_parser("diag", help="Check a Lean candidate and report deterministic diagnostics")
    diag.add_argument("lean_file", type=Path)
    diag.add_argument("--expected-type")
    diag.add_argument("--polarity", choices=("positive", "negative"), default="positive")
    diag.add_argument("--state-file", type=Path)
    diag.add_argument("--lean-dir", type=Path)
    diag.add_argument("--no-compile", action="store_true", help="Run only guard and signature checks")
    package = sub.add_parser("package-check", help="Preflight a whole-paper audit package")
    package.add_argument("--meta", required=True, type=Path)
    package.add_argument("--lean", type=Path, help="Lean source (omit for all-skipped packages)")
    package.add_argument("--lean-dir", type=Path, help="Local Lake project with the locked toolchain and Mathlib")
    package.add_argument("--no-compile", action="store_true", help="Run only package structure and text checks")
    synth = sub.add_parser("fail-synth", help="Generate original drafts from aggregate counts")
    synth.add_argument("--stats", type=Path, help="Defaults to audits/debug_layer_stats.json")
    synth.add_argument("--out-dir", required=True, type=Path)
    ct = sub.add_parser("card-telemetry")
    ct.add_argument("--format", choices=("json", "md"), default="json")
    ct.add_argument("--ingest-submissions", type=Path, help="Refresh aggregates from a read-only submissions snapshot")
    sync = sub.add_parser("sync")
    sync.add_argument("--source-dir", required=True)
    sync.add_argument("--offline", action="store_true")
    sync.add_argument("--push", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "query":
        result = query(args.action, args.query, args.error)
        print(json.dumps(result, ensure_ascii=False) if args.format == "json" else markdown(result))
    elif args.cmd == "confidence-eval":
        from .confidence_tier import corpus_markdown, evaluate_corpus_tiers
        result = evaluate_corpus_tiers()
        print(corpus_markdown(result) if args.format == "md" else json.dumps(result, indent=2))
        return int(not result["stop_loss_passed"])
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
        summary = (registry.sync_card_telemetry_from_submissions(args.ingest_submissions)
                   if args.ingest_submissions is not None else registry.summarize_card_telemetry())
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
    elif args.cmd == "package-check":
        from .lean_diag import check_package
        result = check_package(args.meta, args.lean, lean_dir=args.lean_dir, no_compile=args.no_compile)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result["error_class"] in {"parameter_or_environment", "compile_unavailable"} else int(not result["ok"])
    elif args.cmd in ("diag", "fail-synth"):
        try:
            if args.cmd == "diag":
                from .lean_diag import check_file
                result = check_file(args.lean_file, expected_type=args.expected_type,
                                    expected_polarity=args.polarity, state_file=args.state_file,
                                    lean_dir=args.lean_dir, no_compile=args.no_compile)
                kind = result["error_class"]
                code = 2 if kind == "compile_unavailable" else int(kind != "ok")
            else:
                from .fail_synth import synthesize_drafts
                result = synthesize_drafts(stats_path=args.stats, out_dir=args.out_dir)
                code = 0
        except (OSError, ValueError) as exc:
            result = {"error": "parameter_or_environment",
                      "summary": str(exc) if not isinstance(exc, OSError) else "Unable to access input/output"}
            code = 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    elif args.cmd == "verify":
        return subprocess.call([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT)
    elif args.cmd == "sync":
        from . import sync_and_push
        return sync_and_push.main(["--source-dir", args.source_dir] +
                                  [f for f, on in (("--offline", args.offline), ("--push", args.push)) if on])
    else:
        from .memory_exporter import export_agent_skill
        if args.cmd == "ingest":
            from . import debug_trainer
            debug_trainer.train_debug_layer(args.submissions_dir)
        export_agent_skill()
        print("已刷新 knowledge/catalog.json 与 skills/lean-audit-memory/SKILL.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
