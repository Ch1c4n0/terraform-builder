#!/usr/bin/env python3
"""Board for GitHub Copilot CLI sessions (~/.copilot/session-state/*/events.jsonl). Stdlib only.
Writes the same data shape as the Claude board, so page.html is shared. Cost is Copilot's own unit (AIU)."""
import json, os, re, sys, time, glob, argparse
from collections import defaultdict

ROOT = os.environ.get('COPILOT_SESSIONS') or os.path.join(os.path.expanduser('~'), '.copilot', 'session-state')
PHASE = re.compile(r'\b(?:terraform|tofu)\s+(?:-chdir=\S+\s+)?(init|validate|plan|apply)\b')
AGENT_REF = re.compile(r'agents[\\/]([\w-]+)\.md')
WORKING_SECS = 120  # shortcut: a subagent counts as working while its call has no result and is under 2 min old; Copilot has no liveness signal.
# shortcut: tool names for skills/subagents are guesses from Copilot CLI docs, none occur in local sessions yet; adjust if the board stays empty.
SKILL_TOOLS = {'skill', 'Skill'}
AGENT_TOOLS = {'task', 'Task', 'runSubagent', 'agent'}

def lines(path):
    try:
        with open(path, encoding='utf8') as f:
            for l in f:
                try: yield json.loads(l)
                except ValueError: pass
    except OSError: pass

def specialists():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'terraform-builder', 'agents')  # plugin layout: skills/board next to skills/terraform-builder
    dirs = [here] if os.path.isdir(here) else sorted(glob.glob(os.path.join(os.path.expanduser('~'), '.claude', 'plugins', 'cache', 'terraform-builder', '*', '*', 'skills', 'terraform-builder', 'agents')), key=os.path.getmtime, reverse=True)
    dirs += glob.glob(os.path.join(os.path.expanduser('~'), '.copilot', 'skills', 'terraform-builder', 'agents'))
    return sorted(os.path.splitext(x)[0] for x in os.listdir(dirs[0])) if dirs else []

def text_of(args):
    return json.dumps(args, ensure_ascii=False) if not isinstance(args, str) else args

def is_signal(name, args):
    t = text_of(args).lower()
    if name in SKILL_TOOLS: return 'terraform' in t
    return name in ('view', 'read', 'read_file') and 'terraform-builder' in t.replace('\\\\', '/')

def usage_of(d):
    u = (d.get('data') or {}).get('usage') or {}
    tk = sum(u.get(k, 0) or 0 for k in ('inputTokens', 'outputTokens', 'cacheReadTokens', 'cacheWriteTokens'))
    return tk, ((u.get('copilotUsage') or {}).get('totalNanoAiu') or 0) / 1e9

def collect():
    new_agent = lambda: {'calls': 0, 'tokens': 0, 'cost': 0.0, 'running': 0, 'daily': defaultdict(lambda: {'calls': 0, 'tokens': 0, 'cost': 0.0})}
    agents = defaultdict(new_agent)
    for n in specialists(): agents[n]
    projects = defaultdict(lambda: {'daily': defaultdict(lambda: {'tokens': 0, 'cost': 0.0, 'threads': 0}), 'subthreads': 0, 'tokens': 0, 'cost': 0.0, 'sessions': 0, 'phases': {p: {'ok': 0, 'fail': 0} for p in ('init', 'validate', 'plan', 'apply')}, 'reports': []})
    now = time.time()
    for f in glob.glob(os.path.join(ROOT, '*', 'events.jsonl')):
        rows = list(lines(f))
        cwd = next(((r.get('data') or {}).get('context') or {} for r in rows if r.get('type') == 'session.start'), {}).get('cwd', '')
        start = None
        for n, r in enumerate(rows):
            if r.get('type') == 'tool.execution_start' and is_signal(r['data'].get('toolName', ''), r['data'].get('arguments')):
                start = n; break
        if start is None: continue
        P = projects[os.path.basename(cwd.rstrip('\\/')) or 'sem pasta']
        P['sessions'] += 1
        P['daily'][(rows[start].get('timestamp') or '')[:10]]['threads'] += 1
        pending, done, conclusion, ts = {}, set(), '', ''
        for r in rows[start:]:
            t, d, day = r.get('type'), r.get('data') or {}, (r.get('timestamp') or '')[:10]
            if t == 'session.usage_record':
                tk, cs = usage_of(r); P['tokens'] += tk; P['cost'] += cs
                D = P['daily'][day]; D['tokens'] += tk; D['cost'] += cs
            elif t == 'assistant.message' and (d.get('content') or '').strip():
                conclusion, ts = d['content'].strip(), r.get('timestamp', '')
            elif t == 'tool.execution_start':
                name, args = d.get('toolName', ''), d.get('arguments')
                cmd = (args or {}).get('command', '') if isinstance(args, dict) else ''
                m = PHASE.search(cmd or '')
                if m: pending[d.get('toolCallId')] = m.group(1)
                ref = AGENT_REF.search(text_of(args))
                if ref and ref.group(1) in agents and (name in AGENT_TOOLS or name in ('view', 'read', 'read_file')):
                    A = agents[ref.group(1)]; A['calls'] += 1; A['daily'][day]['calls'] += 1
                    if name in AGENT_TOOLS:
                        P['subthreads'] += 1
                        try: age = now - time.mktime(time.strptime(r['timestamp'][:19], '%Y-%m-%dT%H:%M:%S')) + time.timezone
                        except (KeyError, ValueError): age = 1e9
                        pending[d.get('toolCallId')] = ('agent', ref.group(1), age)
            elif t == 'tool.execution_complete':
                p = pending.pop(d.get('toolCallId'), None)
                if isinstance(p, str): P['phases'][p]['ok' if d.get('success', True) else 'fail'] += 1
        for v in pending.values():
            if isinstance(v, tuple) and v[2] < WORKING_SECS: agents[v[1]]['running'] += 1
        if conclusion: P['reports'].append({'id': os.path.basename(os.path.dirname(f)), 'ts': ts[:16].replace('T', ' '), 'text': conclusion[:20000]})
    for P in projects.values(): P['cost'] = round(P['cost'], 2)
    for A in agents.values(): A['cost'] = round(A['cost'], 2)
    return {'projects': projects, 'agents': agents, 'at': time.strftime('%H:%M:%S'), 'unit': 'AIU'}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--once'); ap.add_argument('--json', action='store_true'); ap.add_argument('--view', default='dashboard')
    a = ap.parse_args()
    if a.json: print(json.dumps(collect())); sys.exit()
    if not a.once: ap.error('use --once <arquivo.html> ou --json')
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.html'), encoding='utf8').read()
    page = page.replace("await (await fetch('data.json')).json()", json.dumps(collect())).replace('<script>', f"<script>window.BOARD_VIEW='{a.view}';", 1)
    open(a.once, 'w', encoding='utf8').write(page); print(a.once)
