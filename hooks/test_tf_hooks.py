"""Tests for the hooks: python hooks/test_tf_hooks.py (no dependencies, no terraform needed)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).parent

def call(name, **ev):
    r = subprocess.run(['sh', str(HERE / 'run.sh'), name], input=json.dumps(ev), capture_output=True, text=True, encoding='utf-8')
    dec = ''
    if r.stdout.strip().startswith('{'):
        j = json.loads(r.stdout)
        dec = j.get('hookSpecificOutput', {}).get('permissionDecision') or j.get('decision') or 'ctx'
    return dec or ('exit2' if r.returncode == 2 else ''), r

def bash(cmd, cwd='.'): return call('guard-bash', tool_name='Bash', tool_input={'command': cmd}, cwd=cwd)[0]
def files(tool, path): return call('guard-files', tool_name=tool, tool_input={'file_path': path})[0]

# dangerous commands
assert bash('terraform destroy') == 'deny'
assert bash('cd infra && terraform -chdir=prd destroy -auto-approve') == 'deny'
assert bash('tofu apply -auto-approve') == 'deny'
assert bash('terraform apply -destroy') == 'deny'
assert bash('terraform state rm aws_s3_bucket.a') == 'deny'
assert bash('terraform force-unlock abc') == 'deny'
assert bash('docker run --rm -v .:/w hashicorp/terraform:1.9 destroy') == 'deny'
assert bash('bash -c "terraform destroy"') == 'deny'
assert bash('C:\\terraform\\terraform.exe destroy') == 'deny'
assert bash('terraform apply tfplan') == 'ask'
assert bash('terraform import aws_s3_bucket.a b') == 'ask'
# what must pass
for ok in ('terraform plan', 'terraform plan -destroy', 'terraform validate', 'terraform fmt -check', 'terraform state list',
           'echo terraform destroy', 'git commit -m "terraform destroy docs"', 'cd terraform && ls', 'ls terraform/', 'grep destroy main.tf'):
    assert bash(ok) == '', ok
# PowerShell: the matcher has to include it, and its syntax has to be understood
assert 'PowerShell' in json.loads((HERE / 'hooks.json').read_text())['hooks']['PreToolUse'][0]['matcher'].split('|')
def ps(cmd): return call('guard-bash', tool_name='PowerShell', tool_input={'command': cmd}, cwd='.')[0]
for bad in ('terraform destroy', '& "C:\\Program Files\\Terraform\\terraform.exe" destroy', 'Set-Location prd; terraform destroy',
            'if ($?) { terraform apply -auto-approve }', 'terraform `\n  destroy', 'pwsh -Command "terraform destroy"',
            'Invoke-Expression "terraform destroy"', 'terraform apply `\r\n -auto-approve'):
    assert ps(bad) == 'deny', bad
assert bash('terraform \\\n destroy') == 'deny'
assert ps('terraform apply tfplan') == 'ask'
for ok in ('Write-Host terraform destroy', 'terraform plan', 'Get-ChildItem terraform'):
    assert ps(ok) == '', ok
# git
assert bash('git add terraform.tfstate') == 'deny'
assert bash('git add .terraform/providers') == 'deny'
assert bash('git add prd/dev.tfvars') == 'ask'
assert bash('git add prd/dev.tfvars.example') == ''
assert bash('git add .terraform.lock.hcl main.tf') == ''
with tempfile.TemporaryDirectory() as t:
    run = lambda *a: subprocess.run(a, cwd=t, capture_output=True, check=True)
    run('git', 'init', '-q'); Path(t, 'terraform.tfstate').write_text('{}'); Path(t, 'main.tf').write_text('')
    assert bash('git add -A', t) == 'deny'
    run('git', 'add', 'main.tf')
    assert bash('git commit -m x', t) == ''
# files
assert files('Write', 'a/terraform.tfstate') == 'deny'
assert files('Edit', 'a/.terraform/modules/x.tf') == 'deny'
assert files('Edit', 'a/.terraform.lock.hcl') == 'deny'
assert files('Edit', 'a/main.tf') == ''
assert files('Read', 'a/prd.tfvars') == 'ask'
assert files('Read', 'a/main.tf') == ''
# secret after editing
with tempfile.TemporaryDirectory() as t:
    f = Path(t, 'main.tf')
    f.write_text('resource "x" "y" {\n  master_password = "S3nh4Forte!"\n}\n')
    d, r = call('after-edit', tool_name='Write', tool_input={'file_path': str(f)}, session_id='t1')
    assert d == 'exit2' and 'line 2' in r.stderr and 'S3nh4Forte' not in r.stderr, r.stderr
    f.write_text('resource "x" "y" {\n  master_password = var.db_password\n  secret = "${var.a}-b"\n}\n')
    assert call('after-edit', tool_name='Write', tool_input={'file_path': str(f)}, session_id='t1')[0] == ''
# stop: blocks on a failed validate, only once
Path(tempfile.gettempdir(), 'tf-hooks-t2.json').write_text(json.dumps({'/p/prd': {'ok': False}}))
assert call('stop', session_id='t2', cwd='.')[0] == 'block'
assert call('stop', session_id='t2', cwd='.', stop_hook_active=True)[0] == ''
Path(tempfile.gettempdir(), 'tf-hooks-t2.json').unlink()
# context only in a Terraform project
with tempfile.TemporaryDirectory() as t:
    assert call('context', cwd=t)[0] == ''
    Path(t, 'main.tf').write_text('')
    assert call('context', cwd=t)[0] == 'ctx'
# agent log: the name comes from the call's description; without it, the type stays
sys.path.insert(0, str(HERE)); import tf_hooks
with tempfile.TemporaryDirectory() as t:
    Path(t, 'agent-1.meta.json').write_text(json.dumps({'description': 'terraform-builder:security-reviewer'}))
    Path(t, 'agent-2.meta.json').write_text(json.dumps({'description': 'other work'}))
    name = lambda n: tf_hooks.agent_name({'agent_type': 'general-purpose', 'agent_transcript_path': str(Path(t, n))})
    assert name('agent-1.jsonl') == 'security-reviewer'
    assert name('agent-2.jsonl') == name('missing.jsonl') == 'general-purpose'
    assert tf_hooks.agent_name({}) is None
print('ok')
