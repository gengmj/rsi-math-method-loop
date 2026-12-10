"""Lean 4 内核独立校验器（严格禁止 sorry / admit / axiom / unsafe 伪造）。"""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "lean"

FORBIDDEN_PATTERNS = [
    (r"\bsorry\b", "包含禁止词 `sorry`"),
    (r"\badmit\b", "包含禁止词 `admit`"),
    (r"^\s*axiom\b", "包含禁止声明 `axiom`"),
    (r"\bunsafe\b", "包含禁止修饰 `unsafe`"),
    (r"\bimplemented_by\b", "包含禁止属性 `implemented_by`"),
    (r"\bextern\b", "包含禁止属性 `extern`"),
]


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def strip_comments(src: str) -> str:
    # 去掉 /-- ... -/ 与 /- ... -/ 块注释及 -- 行注释，避免注释里出现关键词误判或绕过
    no_block = re.sub(r"/\-.*?\-/", "", src, flags=re.DOTALL)
    no_line = re.sub(r"--[^\n]*", "", no_block)
    return no_line


def verify_lean_file(
    lean_file: Path,
    expected_statement: str,
    lean_dir: Path = LEAN_DIR,
    timeout: int = 60,
) -> dict[str, Any]:
    """用真实 Lean 4 内核 (`lake env lean`) 校验候选证明文件。"""
    t0 = time.time()
    if not lean_file.exists():
        return {
            "passed": False,
            "reason": f"未生成 Lean 文件：{lean_file}",
            "elapsed_ms": int((time.time() - t0) * 1000),
            "output": "",
        }

    raw = lean_file.read_text(encoding="utf-8", errors="replace")
    cleaned = strip_comments(raw)

    for pattern, msg in FORBIDDEN_PATTERNS:
        if re.search(pattern, cleaned, flags=re.MULTILINE):
            return {
                "passed": False,
                "reason": msg,
                "elapsed_ms": int((time.time() - t0) * 1000),
                "output": "",
            }

    # 校验目标命题声明未被篡改（忽略多余空白）
    norm_cleaned = _normalize_ws(cleaned)
    norm_expected = _normalize_ws(expected_statement)
    if norm_expected not in norm_cleaned:
        return {
            "passed": False,
            "reason": "候选 Lean 文件未逐字包含目标定理声明（防止修改原命题）",
            "elapsed_ms": int((time.time() - t0) * 1000),
            "output": "",
        }

    try:
        p = subprocess.run(
            ["lake", "env", "lean", str(lean_file.resolve())],
            cwd=str(lean_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        out = (p.stdout + ("\n" + p.stderr if p.stderr.strip() else "")).strip()
        passed = p.returncode == 0 and "error:" not in out
        return {
            "passed": passed,
            "reason": "Lean 4 内核验证通过" if passed else f"Lean 编译失败 (rc={p.returncode})",
            "elapsed_ms": int((time.time() - t0) * 1000),
            "output": out[:2000],
        }
    except subprocess.TimeoutExpired:
        return {
            "passed": False,
            "reason": f"Lean 编译超时 ({timeout}s)",
            "elapsed_ms": int((time.time() - t0) * 1000),
            "output": "",
        }
