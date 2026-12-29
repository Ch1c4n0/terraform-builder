#!/usr/bin/env python3
"""Hooks for the terraform-builder plugin. Usage: tf_hooks.py <name>; the event JSON arrives on stdin.
`tf_hooks.py names <file>` lists the variable names of a .tfvars/.env, without the values.

Fail open: any unexpected error exits with 0 and does not get in the way.
Only an explicit decision (deny/ask/exit 2/block) interferes.
"""
import fnmatch, json, os, re, shlex, shutil, subprocess, sys, tempfile, time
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

# ---------- mandatory agent of the provider ----------

AGENT_OF = {'aws': 'aws', 'awscc': 'aws', 'azurerm': 'azure', 'azuread': 'azure', 'azapi': 'azure', 'azurestack': 'azure', 'google': 'gcp', 'google-beta': 'gcp', 'oci': 'oci', 'docker': 'docker'}
UTILITY = {'random', 'null', 'local', 'tls', 'time', 'archive', 'http', 'external', 'template', 'terraform', 'cloudinit', 'test'}  # no cloud of their own
BLOCK = re.compile(r'^\s*(?:resource|data|ephemeral)\s+"([a-z0-9-]+)_\w+"|^\s*provider\s+"([\w-]+)"', re.M)
SOURCE = re.compile(r'^\s*source\s*=\s*"[^"\s]*/([\w-]+)"', re.M)
DATABASE = re.compile(r'^\s*resource\s+"(aws_(?:db_instance|rds_\w+|dynamodb_table|elasticache_\w+|docdb_\w+|neptune_\w+|redshift\w*)|azurerm_(?:postgresql|mysql|mssql|cosmosdb|redis|managed_redis)\w*|google_(?:sql|redis|spanner|firestore|bigtable|alloydb)_\w+|oci_(?:database|mysql|psql|nosql|redis)_\w+)"', re.M)
NAMED = {'aws': r'aws|amazon web services', 'azure': r'azure|azurerm|azuread|entra id', 'gcp': r'gcp|google cloud|cloud run', 'oci': r'oci|oracle cloud', 'docker': r'docker'}
ABOUT_TF = re.compile(r'terraform|tofu|\bhcl\b|\.tf\b|\biac\b|infra', re.I)
NOT_TYPED = re.compile(r'<task-notification|<agent-message|\[SYSTEM NOTIFICATION')
MAX_DENIES = 3  # shortcut: then the action passes, so a session that cannot open subagents is not stuck; make it strict if hooks ever learn which tools exist

def agents_for(text):
    """Agents that must run for this Terraform code: the provider's, or the researcher for one without a specialist."""
    names = {a or b for a, b in BLOCK.findall(text)} | {s for s in SOURCE.findall(text) if s in AGENT_OF}
    return {AGENT_OF.get(n, 'researcher') for n in names - UTILITY}

def folder_agents(folder):
    p, found = Path(folder), set()
    for g in ('*.tf', '*/*.tf', '*/*/*.tf'):
        for f in list(p.glob(g))[:100]:
            if '.terraform' not in f.parts: found |= agents_for(f.read_text(encoding='utf-8', errors='replace'))
    return found

def mark(d, name):
    """Marker file of this session: one file each, because agents can finish at the same time."""
    return Path(tempfile.gettempdir()) / f"tf-agents-{re.sub(r'[^0-9A-Za-z-]', '', str(d.get('session_id', 'x')))}" / name

def touch(f, text=''):
    f.parent.mkdir(exist_ok=True); f.write_text(text)

def since_request(d, name):
    """The marker, if it was written after the person's last request."""
    f, req = mark(d, name), mark(d, 'request')
    return f if f.is_file() and (not req.is_file() or f.stat().st_mtime_ns >= req.stat().st_mtime_ns) else None

def require_agents(d, names):
    """Denies the action while an agent of the provider has not answered for this request. True if it denied."""
    if d.get('agent_id'): return False  # subagents are the ones called: they do not call others
    missing = sorted(n for n in names if not since_request(d, n))
    if not missing: return False
    seen = since_request(d, 'denied')
    count = int(seen.read_text() or 0) if seen else 0
    if count >= MAX_DENIES: return False
    touch(mark(d, 'denied'), str(count + 1))
    folder = (Path(__file__).resolve().parent.parent / 'skills' / 'terraform-builder' / 'agents').as_posix()
    pre('deny', f"Mandatory agent not run for this request: {', '.join(missing)}. Open one subagent for each, with the description starting with "
                f"{' / '.join('`terraform-builder:' + n + '`' for n in missing)} and the prompt \"Read and follow: {folder}/<agent>.md\" plus the request, project, context and level. "
                "Reading the file yourself does not count. Wait for the answers, then repeat this action.")
    return True

def new_request(d):
    text = d.get('prompt') or ''
    if NOT_TYPED.search(text): return
    if len(text.split()) >= 4: touch(mark(d, 'request'))  # "yes, go on" continues the previous request
    named = [a for a, rx in NAMED.items() if re.search(rf'\b(?:{rx})\b', text, re.I)]
    if named and (ABOUT_TF.search(text) or is_tf_project(d.get('cwd'))):
        out({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext':
            f"terraform-builder: if this request involves Terraform code (create, change, review, explain or run a command on it), running the {', '.join(named)} agent as a subagent is mandatory, even if the request is small."}})

# ---------- dangerous commands ----------

TOOL = re.compile(r'(^|[\\/])(terraform|tofu)(\.exe)?(:[\w.-]+)?$', re.I)
SKIP_FIRST = {'echo', 'printf', 'cat', 'grep', 'rg', 'sed', 'awk', 'less', 'man', 'which', 'type', 'write-host', 'write-output'}

def segments(cmd, depth=0):
    """Split the command into segments (separated by ; && | etc.) and descend into `bash -c "..."`."""
    cmd = re.sub(r'[\\`]\r?\n', ' ', cmd)  # line continuation: \ in bash, ` in PowerShell
    cmd = cmd.replace('\n', ' ; ')
    cmd = re.sub(r'(?<!<)<(?![<#(])', ' ', cmd)  # `cat < file` reads the file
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
    pos = [a for a in args if not a.startswith('-') and not a.isdigit()]
    flags = [a.split('=')[0] for a in args if a.startswith('-')]
    sub, sub2 = (pos + [None, None])[:2]
    if sub == 'destroy': return 'deny', 'terraform destroy deletes the infrastructure.'
    if sub == 'apply' and '-destroy' in flags: return 'deny', 'apply -destroy deletes the infrastructure.'
    if sub == 'apply' and '-auto-approve' in flags: return 'deny', 'apply -auto-approve applies without showing the plan to anyone.'
    if sub == 'state' and sub2 == 'pull' or sub == 'show' and '-json' in flags or sub == 'output' and (sub2 or '-json' in flags or '-raw' in flags):
        return 'deny', 'This command prints secret values into the chat. Use terraform state list or plain terraform output, or ask the person to run it in their own terminal.' + TELL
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

# ---------- secrets must not reach the chat ----------

READERS = {'cat', 'head', 'tail', 'less', 'more', 'grep', 'rg', 'sed', 'awk', 'jq', 'strings', 'type', 'get-content', 'gc', 'select-string', 'sls', 'findstr'}

TELL = (' Always tell the person, whatever the size of the request, in their language: the file, line and kind of data (never the value); '
        'what to change (secrets vault, write-only argument or TF_VAR_ environment variable); and whether the secret must be rotated.')

def secret_file(p):
    """State, .tfvars or .env. Downloaded modules under .terraform/ are ordinary code."""
    p = p.replace('\\', '/')
    return bool(HARD.search(p) and 'tfstate' in p or SOFT.search(p) and not SAFE.search(p))

def secret_lines(f, first=1, last=None):
    """Hits of find_secrets in a .tf file, only in the lines asked for."""
    if not f.name.endswith(('.tf', '.tf.json')) or not f.is_file(): return []
    hits = find_secrets(f.read_text(encoding='utf-8', errors='replace'))
    return [h for h in hits if first <= int(h.split()[1][:-1]) and (last is None or int(h.split()[1][:-1]) <= last)]

def hidden(path):
    return (f'{Path(path).name} holds secrets and must not enter the chat. Do not read it another way. For the variable names only: '
            f'python "{Path(__file__).resolve().as_posix()}" names "<file>". Ask the person to check or edit values themselves.' + TELL)

def tree(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ('.git', 'node_modules')]
        yield from (Path(folder) / n for n in files)

def judge_read_cmd(seg, cwd):
    name = seg[0].lower()
    if not (name in READERS or name == 'git' and len(seg) > 1 and seg[1] in ('diff', 'show', 'blame', 'grep')): return None
    cwd = Path(cwd or '.')
    recursive = name == 'rg' or seg[1:2] == ['grep'] or name == 'grep' and any(re.match(r'-[a-zA-Z]*[rR]|--recursive', a) for a in seg[1:])
    for a in seg[1:]:
        if secret_file(a): return 'deny', hidden(a)
        found = list(cwd.glob(a))[:50] if '*' in a and not Path(a).is_absolute() and not a.startswith('-') else [cwd / a]
        for f in found:
            if secret_file(f.as_posix()): return 'deny', hidden(f.name)
            hits = secret_lines(f)
            if hits: return 'deny', f'{f.name} has a secret in the code ({"; ".join(hits[:5])}). Use the Read tool with offset/limit around those lines.' + TELL
    if recursive and any(secret_file(f.as_posix()) or secret_lines(f) for f in tree(cwd)):
        return 'deny', 'A recursive search here would print secrets. Use the Grep tool with output_mode files_with_matches.' + TELL
    return None

def guard_read(d):
    i = d.get('tool_input') or {}
    path = i.get('file_path') or ''
    if secret_file(path): return pre('deny', hidden(path))
    first = int(i.get('offset') or 1)
    hits = secret_lines(Path(d.get('cwd') or '.') / path, first, first + int(i['limit']) - 1 if i.get('limit') else None)
    if hits: pre('deny', f'Secret in the code ({"; ".join(hits[:5])}). Read with offset/limit around those lines, do not open them.' + TELL)

def guard_grep(d):
    """A content search must not print secrets."""
    i = d.get('tool_input') or {}
    root = Path(d.get('cwd') or '.') / (i.get('path') or '.')
    if i.get('output_mode') != 'content': return
    try: rx = re.compile(i.get('pattern') or '', re.I if i.get('-i') else 0)
    except re.error: rx = re.compile('')  # valid for ripgrep but not for Python: assume it matches
    context = any(i.get(k) for k in ('-A', '-B', '-C', 'context', 'multiline'))
    glob = i.get('glob') or ''
    simple = glob and not set(glob) & set('{!, /')  # any other glob: check every file
    for f in [root] if root.is_file() else tree(root):
        if simple and not root.is_file() and not fnmatch.fnmatch(f.name, glob): continue
        secret = secret_file(f.as_posix())
        hits = secret_lines(f)
        if not (secret or hits): continue
        lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
        shown = lines if secret or context else [lines[int(h.split()[1][:-1]) - 1] for h in hits]
        if any(rx.search(line) for line in shown):
            return pre('deny', f'This search would print secrets of {f.name}. Use output_mode files_with_matches, then Read with offset/limit around them.' + TELL)

def names(path):
    """Variable names and lines, never values."""
    if 'tfstate' in path: return print('State file: use terraform state list.')
    if path.endswith('.json'): return print('.tfvars.json is not supported: ask the person for the variable names.')
    for n, line in enumerate(Path(path).read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        m = re.match(r'(?:export\s+)?([A-Za-z_]\w{0,63})\s*=\s*[^=\s]', line)  # column 0 and a value after "=": skips base64 padding
        if m: print(f'line {n}: {m[1]}')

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
    worst, cwd = None, Path(d.get('cwd') or '.')
    for seg in segments(cmd):
        if not seg: continue
        if seg[0].lower() in ('cd', 'set-location', 'pushd') and len(seg) > 1: cwd = cwd / seg[-1]; continue
        res = judge_read_cmd(seg, cwd)
        if res is None and seg[0].lower() in SKIP_FIRST: continue
        i = next((i for i, t in enumerate(seg[:8]) if TOOL.search(t)), None)
        if i is not None and res is None: res = judge_tf(seg[i + 1:])
        if res is None and seg[0] == 'git': res = judge_git(seg[1:], d.get('cwd'))
        if res and (worst is None or res[0] == 'deny'): worst = res
        if worst and worst[0] == 'deny': break
    if worst and worst[0] == 'deny' or not require_agents(d, command_agents(d, cmd)):
        if worst: pre(*worst)

def command_agents(d, cmd):
    """Agents of the folder where a terraform command (or the skill's validate.py) runs."""
    cwd, found = Path(d.get('cwd') or '.'), set()
    for seg in segments(cmd):
        if not seg or seg[0].lower() in SKIP_FIRST: continue
        if seg[0].lower() in ('cd', 'set-location', 'pushd') and len(seg) > 1: cwd = cwd / seg[-1]; continue
        i = next((i for i, t in enumerate(seg[:8]) if TOOL.search(t) or t.endswith('validate.py')), None)
        if i is None: continue
        args = seg[i + 1:]
        if not args or args[0] in ('version', '-version', '--version', '-help', '--help', 'login', 'logout'): continue
        target = next((a.split('=', 1)[1] for a in args if a.startswith('-chdir=')), None)
        if seg[i].endswith('validate.py'): target = next((a for a in args if not a.startswith('-')), None)
        found |= folder_agents(cwd / (target or '.').strip('"\''))
    return found

def guard_files(d):
    tool, path = d.get('tool_name'), (d.get('tool_input') or {}).get('file_path') or (d.get('tool_input') or {}).get('notebook_path') or ''
    if tool == 'Grep': return guard_grep(d)
    if not path: return
    if tool == 'Read': return guard_read(d)
    kind = classify_path(path)
    if kind == 'hard': pre('deny', 'State and .terraform/ must not be edited by hand. Use terraform state/init.')
    elif path.replace('\\', '/').endswith('/.terraform.lock.hcl') or path == '.terraform.lock.hcl':
        pre('deny', 'The lockfile is generated by terraform init. To update it, use terraform init -upgrade.')
    elif path.endswith('.tf'):
        i = d.get('tool_input') or {}
        text = '\n'.join([i.get('content') or '', i.get('new_string') or ''] + [e.get('new_string') or '' for e in i.get('edits') or []])
        f = Path(d.get('cwd') or '.') / path
        old = f.read_text(encoding='utf-8', errors='replace') if f.is_file() else ''
        need = agents_for(text) | agents_for(old) or (folder_agents(f.parent) if f.parent.is_dir() else set())
        require_agents(d, need | ({'database'} if DATABASE.search(text) else set()))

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
        msgs.append(f'Secret in the code of {f.name} ({"; ".join(hits[:5])}). Use a sensitive variable, a vault or a data source, and do not repeat the value.' + TELL)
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

RULES = ("terraform-builder rules: every request about Terraform code runs the agent of its provider (aws, azure, gcp, oci, docker; researcher for the others) as a subagent, even a small one or a single command; never run apply, destroy or state commands (hooks block them or ask for confirmation); "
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
    name = agent_name(d)
    if re.fullmatch(r'[a-z][a-z-]+', name or ''): touch(mark(d, name))
    if not is_tf_project(d.get('cwd')): return
    f = Path.home() / '.claude' / 'terraform-builder' / 'subagents.jsonl'
    f.parent.mkdir(parents=True, exist_ok=True)
    row = {'ts': int(time.time()), 'session': d.get('session_id'), 'agent': name, 'id': d.get('agent_id'), 'cwd': d.get('cwd')}
    with f.open('a', encoding='utf-8') as fh: fh.write(json.dumps(row) + '\n')

HOOKS = {'new-request': new_request, 'guard-bash': guard_bash, 'guard-files': guard_files, 'after-edit': after_edit, 'stop': stop, 'context': context, 'log-agent': log_agent}

if __name__ == '__main__':
    if sys.argv[1] == 'names': sys.exit(names(sys.argv[2]))
    try:
        raw = sys.stdin.read()
        HOOKS[sys.argv[1]](json.loads(raw) if raw.strip() else {})
    except Exception:
        sys.exit(0)
