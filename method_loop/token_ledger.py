"""OpenCode SQLite 只读 Token 与费用统计器（按 session title 精确归因到每个实验样本）。"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_OPENCODE_DB = (
    Path(os.path.expanduser("~")) / ".local" / "share" / "opencode" / "opencode.db"
)


def query_session_tokens(
    session_title: str,
    db_path: Path = DEFAULT_OPENCODE_DB,
) -> dict[str, Any]:
    """按精确 session title 查询该次实验调用的 Token 与费用。"""
    res = {
        "sessions": 0,
        "steps": 0,
        "total_tokens": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "reasoning_tokens": 0,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "cost_usd": 0.0,
    }
    if not db_path.exists():
        return res

    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA busy_timeout = 3000")
        sids = [
            row[0]
            for row in cur.execute(
                "SELECT id FROM session WHERE title = ?", (session_title,)
            )
        ]
        res["sessions"] = len(sids)
        if not sids:
            return res

        placeholders = ",".join("?" for _ in sids)
        for (raw_data,) in cur.execute(
            f"SELECT data FROM message WHERE session_id IN ({placeholders})", sids
        ):
            try:
                d = json.loads(raw_data)
            except Exception:
                continue
            if d.get("role") != "assistant":
                continue
            tok = d.get("tokens")
            if not isinstance(tok, dict):
                continue
            res["steps"] += 1
            inp = int(tok.get("input") or 0)
            out = int(tok.get("output") or 0)
            reas = int(tok.get("reasoning") or 0)
            cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
            cr = int(cache.get("read") or 0)
            cw = int(cache.get("write") or 0)
            tot = int(tok.get("total") or (inp + out + reas + cr + cw))
            res["input_tokens"] += inp
            res["output_tokens"] += out
            res["reasoning_tokens"] += reas
            res["cache_read_tokens"] += cr
            res["cache_write_tokens"] += cw
            res["total_tokens"] += tot
            res["cost_usd"] += float(d.get("cost") or 0.0)
    finally:
        conn.close()

    res["cost_usd"] = round(res["cost_usd"], 6)
    return res
