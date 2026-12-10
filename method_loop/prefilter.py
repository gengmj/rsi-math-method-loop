"""Python 小参数反例快筛器（对应闭环 N→I 的预算熔断与反例前置筛查）。"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def run_prefilter(script: str | None, timeout: int = 15) -> dict[str, Any]:
    """在 `python -I` 隔离模式下运行小参数验算脚本，提前识别假命题反例。"""
    if not script or not script.strip():
        return {"ran": False, "status": "none", "output": ""}

    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "prefilter.py"
        sp.write_text(script, encoding="utf-8")
        try:
            p = subprocess.run(
                [sys.executable, "-I", str(sp)],
                cwd=tmp,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
            out = (p.stdout + ("\n" + p.stderr if p.stderr.strip() else "")).strip()
            lines = [line.strip() for line in p.stdout.splitlines() if line.strip()]
            verdicts = [line for line in lines if re.match(r"^CHECK (pass|fail)\b", line, re.I)]
            if p.returncode:
                status = "error"
            elif verdicts:
                status = "counterexample_found" if verdicts[-1].lower().startswith("check fail") else "pass"
            elif any(re.match(r"^(?:PREFILTER )?COUNTEREXAMPLE(?:$|:|\s+found\b|\s+\w+=)", line, re.I)
                     and not re.search(r"\b(?:none|not found|false)\s*$", line, re.I) for line in lines):
                status = "counterexample_found"
            else:
                status = "pass"
            return {"ran": True, "status": status, "returncode": p.returncode, "output": out}
        except subprocess.TimeoutExpired:
            return {"ran": True, "status": "timeout", "returncode": -1, "output": f"prefilter timeout ({timeout}s)"}
