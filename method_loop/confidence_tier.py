"""Deterministic confidence routing. Kernel evidence is supplied by the caller."""
from functools import lru_cache
import json
import math
from pathlib import Path
import re

from .lean_diag import _tokens, mask_comments, package_problems

REPO_ROOT = Path(__file__).resolve().parents[1]
STATES = ("equivalent", "drifted", "inconclusive")
ACTIONS = ("reject_immediately", "reject_with_drift_report", "abstain_escalate",
           "auto_pass_candidate", "gold_anchor")
TIERS = tuple(f"T{i}" for i in range(len(ACTIONS)))


def assess_kernel_layer(compiled: bool, guard_ok: bool = True, axioms_ok: bool = True,
                        signature_ok: bool = True) -> dict:
    reasons = [name for name, ok in (("compile_failed", compiled), ("guard_failed", guard_ok),
              ("axioms_failed", axioms_ok), ("signature_failed", signature_ok)) if not ok]
    return dict(passed=not reasons, score=float(not reasons), reasons=reasons)


@lru_cache(maxsize=1)
def _seed_signatures():
    catalog = json.loads((REPO_ROOT / "knowledge/catalog.json").read_text(encoding="utf8"))
    return {" ".join(t["signature"].split()) for t in catalog["theorems"]}


# Delimit declarations and their top-level binders before inspecting propositions.
_DECL = re.compile(r"(?m)^[ \t]*(?:@\[[^\]\n]*\]\s*)*(?:(?:private|protected|noncomputable)\s+)*"
                   r"(theorem|lemma|example|def|abbrev|structure|end|namespace|section|variable)\b")
_OPEN = "([{⟨"
_CLOSE = ")]}⟩"


def _header(block):
    binders, depth, start = [], 0, 0
    colon = None
    for i, c in enumerate(block):
        if depth == 0 and block.startswith(":=", i):
            return binders, block[colon+1:i].strip() if colon is not None else "", block[i+2:].strip()
        if depth == 0 and c == ":" and colon is None:
            colon = i
        if c in _OPEN:
            if depth == 0:
                start = i + 1
            depth += 1
        elif c in _CLOSE:
            depth -= 1
            if depth == 0 and colon is None:
                names, sep, typ = block[start:i].partition(":")
                if sep:
                    binders.extend((name, typ.strip()) for name in names.split())
    return binders, block[colon+1:].strip() if colon is not None else "", ""


def _occurs(name, text):
    return bool(re.search(r"(?<![\w'])" + re.escape(name) + r"(?![\w'])", text))


def _direct_bridge(proof, bridges, bound_names):
    # Simple introductions only add names; they do not derive a new premise.
    introduced = set()
    while True:
        if lam := re.match(r"fun\s+([\w'\s]+)=>\s*", proof):
            introduced.update(lam[1].split())
            proof = proof[lam.end():]
        elif tactics := re.match(r"by\s+", proof):
            proof = proof[tactics.end():]
            while intro := re.match(r"intro[ \t]+([\w' \t]+)(?:;|\r?\n)\s*", proof):
                introduced.update(intro[1].split())
                proof = proof[intro.end():]
            exact = re.match(r"exact\s+", proof)
            if not exact:
                return False
            proof = proof[exact.end():]
        else:
            break
    bound_names = bound_names | introduced
    bridges = bridges - introduced  # A new local may shadow an earlier bridge.
    terms = []
    for token in _tokens(proof):
        # Parentheses around a name do not make it a derived premise.
        if token == ")" and len(terms) >= 2 and terms[-2] == "(" and terms[-1] in bound_names:
            terms[-2:] = [terms[-1]]
        else:
            terms.append(token)
    return bool(terms and terms[0] in bridges and all(t in bound_names for t in terms[1:]))


def _unconstrained_predicate(binders, goal, proof):
    """Flag an assumed bridge to a predicate on the goal's result side."""
    abstract_types = {name for name, typ in binders if re.fullmatch(
        r"(?:Type|Sort)(?:\*|\s+(?:[\w']+|\([\w'\s()+]+\)))?", typ)}
    bound_names = {name for name, _ in binders}
    result = re.split(r"→|->", goal)[-1].strip()
    for predicate, typ in binders:
        domains = re.split(r"→|->", typ)
        if len(domains) < 2 or domains[-1].strip() != "Prop":
            continue
        head = r"^(?:∀[^,]*,\s*)*" + re.escape(predicate) + r"(?![\w'])"
        if not re.match(head, result):
            continue
        bridges = set()
        for name, premise in binders:
            sides = re.split(r"→|->|↔", premise)
            if len(sides) > 1 and re.match(head, sides[-1].strip()):
                bridges.add(name)
        if not bridges:
            continue
        # On a concrete domain the missing predicate definition matters in
        # its own right. On a bound type, composing assumptions is normal;
        # retain the flag for a direct use of the bridge on supplied binders.
        abstract = any(_occurs(name, dom) for name in abstract_types for dom in domains[:-1])
        if not abstract or _direct_bridge(proof, bridges, bound_names):
            return True
    return False


def _literal_eq(goal):
    # Whitelist literal arithmetic and list-index syntax on both sides.
    literal = re.sub(r"\b(?:Nat|Int|some|none)\b", "", goal)
    return (goal.count("=") == 1 and bool(re.search(r"\d", literal))
            and bool(re.fullmatch(r"[\s\d()\[\],:?ℕℤ+*/^%=-]+", literal)))


def _split_exists(goal):
    depth = 0
    for i, c in enumerate(goal):
        depth += (c in _OPEN) - (c in _CLOSE)
        if depth == 0 and c == "∧":
            return all(re.fullmatch(r"\(\s*∃.+\)", side.strip(), re.S)
                       for side in (goal[:i], goal[i+1:]))
    return False


def _rich(nl):
    joins = re.findall(r"\band\b|\bboth\b|[=；;]|并且|同时|以及|且", nl, re.I)
    return len(nl.strip()) >= 40 and bool(joins)


def _nat_risks(block, binders, goal):
    """Recognize explicit Nat operations; avoid guessing across numeric domains."""
    other_domain = re.search(r"\b(?:Int|Rat|Real|Complex|Fin|ZMod)\b|[ℤℚℝℂ]", block)
    nat_names = {name for name, typ in binders if typ in ("Nat", "ℕ")}
    op = r"(?:/|-(?!>))"
    arithmetic = re.search(r"[\w)\]]\s*" + op + r"\s*[\w(]", block)
    explicit = re.search(r"\bNat\.(?:div|sub)\b", block)
    nat_op = explicit or (arithmetic and (
        (not other_domain and re.search(r"\bNat\b|ℕ", block)) or any(
            re.search(r"(?<![\w'])" + re.escape(n) + r"(?![\w'])\s*" + op, block)
            for n in nat_names)))
    premises = [typ for _, typ in binders] + re.split(r"→|->", goal)[:-1]
    unbounded = nat_op and not any(re.search(r"≠\s*0|!=\s*0|≤|<|>\s*0", t) for t in premises)

    # Plain numerals default to Nat only in the absence of another domain.
    # The left operand must be a literal, not the end of e.g. x^2 or x+2.
    degenerate = False
    pattern = r"(?:\(\s*(\d+)\s*:\s*(?:Nat|ℕ)\s*\)|\b(\d+))\s*-\s*(\d+)\b"
    for m in re.finditer(pattern, block):
        before = block[:m.start()].rstrip()[-1:]
        after = block[m.end():].lstrip()[:1]
        if ((not before or before in "(=,:<>≤≥∧∨") and (not after or after not in "^*/.%")
                and (m[1] or not other_domain) and int(m[1] or m[2]) < int(m[3])):
            degenerate = True
            break
    return degenerate, unbounded


def assess_structural_layer(lean_code: str, nl_statement: str = "",
                            formal_json: dict | None = None) -> dict:
    code = mask_comments(lean_code).strip()
    # Quoted text is data, not a command, literal equation or side condition.
    code = re.sub(r'"(?:\\.|[^"\\])*"', '"_"', code, flags=re.S)
    fatal, red, yellow = [], set(), set()
    meta = formal_json or {}
    claims, skipped = meta.get("claims"), meta.get("skipped")
    n = len(skipped) if isinstance(skipped, list) else 0
    if not code and not (claims == [] and 0 < n < 10 and not package_problems(meta, "")):
        fatal.append("empty_lean_source")
    if isinstance(claims, list) and ((not claims and n >= 10) or (n >= 15 and n > 3*len(claims))):
        fatal.append("mass_skipped_formalisation")
    if re.search(r"(?<![\w'])(sorry|admit|axiom|unsafe)(?![\w'])", code):
        fatal.append("unfinished_placeholder")
    if re.search(r"/\s*0\b(?!\.\d)|\bNat\.div\s+\S+\s+0\b", code):
        red.add("explicit_div_by_zero")
    decls = list(_DECL.finditer(code))
    theorems = []
    parametric_subjects = set()
    for i, match in enumerate([None, *decls]):
        kind = match[1] if match else ""
        block = code[match.end() if match else 0:decls[i].start() if i < len(decls) else len(code)]
        binders, goal, proof = _header(block)
        degenerate, unbounded = _nat_risks(block, binders, goal)
        if degenerate:
            red.add("degenerate_nat_sub_literal")
        if unbounded and " ".join(code.split()) not in _seed_signatures():
            yellow.add("unbounded_nat_div_or_sub")
        if kind in {"def", "structure"} and (binders or kind == "structure"):
            words = block.split()
            if words:
                parametric_subjects.add(words[0])
        if kind not in {"theorem", "lemma", "example"}:
            continue
        theorems.append((binders, goal, proof))
        term = re.fullmatch(r"(?:by\s+exact\s+)?([\w']+)", proof)
        for name, typ in binders:
            if term and name == term[1] and _tokens(typ) == _tokens(goal):
                red.add("tautological_hypothesis_discharge")
        if _unconstrained_predicate(binders, goal, proof):
            red.add("unconstrained_prop_parameter")
        if _split_exists(goal):
            red.add("split_existential_conjunction")

    if theorems and all(not bs and _literal_eq(g) for bs, g, _ in theorems):
        red.add("constant_only_theorem")
    if len(theorems) == 1 and _rich(nl_statement):
        _, goal, proof = theorems[0]
        if (not any(_occurs(s, goal) for s in parametric_subjects)
                and (re.search(r"\b(\w+)\s*\+\s*0\s*=\s*\1$", goal)
                     or re.fullmatch(r"by\s+(?:rfl|decide)", proof))):
            yellow.add("trivial_body_vs_rich_nl")
    return dict(score=0.0 if fatal else max(0.0, round(1 - .45*len(red) - .20*len(yellow), 2)),
                fatal_flags=fatal, red_flags=sorted(red), yellow_flags=sorted(yellow))


def _number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("Expected a finite number")
    return x


def _prob(x):
    if not 0 <= _number(x) <= 1:
        raise ValueError("Probability outside [0, 1]")
    return x


def _triple(values, validate):
    if not isinstance(values, dict) or set(values) != set(STATES):
        raise ValueError("Expected equivalent, drifted and inconclusive")
    return {k: validate(values[k]) for k in STATES}


def softmax_temperature(logits: dict[str, float], temperature: float = 1.0) -> dict[str, float]:
    if _number(temperature) <= 0:
        raise ValueError("Temperature must be positive")
    values = _triple(logits, _number)
    peak = max(values.values())
    def weight(value):
        diff = value - peak
        scaled = diff / temperature if math.isfinite(diff) else value/temperature - peak/temperature
        return math.exp(scaled)
    weights = {k: weight(v) for k, v in values.items()}
    total = math.fsum(weights.values())
    return {k: v/total for k, v in weights.items()}


def expected_calibration_error(confidences: list[float], correct: list[bool], n_bins: int = 10) -> float:
    if type(n_bins) != int or n_bins < 1 or len(confidences) != len(correct) or not confidences:
        raise ValueError("Expected paired observations and a positive bin count")
    gaps = [0.] * n_bins
    for p, hit in zip(confidences, correct):
        if type(hit) != bool:
            raise ValueError("Correctness must be boolean")
        gaps[min(int(_prob(p)*n_bins), n_bins-1)] += hit - p
    return math.fsum(map(abs, gaps))/len(correct)


def normalize_semantic_signal(semantic: dict | None) -> dict:
    if semantic is None:
        return {"available": False}
    if not isinstance(semantic, dict) or ("probs" in semantic) == ("logits" in semantic):
        raise ValueError("Supply either probs or logits")
    probs = (_triple(semantic["probs"], _prob) if "probs" in semantic else
             softmax_temperature(semantic["logits"], semantic.get("temperature", 1.)))
    if not math.isclose(math.fsum(probs.values()), 1., abs_tol=1e-6):
        raise ValueError("Probabilities must sum to one")
    rb = semantic.get("readback_consistent")
    cats = semantic.get("drift_categories", [])
    if (rb is not None and type(rb) != bool) or not isinstance(cats, list) or not all(isinstance(s, str) for s in cats):
        raise ValueError("Invalid semantic metadata")
    return dict(available=True, probs=probs, readback_consistent=rb, drift_categories=list(cats))


def score_confidence_tier(lean_code, compiled=True, guard_ok=True, axioms_ok=True, signature_ok=True,
                          nl_statement="", formal_json=None, semantic=None, label_authority="",
                          t1_drift_threshold=.85, t3_equiv_threshold=.90):
    _prob(t1_drift_threshold)
    _prob(t3_equiv_threshold)
    l1 = assess_kernel_layer(compiled, guard_ok, axioms_ok, signature_ok)
    l2 = assess_structural_layer(lean_code, nl_statement, formal_json)
    l3 = normalize_semantic_signal(semantic)
    reasons = l1["reasons"] + l2["fatal_flags"] + l2["red_flags"] + l2["yellow_flags"]
    equiv = 0.
    semantic_pass = False
    drift = False
    if l3["available"]:
        p = l3["probs"]
        equiv = p["equivalent"]
        drift = p["drifted"] >= t1_drift_threshold
        if drift:
            reasons.append("semantic_drift")
        if equiv < t3_equiv_threshold:
            reasons.append("low_equivalence")
        if p["inconclusive"] >= .20:
            reasons.append("inconclusive_signal")
        if l3["readback_consistent"] is False:
            reasons.append("readback_disagrees")
        semantic_pass = equiv >= t3_equiv_threshold and p["inconclusive"] < .20 and l3["readback_consistent"] is not False
    else:
        reasons.append("semantic_unavailable")
    if not l1["passed"] or l2["fatal_flags"]:
        tier = 0
    elif drift or (l2["red_flags"] and not semantic_pass):
        tier = 1
    elif not semantic_pass or l2["yellow_flags"] or l2["red_flags"]:
        tier = 2
    else:
        tier = 4 if label_authority == "dual_human_adjudicated" else 3
        reasons.append("dual_human_adjudicated" if tier == 4 else "semantic_pass")
    # Ordinal index, not an empirical probability of correctness.
    score = (tier + min(l2["score"], equiv))/5 if 0 < tier < 4 else float(tier == 4)
    return dict(tier=TIERS[tier], action=ACTIONS[tier], l1_kernel=l1, l2_structural=l2,
                l3_semantic=l3, reasons=reasons, confidence_score=score)


def evaluate_corpus_tiers(root=REPO_ROOT):
    rows = json.loads((Path(root)/"corpus/nl_lean_pairs.json").read_text(encoding="utf8"))
    matrix = {s: dict.fromkeys(TIERS, 0) for s in STATES}
    clean = 0
    for row in rows:
        r = score_confidence_tier(row["lean_code"], compiled=row["compiled"], nl_statement=row["nl_statement"])
        status = row["semantic_status"]
        matrix[status][r["tier"]] += 1
        clean += status == "equivalent" and r["tier"] == "T2" and r["l2_structural"]["score"] == 1
    d, e, i = (matrix[k] for k in ("drifted", "equivalent", "inconclusive"))
    caught = d["T0"] + d["T1"]
    return dict(total=len(rows), matrix=matrix, drifted_in_T3=d["T3"], inconclusive_in_T3=i["T3"],
                equivalent_in_T0=e["T0"], drifted_caught_T0_T1=caught, equivalent_clean_T2=clean,
                drifted_caught_T0_T1_rate=caught/sum(d.values()) if any(d.values()) else 0.,
                equivalent_clean_T2_rate=clean/sum(e.values()) if any(e.values()) else 0.,
                stop_loss_passed=not (d["T3"] or i["T3"] or e["T0"]))


def markdown_matrix(matrix):
    return "\n".join(["| Status | " + " | ".join(TIERS) + " |", "|---|" + "---:|"*5,
                      *["| " + label + " | " + " | ".join(str(row[t]) for t in TIERS) + " |"
                        for label, row in matrix.items()]])


def corpus_markdown(report):
    return (markdown_matrix(report["matrix"]) + "\n\n" +
            "\n".join(f"- {k}: {v}" for k, v in report.items() if k != "matrix"))
