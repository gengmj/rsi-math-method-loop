"""Deterministic diagnostics for trusted Lean sources in the local Lake project."""
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from os import PathLike
from pathlib import Path
import re
import subprocess
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[1]
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}

_KEYWORDS = "sorry|admit|axiom|unsafe|implemented_by|extern|native_decide|set_option"
_GUARD = re.compile(rf"(?:\#(?:eval|check|print)|(?<![\w'])(?:{_KEYWORDS}))(?![\w'])")
_LITERAL = re.compile(
    r'(?<![\w\x27])r(?P<hashes>\#*)".*?"(?P=hashes)|'
    r'"(?:\\[\s\S]|[^"\\])*"|«[^»]*»|(?<![\w\x27])\x27(?:\\.|[^\\\x27\n])\x27', re.S,
)
_DECL = re.compile(r"(?<![\w.'])(theorem|lemma|def|abbrev|opaque)\s+([^\W\d][\w']*)(?![\w'.])")
_TOKEN = re.compile(r'"(?:\\[\s\S]|[^"\\])*"|«[^»]*»|\w+[\w\']*|:=|=>|->|<=|>=|==|!=|[^\s]')
_DELIMITER = re.compile(r":=|[(){}\[\]⟨⟩]")
_HEADER = re.compile(
    r"^.+?:(\d+):(\d+):[ \t]*(error|warning|information|info)(?:\([^\n)]*\))?:[ \t]*([^\n]*)",
    re.M,
)
_AXIOM_REPORT = re.compile(
    r"^'solution' (?:depends on axioms:\s*\[([^\]]*)\]|does not depend on any axioms)[ \t]*$",
    re.M,
)
_AXIOM_LINE = re.compile(r"^'[^'\n]+' (?:depends on axioms:|does not depend on any axioms)", re.M)
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_LINE_COMMENT = re.compile(r"[^\r\n]*")

OPEN_SHARE = 3
OPEN_MIN = 15
MAX_PACKAGE_BYTES = 2 * 1024 * 1024
PACKAGE_LEAN_VERSION = "4.36.0"

# The submission guard scans raw text, including comments. This is separate
# from the older diagnostic guard for local solution drafts.
_OFFICIAL_TOKENS = (
    '"', '«', '»', 'simproc', 'builtin_', 'native', 'bv_decide', 'ofReduce',
    'reduceNat', 'reduceBool', '_root_', 'RealWorld', 'BaseIO', 'include_str',
    'notation', 'polyrith', 'initialize', 'run_cmd', 'run_tac', 'run_elab',
    'run_meta', 'by_elab', 'implemented_by', 'extern', '`(', '$(', '%[',
    'register_', 'declare_', 'lcProof', 'lcUnreachable', 'binder_predicate',
    'unif_hint', 'add_decl_doc', 'unseal', 'compile_inductive', 'irreducible_def',
)
_OFFICIAL_WORDS = re.compile(
    r"(?<![\w.])(?:Lean|System|IO|Elab|Meta|Lake|FS|Process|EIO|elab|macro|syntax|"
    r"attribute|axiom|opaque|unsafe|partial|sorry|admit|infix|prefix|postfix|namespace|"
    r"section|end|export|import)(?!\w)"
)
_OFFICIAL_SUBSTRINGS = re.compile("|".join(map(re.escape, _OFFICIAL_TOKENS)))
_OFFICIAL_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f"
                               r"\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
_OFFICIAL_OPTION = re.compile(
    r"set_option\s+(?:maxRecDepth|maxHeartbeats|synthInstance\.maxSize|"
    r"synthInstance\.maxHeartbeats)\s+\d+\s+in\b"
)
_OFFICIAL_ATTRIBUTE = re.compile(r"@\[(?:local\s+)?simp\]")
_IMPORT_LINE = re.compile(r"^(\s*import\s+)(\S+)\s*$")
_MODULE_NAME = re.compile(r"[^\W\d][\w']*(?:\.[^\W\d][\w']*)*")
_CLAIM_NAME = re.compile(r"claim_[0-9]+")
_ATTACHED = re.compile(r"(prove|refute)_(claim_[0-9]+)")
_PACKAGE_AXIOM_REPORT = re.compile(
    r"^'(AuditPkg\.[A-Za-z_0-9]+)' (?:depends on axioms:\s*\[([^\]]*)\]|"
    r"does not depend on any axioms)[ \t]*$", re.M
)
_VAGUE_SKIPS = {
    "其余", "其余结果", "其他结果", "剩余结果", "全部结果", "略", "跳过", "不做", "未做",
    "超出范围", "超出审计范围", "不在范围内", "只验算了有限范围", "仅验算了有限范围",
    "只检查了有限范围", "时间不够", "时间不足", "时间有限", "没有时间", "没时间",
    "out of scope", "time", "not enough time", "no time", "time constraints",
    "time limit", "other results", "remaining results", "only checked finite cases",
}

_CLASSES = (
    ("compile_unavailable", r"unknown module prefix|unknown toolchain|no default toolchain|"
     r"toolchain.*not installed|failed to (?:download|fetch)|failed to read file|"
     r"object file.*does not exist|failed to (?:launch|execute|spawn)|permission denied"),
    ("guard_violation", r"guard violation|forbidden Lean token"),
    ("polarity_flip", r"polarity flip|opposite target polarity"),
    ("signature_mismatch", r"signature mismatch|missing locked theorem"),
    ("axiom_violation", r"axiom violation|disallowed axioms?|missing axiom report|uses 'sorry'"),
    ("timeout_or_heartbeats", r"max(?:imum)?\s*(?:heartbeats?|recursion)|timed out|timeout|heartbeat"),
    ("syntax_or_parse", r"unexpected (?:token|identifier|end|character)|expected (?:token|term|command|identifier|['\x60])|"
     r"unterminated|invalid syntax|parse error|parser error"),
    ("type_mismatch", r"type mismatch|type error|has type[\s\S]*but is expected"),
    ("api_or_identifier", r"unknown (?:identifier|constant|namespace|tactic)|invalid (?:argument|field)|"
     r"failed to synthesize|typeclass instance problem|already been declared|not a field"),
    ("tactic_stall", r"unsolved goals?|tactic.*fail|could not prove|no goals to be solved"),
)
_ACTIONS = {
    "ok": "done",
    "guard_violation": "fix_guard",
    "polarity_flip": "fallback_gate1_or_refute",
    "signature_mismatch": "fix_signature",
    "axiom_violation": "remove_disallowed_axiom",
    "compile_unavailable": "check_lean_env",
}


def _blank(text):
    return re.sub(r"[^\r\n]", " ", text)


def mask_comments(src):
    """Blank nested comments without moving character offsets or line endings."""
    out, i, depth = list(src), 0, 0
    while i < len(src):
        if src.startswith("/-", i):
            out[i:i+2] = "  "
            depth += 1
            i += 2
        elif depth:
            if src.startswith("-/", i):
                out[i:i+2] = "  "
                depth -= 1
                i += 2
            else:
                if src[i] not in "\r\n":
                    out[i] = " "
                i += 1
        elif src.startswith("--", i):
            end = _LINE_COMMENT.match(src, i).end()
            out[i:end] = " " * (end - i)
            i = end
        elif (literal := _LITERAL.match(src, i)):
            i = literal.end()
        else:
            i += 1
    return "".join(out)


def _diagnostic(kind, message, line=None, col=None, snippet="", expected="", got=""):
    return dict(kind=kind, message=message, line=line, col=col,
                snippet=snippet[:80], expected=expected, got=got)


def _location(src, offset):
    start = src.rfind("\n", 0, offset) + 1
    return dict(line=src.count("\n", 0, offset) + 1, col=offset - start + 1,
                snippet=src[start:].split("\n", 1)[0].rstrip("\r"))


def guard_detailed(src):
    """Return banned-token occurrences in source order with 1-based coordinates."""
    return [dict(_diagnostic("guard_violation", f"Forbidden Lean token: {m[0]}",
                             **_location(src, m.start())), rule=m[0])
            for m in _GUARD.finditer(mask_comments(src))]


def _tokens(text):
    return _peel_parens(_TOKEN.findall(text))


def _peel_parens(tokens):
    # Peel only parentheses enclosing the entire proposition.
    while tokens and tokens[0] == "(" and tokens[-1] == ")":
        depth = 0
        for i, token in enumerate(tokens):
            depth += (token == "(") - (token == ")")
            if depth == 0:
                break
        if i != len(tokens) - 1 or depth:
            break
        tokens = tokens[1:-1]
    return tokens


def _opposite(base, candidate):
    if not candidate or candidate[0] not in ("¬", "Not"):
        return False
    inner = candidate[1:]
    if inner and inner[0] == "(":
        return _peel_parens(inner) == base and inner != base
    return len(base) == 1 and inner == base


def _signature_span(skeleton, start, end):
    colon = re.match(r"\s*:(?!=)", skeleton[start:end])
    if colon is None:
        return None
    start += colon.end()
    depth = 0
    for m in _DELIMITER.finditer(skeleton, start, end):
        if depth == 0 and m[0] == ":=":
            return start, m.start()
        depth += (m[0] in "([{⟨") - (m[0] in ")]}⟩")
    return None


def signature_diagnostics(src, expected_type, expected_polarity="positive"):
    """Check an explicit solution header; a negative lock accepts a base or its negation."""
    if expected_polarity not in ("positive", "negative"):
        raise ValueError("Expected polarity must be positive or negative")
    if expected_type is None:
        return []
    expected = _tokens(mask_comments(expected_type))
    if not expected:
        raise ValueError("Expected type is empty")
    negative = expected_polarity == "negative"
    explicit_negation = negative and expected[0] in ("¬", "Not")
    base = _peel_parens(expected[1:]) if explicit_negation else expected
    expected_text = f"¬ ({expected_type})" if negative and base == expected else expected_type
    clean = mask_comments(src)
    skeleton = _LITERAL.sub(lambda m: _blank(m[0]), clean)
    flips, solutions = [], []
    matches = list(_DECL.finditer(skeleton))
    for i, decl in enumerate(matches):
        if decl[1] != "theorem":
            continue
        end = matches[i+1].start() if i+1 < len(matches) else len(clean)
        # Lock the explicit colon/type/assignment form, rather than binder sugar.
        span = _signature_span(skeleton, decl.end(), end)
        if span is None:
            continue
        start, stop = span
        tail = clean[start:stop]
        actual = tail.strip()
        start += len(tail) - len(tail.lstrip())
        tokens = _tokens(actual)
        if decl[2] == "solution":
            solutions.append((start, actual))
            if (tokens == expected and (not negative or explicit_negation)) or (
                negative and _opposite(base, tokens)
            ):
                return []
        if decl[2] in ("solution", "counterexample") and (
            (negative and tokens == base) or (not negative and _opposite(base, tokens))
        ):
            flips.append(_diagnostic("polarity_flip", "Declared theorem has opposite target polarity",
                                     expected=expected_text, got=actual, **_location(src, start)))
    if flips:
        return flips
    location, actual = solutions[0] if solutions else (None, "")
    return [_diagnostic("signature_mismatch", "Missing locked theorem solution signature",
                        expected=expected_text, got=actual,
                        **(_location(src, location) if location is not None else {}))]


def _clean_output(output):
    return _ANSI.sub("", output).replace("\r\n", "\n")


def _classify_message(text, default=None):
    for kind, pattern in _CLASSES:
        if text.strip() == kind or re.search(pattern, text, re.I):
            return kind
    return default


def classify(text):
    """Classify a Lean diagnostic message or a complete compiler report."""
    clean = _clean_output(text).strip()
    rows, _ = parse_diagnostics(clean)
    if rows:
        return rows[0]["kind"]
    if not clean or clean == "ok" or _HEADER.search(clean) or _AXIOM_LINE.match(clean):
        return "ok"
    return "tactic_stall"


def parse_diagnostics(output, line_offset=0):
    """Return (error rows, up to five goals). Subtract wrapper lines from line numbers."""
    clean = _clean_output(output)
    rows, goals = [], []
    headers = list(_HEADER.finditer(clean))
    for i, header in enumerate(headers):
        if header[3] != "error":
            continue
        end = headers[i+1].start() if i+1 < len(headers) else len(clean)
        block = _AXIOM_LINE.split(clean[header.start(4):end], maxsplit=1)[0].strip()
        kind = _classify_message(header[4]) or _classify_message(block, "tactic_stall")
        types = re.search(
            r"(?:\bhas type|\bgot\s*:)\s*(.+?)\s*(?:but is expected to have type|\bexpected(?: type)?\s*:)\s*(.+)",
            block, re.I | re.S,
        )
        got, expected = (re.split(r"\n\s*(?:of sort\b|in the application\b|(?:Note|Hint):)", t, maxsplit=1)[0].strip()
                         for t in types.groups()) if types else ("", "")
        line = int(header[1]) - line_offset
        rows.append(_diagnostic(kind, block, line if line > 0 else None,
                                int(header[2]) + 1 if line > 0 else None,
                                expected=expected, got=got))
        if re.search(r"unsolved goals?", header[4], re.I):
            tail = block.partition("\n")[2].strip()
            for goal in re.split(r"\n\s*\n|\n(?=case\s)", tail):
                if "⊢" in goal and len(goals) < 5:
                    goals.append(goal.strip())
    if not headers and clean.strip() and not _AXIOM_LINE.match(clean.lstrip()):
        raw = clean.strip()
        kind = _classify_message(raw)
        if kind or re.search(r"(?im)^error(?:\([^)]*\))?:", raw):
            rows.append(_diagnostic(kind or "tactic_stall", raw))
    return rows, goals


def _compile(src, project, timeout):
    skeleton = _LITERAL.sub(lambda m: _blank(m[0]), mask_comments(src))
    audit = any(m[2] == "solution" for m in _DECL.finditer(skeleton))
    try:
        # Keep candidates out of the public file inventory and system temp.
        scratch = project / ".lake"
        scratch.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix="Diag_", suffix=".lean", dir=scratch,
                                         mode="w", encoding="utf-8", newline="\n",
                                         delete_on_close=False) as path:
            path.write(src)
            if audit:
                path.write("\n#print axioms solution\n")
            path.close()
            filename = Path(path.name)
            proc = subprocess.run(
                ["lake", "env", "lean", filename.relative_to(project).as_posix()],
                cwd=project, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
            )
    except subprocess.TimeoutExpired:
        kind = "timeout_or_heartbeats"
        return kind, [_diagnostic(kind, "Lean compilation timed out")], [], []
    except OSError:
        kind = "compile_unavailable"
        return kind, [_diagnostic(kind, "Unable to access the Lean project or run Lake")], [], []
    # Scratch names must not change fingerprints across equivalent attempts.
    output = _clean_output("\n".join((proc.stdout, proc.stderr)))
    output = output.replace(str(filename), "Check.lean").replace(filename.as_posix(), "Check.lean")
    output = output.replace(filename.relative_to(project).as_posix(), "Check.lean")
    output = output.replace(filename.name, "Check.lean")
    rows, goals = parse_diagnostics(output)
    lines = src.split("\n")
    for row in rows:
        if row["line"] is not None and row["line"] > len(lines):
            if row["kind"] == "syntax_or_parse":
                row.update(line=len(lines), col=len(lines[-1]) + 1)
            else:
                row.update(line=None, col=None)
        if row["line"] is not None:
            row["snippet"] = lines[row["line"] - 1].rstrip("\r")[:80]
    if rows or proc.returncode:
        if not rows:
            kind = _classify_message(output, "compile_unavailable")
            rows.append(_diagnostic(kind, output.strip() or "Lake exited without diagnostics"))
        return rows[0]["kind"], rows, goals, []
    reports = _AXIOM_REPORT.findall(output)
    axioms = sorted({a.strip() for report in reports for a in report.split(",") if a.strip()})
    bad = set(axioms) - AXIOMS
    if bad or (audit and not reports):
        kind = "axiom_violation"
        message = "Disallowed axioms: " + ", ".join(sorted(bad)) if bad else "Missing axiom report for solution"
        return kind, [_diagnostic(kind, message)], [], axioms
    return "ok", [], [], axioms


def _finalize(result, state_file):
    kind = result["error_class"]
    rows, goals = result["diagnostics"], result["unsolved_goals"]
    content = [kind, *(d[key] for d in rows[:3] for key in ("message", "expected", "got")), *goals[:2]]
    normalized = [" ".join(s.casefold().split()) for s in content]
    fingerprint = hashlib.blake2s("\n".join(normalized).encode(), digest_size=6).hexdigest()
    path = Path(state_file) if state_file is not None else None
    history = []
    if path is not None and path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
        history = state.get("history") if isinstance(state, dict) else None
        if not isinstance(history, list) or any(
            not isinstance(row, dict) or not isinstance(row.get("fingerprint"), str) for row in history
        ):
            raise ValueError("Invalid diagnostic state history")
    history.append({"fingerprint": fingerprint})
    consecutive = 0
    for row in reversed(history):
        if row["fingerprint"] != fingerprint:
            break
        consecutive += 1
    total = sum(row["fingerprint"] == fingerprint for row in history)
    stalled = consecutive >= 2 or total >= 3
    action = _ACTIONS.get(kind)
    if action is None:
        if kind in ("syntax_or_parse", "api_or_identifier", "type_mismatch"):
            action = "split_lemma" if stalled else "fix_type_or_api"
        else:
            action = "split_lemma_or_fallback_gate1" if stalled else "inspect_goal"
    result.update(fingerprint=fingerprint, consecutive_repeats=consecutive, total_repeats=total,
                  stalled=stalled, next_action=action, summary=f"{kind}: {action}")
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"history": history}, indent=2) + "\n", encoding="utf-8")
    return result


def check_source(src, expected_type=None, expected_polarity="positive", state_file=None,
                 lean_dir=None, no_compile=False, timeout=120):
    """Run guard, signature lock, then optional kernel and solution axiom checks."""
    src = src.replace("\r\n", "\n").replace("\r", "\n")
    rows = guard_detailed(src)
    if not rows:
        rows = signature_diagnostics(src, expected_type, expected_polarity)
    gate_ok = not rows
    kind = rows[0]["kind"] if rows else "ok"
    compile_ok, goals, axioms = None, [], []
    if gate_ok and not no_compile:
        project = Path(lean_dir) if lean_dir is not None else REPO_ROOT / "lean"
        kind, rows, goals, axioms = _compile(src, project.resolve(), timeout)
        compile_ok = kind == "ok"
    return _finalize(dict(gate_ok=gate_ok, compile_ok=compile_ok, error_class=kind,
                          diagnostics=rows, unsolved_goals=goals, axioms=axioms), state_file)


def check_file(path, expected_type=None, expected_polarity="positive", state_file=None,
               lean_dir=None, no_compile=False, timeout=120):
    path = Path(path)
    if state_file is not None and path.resolve() == Path(state_file).resolve():
        raise ValueError("Source and diagnostic state must be different files")
    return check_source(path.read_text(encoding="utf-8-sig"), expected_type, expected_polarity,
                        state_file, lean_dir, no_compile, timeout)


def strip_comments(src: str) -> str:
    """Return blind-read source with nested comments blanked, preserving coordinates."""
    return mask_comments(src)


def _import_preamble(src):
    imports, offset = [], 0
    for line in src.split("\n"):
        if line.strip():
            match = _IMPORT_LINE.fullmatch(line)
            if not match:
                break
            imports.append((match[2], offset + len(match[1])))
        offset += len(line) + 1
    return imports, min(offset, len(src))


def official_guard_detailed(src: str, allowed_audit=(), *,
                            require_mathlib_import=True) -> list[dict]:
    """Apply the submission guard to raw text, with 1-based source coordinates."""
    if len(src.encode("utf-8")) > MAX_PACKAGE_BYTES:
        return [dict(line=1, col=1, snippet=src.split("\n", 1)[0][:160],
                     rule="size", message="Lean source exceeds 2 MiB")]

    imports, body_start = _import_preamble(src)
    issues = []

    def report(offset, rule, message):
        issues.append((offset, rule, message))

    if require_mathlib_import and not imports:
        report(0, "import", "Start with import Mathlib or an allowed module, one import per line")
    for module, offset in imports:
        root = module.split(".", 1)[0]
        if (not _MODULE_NAME.fullmatch(module) or root in {"MethodLoop", "Mathlib2"} or
                not (root == "Mathlib" or module in allowed_audit)):
            report(offset, "import", "Only Mathlib modules and explicitly allowed Audit modules may be imported")

    for pattern, rule, message, allowed in (
        (_OFFICIAL_CONTROL, "control", "Forbidden control or invisible character", None),
        (_OFFICIAL_SUBSTRINGS, None, "Forbidden Lean token", None),
        (_OFFICIAL_WORDS, None, "Forbidden Lean word", None),
        (re.compile(r"#[A-Za-z_]{3,}"), None, "Forbidden Lean # command", None),
        (re.compile(r"set_option\b"), "set_option", "Only approved local numeric options followed by in are allowed",
         _OFFICIAL_OPTION),
        (re.compile(r"@\["), "attribute", "Only @[simp] and @[local simp] are allowed", _OFFICIAL_ATTRIBUTE),
    ):
        start = 0 if pattern is _OFFICIAL_CONTROL else body_start
        for match in pattern.finditer(src, start):
            if allowed is None or not allowed.match(src, match.start()):
                report(match.start(), rule or match[0], f"{message}: {match[0]!r}")

    starts = [0, *(m.end() for m in re.finditer("\n", src))]
    rows = []
    for offset, rule, message in sorted(issues):
        line = bisect_right(starts, offset)
        end = starts[line] - 1 if line < len(starts) else len(src)
        rows.append(dict(line=line, col=offset - starts[line - 1] + 1,
                         snippet=src[starts[line - 1]:min(end, starts[line - 1] + 160)].rstrip("\r"),
                         rule=rule, message=message))
    return rows


def _package_code(src):
    return _LITERAL.sub(lambda m: _blank(m[0]), strip_comments(src))


def _attached_proofs(code):
    return [parts.groups() for decl in _DECL.finditer(code)
            if decl[1] == "theorem" and (parts := _ATTACHED.fullmatch(decl[2]))]


def attached_proofs(src: str) -> list[tuple[str, str]]:
    """List (prove/refute, claim name) pairs in source order, including duplicates."""
    return _attached_proofs(_package_code(src))


def _nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def _vague_skip(why):
    pieces = re.split(r"[，,。.!！:：;；、/／？?…]+", why.casefold())
    reasons = [s for p in pieces if (s := " ".join(p.split()).strip(" -·'\"“”‘’()（）"))]
    return not reasons or all(s in _VAGUE_SKIPS or s.replace(" ", "") in _VAGUE_SKIPS for s in reasons)


def _inspect_package(meta, code):
    problems, names, open_claims = [], set(), set()
    if not isinstance(meta, dict):
        problems.append("formal.json must contain a JSON object")
        meta = {}
    claims = meta.get("claims")
    if not isinstance(claims, list):
        problems.append("claims must be a list")
        claims = []
    skipped = meta.get("skipped", [])
    if not isinstance(skipped, list):
        problems.append("skipped must be a list")
        skipped = []
    if not claims and not skipped:
        problems.append("An empty claims list requires a nonempty skipped list")
    for i, row in enumerate(skipped, 1):
        if not isinstance(row, dict) or not all(_nonblank(row.get(k)) for k in ("label", "why")):
            problems.append(f"skipped[{i}] needs a nonempty label and why")
        elif _vague_skip(row["why"]):
            problems.append(f"skipped[{i}] needs a specific reason, not a blanket excuse")

    attached = _attached_proofs(code)
    counts = Counter(name for _, name in attached)
    for i, row in enumerate(claims, 1):
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not _CLAIM_NAME.fullmatch(name):
            problems.append(f"claims[{i}] needs a name of the form claim_N")
            continue
        if name in names:
            problems.append(f"Duplicate claim name: {name}")
        names.add(name)
        for key in ("label", "original", "plain"):
            if not _nonblank(row.get(key)):
                problems.append(f"{name} needs a nonempty {key}")
        if not counts[name]:
            open_claims.add(name)
            explanation = row.get("open")
            if not isinstance(explanation, str) or len("".join(explanation.split())) < OPEN_MIN:
                problems.append(f"{name} needs an attached proof/refutation or open with at least {OPEN_MIN} non-whitespace characters")
    for name, count in counts.items():
        if name not in names:
            problems.append(f"Attached proof/refutation for undeclared {name}")
        if count > 1:
            problems.append(f"{name} has more than one attached proof/refutation")
    if OPEN_SHARE * len(open_claims) > len(claims):
        problems.append(f"Open claims exceed 1/{OPEN_SHARE} ({len(open_claims)}/{len(claims)})")

    if claims:
        header = re.compile(r"\s*:\s*Prop\s*:=")
        defs = Counter()
        for match in _DECL.finditer(code):
            if match[1] == "def" and _CLAIM_NAME.fullmatch(name := match[2]):
                defs[name] += 1
                if not header.match(code, match.end()):
                    problems.append(f"{name} must be defined as def {name} : Prop :=")
        for name in sorted(names - defs.keys()):
            problems.append(f"Missing Lean definition: {name}")
        for name in sorted(defs.keys() - names):
            problems.append(f"Lean definition not listed in claims: {name}")
        for name, count in defs.items():
            if count > 1:
                problems.append(f"Duplicate Lean definition: {name}")

    sizes = dict(claims_count=len(claims), attached_count=len(attached), open_count=len(open_claims),
                 max_open_allowed=len(claims) // OPEN_SHARE, skipped_count=len(skipped))
    return problems, sizes, sorted(names), attached


def package_problems(meta: dict, src: str) -> list[str]:
    """Check the package's coverage within its JSON and Lean source, without compiling."""
    return _inspect_package(meta, _package_code(src))[0]


def wrap(module, imports, body):
    """Wrap a validated body in the audit namespace with implicit variables disabled."""
    head = "".join(f"import {m}\n" for m in imports)
    return f"{head}\nset_option autoImplicit false\n\nnamespace {module}\n\n{body}\n\nend {module}\n"


def _compile_package(src, names, attached, project, timeout):
    imports, start = _import_preamble(src)
    modules = [name for name, _ in imports]
    body = src[start:]
    source = wrap("AuditPkg", modules, body)
    queries, expected = [], []
    for name in names:
        decl = f"AuditPkg.{name}"
        queries += [f"#check ({decl} : Prop)", f"#print axioms {decl}"]
        expected.append(decl)
    for action, name in attached:
        decl = f"AuditPkg.{action}_{name}"
        polarity = "¬ " if action == "refute" else ""
        # Do not let elaboration silently supply extra implicit/instance hypotheses.
        queries += [f"example : {polarity}AuditPkg.{name} := @{decl}", f"#print axioms {decl}"]
        expected.append(decl)
    source += "\n".join(queries) + "\n"

    def failure(kind, message):
        return kind, [_diagnostic(kind, message)], {}

    options = dict(cwd=project, capture_output=True, encoding="utf-8",
                   errors="replace", timeout=timeout)
    command = ["lake", "env", "lean"]
    try:
        if not any((project / name).is_file() for name in ("lakefile.toml", "lakefile.lean")):
            return failure("compile_unavailable", "No Lake project found in the Lean directory")
        version = subprocess.run(command + ["--version"], stdin=subprocess.DEVNULL, **options)
        if version.returncode or not re.search(
            rf"(?m)^Lean \(version {re.escape(PACKAGE_LEAN_VERSION)}(?=[,\s)])", version.stdout
        ):
            return failure("compile_unavailable", f"Lean v{PACKAGE_LEAN_VERSION} is required")
        proc = subprocess.run(command + ["--stdin"], input=source, **options)
    except subprocess.TimeoutExpired:
        return failure("timeout_or_heartbeats", "Lean package check timed out")
    except OSError:
        return failure("compile_unavailable", "Unable to access the Lean project or run Lake")

    output = _clean_output(proc.stdout + "\n" + proc.stderr)
    # Map only the submitted body back to the user's file, not generated queries.
    body_line = src.count("\n", 0, start) + 1
    wrapped_body_line = len(modules) + 6
    rows, _ = parse_diagnostics(output, line_offset=wrapped_body_line - body_line)
    lines = src.split("\n")
    for row in rows:
        line = row["line"]
        if line is not None and body_line <= line <= len(lines):
            row["snippet"] = lines[line - 1].rstrip("\r")[:80]
        else:
            row.update(line=None, col=None)
    if rows or proc.returncode:
        kind = rows[0]["kind"] if rows else _classify_message(output, "compile_failed")
        if kind == "compile_unavailable":
            return failure(kind, "Lean dependencies are unavailable; check the local Lake environment")
        return kind, rows or [_diagnostic(kind, "Lean exited without a source diagnostic")], {}

    reports = {}
    for match in _PACKAGE_AXIOM_REPORT.finditer(output):
        reports.setdefault(match[1], []).append((match[2] or "").split(","))
    axioms, errors = {}, []
    kind = "axiom_violation"
    for decl in expected:
        entries = reports.get(decl, [])
        if len(entries) != 1:
            errors.append(_diagnostic(kind, f"Expected exactly one axiom report for {decl}"))
            continue
        used = axioms[decl] = sorted({a.strip() for a in entries[0] if a.strip()})
        if bad := set(used) - AXIOMS:
            errors.append(_diagnostic(kind, f"{decl} uses disallowed axioms: {', '.join(sorted(bad))}"))
    return (kind if errors else "ok"), errors, axioms


def check_package(meta_path_or_dict, lean_path_or_src=None, *, lean_dir=None,
                  no_compile=False, timeout=600, require_mathlib_import=True) -> dict:
    """Preflight a trusted audit package. Use Path for an unambiguous Lean filename.

    The no-import switch is for Lean Core fixtures, not official submissions.
    Numbered-result coverage and as_printed fidelity still need the paper.
    """
    result = dict(ok=False, gate_ok=False, compile_ok=None, error_class="ok",
                  claims_count=0, attached_count=0, open_count=0, max_open_allowed=0,
                  skipped_count=0, problems=[], diagnostics=[], axioms={}, summary="")
    try:
        meta = (json.loads(Path(meta_path_or_dict).read_text(encoding="utf-8-sig"))
                if isinstance(meta_path_or_dict, (str, PathLike)) else meta_path_or_dict)
        if isinstance(lean_path_or_src, PathLike) or (
            isinstance(lean_path_or_src, str) and "\n" not in lean_path_or_src
            and "\r" not in lean_path_or_src and lean_path_or_src.endswith(".lean")
        ):
            src = Path(lean_path_or_src).read_bytes().decode("utf-8")
        else:
            src = "" if lean_path_or_src is None else lean_path_or_src
        if not isinstance(src, str):
            raise ValueError("Expected a Lean path or source string")
        if timeout <= 0:
            raise ValueError("Expected a positive timeout")
    except OSError:
        return dict(result, error_class="parameter_or_environment",
                    summary="Unable to read the JSON metadata or Lean input")
    except (TypeError, ValueError):
        return dict(result, error_class="parameter_or_environment",
                    summary="Expected valid UTF-8 JSON, UTF-8 Lean source, and a positive timeout")

    has_claims = isinstance(meta, dict) and isinstance(meta.get("claims"), list) and bool(meta["claims"])
    if src or has_claims:
        result["diagnostics"] = official_guard_detailed(src, require_mathlib_import=require_mathlib_import)
    # Do not parse an oversized file after the guard has already rejected it.
    code = "" if any(d["rule"] == "size" for d in result["diagnostics"]) else _package_code(src)
    problems, sizes, names, attached = _inspect_package(meta, code)
    result.update(sizes, problems=problems)
    if result["diagnostics"]:
        return dict(result, error_class="guard_violation", summary="Official Lean text guard failed")
    if problems:
        return dict(result, error_class="package_invalid", summary="Audit package structure failed")
    result["gate_ok"] = True
    if not names:
        return dict(result, ok=True, summary="All numbered results recorded as skipped; no Lean compilation")
    if no_compile:
        return dict(result, ok=True, summary="Static audit package checks passed; no Lean compilation")
    project = Path(lean_dir) if lean_dir is not None else REPO_ROOT / "lean"
    kind, rows, axioms = _compile_package(src, names, attached, project.resolve(), timeout)
    ok = kind == "ok"
    return dict(result, ok=ok, compile_ok=ok, error_class=kind, diagnostics=rows, axioms=axioms,
                summary="Lean kernel and axiom checks passed" if ok else f"Lean package check failed: {kind}")
