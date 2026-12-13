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
    "ai": {"track3_mathlib2_bridge"},
    "prob": {"track3_mathlib2_bridge"},
    "analysis": {"track3_mathlib2_bridge"},
    "comb": {"track1_graph"},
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

# Index mathematical content only, including aliases used by older harvests.
# Provenance, certification diagnostics and cross-entry references are not topics.
LEMMA_FIELDS = (
    "name", "full_name", "domain", "statement_nl", "method_hint", "code",
    "signature", "statement", "lean", "summary", "idea", "description",
    "conclusion", "keywords", "keywords_en",
)

OFFICIAL_RULES = (
    "## 官方整包铁律（UTF-8 与协议）",
    "1. 整包一次性交 `formalise`：每条编号结论写成 `def claim_k : Prop := …`，"
    "或在 `skipped` 点名 `label` 并写具体理由；漏一条退回整包。",
    "2. 每条附 `prove_claim_k` 或 `refute_claim_k`；无证者写 ≥15 字符 `open` 且不超过三分之一；遵守 `as_printed`。",
    "3. 源码 UTF-8 无 BOM，只从 Mathlib 导入，禁止 `import MethodLoop` 与 `Mathlib2`、`sorry`、`native_decide` 等；提交前跑 `package-check`。",
    "4. 反例快筛优先：遇带显式常数、指数或边界参数的不等式命题，"
    "先代最小合法参数检验是否存在无默认值反例；若印刷版不成立且无 `junk_values`，"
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


def _harvest_lemmas(path, query_tokens, *, certified_only=False, min_score=1):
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
        if certified_only and entry.get("standalone_certified") is not True:
            continue
        parts = []
        for field in LEMMA_FIELDS:
            value = entry.get(field)
            if isinstance(value, str):
                parts.append(value)
            elif isinstance(value, list):
                parts.extend(item for item in value if isinstance(item, str))
        text = " ".join(parts)
        ranked.append((len(query_tokens & _tokens(text)), entry))
    ranked.sort(key=lambda pair: -pair[0])
    return [entry for score, entry in ranked if score >= min_score][:3]


def _render_lemma_legacy(entry: dict) -> str:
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


GENERIC_STOP_TOKENS = frozenset({
    # English prose glue does not count as evidence of mathematical relevance.
    "a", "an", "the", "and", "or", "but", "if", "iff", "as", "at", "by", "for",
    "of", "in", "on", "to", "with", "from", "into", "is", "are", "was", "were",
    "be", "been", "being", "has", "have", "had", "no", "not", "it", "its",
    "they", "their", "we", "our", "all", "any", "each", "every", "some", "let",
    "then", "that", "these", "those", "this", "such", "where", "when", "which",
    "only", "also", "than", "over", "under", "between", "there", "new", "still",
    # Generic mathematical scaffolding is not a topic match either.
    "exist", "exists", "given", "define", "defined", "holds", "obeys", "implies",
    "true", "false", "corollary", "claim", "functions", "numbers", "value", "values",
    "equal", "equals", "result", "using", "show", "satisfies", "satisfying",
    "following", "stated", "printed",
    "graph", "edge", "edges", "bound", "bounds", "measure", "finite", "card",
    "set", "sum", "theorem", "lemma", "proposition", "proof", "real", "nat",
    "number", "function", "inequality", "图", "图论", "边", "界", "集", "和",
    "定理", "引理", "证明", "函数", "不等式",
    # Broad probability labels do not identify a reusable proof mechanism.
    "martingale", "concentration",
})


def _gated(cards, tokens, fields, limit, threshold, bonus=None):
    # Admission uses relevance alone; bonuses only order admitted candidates.
    admitted = [c for c in cards
                if len(tokens & (_tokens(_text_of(c, fields)) - GENERIC_STOP_TOKENS))
                >= threshold]
    return _select_top(admitted, tokens, fields, limit, bonus)


def _render_lemma(entry, mode):
    name = entry.get("name") or entry.get("id") or "lemma"
    summary = entry.get("statement_nl", "")
    head = f"- `{name}` — {summary}"
    code = entry.get("code", "")
    if mode == "full_code" and code:
        return head + "\n```lean\n" + code.rstrip() + "\n```"
    if mode == "signature":
        # Anchored declarations avoid imports and namespace preambles. Match the
        # declaration assignment, not a default parameter's nested assignment.
        match = re.search(r"(?m)^\s*(?:(?:private|protected|noncomputable)\s+)*(?:theorem|lemma|def)\s+", code)
        signature = ""
        if match:
            declaration = code[match.start():].strip()
            depth = 0
            for token in re.finditer(r"[({\[]|[)}\]]|:=", declaration):
                value = token.group()
                if value in ("(", "{", "["):
                    depth += 1
                elif value in (")", "}", "]"):
                    depth -= 1
                elif depth == 0:
                    signature = declaration[:token.start()].rstrip()
                    break
            else:
                signature = declaration
        if signature:
            head += "\n```lean\n" + signature + "\n```"
        if entry.get("method_hint"):
            head += "\n" + entry["method_hint"]
    return head


def _compose(header, blocks):
    return "\n\n".join(part for part in [header, *(b[1] for b in blocks)] if part)


def _fit(header, blocks, max_bytes, *, return_blocks=False):
    """Drop whole entries, including signatures and code, under one total cap."""
    blocks = list(blocks)
    while blocks and len(_compose(header, blocks).encode("utf-8")) > max_bytes:
        idx = min(range(len(blocks)), key=lambda i: (blocks[i][0], -i))
        blocks.pop(idx)
    text = _compose(header, blocks)
    if len(text.encode("utf-8")) > max_bytes:
        # Only the fixed, non-code protocol may be shortened for tiny budgets.
        text = header.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")
    return (text, blocks) if return_blocks else text


def build_context_bundle(query: str, domain: str | None = None, max_bytes: int = 5000,
                         harvested_json: str | None = None, *, legacy_v3=False,
                         abstain_low_confidence=True, min_method_score=2,
                         min_review_score=2, min_error_score=2, min_lemma_score=2,
                         certified_only=True, lemma_mode="signature",
                         include_protocol=True) -> dict:
    if max_bytes < 0:
        raise ValueError("max_bytes must be nonnegative")
    if lemma_mode not in {"name_only", "signature", "full_code"}:
        raise ValueError("invalid lemma_mode")
    thresholds = dict(methods=min_method_score, review=min_review_score,
                      errors=min_error_score, lemmas=min_lemma_score)
    if any(v < 0 for v in thresholds.values()):
        raise ValueError("thresholds must be nonnegative")
    tokens = _tokens(query)
    methods = _load("methods/library.json")["methods"]
    reviews = _load("methods/review_fidelity_cards.json")
    errors = _load("methods/error_fix_cards.json")
    if legacy_v3:
        selected = dict(methods=_select_methods(methods, tokens, domain),
                        review=_select_top(reviews, tokens, RF_FIELDS, 4),
                        errors=_select_top(errors, tokens, EF_FIELDS, 3, _error_bonus),
                        lemmas=_harvest_lemmas(harvested_json, tokens))
    else:
        tokens -= GENERIC_STOP_TOKENS
        def threshold(key):
            return thresholds[key] if abstain_low_confidence else 0
        methods = [c for c in methods if c.get("telemetry", {}).get("status") != "deprecated"]
        selected = dict(
            methods=_gated(methods, tokens, METHOD_FIELDS, 4, threshold("methods"), _method_bonus(domain)),
            review=_gated(reviews, tokens, RF_FIELDS, 4, threshold("review")),
            errors=_gated(errors, tokens, EF_FIELDS, 3, threshold("errors"), _error_bonus),
            lemmas=_harvest_lemmas(harvested_json, tokens, certified_only=certified_only,
                                   min_score=threshold("lemmas")))
    renderers = dict(methods=_render_method, review=_render_rf, errors=_render_ef,
                     lemmas=_render_lemma_legacy if legacy_v3 else lambda e: _render_lemma(e, lemma_mode))
    titles = dict(methods="方法卡", review="语义漂移防线", errors="Lean 调试层修复", lemmas="外部引理")
    priorities = dict(methods=30, review=40, errors=50, lemmas=20)
    blocks = []
    for source, entries in selected.items():
        for entry in entries:
            identifier = entry.get("id") if source != "lemmas" else entry.get("name", entry.get("id", "lemma"))
            blocks.append((priorities[source], "## " + titles[source] + "\n" + renderers[source](entry), source, identifier))
    protocol = "\n".join(OFFICIAL_RULES) if include_protocol else ""
    text, kept = _fit(protocol, blocks, max_bytes, return_blocks=True)
    ids = {key: [] for key in selected}
    dropped = {key: [] for key in selected}
    for block in blocks:
        (ids if block in kept else dropped)[block[2]].append(block[3])
    return dict(text=text, bytes_utf8=len(text.encode("utf-8")),
                abstained=not any(ids.values()), mode="legacy_v3" if legacy_v3 else "v4_gated",
                selected_ids=ids, thresholds=thresholds, dropped_for_budget=dropped)


def build_context(query: str, domain: str | None = None, max_bytes: int = 5000,
                  harvested_json: str | None = None, **kwargs) -> str:
    return build_context_bundle(query, domain, max_bytes, harvested_json, **kwargs)["text"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--domain", choices=sorted(DOMAIN_TRACKS), default=None)
    parser.add_argument("--max-bytes", type=int, default=5000)
    parser.add_argument("--harvested-json", default=None)
    parser.add_argument("--legacy-v3", action="store_true")
    parser.add_argument("--no-abstain", dest="abstain_low_confidence", action="store_false")
    parser.add_argument("--include-uncertified", dest="certified_only", action="store_false")
    parser.add_argument("--lemma-mode", choices=["name_only", "signature", "full_code"], default="signature")
    parser.add_argument("--no-protocol", dest="include_protocol", action="store_false")
    for source in ("method", "review", "error", "lemma"):
        parser.add_argument(f"--min-{source}-score", type=int, default=2)
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = vars(parser.parse_args(argv))
    as_json = args.pop("as_json")
    bundle = build_context_bundle(**args)
    sys.stdout.write((json.dumps(bundle, ensure_ascii=False) if as_json else bundle["text"]) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
