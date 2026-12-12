"""Deterministic diagnostics for trusted Lean sources in the local Lake project."""
import hashlib
import json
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
            end = i + len(re.match(r"[^\r\n]*", src[i:])[0])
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
