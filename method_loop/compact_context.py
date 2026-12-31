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
import math
import re
import shlex
import subprocess
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
METHODS_DIR = REPO_ROOT / "methods"

DOMAIN_TRACKS = {
    "graph": {"track1_graph"},
    "nt": {"track3_mathlib2_nt", "track3_mathlib2_bridge"},
    "alg": {"track3_mathlib2_nt", "track3_mathlib2_bridge"},
    "seq": {"track2_coding"},
    "ai": {"track3_mathlib2_bridge"},
    "econ": {"track3_mathlib2_bridge"},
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


# Legacy tokenization above remains frozen for the v3 ablation. These mappings
# apply to both query and corpus in v4.1, before admission and IDF scoring.
LATEX_CONCEPTS = (
    (r"\\operatorname\s*\{\s*tr\s*\}|\\tr(?![A-Za-z])", " trace "),
    (r"\\det(?![A-Za-z])", " determinant "),
    (r"\\mathbb\s*\{?E\}?|\\E(?![A-Za-z])|𝔼", " expectation "),
    (r"\\mathbb\s*\{?P\}?|\\Pr(?![A-Za-z])|ℙ", " probability "),
    (r"\\binom(?![A-Za-z])", " binomial choose "),
    (r"\bD_?\s*\{\s*KL\s*\}|\bD_KL\b|\bKL\b", " kl divergence "),
    (r"(?:\\\||\|)[^\n]*?(?:\\\||\|)\s*_\s*\{?F\}?", " frobenius norm "),
    (r"\\ell\s*_\s*\{?1\}?|ℓ₁", " l1 sparse "),
    (r"\\nabla(?![A-Za-z])|∇", " gradient smooth "),
    (r"\\(?:varphi|phi)(?![A-Za-z])|φ|ϕ", " totient "),
    (r"\bK_", " clique graph "),
    (r"\\chi(?![A-Za-z])|χ", " characteristic polynomial "),
    (r"\\gamma(?![A-Za-z])|γ", " gamma "),
)

IRREGULAR_STEMS = {
    "matrices": "matrix", "indices": "index", "vertices": "vertex",
    "eigenvalues": "eigenvalue", "minimizers": "minimizer",
    "probabilities": "probability", "inequalities": "inequality",
    "identities": "identity", "policies": "policy", "strategies": "strategy",
    "converges": "converge", "converged": "converge", "converging": "converge",
    "minimizes": "minimize", "minimized": "minimize", "minimizing": "minimize",
    "telescoping": "telescope", "telescopes": "telescope",
    "sampling": "sample", "sampled": "sample", "bounded": "bound",
    "bounding": "bound", "optimized": "optimize", "optimizing": "optimize",
}


def _stem(word: str) -> str:
    if word in IRREGULAR_STEMS:
        return IRREGULAR_STEMS[word]
    if (len(word) > 4 and word.endswith("s")
            and not word.endswith(("ss", "is", "us", "ics"))):
        return word[:-1]
    return word


def _normalized_tokens(text: str) -> set[str]:
    text = text or ""
    for pattern, replacement in LATEX_CONCEPTS:
        text = re.sub(pattern, replacement, text)
    # Keep full Lean identifiers as well as their mathematical components.
    pieces = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).replace("_", " ")
    return {_stem(word) for word in _tokens(text + " " + pieces)}


CONCEPT_CLUSTERS = {
    "prob_info": "gaussian gaussianreal bernoulli chernoff kl kullback divergence entropy probability distribution mgf variance expectation kernel likelihood 高斯 概率 散度",
    "spectral_linalg": "matrix frobenius hermitian gram eigenvalue spectral quadratic rank neumann determinant trace sparse nullspace 矩阵 稀疏 谱界",
    "opt_rl": "gradient descent smooth polyak lojasiewicz bellman contraction discount reinforcement minimizer hedge regret 梯度 优化 收缩 遗憾",
    "econ_game": "minimax vickrey vcg auction truthful bidding game payoff nash mechanism 博弈 拍卖 报价 机制",
    "alg_comm": "amortized potential telescope tarjan yao randomized communication rectangle fooling complexity algorithm 摊还 势能 通信 矩形",
    "nt_poly": "prime totient coprime gcd polynomial vandermonde stirling divisor radical ideal ring colon euler tprod multipliable 素数 多项式 互素 欧拉",
    "graph_comb": "graph clique triangle independent matching ramsey container partition chromatic hypergraph incidence bipartite 图论 二部 划分 匹配",
    "convex_analysis": "convex simplex jensen convexon logconvex holder integral convexity continuity 凸性 单纯形 积分",
}
CONCEPT_CLUSTERS = {key: frozenset(value.split()) for key, value in CONCEPT_CLUSTERS.items()}


def _concepts(tokens):
    return {key: tokens & anchors for key, anchors in CONCEPT_CLUSTERS.items()
            if tokens & anchors}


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


def _read_lemmas(path, *, certified_only=False):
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
    entries = []
    for entry in data:
        if not isinstance(entry, dict):
            continue
        if certified_only and entry.get("standalone_certified") is not True:
            continue
        entries.append(entry)
    return entries


def _harvest_lemmas(path, query_tokens, *, certified_only=False, min_score=1):
    ranked = []
    for entry in _read_lemmas(path, certified_only=certified_only):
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


def _lemma_text(entry):
    # Nested objects can contain provenance; only textual topic fields count.
    parts = []
    for field in LEMMA_FIELDS:
        value = entry.get(field)
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            parts.extend(item for item in value if isinstance(item, str))
    return " ".join(parts)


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


@lru_cache(maxsize=4096)
def _public_tokens(content: str) -> frozenset[str]:
    """Reuse normalization across queries; edited public text gets a new key."""
    return frozenset(_normalized_tokens(content))


def _semantic_select(query, banks, thresholds, domain, *, abstain, reranker=None,
                     bundled_lemmas=False):
    """IDF shortlist, concept-consistency rerank, then optional external order.

    A reranker is called once as ``reranker(query, candidates)``. Each candidate
    has ``key`` (``source:id``), ``source``, ``id``, ``score``, ``stage1_score``,
    ``concepts``, ``matched_tokens`` and mathematical ``content``. Return a list
    of candidate keys in preferred order; omitted keys retain their relative
    order. Unknown or duplicate keys raise ValueError. Only admitted, coherent
    Top-K entries are exposed, so a callback cannot bypass confidence gates.
    """
    fields = dict(methods=METHOD_FIELDS, review=RF_FIELDS, errors=EF_FIELDS,
                  lemmas=LEMMA_FIELDS)
    stops = {_stem(word) for word in GENERIC_STOP_TOKENS}
    raw_query = _normalized_tokens(query)
    query_tokens = raw_query - stops
    query_concepts = _concepts(raw_query)
    # An incidental single word must not overrule a multi-anchor subject.
    maximum = max((len(hits) for hits in query_concepts.values()), default=0)
    primary = {key for key, hits in query_concepts.items() if len(hits) == maximum}
    records = []
    for source, cards in banks.items():
        normalize = _normalized_tokens if source == "lemmas" and not bundled_lemmas else _public_tokens
        for index, card in enumerate(cards):
            content = (_lemma_text(card) if source == "lemmas"
                       else _text_of(card, fields[source]))
            raw_tokens = normalize(content)
            tokens = raw_tokens - stops
            identifier = (card.get("name") or card.get("id") or f"lemma_{index}"
                          if source == "lemmas" else card.get("id", str(index)))
            concepts = _concepts(raw_tokens)
            if not concepts and source == "methods":
                # A taxonomy backstop for older number-theory cards whose
                # descriptions use only broad asymptotic/quantifier vocabulary.
                if card.get("track") == "track3_mathlib2_nt":
                    concepts = {"nt_poly": set()}
            records.append(dict(source=source, id=identifier, entry=card,
                                content=content, tokens=tokens,
                                concepts=concepts))
    frequencies = Counter(token for record in records for token in record["tokens"])
    idf = {token: 1.0 + math.log((len(records) + 1) / (count + 1))
           for token, count in frequencies.items()}
    # Equal token scores are common across related papers. Prefer a contiguous
    # phrase (including words in a Lean identifier) before lexical ID order.
    phrase = query.strip().casefold().replace("_", " ")
    shortlisted = []
    for source in banks:
        admitted = []
        for record in records:
            if record["source"] != source:
                continue
            matched = query_tokens & record["tokens"]
            if len(matched) < (thresholds[source] if abstain else 0):
                continue
            score = sum(idf[token] for token in matched)
            # Bonuses order relevant items, never establish admission.
            if source == "methods":
                score += _method_bonus(domain)(record["entry"]) * 0.2
            elif source == "errors":
                score += _error_bonus(record["entry"]) * 0.2
            phrase_hit = phrase in record["content"].casefold().replace("_", " ")
            record.update(stage1_score=score, matched_tokens=sorted(matched), phrase_hit=phrase_hit)
            admitted.append(record)
        admitted.sort(key=lambda r: (-r["stage1_score"], not r["phrase_hit"], r["id"]))
        for record in admitted[:24]:
            same = primary & record["concepts"].keys()
            # With the gate disabled, retain the v4 no-abstain behavior.
            if abstain and primary and record["concepts"] and not same:
                continue
            # Reward multiple shared anchors without letting broad prose win.
            coherence = sum(len(query_concepts[key] & record["concepts"][key])
                            for key in same)
            record["score"] = record["stage1_score"] + 1.5 * len(same) + 0.5 * coherence
            record["key"] = source + ":" + str(record["id"])
            shortlisted.append(record)
    shortlisted.sort(key=lambda r: (-r["score"], not r["phrase_hit"], r["key"]))
    if reranker is not None and shortlisted:
        # Expose copies containing mathematical fields only, not private metadata.
        candidates = [dict(key=r["key"], source=r["source"], id=r["id"],
                           score=r["score"], stage1_score=r["stage1_score"],
                           concepts=sorted(r["concepts"]),
                           matched_tokens=list(r["matched_tokens"]), content=r["content"])
                      for r in shortlisted]
        order = reranker(query, candidates)
        allowed = {r["key"] for r in shortlisted}
        if (not isinstance(order, (list, tuple))
                or any(not isinstance(key, str) or key not in allowed for key in order)
                or len(order) != len(set(order))):
            raise ValueError("reranker must return unique admitted candidate keys")
        priority = {key: index for index, key in enumerate(order)}
        shortlisted.sort(key=lambda r: priority.get(r["key"], len(priority)))
    limits = dict(methods=4, review=4, errors=3, lemmas=3)
    selected = {source: [] for source in banks}
    for record in shortlisted:
        group = selected[record["source"]]
        if len(group) < limits[record["source"]]:
            group.append(record["entry"])
    return selected


def _command_reranker(command):
    """JSON stdin {query,candidates}; JSON stdout {order:[source:id,...]}.

    The command is an explicit opt-in, executed without a shell, with a 30s
    timeout. Failures are reported rather than silently changing retrieval.
    """
    argv = shlex.split(command)
    if not argv:
        raise ValueError("rerank command must not be empty")

    def rerank(query, candidates):
        result = subprocess.run(argv, input=json.dumps(dict(query=query, candidates=candidates),
                                                      ensure_ascii=False),
                                capture_output=True, text=True, encoding="utf-8",
                                check=True, timeout=30)
        response = json.loads(result.stdout)
        if not isinstance(response, dict) or "order" not in response:
            raise ValueError("rerank command must return a JSON object with order")
        return response["order"]

    return rerank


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
                         include_protocol=True, reranker=None) -> dict:
    """Build a byte-capped bundle using offline deterministic v4.1 retrieval.

    ``harvested_json=None`` selects the bundled certified pool outside v3.
    An explicit path replaces that pool. See ``_semantic_select`` for the
    optional reranker callback protocol; v3 never calls a reranker.
    """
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
        methods = [c for c in methods if c.get("telemetry", {}).get("status") != "deprecated"]
        lemma_path = (METHODS_DIR / "certified_mathlib_lemmas.json"
                      if harvested_json is None else harvested_json)
        banks = dict(methods=methods, review=reviews, errors=errors,
                     lemmas=_read_lemmas(lemma_path, certified_only=certified_only))
        selected = _semantic_select(query, banks, thresholds, domain,
                                    abstain=abstain_low_confidence, reranker=reranker,
                                    bundled_lemmas=harvested_json is None)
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
    parser.add_argument("--rerank-cmd", default=None,
                        help="opt-in JSON stdin/stdout reranker command (no shell, 30s timeout)")
    parser.add_argument("--no-abstain", dest="abstain_low_confidence", action="store_false")
    parser.add_argument("--include-uncertified", dest="certified_only", action="store_false")
    parser.add_argument("--lemma-mode", choices=["name_only", "signature", "full_code"], default="signature")
    parser.add_argument("--no-protocol", dest="include_protocol", action="store_false")
    for source in ("method", "review", "error", "lemma"):
        parser.add_argument(f"--min-{source}-score", type=int, default=2)
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = vars(parser.parse_args(argv))
    as_json = args.pop("as_json")
    command = args.pop("rerank_cmd")
    if command is not None:
        args["reranker"] = _command_reranker(command)
    bundle = build_context_bundle(**args)
    sys.stdout.write((json.dumps(bundle, ensure_ascii=False) if as_json else bundle["text"]) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
