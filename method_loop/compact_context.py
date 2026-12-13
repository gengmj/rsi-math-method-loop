"""按需构建轻量 Lean 审计上下文。

读取仓库内的结构化方法库、语义漂移防线卡与调试层修复卡，按关键词与领域
相关性打分，组装一份可放入动态前缀的 Markdown 片段；输出 UTF-8 字节数
严格不超过 `--max-bytes`（默认 5000）。

用法：
    python -X utf8 -m method_loop.compact_context --query "graph container"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
METHODS_DIR = REPO_ROOT / "methods"

DOMAIN_TRACKS = {
    "graph": {"track1_graph"},
    "nt": {"track3_mathlib2_nt", "track3_mathlib2_bridge"},
    "alg": {"track3_mathlib2_nt", "track3_mathlib2_bridge"},
    "seq": {"track2_coding"},
    "other": set(),
}

METHOD_FIELDS = (
    "id", "name", "keywords", "bottleneck_pattern", "core_transformation",
    "required_hypotheses", "failure_conditions", "proven_variants",
)
RF_FIELDS = (
    "id", "title", "keywords", "symptom_pattern", "rule", "anti_pattern", "fix_strategy",
)
EF_FIELDS = ("id", "category", "error_signature", "keywords", "fix_pattern")

OFFICIAL_RULES = (
    "## 官方整包铁律（UTF-8 与协议）",
    "1. 整包一次性交 `formalise`：每条编号结论写成 `def claim_k : Prop := …`，"
    "或在 `skipped` 点名 `label` 并写具体理由；漏一条退回整包。",
    "2. 每条附 `prove_claim_k` 或 `refute_claim_k`；无证者写 ≥15 字符 `open` 且不超过三分之一；遵守 `as_printed`。",
    "3. 源码 UTF-8 无 BOM，只从 Mathlib 导入，禁止 `import MethodLoop` 与 `Mathlib2`、`sorry`、`native_decide` 等；提交前跑 `package-check`。",
    "4. 反例快筛优先：遇带显式常数或指数的不等式（如 Hoeffding–Azuma、浓度界、边界参数），"
    "先代 `k=1` 或最小合法参数心算检验；若印刷版不成立且无 `junk_values`，"
    "优先写出简洁的 `theorem refute_claim_k : ¬ claim_k`。",
)


def _load(rel: str):
    return json.loads((REPO_ROOT / rel).read_text(encoding="utf-8-sig"))


def _tokens(text: str) -> set[str]:
    out: set[str] = set()
    for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text or ""):
        if len(word) >= 2:
            out.add(word.lower())
    for run in re.findall(r"[\u4e00-\u9fff]+", text or ""):
        if len(run) >= 2:
            out.add(run)
            out.update(run[i:i + 2] for i in range(len(run) - 1))
    return out


def _text_of(card: dict, fields) -> str:
    parts: list[str] = []
    for field in fields:
        value = card.get(field)
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    parts.extend(str(v) for v in item.values() if isinstance(v, str))
    return " ".join(parts)


def _clip(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _rank(cards, query_tokens: set[str], fields, bonus=None):
    scored = []
    for card in cards:
        score = len(query_tokens & _tokens(_text_of(card, fields)))
        if bonus is not None:
            score += bonus(card)
        scored.append((score, card))
    scored.sort(key=lambda pair: (-pair[0], pair[1].get("id", "")))
    return scored


def _method_bonus(domain):
    allowed = DOMAIN_TRACKS.get(domain or "", set())

    def bonus(card: dict) -> int:
        return 3 if card.get("track") in allowed else 0

    return bonus


def _error_bonus(card: dict) -> int:
    return min(int(card.get("hit_count") or 0), 80) // 20


def _select_methods(cards, query_tokens, domain):
    ranked = _rank(cards, query_tokens, METHOD_FIELDS, _method_bonus(domain))
    positive = [card for score, card in ranked if score > 0][:4]
    if len(positive) >= 3:
        return positive
    chosen = positive
    chosen_ids = {card["id"] for card in chosen}
    for _, card in ranked:
        if card["id"] not in chosen_ids:
            chosen.append(card)
            chosen_ids.add(card["id"])
        if len(chosen) >= 3:
            break
    return chosen


def _select_top(cards, query_tokens, fields, limit, bonus=None):
    return [card for _, card in _rank(cards, query_tokens, fields, bonus)][:limit]


def _render_method(card: dict) -> str:
    name = _clip(card.get("name", ""), 50)
    core = _clip(card.get("core_transformation", ""), 64)
    failure = _clip("；".join(card.get("failure_conditions") or []), 44)
    lines = [f"### `{card['id']}` {name}", f"- 变换：{core}"]
    if failure:
        lines.append(f"- 边界：{failure}")
    return "\n".join(lines)


def _render_rf(card: dict) -> str:
    return (f"- `{card['id']}` {_clip(card.get('title', ''), 36)}："
            f"{_clip(card.get('rule', ''), 48)}")


def _render_ef(card: dict) -> str:
    return (f"- `{card['id']}` ｜ {_clip(card.get('error_signature', ''), 52)}："
            f"{_clip(card.get('fix_pattern', ''), 56)}")


def _harvest_lemmas(path, query_tokens):
    if not path:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    if isinstance(data, dict):
        for key in ("lemmas", "harvested_lemmas", "theorems", "methods", "items"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = list(data.values())
    if not isinstance(data, list):
        return []
    ranked = []
    for entry in data:
        if not isinstance(entry, dict):
            continue
        text = " ".join(str(v) for v in entry.values() if isinstance(v, str))
        ranked.append((len(query_tokens & _tokens(text)), entry))
    ranked.sort(key=lambda pair: -pair[0])
    return [entry for score, entry in ranked if score > 0][:3]


def _render_lemma(entry: dict) -> str:
    name = entry.get("full_name") or entry.get("name") or entry.get("id") or "lemma"
    signature = entry.get("signature") or entry.get("statement") or entry.get("lean") or ""
    idea = (entry.get("summary") or entry.get("idea") or entry.get("description")
            or entry.get("conclusion") or "")
    head = f"- `{_clip(str(name), 40)}`"
    if signature:
        head += f"：{_clip(str(signature), 60)}"
    if idea:
        head += f" — {_clip(str(idea), 60)}"
    return head


def _compose(header: str, blocks) -> str:
    body = "\n\n".join(block for _, block in blocks)
    return header + "\n\n" + body if body else header


def _fit(header: str, blocks, max_bytes: int) -> str:
    blocks = list(blocks)
    while len(_compose(header, blocks).encode("utf-8")) > max_bytes:
        # 先移除优先级最低的可选块（维护插入顺序的稳定选择）。
        droppable = [(priority, idx) for idx, (priority, _) in enumerate(blocks) if priority < 100]
        if not droppable:
            break
        _, idx = min(droppable, key=lambda item: (item[0], -item[1]))
        blocks.pop(idx)
    text = _compose(header, blocks)
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    encoded = encoded[:max_bytes]
    while encoded:
        try:
            return encoded.decode("utf-8")
        except UnicodeDecodeError:
            encoded = encoded[:-1]
    return ""


def build_context(query: str, domain: str | None = None, max_bytes: int = 5000,
                  harvested_json: str | None = None) -> str:
    query_tokens = _tokens(query)
    methods = _load("methods/library.json")["methods"]
    review_cards = _load("methods/review_fidelity_cards.json")
    error_cards = _load("methods/error_fix_cards.json")

    selected_methods = _select_methods(methods, query_tokens, domain)
    selected_review = _select_top(review_cards, query_tokens, RF_FIELDS, 4)
    selected_errors = _select_top(error_cards, query_tokens, EF_FIELDS, 3, _error_bonus)
    harvested = _harvest_lemmas(harvested_json, query_tokens)

    header = "# 轻量方法上下文"
    blocks = []
    if selected_methods:
        block = "## 方法卡（Top %d）\n" % len(selected_methods) + "\n\n".join(
            _render_method(card) for card in selected_methods)
        blocks.append((30, block))
    if selected_review:
        block = "## 语义漂移防线（Top 4）\n" + "\n".join(_render_rf(card) for card in selected_review)
        blocks.append((40, block))
    if selected_errors:
        block = "## Lean 调试层修复（Top 3）\n" + "\n".join(_render_ef(card) for card in selected_errors)
        blocks.append((50, block))
    if harvested:
        block = "## 外部引理（Top %d）\n" % len(harvested) + "\n".join(
            _render_lemma(entry) for entry in harvested)
        blocks.append((20, block))
    blocks.append((100, "\n".join(OFFICIAL_RULES)))
    return _fit(header, blocks, max_bytes)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--domain", choices=sorted(DOMAIN_TRACKS), default=None)
    parser.add_argument("--max-bytes", type=int, default=5000)
    parser.add_argument("--harvested-json", default=None)
    args = parser.parse_args(argv)
    text = build_context(args.query, domain=args.domain, max_bytes=args.max_bytes,
                         harvested_json=args.harvested_json)
    sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
