"""三组严格消融评测引擎：G0 (Direct) vs G1 (TheoremLib-only) vs G2 (TheoremLib + MethodLib + Pre-filter)。

遵循科研 SOP 与 RSI-Math 原则 1 & 6：
- 统一模型、统一超时与 Lean 4 内核校验口径；
- 每题精确记录：通过状态、耗时、LLM 步数、总 Token、Output/Reasoning Token、估算费用 (USD)；
- 自动生成 Markdown 消融对比报告，并将 G2 新证出的变体回流写入 methods/library.json。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from method_loop.lean_verifier import LEAN_DIR, verify_lean_file
from method_loop.prefilter import run_prefilter
from method_loop.registry import (
    REPO_ROOT,
    record_verified_variant,
    retrieve_dual_entry,
    retrieve_theorems,
)
from method_loop.token_ledger import query_session_tokens

BENCHMARK_FILE = REPO_ROOT / "benchmarks" / "blind_tasks.json"
EXPERIMENTS_DIR = REPO_ROOT / "experiments"
DEFAULT_MODEL = "openai/gpt-6-luna"


def resolve_opencode() -> str:
    for name in ("opencode.cmd", "opencode.exe", "opencode"):
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("未找到 opencode CLI，请先安装 opencode-ai。")


def build_group_prompt(
    group: str,
    task: dict[str, Any],
    solution_path: Path,
) -> tuple[str, dict[str, Any]]:
    """按实验组 G0 / G1 / G2 构造严格隔离的提示词，返回 (prompt, retrieval_meta)。"""
    imports_block = "\n".join(f"import {imp}" for imp in task.get("imports") or [])
    retrieval_meta: dict[str, Any] = {"group": group, "theorems": [], "methods": [], "prefilter": None}

    context_sections: list[str] = []

    if group == "G1":
        thms = retrieve_theorems(
            f"{task['title']} {task['description']} {task['lean_statement']}",
            track=task.get("track"),
            top_k=5,
        )
        retrieval_meta["theorems"] = [t["full_name"] for t in thms]
        if thms:
            lines = ["## 可参考的 Mathlib2 / MethodLoop 定理声明（仅定理，无方法卡）"]
            for t in thms:
                lines.append(f"- `{t['full_name']}`:\n```lean\n{t['signature']}\n```")
            context_sections.append("\n".join(lines))

    elif group == "G2":
        dual = retrieve_dual_entry(
            f"{task['title']} {task['description']} {task['lean_statement']}",
            track=task.get("track"),
        )
        retrieval_meta["theorems"] = [t["full_name"] for t in dual["theorems"]]
        retrieval_meta["methods"] = [m["id"] for m in dual["methods"]]

        if dual["theorems"]:
            lines = ["## 入口一/二检索到的支撑定理（Mathlib2 / MethodLoop）"]
            for t in dual["theorems"]:
                lines.append(f"- `{t['full_name']}`:\n```lean\n{t['signature']}\n```")
            context_sections.append("\n".join(lines))

        if dual["methods"]:
            lines = ["## 入口二检索到的结构化证明方法卡（含前提、失败边界与变体方向）"]
            for m in dual["methods"]:
                lines.append(f"### [{m['id']}] {m['name']}")
                lines.append(f"- **解决的卡点**：{m['bottleneck_pattern']}")
                lines.append(f"- **核心转化**：{m['core_transformation']}")
                lines.append(f"- **依赖前提**：{'; '.join(m['required_hypotheses'])}")
                lines.append(f"- **失效条件/反例边界**：{'; '.join(m['failure_conditions'])}")
                if m.get("variant_directions"):
                    lines.append(f"- **条件不满足时的变体方向**：{'; '.join(m['variant_directions'])}")
            context_sections.append("\n".join(lines))

        pf = run_prefilter(task.get("prefilter_python"))
        retrieval_meta["prefilter"] = pf
        if pf.get("ran"):
            context_sections.append(
                "## Python 小参数反例快筛结果\n"
                f"- 状态：`{pf['status']}`\n"
                f"- 输出：\n```text\n{pf['output']}\n```"
            )

    extra_context = ("\n\n" + "\n\n".join(context_sections)) if context_sections else ""

    prompt = f"""你是 Lean 4 形式化数学证明助手（当前消融实验组：`{group}`）。

## 任务目标
- 题目 ID：`{task['id']}`
- 标题：{task['title']}
- 说明：{task['description']}

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
{imports_block}

{task['lean_statement']} := by
  sorry
```
{extra_context}

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`{solution_path}`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `{LEAN_DIR}` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "{solution_path}"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
"""
    return prompt, retrieval_meta


def run_opencode_task(
    opencode_bin: str,
    model: str,
    work_dir: Path,
    session_title: str,
    prompt: str,
    log_path: Path,
    timeout: int = 300,
) -> tuple[int, bool, float]:
    cmd = [
        opencode_bin,
        "run",
        "-m",
        model,
        "--auto",
        "--dir",
        str(work_dir),
        "--title",
        session_title,
        "请严格按照标准输入中的 Lean 4 证明任务要求完成证明文件并用 lake env lean 验证。",
    ]
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    t0 = time.time()
    try:
        p = subprocess.run(
            cmd,
            cwd=str(work_dir),
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
        elapsed = time.time() - t0
        log_path.write_text(
            f"=== RC={p.returncode} elapsed={elapsed:.1f}s ===\n"
            f"--- STDOUT ---\n{p.stdout}\n--- STDERR ---\n{p.stderr}\n",
            encoding="utf-8",
        )
        return p.returncode, False, elapsed
    except subprocess.TimeoutExpired as exc:
        elapsed = time.time() - t0
        log_path.write_text(
            f"=== TIMEOUT ({timeout}s) ===\nSTDOUT:\n{exc.stdout or ''}\nSTDERR:\n{exc.stderr or ''}\n",
            encoding="utf-8",
        )
        return -1, True, elapsed


def fmt_tok(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def generate_markdown_report(run_data: dict[str, Any], out_path: Path) -> None:
    groups = run_data["groups"]
    records = run_data["records"]
    by_group: dict[str, list[dict[str, Any]]] = {g: [] for g in groups}
    for r in records:
        by_group[r["group"]].append(r)

    lines: list[str] = [
        f"# 消融实验报告：`{run_data['run_id']}`",
        "",
        f"- **运行时间**：{run_data['started_at']} ~ {run_data['finished_at']}",
        f"- **评测模型**：`{run_data['model']}`",
        f"- **Lean 内核版本**：`leanprover/lean4:v4.36.0`（零 `sorry` / 零 `axiom` 独立校验）",
        f"- **评测题数**：{len(run_data['tasks'])} 题（覆盖 Track 1 图论/增广结构、Track 2 编码理论、Track 3 RSI-Math 数论同族；含 3 证明题 + 3 反例证伪题）",
        "",
        "## 1. 三组消融总览（G0 vs G1 vs G2）",
        "",
        "| 实验组 | 配置说明 | 通过率 | 平均耗时/题 | 平均步数/题 | 总 Token | 平均 Token/题 | 总费用 (USD) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    desc_map = {
        "G0": "Direct Agent（无库基线）",
        "G1": "Agent + Mathlib2 定理库（无方法卡）",
        "G2": "Agent + 定理库 + 方法库 + Python 快筛（完整闭环）",
    }
    for g in groups:
        rs = by_group[g]
        n = max(1, len(rs))
        passed = sum(1 for r in rs if r["verified"]["passed"])
        avg_s = sum(r["elapsed_sec"] for r in rs) / n
        avg_steps = sum(r["tokens"]["steps"] for r in rs) / n
        tot_tok = sum(r["tokens"]["total_tokens"] for r in rs)
        avg_tok = tot_tok / n
        tot_cost = sum(r["tokens"]["cost_usd"] for r in rs)
        lines.append(
            f"| **{g}** | {desc_map.get(g, g)} | {passed}/{len(rs)} ({passed*100/n:.0f}%) | "
            f"{avg_s:.1f}s | {avg_steps:.1f} | {fmt_tok(tot_tok)} | {fmt_tok(int(avg_tok))} | ${tot_cost:.4f} |"
        )

    lines += [
        "",
        "## 2. 逐题明细对照",
        "",
        "| 题目 ID | 赛道 | 类型 | G0 (Direct) | G1 (TheoremLib) | G2 (Full Loop) |",
        "|---|---|---|---|---|---|",
    ]
    by_task: dict[str, dict[str, dict[str, Any]]] = {}
    for r in records:
        by_task.setdefault(r["task_id"], {})[r["group"]] = r

    for t in run_data["tasks"]:
        tid = t["id"]
        row_cells = []
        for g in groups:
            r = by_task.get(tid, {}).get(g)
            if not r:
                row_cells.append("-")
                continue
            mark = "✅" if r["verified"]["passed"] else "❌"
            tk = r["tokens"]
            row_cells.append(
                f"{mark} {r['elapsed_sec']:.1f}s / {tk['steps']}步 / {fmt_tok(tk['total_tokens'])} / ${tk['cost_usd']:.4f}"
            )
        lines.append(f"| `{tid}` | `{t['track']}` | `{t['kind']}` | " + " | ".join(row_cells) + " |")

    lines += [
        "",
        "## 3. 闭环回流记录（仅记录经 Lean 4 内核独立校验通过的 G2 结果）",
        "",
    ]
    wb = run_data.get("writebacks") or []
    if wb:
        for item in wb:
            lines.append(
                f"- 方法 `{item['method_id']}` ← 新增已验证变体/实例 `{item['task_id']}`（Lean 文件：`{item['solution_rel']}`）"
            )
    else:
        lines.append("- 本轮未开启 `--writeback` 或无新增回流条目。")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description="RSI-Math Method Loop G0/G1/G2 消融评测脚本")
    p.add_argument("--run-id", default=dt.datetime.now().strftime("ablation_%Y%m%d_%H%M%S"))
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--groups", default="G0,G1,G2", help="逗号分隔实验组，默认 G0,G1,G2")
    p.add_argument("--tasks", default="", help="逗号分隔指定题目 ID，留空则跑全部盲测题")
    p.add_argument("--timeout", type=int, default=240, help="单次 OpenCode 超时秒数")
    p.add_argument("--writeback", action="store_true", help="将 G2 经 Lean 验证通过的新题回流写入 methods/library.json")
    args = p.parse_args()

    opencode_bin = resolve_opencode()
    bench = json.loads(BENCHMARK_FILE.read_text(encoding="utf-8"))
    all_tasks = bench["tasks"]
    if args.tasks.strip():
        wanted = {x.strip() for x in args.tasks.split(",") if x.strip()}
        tasks = [t for t in all_tasks if t["id"] in wanted]
    else:
        tasks = all_tasks

    groups = [g.strip().upper() for g in args.groups.split(",") if g.strip()]
    run_dir = EXPERIMENTS_DIR / args.run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    started_at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    records: list[dict[str, Any]] = []
    writebacks: list[dict[str, Any]] = []

    print(
        f"[ablation] run_id={args.run_id} model={args.model} groups={groups} tasks={len(tasks)}",
        flush=True,
    )

    for task in tasks:
        tid = task["id"]
        for group in groups:
            case_dir = run_dir / group / tid
            case_dir.mkdir(parents=True, exist_ok=True)
            sol_path = case_dir / f"{tid}.lean"
            prompt_path = case_dir / "prompt.md"
            log_path = case_dir / "opencode.log"
            session_title = f"mloop-{args.run_id}-{group}-{tid}"

            prompt, retrieval_meta = build_group_prompt(group, task, sol_path)
            prompt_path.write_text(prompt, encoding="utf-8")

            print(f"[ablation] Running {group} / {tid} ...", flush=True)
            rc, timed_out, elapsed = run_opencode_task(
                opencode_bin=opencode_bin,
                model=args.model,
                work_dir=case_dir,
                session_title=session_title,
                prompt=prompt,
                log_path=log_path,
                timeout=args.timeout,
            )
            verified = verify_lean_file(sol_path, task["lean_statement"])
            tokens = query_session_tokens(session_title)

            rec = {
                "group": group,
                "task_id": tid,
                "track": task["track"],
                "kind": task["kind"],
                "session_title": session_title,
                "opencode_rc": rc,
                "timed_out": timed_out,
                "elapsed_sec": round(elapsed, 2),
                "retrieval": retrieval_meta,
                "verified": verified,
                "tokens": tokens,
                "solution_rel": str(sol_path.relative_to(REPO_ROOT)).replace("\\", "/"),
            }
            records.append(rec)

            mark = "PASS" if verified["passed"] else "FAIL"
            print(
                f"  -> {group}/{tid}: {mark} | {elapsed:.1f}s | {tokens['steps']} steps | "
                f"{fmt_tok(tokens['total_tokens'])} tok | ${tokens['cost_usd']:.4f} | {verified['reason']}",
                flush=True,
            )

            if args.writeback and group == "G2" and verified["passed"] and task.get("related_method"):
                ok_wb = record_verified_variant(
                    method_id=task["related_method"],
                    task_id=tid,
                    lean_theorem=f"{rec['solution_rel']}::{tid}",
                    summary=f"[{task['kind']}] {task['title']}",
                )
                if ok_wb:
                    writebacks.append(
                        {
                            "method_id": task["related_method"],
                            "task_id": tid,
                            "solution_rel": rec["solution_rel"],
                        }
                    )

    finished_at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    run_data = {
        "run_id": args.run_id,
        "model": args.model,
        "groups": groups,
        "started_at": started_at,
        "finished_at": finished_at,
        "tasks": tasks,
        "records": records,
        "writebacks": writebacks,
    }
    (run_dir / "results.json").write_text(
        json.dumps(run_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    report_path = run_dir / "REPORT.md"
    generate_markdown_report(run_data, report_path)
    print(f"[ablation] Done! Report saved to: {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
