"""Deterministic public projections. Only public bank fields enter the output."""
from collections import Counter
import json
import os
from pathlib import Path

from jsonschema import validate
from . import registry
from .lean_diag import guard_detailed
from .curate_audits import PRIVATE, read, strings
from .sync_lock import acquire
from .corpus_builder import validate_corpus

ROOT = registry.REPO_ROOT
CATALOG = "knowledge/catalog.json"
SKILL = "skills/lean-audit-memory/SKILL.md"
BANKS = {
    "proof_methods": ("library", "可内联借鉴的证明骨架、必要前提与失效边界"),
    "certified_mathlib_lemmas": ("certified_mathlib_lemmas", "独立认证的 Mathlib 引理、证明与公理依赖"),
    "formalisation_patterns": ("formalisation_patterns", "排除明确二审退回样本的建模模式与符号"),
    "review_fidelity_cards": ("review_fidelity_cards", "提交前语义自检与 misformal 巡检的漂移规则"),
    "error_fix_cards": ("error_fix_cards", "本地编译诊断与修复提示"),
    "audit_patterns": ("audit_patterns", "历史归档：各方向的审计步骤与适用边界"),
}


def _snapshot(root):
    banks = {}
    for name, (stem, _) in BANKS.items():
        data = read(root / f"methods/{stem}.json")
        banks[name] = data["methods"] if name == "proof_methods" else data
    lean = root / "lean/MethodLoop"
    for p in lean.glob("*.lean"):
        if guard_detailed(p.read_text("utf8")):
            raise ValueError(f"未完成或含禁用标记的 Lean 模块：{p.name}")
    theorems = [{k: v for k, v in t.items() if k != "tokens"}
                for t in registry.index_lean_theorems(lean)]
    counts = Counter(r["topic"] for r in read(root / "audits/manifest.json"))
    models = Counter(r["domain"] for r in banks["formalisation_patterns"])
    metrics = read(root / "audits/debug_layer_stats.json")
    validate(metrics, read(root / "methods/debug_layer_stats_schema.json"))
    paired = validate_corpus(root, compile_lean=False)["summary"]
    benchmark = "benchmarks/engineering_semantic_drift_probes.json"
    audit = "audits/semantic_drift_audit_summary.json"
    summary = read(root / audit)
    equiv = summary["non_vacuous_equiv"]
    cohort_fields = ("waves", "audited", "strict_ok", "submitted", "kernel_verified", "meta_passed")
    cohorts = [{key: row[key] for key in cohort_fields} for row in summary["cohorts"]]
    drift = dict(benchmark=dict(file=benchmark, count=read(root / benchmark)["summary"]["probes"]),
                 audit=dict(file=audit, count=summary["audited"], strict_ok=summary["strict_ok"],
                            submitted=equiv["submitted"], kernel_verified=equiv["kernel_verified"],
                            meta_passed=equiv["meta_passed"],
                            as_printed_passed=equiv["as_printed_passed"], cohorts=cohorts))
    catalog = dict(semantic_drift=drift, theorems=theorems, debug_metrics=metrics, paired_corpus=paired,
                   domains={d: dict(audited_papers=counts[d], modelling_cards=models[d])
                            for d in sorted(counts.keys() | models.keys())},
                   card_banks={k: dict(count=len(banks[k]), file=f"methods/{stem}.json", summary=summary)
                               for k, (stem, summary) in BANKS.items()})
    return catalog, banks


def _skill(c, banks):
    drift = c["semantic_drift"]
    benchmark, audit = drift["benchmark"], drift["audit"]
    stats = c["debug_metrics"]
    lines = ["---", "name: lean-audit-memory",
             "description: 为官方整篇审计包提供提交前语义自检、内联证明骨架与本地预检。",
             "---", "", "# Lean 审计记忆", "",
             "先核对目标的定义、量词和前提，再选引理。编译通过只验证 Lean 声明，不验证它忠实于论文。",
             "", "## 官方审计包提交红线（2026-12-12）", "",
             "- 一次交整篇 `formalise` 审计包：每条编号结论都写成 `def claim_k : Prop := …`，"
             "或在 `skipped` 点名 `label` 并写具体原因；漏一条会退回整包。全部跳过可用 `claims: []`，不交 Lean 文件。",
             "- 每条命题附同文件的 `prove_claim_k` 或 `refute_claim_k`，二者择一；"
             "没有附证的写至少 15 个非空白字符的 `open`，交代卡点和已测试的边界情形，且 `open` 不超过三分之一。",
             "- 遵守 `as_printed`：保留印刷版的条件与常数，在 `plain` 另注解释；"
             "严禁以有限特例替代一般全称命题 `∀`。版本由领取时记录；提交上报 `--model` / `--effort`，未解可用 `stuck` 登记。",
             "- 提交前运行 `python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean`。"
             "无本地 Mathlib 时先加 `--no-compile` 做静态检查；要真编译，用 `--lean-dir` 指向已有 Mathlib 的锁定环境。",
             "", "## 角色分工与复用边界", "",
             "官方不再收人工 `review`、单独第二版或 `equiv`：`desk-ai` 去注释盲审，"
             "不读作者 `plain`，独立 readback 并核对八项 Checklist；再盲写第二版，用 Lean 内核证明 `↔`。"
             "成立和证伪都须过等价；平台还做异构双模型 `differ` 仲裁、按原文 Python 重算，并提供 `misformal` 举报渠道。",
             "本仓 `query --action review` 仅用于提交前本地语义自检与 `misformal` 巡检。",
             "官方 CI 不接受 `import MethodLoop.*`、`import MethodLoop` 或 `Mathlib2.*`；"
             "官方提交只从 Mathlib 导入，借鉴声明与证明骨架时内联必要的辅助引理。",
             "",
             f"训练快照：{stats['samples']} 份产物，{stats['compiled']} 份编译通过，{stats['submitted']} 份已提交。",
             "", "## 本地 Lean 声明索引", "",
             "`import MethodLoop` 只用于本仓本地开发和复现；完整签名见 `knowledge/catalog.json`。"]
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
              "", "## 工程语义漂移：先盲读，再对照", "",
              f"`{benchmark['file']}`：{benchmark['count']} 道工程探针。每次只展示原文、标签和一个命题，"
              "独立复述后再核对八项 CHECKLIST。按题族切分，隐藏答案和解释。",
              f"`{audit['file']}`：第 1–6、9–40 批共盲审 {audit['count']} 条定理，"
              f"{audit['strict_ok']} 条严格通过。Lean v4.36.0 内核与 Meta "
              f"`checkNonVacuousEquiv` 通过 {audit['meta_passed']}/{audit['submitted']}。"
              f"第 11–20 批 640/640 通过等价检查，其中 {audit['as_printed_passed']} 条在第二版显式写出边界取值，"
              "不计入严格通过数。第 21–40 批 1280/1280 严格通过并通过等价检查。复用前按引理名查 `as_printed`。",
              "", "## 提交前自检：先查高频语义偏移", ""]
    for r in sorted(banks["review_fidelity_cards"], key=lambda r: (-r["evidence_count"], r["id"])):
        lines.append(f"- **{r['title']}**（{r['evidence_count']} 份）：{r['rule']}。{r['fix_strategy']}")
    lines += ["", "## Mathlib v4.36.0：建模模式与符号", ""]
    patterns = Counter(p for r in banks["formalisation_patterns"] for p in set(r["modeling_patterns"]))
    for p, n in sorted(patterns.items(), key=lambda x: (-x[1], x[0])):
        symbols = sorted({s for r in banks["formalisation_patterns"] if p in r["modeling_patterns"]
                          for s in r["mathlib_symbols"]})
        lines.append(f"- {p}（{n} 张卡）；同组卡中记录的符号：" + ("、".join(symbols) or "无"))
    lines += ["", "## 证明方法与失效边界", "",
              f"从 `methods/library.json` 的 {len(banks['proof_methods'])} 张双语证明方法卡和 "
              f"`methods/certified_mathlib_lemmas.json` 的 {len(banks['certified_mathlib_lemmas'])} 条独立认证 Mathlib 引理中按需检索。",
              "例如运行 `python -m method_loop.compact_context --query \"Compact WY orthogonality defect\" --json`，"
              "先核对卡片前提，再按 `proven_variants` 中的定理名查找可内联的证明。", ""]
    for r in banks["proof_methods"]:
        citation = f"（arXiv:{r['source_arxiv']}）" if "source_arxiv" in r else ""
        lines += [f"- **{r['id']} · {r['name']}**{citation}：{r['core_transformation']}",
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
