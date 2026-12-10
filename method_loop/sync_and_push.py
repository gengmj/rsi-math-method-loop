"""Rebuild public projections and run the publication gate; --offline never publishes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from method_loop.curate_audits import ROOT, curated_files
from method_loop.optimization import comparison, update_readme
from method_loop.sync_lock import acquire

REMOTE = 'https://github.com/gengmj/rsi-math-method-loop'
COMPARISON = 'audits/optimization_comparison.json'
# Initial AGY-reviewed installation; unrelated work must never enter an automatic commit.
INSTALL = {'.gitignore', 'tests/test_repo_integrity.py', 'method_loop/curate_audits.py',
           'method_loop/sync_and_push.py', 'method_loop/optimization.py', 'method_loop/sync_lock.py'}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf8').rstrip('\n')


def atomic(path, content):
    if path.exists() and path.read_bytes() == content:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.tmp', delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def run_gate(src):
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                   cwd=ROOT, stdout=sys.stderr, check=True,
                   env={**os.environ, 'AUDIT_SYNC_SOURCE': str(src.resolve())})


def sync(src, offline, publish, out):
    if offline and publish:
        raise ValueError('--offline cannot be combined with --push')
    lock = acquire(ROOT / '.sync.lock')
    if lock is None:
        raise RuntimeError('Another synchronization is running')
    with lock:
        files = curated_files(src, offline)
        data = comparison(src)
        files[COMPARISON] = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
        files['README.md'] = update_readme((ROOT/'README.md').read_text(encoding='utf8'), data).encode()
        for name, content in files.items():
            atomic(ROOT / name, content)
        groups = data['real_audit']
        out.update(papers_total=sum(r['n'] for r in groups), optimized_papers=groups[1]['n'],
                   round1_savings={r['group']: r['savings'] for r in data['round1_mvp']},
                   real_audit_savings=groups[1]['savings'])
        run_gate(src)
        entries = git('status', '--porcelain=v1', '-z', '--no-renames', '--untracked-files=all').split('\0')
        changed = [s[3:] for s in entries if s]
        out.update(changed_files=changed, commit=git('rev-parse', 'HEAD'))
        if not publish:
            return
        if git('branch', '--show-current') != 'main' or git('remote', 'get-url', '--push', '--all', 'origin') not in (REMOTE, REMOTE+'.git'):
            raise ValueError('Unexpected publication branch or destination')
        bootstrap = not git('ls-tree', '--name-only', 'HEAD', '--', 'method_loop/sync_and_push.py')
        allowed = files.keys() | (INSTALL if bootstrap else set())
        if set(changed) - allowed or any(not (ROOT / p).is_file() for p in changed):
            raise ValueError('Unreviewed paths in worktree or index; publication stopped')
        pending = ROOT / git('rev-parse', '--git-path', 'audit-sync-pending')
        upstream = git('rev-parse', 'origin/main')
        head = out['commit']
        if head != upstream and (not pending.exists() or pending.read_text() != head):
            raise ValueError('Review unpublished local history before syncing')
        if changed:
            git('add', '-A', '--', *changed)
            git('commit', '-m', f"chore: auto-sync audits and optimization metrics ({out['papers_total']} papers)")
            head = out['commit'] = git('rev-parse', 'HEAD')
            pending.write_text(head)
        if head != upstream:
            git('-c', 'http.sslBackend=openssl', 'push', 'origin', 'main')
            out['pushed'] = True
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', required=True, type=Path)
    for flag in ('--push', '--offline', '--json'):
        parser.add_argument(flag, action='store_true')
    args = parser.parse_args()
    out = dict(ok=False, pushed=False, commit=None, changed_files=[], papers_total=None,
               optimized_papers=None, round1_savings={}, real_audit_savings={}, error=None)
    try:
        sync(args.source_dir, args.offline, args.push, out)
        out['ok'] = True
    except Exception as exc:
        out['error'] = str(exc)
    print(json.dumps(out, ensure_ascii=True, indent=None if args.json else 2))
    return int(not out['ok'])


if __name__ == '__main__':
    sys.exit(main())
