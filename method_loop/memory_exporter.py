"""Deterministic public projections. Only public bank fields enter the output."""
from collections import Counter
import json
import os
from pathlib import Path
import re

from jsonschema import validate
from . import cards, registry
from .curate_audits import PRIVATE, read, strings
from .sync_lock import acquire
from .corpus_builder import validate_corpus

ROOT = registry.REPO_ROOT
CATALOG = "knowledge/catalog.json"
SKILL = "skills/lean-audit-memory/SKILL.md"
BANKS = {
    "proof_methods": ("library", "证明变换、必要前提与失效边界"),
    "formalisation_patterns": ("formalisation_patterns", "已编译的建模模式与符号"),
    "review_fidelity_cards": ("review_fidelity_cards", "二审发现的语义偏移与修复策略"),
    "error_fix_cards": ("error_fix_cards", "编译诊断与修复提示"),
    "audit_patterns": ("audit_patterns", "历史归档：各方向的审计步骤与适用边界"),
}


def _snapshot(root):
    banks = {}
    for name, (stem, _) in BANKS.items():
        data = read(root / f"methods/{stem}.json")
        banks[name] = data["methods"] if name == "proof_methods" else data
    lean = root / "lean/MethodLoop"
    for p in lean.glob("*.lean"):
        if re.search(r"\b(sorry|admit)\b", cards._code(p.read_text("utf8"))):
            raise ValueError(f"未完成的 Lean 模块：{p.name}")
    theorems = [{k: v for k, v in t.items() if k != "tokens"}
                for t in registry.index_lean_theorems(lean)]
    counts = Counter(r["topic"] for r in read(root / "audits/manifest.json"))
    models = Counter(r["domain"] for r in banks["formalisation_patterns"])
    metrics = read(root / "audits/debug_layer_stats.json")
    validate(metrics, read(root / "methods/debug_layer_stats_schema.json"))
    paired = validate_corpus(root, compile_lean=False)["summary"]
    catalog = dict(theorems=theorems, debug_metrics=metrics, paired_corpus=paired,
                   domains={d: dict(audited_papers=counts[d], modelling_cards=models[d])
                            for d in sorted(counts.keys() | models.keys())},
                   card_banks={k: dict(count=len(banks[k]), file=f"methods/{stem}.json", summary=summary)
                               for k, (stem, summary) in BANKS.items()})
    return catalog, banks


def _skill(c, banks):
    stats = c["debug_metrics"]
    lines = ["---", "name: lean-audit-memory",
             "description: 在论文形式化、语义二审、证明或证伪时检索已编译的 MethodLoop 声明与审计经验。",
             "---", "", "# Lean 审计记忆", "",
             "先核对目标的定义、量词和前提，再选引理。编译通过只验证 Lean 声明，不验证它忠实于论文。",
             f"训练快照：{stats['samples']} 份产物，{stats['compiled']} 份编译通过，{stats['submitted']} 份已提交。",
             "", "## 可导入的 Lean 声明", "", "使用 `import MethodLoop`；完整签名见 `knowledge/catalog.json`。"]
    for t in c["theorems"]:
        lines.append(f"- `{t['full_name']}` · {t['kind']}")
    paired = c["paired_corpus"]
    lines += ["", "## 自然语言 ↔ Lean 配对语料", "",
              f"`corpus/nl_lean_pairs.json`：{paired['total']} 条；" +
              "、".join(f"{k} {n}" for k, n in paired["semantic_status"].items()) + "。",
              "种子是内核证明 + 作者编写的文字对齐，不是独立人类金标；合成漂移探针只作门禁评测，待定样例隔离。",
              "按 family_id 整组切分；当前均为已见种子或调试样例，不可宣称未见泛化成绩。",
              "运行 `python -m method_loop corpus-check` 真实编译探针并检查来源锚点；",
              "`python -m method_loop corpus-stats` 只输出统计。详见 `docs/REPO_GUIDE.md`。",
              "", "## 二审：先查高频语义偏移", ""]
    for r in sorted(banks["review_fidelity_cards"], key=lambda r: (-r["evidence_count"], r["id"])):
        lines.append(f"- **{r['title']}**（{r['evidence_count']} 份）：{r['rule']}。{r['fix_strategy']}")
    lines += ["", "## Mathlib v4.36.0：建模模式与符号", ""]
    patterns = Counter(p for r in banks["formalisation_patterns"] for p in set(r["modeling_patterns"]))
    for p, n in sorted(patterns.items(), key=lambda x: (-x[1], x[0])):
        symbols = sorted({s for r in banks["formalisation_patterns"] if p in r["modeling_patterns"]
                          for s in r["mathlib_symbols"]})
        lines.append(f"- {p}（{n} 张卡）；同组卡中记录的符号：" + ("、".join(symbols) or "无"))
    lines += ["", "## 证明方法与失效边界", ""]
    for r in banks["proof_methods"]:
        lines += [f"- **{r['id']} · {r['name']}**：{r['core_transformation']}",
                  "  前提：" + "；".join(r["required_hypotheses"]),
                  "  失效边界：" + "；".join(r["failure_conditions"])]
    lines += ["", "## Lean 4.36：从诊断找修复卡", ""]
    for r in sorted(banks["error_fix_cards"], key=lambda r: (-r["hit_count"], r["id"])):
        lines.append(f"- `{r['error_signature']}`（{r['hit_count']} 次）：{r['fix_pattern']}")
    lines += ["", "## 按任务取回最小上下文", "", "在仓库根目录运行；需要机器可读结果时加 `--format json`。",
              "", "```sh", 'python -m method_loop query --action prove --query "hereditary_minimal_obstruction"',
              'python -m method_loop query --action review --query "量词 边界"',
              'python -m method_loop query --action formalise --query "Real.exp" --error "unknown module"',
              "```", ""]
    return "\n".join(lines)


def memory_files(root, source=None):
    root = Path(root)
    c, banks = _snapshot(root)
    validate(c, read(root / "knowledge/catalog_schema.json"))
    skill = _skill(c, banks)
    values = list(strings(c)) + [skill]
    if any(PRIVATE.search(v) for v in values):
        raise ValueError("Private material in memory export")
    # Reject even a partial withheld quote before either file is written.
    windows = {s[i:i+24] for s in values for i in range(len(s)-23)}
    for p in (Path(source or os.getenv("AUDIT_SYNC_SOURCE") or root.parent) / "runs").glob("*/result.json"):
        for claim in read(p)["claims"]:
            if claim["status"] == "fail":
                for key in ("quote", "counterexample", "script"):
                    s = claim.get(key) or ""
                    if any(s[i:i+24] in windows for i in range(len(s)-23)):
                        raise ValueError("Private claim overlap in memory export")
    return {CATALOG: (json.dumps(c, ensure_ascii=False, indent=2)+"\n").encode(), SKILL: skill.encode()}


def _write(root, names):
    from .sync_and_push import atomic
    root = Path(root)
    with acquire(root / ".sync.lock", blocking=True):
        files = memory_files(root)
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic(path, files[name])
    return root / names[-1]


def build_catalog(repo_root=ROOT):
    return _write(repo_root, [CATALOG])


def export_agent_skill(repo_root=ROOT):
    return _write(repo_root, [CATALOG, SKILL])
