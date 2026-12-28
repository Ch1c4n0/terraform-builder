#!/usr/bin/env python3
"""Hooks for the terraform-builder plugin. Usage: tf_hooks.py <name>; the event JSON arrives on stdin.

Fail open: any unexpected error exits with 0 and does not get in the way.
Only an explicit decision (deny/ask/exit 2/block) interferes.
"""
import json, os, re, shlex, shutil, subprocess, sys, tempfile, time
from pathlib import Path

# ---------- utilities ----------

def out(obj):
    print(json.dumps(obj, ensure_ascii=False))

def pre(decision, reason):
    out({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': decision, 'permissionDecisionReason': reason}})

def tf_bin():
    return shutil.which('terraform') or shutil.which('tofu')

def run(cmd, cwd=None, timeout=20):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, encoding='utf-8', errors='replace')

def is_tf_project(cwd):
    p = Path(cwd or '.')
    return any(next(p.glob(g), None) for g in ('*.tf', '*/*.tf', '*/*/*.tf'))

def state_file(d):
    return Path(tempfile.gettempdir()) / f"tf-hooks-{d.get('session_id', 'x')}.json"

def load_state(d):
    try: return json.loads(state_file(d).read_text())
    except Exception: return {}

# ---------- dangerous commands ----------

TOOL = re.compile(r'(^|[\\/])(terraform|tofu)(\.exe)?(:[\w.-]+)?$', re.I)
SKIP_FIRST = {'echo', 'printf', 'cat', 'grep', 'rg', 'sed', 'awk', 'less', 'man', 'which', 'type', 'write-host', 'write-output'}

def segments(cmd, depth=0):
    """Split the command into segments (separated by ; && | etc.) and descend into `bash -c "..."`."""
    cmd = re.sub(r'[\\`]\r?\n', ' ', cmd)  # line continuation: \ in bash, ` in PowerShell
    cmd = cmd.replace('\n', ' ; ')
    try:
        lex = shlex.shlex(cmd, posix=False, punctuation_chars=True)
        lex.whitespace_split = True
        toks = list(lex)
    except ValueError:
        toks = cmd.split()
    segs, cur = [], []
    for t in toks:
        if t and set(t) <= set('();<>|&'):
            if cur: segs.append(cur); cur = []
        else:
            cur.append(t.strip('"\''))
    if cur: segs.append(cur)
    if depth < 2:
        for s in list(segs):
            for prev, t in zip(s, s[1:]):  # only the text passed to a shell: bash -c "..."
                if prev.lower() in ('-c', '-lc', '-command', '/c', 'iex', 'invoke-expression') and ' ' in t: segs += segments(t, depth + 1)
    return segs

def judge_tf(args):
    pos = [a for a in args if not a.startswith('-')]
    flags = [a.split('=')[0] for a in args if a.startswith('-')]
    sub, sub2 = (pos + [None, None])[:2]
    if sub == 'destroy': return 'deny', 'terraform destroy deletes the infrastructure.'
    if sub == 'apply' and '-destroy' in flags: return 'deny', 'apply -destroy deletes the infrastructure.'
    if sub == 'apply' and '-auto-approve' in flags: return 'deny', 'apply -auto-approve applies without showing the plan to anyone.'
    if sub == 'force-unlock': return 'deny', 'force-unlock can corrupt the state if another run is active.'
    if sub == 'state' and sub2 in ('rm', 'push'): return 'deny', f'state {sub2} edits the state by hand and can lose the link to real resources.'
    if sub in ('apply', 'import', 'taint', 'untaint') or (sub == 'state' and sub2 == 'mv') or (sub == 'workspace' and sub2 == 'delete'):
        return 'ask', f'{sub} {sub2 or ""}'.strip() + ' changes the infrastructure or the state. Confirm.'
    return None

HARD = re.compile(r'(\.tfstate(\.\d+)?(\.backup)?$|(^|/)\.terraform/)')
SOFT = re.compile(r'(\.tfvars(\.json)?$|(^|/)\.env(\.[\w-]+)?$)')
SAFE = re.compile(r'\.(example|sample|template)$')

def classify_path(p):
    p = p.replace('\\', '/')
    if HARD.search(p + ('/' if p.endswith('.terraform') else '')): return 'hard'
    if SOFT.search(p) and not SAFE.search(p): return 'soft'
    return None

def git_files(cwd, *a):
    r = run(['git', *a], cwd=cwd, timeout=10)
    return [l for l in r.stdout.splitlines() if l]

def judge_git(args, cwd):
    sub = next((a for a in args if a in ('add', 'commit')), None)
    if not sub: return None
    rest = args[args.index(sub) + 1:]
    flags = [a for a in rest if a.startswith('-')]
    paths = [a for a in rest if not a.startswith('-')]
    if sub == 'add':
        everything = '.' in paths or any(f in ('-A', '--all', '-u', '--update') for f in flags)
        files = git_files(cwd, 'ls-files', '-m', '-o', '--exclude-standard') if everything else paths
    else:
        files = git_files(cwd, 'diff', '--cached', '--name-only')
        if any(re.fullmatch(r'-[a-zA-Z]*a[a-zA-Z]*', f) or f == '--all' for f in flags):
            files += git_files(cwd, 'diff', '--name-only')
    hard = [f for f in files if classify_path(f) == 'hard']
    soft = [f for f in files if classify_path(f) == 'soft']
    if hard: return 'deny', 'Do not commit state or .terraform/: ' + ', '.join(hard[:5])
    if soft: return 'ask', '.tfvars/.env often contain secrets. Confirm these have none: ' + ', '.join(soft[:5])
    return None

def guard_bash(d):
    cmd = (d.get('tool_input') or {}).get('command', '')
    worst = None
    for seg in segments(cmd):
        if not seg or seg[0].lower() in SKIP_FIRST: continue
        res = None
        i = next((i for i, t in enumerate(seg[:8]) if TOOL.search(t)), None)
        if i is not None: res = judge_tf(seg[i + 1:])
        if res is None and seg[0] == 'git': res = judge_git(seg[1:], d.get('cwd'))
        if res and (worst is None or res[0] == 'deny'): worst = res
        if worst and worst[0] == 'deny': break
    if worst: pre(*worst)

def guard_files(d):
    tool, path = d.get('tool_name'), (d.get('tool_input') or {}).get('file_path') or (d.get('tool_input') or {}).get('notebook_path') or ''
    if not path: return
    kind = classify_path(path)
    if tool == 'Read':
        if kind: pre('ask', 'This file often contains secrets and would go into the context. Confirm the read.')
        return
    if kind == 'hard': pre('deny', 'State and .terraform/ must not be edited by hand. Use terraform state/init.')
    elif path.replace('\\', '/').endswith('/.terraform.lock.hcl') or path == '.terraform.lock.hcl':
        pre('deny', 'The lockfile is generated by terraform init. To update it, use terraform init -upgrade.')

# ---------- after editing ----------

SECRETS = [
    (re.compile(r'AKIA[0-9A-Z]{16}'), 'AWS access key'),
    (re.compile(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'), 'private key'),
    (re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,}'), 'GitHub token'),
    (re.compile(r'\w*(?:password|passwd|secret|secret_key|access_key|api_key|token|client_secret)\s*=\s*"(?![^"]*\$\{)[^"\s]{6,}"', re.I), 'literal value in a secret field'),
]

def find_secrets(text):
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(('#', '//')) or 'tf-hooks: ignore' in line: continue
        hits += [f'line {n}: {what}' for rx, what in SECRETS if rx.search(line)]
    return hits

def after_edit(d):
    path = (d.get('tool_input') or {}).get('file_path') or ''
    f = Path(path)
    if f.suffix not in ('.tf', '.tfvars') and not path.endswith('.tf.json') or not f.is_file(): return
    msgs, binary = [], tf_bin()
    if binary and f.suffix in ('.tf', '.tfvars'):
        run([binary, 'fmt', f.name], cwd=f.parent)  # erro de sintaxe aparece no validate
    hits = find_secrets(f.read_text(encoding='utf-8', errors='replace'))
    if hits:
        msgs.append(f'Secret in the code of {f.name} ({"; ".join(hits[:5])}). Use a sensitive variable, a vault or a data source, and do not repeat the value.')
    if binary and f.suffix == '.tf' and (f.parent / '.terraform').is_dir():
        r = run([binary, 'validate', '-no-color'], cwd=f.parent, timeout=45)
        st = load_state(d)
        st[str(f.parent)] = {'ok': r.returncode == 0}
        state_file(d).write_text(json.dumps(st))
        if r.returncode != 0: msgs.append(f'terraform validate failed in {f.parent.name}:\n' + (r.stderr or r.stdout).strip()[:1500])
    if msgs:
        print('\n\n'.join(msgs), file=sys.stderr)
        sys.exit(2)

# ---------- end, context and logging ----------

def notify(text):
    try:
        text = re.sub(r'[^\w .,-]', '', text)
        if sys.platform == 'win32':
            ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;$n=New-Object System.Windows.Forms.NotifyIcon;"
                  f"$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;$n.ShowBalloonTip(5000,'Terraform Builder','{text}',0);Start-Sleep 6;$n.Dispose()")
            cmd, flags = ['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', ps], 0x08000008
        elif sys.platform == 'darwin':
            cmd, flags = ['osascript', '-e', f'display notification "{text}" with title "Terraform Builder"'], 0
        else:
            cmd, flags = ['notify-send', 'Terraform Builder', text], 0
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=flags)
    except Exception:
        pass

def stop(d):
    failed = [p for p, v in load_state(d).items() if v.get('ok') is False]
    if failed and not d.get('stop_hook_active'):
        out({'decision': 'block', 'reason': 'The last terraform validate failed in: ' + ', '.join(Path(p).name for p in failed) + '. Fix it or state in the delivery that it was not validated.'})
        return
    if is_tf_project(d.get('cwd')) or load_state(d):
        notify(f"Claude finished in {Path(d.get('cwd') or '.').name}")

RULES = ("terraform-builder rules: never run apply, destroy or state commands (hooks block them or ask for confirmation); "
         "validate before delivering; do not commit state or .tfvars with secrets; the delivery has an 'Agents' line listing the agents called and what the review changed. Medium, large or production work goes through security-reviewer and simplicity-reviewer before the delivery.")

def context(d):
    cwd = d.get('cwd') or '.'
    if not is_tf_project(cwd): return
    binary, ver = tf_bin(), 'none'
    if binary:
        try: ver = run([binary, 'version'], timeout=5).stdout.splitlines()[0]
        except Exception: pass
    p = Path(cwd)
    dirs = sorted({str(f.parent.relative_to(p)) for g in ('*.tf', '*/*.tf', '*/*/*.tf') for f in p.glob(g)})[:10]
    out({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext':
        f"Terraform in this project: {ver}. Docker: {'yes' if shutil.which('docker') else 'no'}. Folders with .tf: {', '.join(dirs)}.\n{RULES}"}})

def agent_name(d):
    """The specialists run as generic subagents: their name is in the call's description, kept next to the transcript."""
    try:
        meta = Path(d['agent_transcript_path']).with_suffix('.meta.json')
        return re.search(r'terraform-builder:([\w-]+)', json.loads(meta.read_text(encoding='utf-8'))['description']).group(1)
    except (KeyError, TypeError, AttributeError, OSError, ValueError):
        return d.get('agent_type')

def log_agent(d):
    if not is_tf_project(d.get('cwd')): return
    f = Path.home() / '.claude' / 'terraform-builder' / 'subagents.jsonl'
    f.parent.mkdir(parents=True, exist_ok=True)
    row = {'ts': int(time.time()), 'session': d.get('session_id'), 'agent': agent_name(d), 'id': d.get('agent_id'), 'cwd': d.get('cwd')}
    with f.open('a', encoding='utf-8') as fh: fh.write(json.dumps(row) + '\n')

HOOKS = {'guard-bash': guard_bash, 'guard-files': guard_files, 'after-edit': after_edit, 'stop': stop, 'context': context, 'log-agent': log_agent}

if __name__ == '__main__':
    try:
        raw = sys.stdin.read()
        HOOKS[sys.argv[1]](json.loads(raw) if raw.strip() else {})
    except Exception:
        sys.exit(0)
