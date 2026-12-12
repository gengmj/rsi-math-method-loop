"""Prioritize original teaching drafts using public aggregate counts only."""
import json
from pathlib import Path

from . import curate_audits
from .lean_diag import guard_detailed

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATS = REPO_ROOT / "audits/debug_layer_stats.json"
DEFAULT_OUT = REPO_ROOT / "audits/fail_synth_drafts"


def _drift(slug, domain, statement, declaration, rationale):
    return dict(id=f"DRAFT-DRIFT-{slug}-01", family_id=f"SYNTH-DRIFT-{slug}", domain=domain,
                nl_statement=statement, lean_code=f"namespace CorpusProbe\n{declaration}\nend CorpusProbe\n",
                audit_rationale=rationale)


DRIFT_PROBE_TEMPLATES = {
    "isolated_arithmetic": _drift(
        "ARITH", "nt", "For every natural number n, twice its successor is 2n + 2.",
        "theorem probe : 2 * Nat.succ 4 = 2 * 4 + 2 := by rfl",
        "Tests one input instead of a universally quantified identity."),
    "missing_definitions": _drift(
        "DEFS", "graph", "Reachability by a directed walk is closed under concatenation.",
        "theorem probe (R : Nat → Nat → Prop)\n"
        "    (h : ∀ a b c, R a b → R b c → R a c) : ∀ a b c, R a b → R b c → R a c := h",
        "Leaves walks undefined and assumes transitivity of an abstract relation."),
    "quantifier_mismatch": _drift(
        "QUANT", "nt", "One natural number exceeds every natural number.",
        "theorem probe : ∀ n : Nat, ∃ m : Nat, n < m := fun n => ⟨n + 1, Nat.lt_succ_self n⟩",
        "Chooses a fresh witness for each input instead of one uniform bound."),
    "incomplete_witness": _drift(
        "WITNESS", "alg", "A single natural number is both less than 2 and greater than 4.",
        "theorem probe : (∃ x : Nat, x < 2) ∧ (∃ y : Nat, 4 < y) := ⟨⟨0, by decide⟩, ⟨5, by decide⟩⟩",
        "Splits the required shared witness into two independent ones."),
    "skipped_core_theorems": _drift(
        "CORE", "seq", "Reversing a list twice restores the list and preserves its length.",
        "theorem probe (xs : List Nat) : xs.reverse.length = xs.length := List.length_reverse",
        "Proves length preservation but omits the main involution claim."),
    "convention_drift": _drift(
        "INDEX", "seq", "Under one-based indexing, position 1 of [7, 9, 12] holds 7.",
        "theorem probe : [7, 9, 12][1]? = some 9 := by rfl",
        "Reuses position 1 under zero-based indexing."),
    "junk_values": _drift(
        "DOMAIN", "nt", "For positive divisors d, the quotient of zero by d equals zero.",
        "theorem probe : (0 : Nat) / 0 = 0 := by decide",
        "Uses the totalized quotient outside the intended domain."),
}


def _regression(slug, category, target, initial, proof, *, flipped=False):
    header = f"theorem solution : {target} := "
    return dict(
        id=f"draft_reg_{slug.lower()}", family_id=f"SYNTH-DRAFT-REG-{slug}", sentinel=False,
        category=category, target_type=target,
        initial_source=(f"theorem counterexample : ¬ ({target}) := {initial}\n"
                        if flipped else header + initial + "\n"),
        solution_source=header + proof + "\n",
    )


HARD_REGRESSION_TEMPLATES = {
    "tactic_stall": _regression(
        "INTRO", "tactic", "∀ p : Prop, p → p ∧ p", "by intro p h", "by intro p h; exact ⟨h, h⟩"),
    "api_or_identifier": _regression(
        "ADD", "api", "∀ n : Nat, n + 0 = n", "Nat.no_such_add_zero", "Nat.add_zero"),
    "type_mismatch": _regression(
        "BOOL", "type", "∀ b : Bool, b = b", "by intro b; exact b", "by intro b; rfl"),
    "syntax_or_parse": _regression(
        "TERM", "syntax", "∀ n : Nat, n ≤ n", "by intro n; exact", "Nat.le_refl"),
    "guard_violation": _regression(
        "ADMIT", "guard", "False → True", "by admit", "fun _ => True.intro"),
    "polarity_flip": _regression(
        "POLARITY", "polarity", "∀ x : Nat, x = x", "by intro h",
        "fun x => rfl", flipped=True),
}


def _counts(values, templates):
    if not isinstance(values, dict):
        raise ValueError("Expected an aggregate count mapping")
    result = {}
    for key in templates:
        if key in values:
            n = values[key]
            if type(n) is not int or n < 0:
                raise ValueError("Aggregate counts must be nonnegative integers")
            result[key] = n
    return result


def _rank(templates, counts):
    return sorted(templates, key=lambda key: (-counts.get(key, 0), key))


def synthesize_drafts(drift_counts=None, error_counts=None, stats_path=None, out_dir=None):
    """Write original drafts after a zero-hit scan; return the public manifest.

    Explicit count mappings override their respective aggregate distribution.
    Unrecognized categories and all non-aggregate input fields stay out of the output.
    """
    stats = {}
    if stats_path is not None or drift_counts is None or error_counts is None:
        stats = curate_audits.read(Path(stats_path) if stats_path is not None else DEFAULT_STATS)
        if not isinstance(stats, dict):
            raise ValueError("Expected a stats JSON object")
    drift = _counts(stats.get("review_categories", {}) if drift_counts is None else drift_counts,
                    DRIFT_PROBE_TEMPLATES)
    aggregate_errors = next((stats[key] for key in ("kernel_error_classes", "error_classes", "error_counts")
                             if key in stats), {})
    errors = _counts(aggregate_errors if error_counts is None else error_counts, HARD_REGRESSION_TEMPLATES)

    probes = [
        dict(DRIFT_PROBE_TEMPLATES[key], source_layer="deidentified_drift_probe",
             seen_status="seen_debug_or_seed", lean_version="v4.36.0", lean_module=None,
             compiled=False, semantic_status="drifted", drift_categories=[key],
             label_authority="deidentified_synthetic_probe", usage_role="r1_gate_drift_probe",
             observed_rejection_count=drift.get(key, 0), requires_human_signoff=True)
        for key in _rank(DRIFT_PROBE_TEMPLATES, drift)
    ]
    tasks = [
        dict(HARD_REGRESSION_TEMPLATES[key], error_class=key, observed_error_count=errors.get(key, 0),
             requires_human_signoff=True)
        for key in _rank(HARD_REGRESSION_TEMPLATES, errors)
    ]
    manifest = dict(schema_version=1, scan_passed=True, hits=0, requires_human_signoff=True,
                    drifted_draft_count=len(probes), regression_draft_count=len(tasks),
                    observed_drift_counts=drift, observed_error_counts=errors)
    payloads = {
        "drifted_probe_drafts.json": dict(schema_version=1, requires_human_signoff=True, probes=probes),
        "hard_regression_drafts.json": dict(schema_version=1, requires_human_signoff=True, tasks=tasks),
        "synth_manifest.json": manifest,
    }
    # Scan all keys and values before touching the output directory or existing drafts.
    hits = sum(len(curate_audits.PRIVATE.findall(value)) for value in curate_audits.strings(payloads))
    if hits:
        raise ValueError(f"Draft privacy scan failed ({hits} hits); no files written")
    if any(guard_detailed(source) for source in (
        *(p["lean_code"] for p in probes), *(t["solution_source"] for t in tasks)
    )):
        raise ValueError("Draft probe or reference solution failed the Lean guard")
    rendered = {name: json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
                for name, obj in payloads.items()}
    out = Path(out_dir) if out_dir is not None else DEFAULT_OUT
    out.mkdir(parents=True, exist_ok=True)
    for name, content in rendered.items():
        (out / name).write_text(content, encoding="utf-8", newline="\n")
    return manifest
