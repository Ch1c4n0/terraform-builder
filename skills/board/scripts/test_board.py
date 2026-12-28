"""Tests for the board data: python skills/board/scripts/test_board.py (no dependencies)."""
import json, os, tempfile
import board

def use(id, name, **i): return {'type': 'assistant', 'timestamp': '2026-12-28T10:00:00Z', 'message': {'content': [{'type': 'tool_use', 'id': id, 'name': name, 'input': i}]}}
def said(t, **k): return {'type': 'user', 'cwd': '/x/shop', 'message': {'content': t}, **k}

ROWS = [
    said('Use the skill, I need <system-reminder>noise</system-reminder>an API'), use('1', 'Skill', skill='terraform-builder:terraform-builder'), said('Base directory for this skill is here', isMeta=True),
    use('2', 'Agent', prompt='Read and follow: /p/agents/aws.md'),
    said('yes, go on'),
    use('3', 'Agent', prompt='Leia e siga: /p/agents/revisor-seguranca.md'),
    use('4', 'Agent', prompt='no path here', description='terraform-builder:database specialist'),
    use('5', 'Agent', prompt='Research something else', description='other work'),
    said('now a second request'), use('6', 'Read', file_path='/p/terraform-builder/agents/gcp.md'),
]
with tempfile.TemporaryDirectory() as t:
    os.mkdir(os.path.join(t, 'p')); board.ROOT = t
    with open(os.path.join(t, 'p', 's1.jsonl'), 'w', encoding='utf8') as f: f.write('\n'.join(map(json.dumps, ROWS)))
    data = board.collect()
got = [(d['text'], d['agents']) for d in data['projects']['shop']['demands']]
assert got == [('Use the skill, I need an API', {'aws': 1, 'security-reviewer': 1, 'database': 1}), ('now a second request', {'gcp': 1})], got
assert data['agents']['security-reviewer']['calls'] == 1  # old Portuguese name
print('ok')
