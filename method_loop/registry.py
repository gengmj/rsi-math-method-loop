"""双向索引引擎：Mathlib2 (Lean 定理库) <-> 结构化证明方法库。

实现闭环流图中的双入口检索：
- 入口一（G1/G2）：按命题查 Lean 定理库，并沿定理名反查背后的方法卡；
- 入口二（G2）：按卡点关键词查方法库（带置信度阈值防噪声污染），再回查支撑引理与失败反例。
"""

from __future__ import annotations

import datetime as dt
import json
import math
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


def compute_card_utility(card: dict[str, Any]) -> float:
    """AlphaEvolve-style bounded utility score from observed card telemetry."""
    tel = card.get("telemetry")
    if not isinstance(tel, dict):
        return 0.0
    hits = int(tel.get("hits") or 0)
    if hits <= 0:
        return 0.0
    passed = int(tel.get("pass_with_card") or 0)
    failed = int(tel.get("fail_with_card") or 0)
    avg_tok_delta = float(tel.get("avg_token_delta") or 0.0)
    sentinel_hurt = int(tel.get("sentinel_hurt") or 0)
    smoothed_rate = (passed + 1.0) / (passed + failed + 2.0)
    rate_term = (smoothed_rate - 0.5) * 1.2
    token_term = max(-1.0, min(1.0, -avg_tok_delta / 50000.0)) * 0.8
    sentinel_penalty = -0.6 * sentinel_hurt
    return max(-2.0, min(2.0, round(rate_term + token_term + sentinel_penalty, 4)))


def retrieve_dual_entry(
    query_text: str,
    track: str | None = None,
    min_method_score: float = 3.5,
    lean_dir: Path = LEAN_LIB_DIR,
    methods_file: Path = METHODS_FILE,
    include_deprecated: bool = False,
) -> dict[str, Any]:
    """双向检索（G2 完整闭环入口一 + 入口二，带置信度阈值、收益选父排序与低效卡淘汰）。"""
    theorems = retrieve_theorems(query_text, track=track, top_k=6, lean_dir=lean_dir)
    thm_names = {t["full_name"] for t in theorems}
    q_toks = _tokenize(query_text)

    methods = load_methods(methods_file)
    matched_methods: list[tuple[float, dict[str, Any]]] = []
    for m in methods:
        tel = m.get("telemetry") or {}
        if not include_deprecated and isinstance(tel, dict) and tel.get("status") == "deprecated":
            continue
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
        base_score = (8 if exact_link else 0) + linked_hits * 2.5 + kw_hits * 1.0 + track_bonus
        if base_score >= min_method_score:
            score = base_score + compute_card_utility(m)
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


def _accumulate_card_outcome(
    prev: dict[str, Any], passed: bool, token_delta: float, sentinel_hurt: bool,
) -> dict[str, Any]:
    prev_hits = int(prev.get("hits") or 0)
    hits = prev_hits + 1
    pass_cnt = int(prev.get("pass_with_card") or 0) + int(passed)
    fail_cnt = int(prev.get("fail_with_card") or 0) + int(not passed)
    prev_avg = float(prev.get("avg_token_delta") or 0.0)
    avg_delta = round((prev_avg * prev_hits + float(token_delta)) / hits, 2)
    hurt_cnt = int(prev.get("sentinel_hurt") or 0) + int(sentinel_hurt)
    pass_rate = pass_cnt / hits
    if hurt_cnt >= 2 or (hits >= 5 and pass_rate < 0.25 and avg_delta > 0):
        status = "deprecated"
    elif hurt_cnt >= 1 or (hits >= 3 and avg_delta > 0 and pass_rate < 0.6):
        status = "watch"
    else:
        status = "active"
    return {
        "hits": hits,
        "pass_with_card": pass_cnt,
        "fail_with_card": fail_cnt,
        "avg_token_delta": avg_delta,
        "sentinel_hurt": hurt_cnt,
        "status": status,
    }


def record_card_outcome(
    method_id: str,
    passed: bool,
    token_delta: float = 0.0,
    sentinel_hurt: bool = False,
    methods_file: Path = METHODS_FILE,
) -> dict[str, Any] | None:
    """原子更新方法卡实测收益账本，并按确定性规则维护 active/watch/deprecated 状态。"""
    from . import cards

    if type(passed) is not bool or type(sentinel_hurt) is not bool:
        raise ValueError("Card outcome flags must be boolean")
    if type(token_delta) not in (int, float) or not math.isfinite(token_delta):
        raise ValueError("Token delta must be a finite number")

    def edit(data):
        for m in data.get("methods") or []:
            if m.get("id") != method_id:
                continue
            prev = m.get("telemetry") if isinstance(m.get("telemetry"), dict) else {}
            telemetry = _accumulate_card_outcome(prev, passed, token_delta, sentinel_hurt)
            telemetry["updated_at"] = cards._now()
            cards._public(telemetry)
            m["telemetry"] = telemetry
            return telemetry
        return None

    return cards.edit_library(methods_file, "schema", edit)


def sync_card_telemetry_from_submissions(
    submissions_dir: Path, methods_file: Path = METHODS_FILE,
) -> dict[str, Any]:
    """用只读提交快照覆盖有命中的卡片账本；无命中的卡片保持原状。"""
    from . import cards

    def edit(data):
        methods = {m["id"]: m for m in data["methods"]}
        rollups: dict[str, dict[str, Any]] = {}
        for path in sorted(Path(submissions_dir).glob("*/meta.json")):
            meta = cards._read(path)
            if "card_telemetry_outcome" in meta:
                outcome = meta["card_telemetry_outcome"]
                if (not isinstance(outcome, dict) or type(outcome.get("passed")) is not bool
                        or not isinstance(outcome.get("cards"), list)):
                    continue
                passed = outcome["passed"]
                method_ids = {mid for mid in outcome["cards"] if isinstance(mid, str) and mid in methods}
            else:
                if (meta.get("status") == "生成中" or
                        meta.get("compile_status") in ("未配置官方工程", "编译不可用")):
                    continue
                method_ids = set()
                for key in ("telemetry_updated", "learned_cards"):
                    ids = meta.get(key)
                    if isinstance(ids, list):
                        method_ids = {mid for mid in ids if isinstance(mid, str) and mid in methods}
                        if method_ids:
                            break
                passed = (meta.get("review_passed") is not False and
                          ((meta.get("compile_passed") is True and meta.get("guard_passed") is not False)
                           or meta.get("status") == "已提交"))
                outcome = meta
            if not method_ids:
                continue
            delta = outcome.get("token_delta")
            if type(delta) not in (int, float) or not math.isfinite(delta):
                delta = 0.0
            hurt = outcome.get("sentinel_hurt") is True
            for mid in method_ids:
                rollups[mid] = _accumulate_card_outcome(rollups.get(mid, {}), passed, delta, hurt)

        updated_at = cards._now()
        for mid, method in methods.items():
            if mid not in rollups:
                continue
            telemetry = rollups[mid]
            previous = method.get("telemetry") or {}
            if "updated_at" in previous and previous == dict(telemetry, updated_at=previous["updated_at"]):
                continue
            telemetry["updated_at"] = updated_at
            cards._public(telemetry)
            method["telemetry"] = telemetry

    cards.edit_library(methods_file, "schema", edit)
    return summarize_card_telemetry(methods_file)


def summarize_card_telemetry(methods_file: Path = METHODS_FILE) -> dict[str, Any]:
    """汇总全部方法卡的收益账本与淘汰状态，供上层门禁评审。"""
    methods = load_methods(methods_file)
    by_status = {"active": 0, "watch": 0, "deprecated": 0}
    rows = []
    tracked = 0
    for m in methods:
        tel = m.get("telemetry") if isinstance(m.get("telemetry"), dict) else {}
        status = tel.get("status", "active")
        by_status[status] = by_status.get(status, 0) + 1
        hits = int(tel.get("hits") or 0)
        if hits > 0:
            tracked += 1
        rows.append(
            {
                "id": m["id"],
                "name": m["name"],
                "status": status,
                "hits": hits,
                "pass_with_card": int(tel.get("pass_with_card") or 0),
                "fail_with_card": int(tel.get("fail_with_card") or 0),
                "avg_token_delta": float(tel.get("avg_token_delta") or 0.0),
                "sentinel_hurt": int(tel.get("sentinel_hurt") or 0),
                "utility": compute_card_utility(m),
            }
        )
    rows.sort(key=lambda r: (-r["utility"], -r["hits"], r["id"]))
    return {
        "total_cards": len(methods),
        "tracked_cards": tracked,
        "by_status": by_status,
        "cards": rows,
    }
