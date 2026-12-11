"""双向索引引擎：Mathlib2 (Lean 定理库) <-> 结构化证明方法库。

实现闭环流图中的双入口检索：
- 入口一（G1/G2）：按命题查 Lean 定理库，并沿定理名反查背后的方法卡；
- 入口二（G2）：按卡点关键词查方法库（带置信度阈值防噪声污染），再回查支撑引理与失败反例。
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_LIB_DIR = REPO_ROOT / "lean" / "MethodLoop"
METHODS_FILE = REPO_ROOT / "methods" / "library.json"


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[\u4e00-\u9fff]{2,}", text or ""))
    return {t.lower() for t in tokens if len(t) >= 2}


def index_lean_theorems(lean_dir: Path = LEAN_LIB_DIR) -> list[dict[str, Any]]:
    """解析 lean/MethodLoop/*.lean，提取全部 theorem / def 声明及所属模块。"""
    entries: list[dict[str, Any]] = []
    if not lean_dir.exists():
        return entries

    decl_re = re.compile(
        r"^(theorem|def)\s+([A-Za-z0-9_']+)(.*?)(?=\n(?:theorem|def|end\s)|\Z)",
        flags=re.MULTILINE | re.DOTALL,
    )
    ns_re = re.compile(r"^namespace\s+([A-Za-z0-9_.]+)", flags=re.MULTILINE)

    for lf in sorted(lean_dir.glob("*.lean")):
        src = lf.read_text(encoding="utf-8")
        # Drop documentation before matching a declaration or its equation clauses.
        from .cards import _code
        src = _code(src)
        m_ns = ns_re.search(src)
        ns = m_ns.group(1) if m_ns else f"MethodLoop.{lf.stem}"
        for m in decl_re.finditer(src):
            kind, name, body = m.group(1), m.group(2), m.group(3)
            full_name = f"{ns}.{name}"
            # 截取到 `:=` 为止的声明签名（不含证明体，避免 G1 泄露多余上下文，同时保留完整类型）
            sig_part = re.split(r":=|\n\s*\|", body, maxsplit=1)[0].strip()
            entries.append(
                {
                    "kind": kind,
                    "name": name,
                    "full_name": full_name,
                    "module": ns,
                    "file": lf.name,
                    "signature": f"{kind} {name} {sig_part}".strip(),
                    "tokens": _tokenize(f"{name} {sig_part} {ns}"),
                }
            )
    return entries


def load_methods(methods_file: Path = METHODS_FILE) -> list[dict[str, Any]]:
    data = json.loads(methods_file.read_text(encoding="utf-8"))
    return list(data.get("methods") or [])


def retrieve_theorems(
    query_text: str,
    track: str | None = None,
    top_k: int = 5,
    lean_dir: Path = LEAN_LIB_DIR,
) -> list[dict[str, Any]]:
    """入口一（定理库检索）：根据新题陈述检索最相关的已验证 Lean 定理/定义。"""
    q_toks = _tokenize(query_text)
    all_thms = index_lean_theorems(lean_dir)
    scored: list[tuple[float, dict[str, Any]]] = []
    for thm in all_thms:
        overlap = len(q_toks & thm["tokens"])
        track_bonus = 2.0 if (track and track.split("_")[-1] in thm["module"].lower()) else 0.0
        score = overlap + track_bonus + (8 if thm["name"].lower() in q_toks else 0)
        if score >= 1.5:
            scored.append((score, thm))
    scored.sort(key=lambda x: (-x[0], x[1]["full_name"]))
    return [t for _, t in scored[:top_k]]


def retrieve_dual_entry(
    query_text: str,
    track: str | None = None,
    min_method_score: float = 3.5,
    lean_dir: Path = LEAN_LIB_DIR,
    methods_file: Path = METHODS_FILE,
) -> dict[str, Any]:
    """双向检索（G2 完整闭环入口一 + 入口二，带置信度阈值防噪声污染）。"""
    theorems = retrieve_theorems(query_text, track=track, top_k=6, lean_dir=lean_dir)
    thm_names = {t["full_name"] for t in theorems}
    q_toks = _tokenize(query_text)

    methods = load_methods(methods_file)
    matched_methods: list[tuple[float, dict[str, Any]]] = []
    for m in methods:
        # 入口一反查：是否关联到命中的 Lean 定理
        linked_hits = len(thm_names & set(m.get("lean_theorems") or []))
        # 入口二按卡点/关键词检索
        m_toks = _tokenize(
            " ".join(
                [
                    m.get("name", ""),
                    m.get("bottleneck_pattern", ""),
                    m.get("core_transformation", ""),
                    " ".join(m.get("keywords") or []),
                ]
            )
        )
        kw_hits = len(q_toks & m_toks)
        track_bonus = 2.0 if (track and m.get("track") == track) else 0.0
        exact_link = any(ref.split(".")[-1].lower() in q_toks for ref in m.get("lean_theorems", []))
        score = (8 if exact_link else 0) + linked_hits * 2.5 + kw_hits * 1.0 + track_bonus
        if score >= min_method_score:
            matched_methods.append((score, m))

    matched_methods.sort(key=lambda x: (-x[0], x[1]["id"]))
    if matched_methods:
        top_score = matched_methods[0][0]
        matched_methods = [item for item in matched_methods if item[0] >= top_score * 0.65]
    selected_methods = [m for _, m in matched_methods[:2]]

    # 入口二反查支撑引理与失败反例：补齐方法卡指向的 Lean 声明
    all_by_name = {t["full_name"]: t for t in index_lean_theorems(lean_dir)}
    seen = {t["full_name"] for t in theorems}
    for m in selected_methods:
        for ref in list(m.get("lean_theorems") or []) + list(m.get("lean_counterexamples") or []):
            if ref in all_by_name and ref not in seen:
                theorems.append(all_by_name[ref])
                seen.add(ref)

    return {
        "theorems": theorems,
        "methods": selected_methods,
        "method_hit": len(selected_methods) > 0,
    }


def record_verified_variant(
    method_id: str,
    task_id: str,
    lean_theorem: str,
    summary: str,
    methods_file: Path = METHODS_FILE,
) -> bool:
    """将经 Lean 内核验证通过的新证明/变体回流写入 methods/library.json（仅收真实验证结果）。"""
    from .cards import edit_library, _public

    def edit(data):
        updated = False
        for m in data.get("methods") or []:
            if m.get("id") != method_id:
                continue
            variants = m.setdefault("proven_variants", [])
            variants = [v for v in variants if v.get("task_id") != task_id]
            variants.append(
                {
                    "task_id": task_id,
                    "lean_theorem": lean_theorem.replace(chr(92), "/"),
                    "summary": summary,
                    "verified_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            )
            m["proven_variants"] = variants
            updated = True
            break
        if updated:
            _public(variants[-1])
        return updated

    return edit_library(methods_file, "schema", edit)
