#!/usr/bin/env python3
"""Board: local dashboard built from Claude Code transcripts. Stdlib only."""
import json, os, re, sys, time, glob, argparse, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import defaultdict
import resources

ROOT = os.path.join(os.path.expanduser('~'), '.claude', 'projects')
# shortcut: USD per million tokens (in, out, cache-read, cache-write), approximate; edit when prices change.
PRICES = {'opus': (15, 75, 1.5, 18.75), 'sonnet': (3, 15, 0.3, 3.75), 'haiku': (1, 5, 0.1, 1.25)}
PHASE = re.compile(r'\b(?:terraform|tofu)\s+(?:-chdir=\S+\s+)?(init|validate|plan|apply)\b')
WORKING_SECS = 20

def price(model):
    m = (model or '').lower()
    for k, v in PRICES.items():
        if k in m: return v
    return PRICES['sonnet']

def usage_cost(u, model):
    i, o, cr, cw = price(model)
    return (u.get('input_tokens', 0) * i + u.get('output_tokens', 0) * o +
            u.get('cache_read_input_tokens', 0) * cr + u.get('cache_creation_input_tokens', 0) * cw) / 1e6

def tokens(u):
    return sum(u.get(k, 0) for k in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))

def lines(path):
    try:
        with open(path, encoding='utf8') as f:
            for l in f:
                try: yield json.loads(l)
                except ValueError: pass
    except OSError: pass

def project_name(dirname, cwd):
    if cwd: return os.path.basename(cwd.rstrip('\\/')) or cwd
    return 'no folder (scratch)' if 'scratch' in dirname else dirname.split('-')[-1] or dirname


def tf_signal(b):
    """A project counts only where the terraform skill was invoked (e.g. terraform-builder)."""
    return b.get('name') == 'Skill' and 'terraform' in str((b.get('input') or {}).get('skill', '')).lower()

AGENT_REF = re.compile(r'agents[\\/]([\w-]+)\.md')
AGENT_LABEL = re.compile(r'terraform-builder:([\w-]+)')  # description of the subagent call, when the prompt has no path
READ_CMD = re.compile(r'\b(cat|sed|head|tail|less|type)\b')

def specialists():
    """Names of the terraform-builder specialist files (agents/*.md), newest install first."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'terraform-builder', 'agents')  # plugin layout: skills/board next to skills/terraform-builder
    dirs = [here] if os.path.isdir(here) else sorted(glob.glob(os.path.join(os.path.expanduser('~'), '.claude', 'plugins', 'cache', 'terraform-builder', '*', '*', 'skills', 'terraform-builder', 'agents')), key=os.path.getmtime, reverse=True)
    return sorted(os.path.splitext(x)[0] for x in os.listdir(dirs[0])) if dirs else []

def collect():
    # Only sessions that used Terraform count, and only from their first Terraform signal onward.
    projects = defaultdict(lambda: {'daily': defaultdict(lambda: {'tokens': 0, 'cost': 0.0, 'threads': 0}), 'subthreads': 0, 'tokens': 0, 'cost': 0.0, 'sessions': 0, 'phases': {p: {'ok': 0, 'fail': 0} for p in ('init', 'validate', 'plan', 'apply')}, 'reports': [], 'cwds': []})
    new_agent = lambda: {'reads': 0, 'calls': 0, 'tokens': 0, 'cost': 0.0, 'running': 0, 'daily': defaultdict(lambda: {'calls': 0, 'tokens': 0, 'cost': 0.0})}
    agents = defaultdict(new_agent)
    for name in specialists(): agents[name]
    now = time.time()
    for d in glob.glob(os.path.join(ROOT, '*')):
        if not os.path.isdir(d): continue
        dirname = os.path.basename(d)
        for f in glob.glob(os.path.join(d, '*.jsonl')):
            rows = list(lines(f))
            cwd = next((r['cwd'] for r in rows if r.get('cwd')), None)
            start = None
            for n, r in enumerate(rows):
                c = (r.get('message') or {}).get('content')
                if r.get('type') == 'assistant' and isinstance(c, list) and any(b.get('type') == 'tool_use' and tf_signal(b) for b in c):
                    start = n; break
            if start is None: continue
            P = projects[project_name(dirname, cwd)]
            P['sessions'] += 1
            if cwd and cwd not in P['cwds']: P['cwds'].append(cwd)
            P['daily'][(rows[start].get('timestamp') or '')[:10]]['threads'] += 1
            pending, conclusion, ts, spawned = {}, '', '', {}
            for r in rows[start:]:
                m = r.get('message') or {}
                u = m.get('usage')
                if r.get('type') == 'assistant' and u:
                    tk, cs = tokens(u), usage_cost(u, m.get('model'))
                    P['tokens'] += tk; P['cost'] += cs
                    D = P['daily'][(r.get('timestamp') or '')[:10]]; D['tokens'] += tk; D['cost'] += cs
                c = m.get('content')
                if not isinstance(c, list): continue
                for b in c:
                    t = b.get('type')
                    if t == 'text' and r.get('type') == 'assistant' and b.get('text', '').strip():
                        conclusion, ts = b['text'].strip(), r.get('timestamp', '')
                    elif t == 'tool_use':
                        if b.get('name') in ('Bash', 'PowerShell'):
                            mt = PHASE.search((b.get('input') or {}).get('command', ''))
                            if mt: pending[b['id']] = mt.group(1)
                            cmd = (b.get('input') or {}).get('command', '')
                            if 'terraform-builder' in cmd and READ_CMD.search(cmd):  # small request: the skill reads the agent file with cat/sed, without opening a subagent
                                for name in set(AGENT_REF.findall(cmd)):
                                    if name in agents: agents[name]['reads'] += 1
                        elif b.get('name') in ('Agent', 'Task'):
                            ref = AGENT_REF.search((b.get('input') or {}).get('prompt', '')) or AGENT_LABEL.search((b.get('input') or {}).get('description', ''))
                            if ref and ref.group(1) in agents: spawned[b['id']] = ref.group(1); agents[ref.group(1)]['calls'] += 1; agents[ref.group(1)]['daily'][(r.get('timestamp') or '')[:10]]['calls'] += 1
                        elif b.get('name') == 'Read':
                            ref = AGENT_REF.search(str((b.get('input') or {}).get('file_path', '')))
                            if ref and 'terraform-builder' in str(b['input']['file_path']) and ref.group(1) in agents: agents[ref.group(1)]['calls'] += 1; agents[ref.group(1)]['daily'][(r.get('timestamp') or '')[:10]]['calls'] += 1
                    elif t == 'tool_result' and b.get('tool_use_id') in pending:
                        P['phases'][pending.pop(b['tool_use_id'])]['fail' if b.get('is_error') else 'ok'] += 1
            if conclusion: P['reports'].append({'id': os.path.basename(f)[:-6], 'ts': ts[:16].replace('T', ' '), 'text': conclusion[:20000]})
            sub = os.path.join(d, os.path.basename(f)[:-6], 'subagents')
            for meta in glob.glob(os.path.join(sub, '*.meta.json')):
                try: info = json.load(open(meta, encoding='utf8'))
                except (OSError, ValueError): continue
                log = meta[:-len('.meta.json')] + '.jsonl'
                A = agents.get(spawned.get(info.get('toolUseId'))) or new_agent()
                P['subthreads'] += 1
                for r in lines(log):
                    m = r.get('message') or {}
                    if r.get('type') == 'assistant' and m.get('usage'):
                        tk, cs = tokens(m['usage']), usage_cost(m['usage'], m.get('model'))
                        A['tokens'] += tk; A['cost'] += cs; P['tokens'] += tk; P['cost'] += cs
                        AD = A['daily'][(r.get('timestamp') or '')[:10]]; AD['tokens'] += tk; AD['cost'] += cs
                        D = P['daily'][(r.get('timestamp') or '')[:10]]; D['tokens'] += tk; D['cost'] += cs
                try: fresh = now - os.path.getmtime(log) < WORKING_SECS
                except OSError: fresh = False
                if fresh and not info.get('finished'): A['running'] += 1
    for P in projects.values(): P['cost'] = round(P['cost'], 2)
    for A in agents.values(): A['cost'] = round(A['cost'], 2)
    return {'projects': projects, 'agents': agents, 'at': time.strftime('%H:%M:%S')}

PAGE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.html'), encoding='utf8').read()

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/data.json'): body, ct = json.dumps(resources.add(collect())).encode(), 'application/json'
        else: body, ct = PAGE.encode(), 'text/html; charset=utf-8'
        self.send_response(200); self.send_header('Content-Type', ct); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8765); ap.add_argument('--once'); ap.add_argument('--json', action='store_true'); ap.add_argument('--no-open', action='store_true'); ap.add_argument('--icons', action='store_true')
    a = ap.parse_args()
    if a.icons: resources.download(); sys.exit()
    if a.json: print(json.dumps(collect())); sys.exit()
    if a.once:
        data = json.dumps(resources.add(collect())).replace('<', '\\u003c')  # inside <script>
        open(a.once, 'w', encoding='utf8').write(PAGE.replace("await (await fetch('data.json')).json()", data))
        print(a.once); sys.exit()
    try: srv = ThreadingHTTPServer(('127.0.0.1', a.port), H)
    except OSError: print(f'port {a.port} busy: the board is already running at http://127.0.0.1:{a.port}'); sys.exit()
    print(f'Board em http://127.0.0.1:{a.port}')
    if not a.no_open: threading.Timer(0.5, lambda: webbrowser.open(f'http://127.0.0.1:{a.port}')).start()
    srv.serve_forever()
