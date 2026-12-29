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
for p in ('a/prd.tfvars', 'a/.env', 'a\\terraform.tfstate', 'a/.terraform/terraform.tfstate'):
    assert files('Read', p) == 'deny', p
assert files('Read', 'a/prd.tfvars.example') == files('Read', 'a/.terraform/modules/x/main.tf') == ''
for bad in ('cat prd.tfvars', 'grep pass .env', 'git diff prd.tfvars', 'ls && head -5 a/terraform.tfstate', 'terraform output db_password',
            'terraform output -json', 'terraform show -json', 'terraform state pull'):
    assert bash(bad) == 'deny', bad
assert ps('Get-Content -Path .\\prd.tfvars') == 'deny'
for ok in ('terraform output 2>&1', 'terraform output 2>/dev/null', 'cat prd.tfvars.example', 'echo prd.tfvars', 'ls .env', 'terraform output', 'terraform show', 'terraform state list'):
    assert bash(ok) == '', ok
with tempfile.TemporaryDirectory() as t:
    Path(t, 'main.tf').write_text('# a\n\n\npassword = "S3nh4Forte!"\n')
    Path(t, 'p.tfvars').write_text('db_password = "S3nh4Forte!"\nkey = <<EOT\nQUJDRA=\nEOT\n')
    def look(tool, **i): return call('guard-files', tool_name=tool, tool_input=i, cwd=t)
    d, r = look('Read', file_path=str(Path(t, 'main.tf')))
    assert d == 'deny' and 'line 4' in r.stdout and 'S3nh4Forte' not in r.stdout and 'rotated' in r.stdout
    assert look('Read', file_path=str(Path(t, 'main.tf')), offset=1, limit=3)[0] == ''
    assert bash('cat main.tf', t) == 'deny'
    assert look('Grep', pattern='password', output_mode='content')[0] == 'deny'
    for g in ('*.tf', '!*.md', '*.tf,*.tfvars'):
        assert look('Grep', pattern='password', output_mode='content', glob=g)[0] == 'deny', g
    assert look('Grep', pattern=r'\p{L}+', output_mode='content')[0] == 'deny'
    assert look('Grep', pattern='# a', output_mode='content', glob='*.tf')[0] == ''
    assert look('Grep', pattern='# a', output_mode='content', glob='*.tf', **{'-A': 5})[0] == 'deny'
    for bad in ('grep -rn password .', 'rg password', 'git grep password', 'cat *.tf', 'cat < p.tfvars'):
        assert bash(bad, t) == 'deny', bad
    Path(t, 'sub').mkdir(); Path(t, 'sub', 'x.tf').write_text('token = "abcdefgh123"\n')
    assert bash('cd sub && cat x.tf', t) == 'deny'
    assert look('Grep', pattern='password')[0] == look('Grep', pattern='nothing', output_mode='content')[0] == ''
    out = subprocess.run([sys.executable, str(HERE / 'tf_hooks.py'), 'names', str(Path(t, 'p.tfvars'))], capture_output=True, text=True).stdout
    assert 'db_password' in out and 'key' in out and 'S3nh4' not in out and 'QUJD' not in out, out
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
# mandatory agent: blocked until the provider's agent answers, once per request
assert tf_hooks.agents_for('resource "azurerm_subnet" "a" {}\nresource "random_id" "b" {}') == {'azure'}
assert tf_hooks.agents_for('provider "google-beta" {}\nmodule "v" {\n  source = "terraform-aws-modules/vpc/aws"\n}\nmodule "x" {\n  source = "../modules/app"\n}') == {'gcp', 'aws'}
assert tf_hooks.agents_for('resource "cloudflare_record" "a" {}') == {'researcher'}
import shutil, uuid
with tempfile.TemporaryDirectory() as t:
    sid = 'test-' + uuid.uuid4().hex
    def ev(name, **k): return call(name, session_id=sid, cwd=t, **k)
    def write(text, name='main.tf', **k): return ev('guard-files', tool_name='Write', tool_input={'file_path': str(Path(t, name)), 'content': text}, **k)[0]
    def cmd(c): return ev('guard-bash', tool_name='Bash', tool_input={'command': c})
    def finish(agent):
        Path(t, 'agent-9.meta.json').write_text(json.dumps({'description': 'terraform-builder:' + agent})); ev('log-agent', agent_transcript_path=str(Path(t, 'agent-9.jsonl')))
    AZ = 'resource "azurerm_resource_group" "a" {}'
    try:
        env = dict(os.environ); os.environ['HOME'] = os.environ['USERPROFILE'] = t  # the agent log goes to the temporary folder
        assert '"additionalContext"' in ev('new-request', prompt='create a terraform bucket on Azure')[1].stdout
        assert write(AZ) == 'deny'
        assert write(AZ, agent_id='sub1') == '' and write('variable "x" {}', 'variables.tf') == ''
        finish('aws'); assert write(AZ) == 'deny'
        finish('azure'); assert write(AZ) == ''
        assert write('resource "azurerm_postgresql_flexible_server" "a" {}') == 'deny'
        Path(t, 'main.tf').write_text(AZ)
        assert cmd('terraform validate')[0] == ''
        ev('new-request', prompt='yes'); ev('new-request', prompt='<task-notification> agent finished its work now'); assert cmd('terraform validate')[0] == ''
        ev('new-request', prompt='now run the plan again please')
        r = cmd('terraform plan')[1].stdout; assert 'azure' in r and '"deny"' in r
        assert cmd('terraform version')[0] == '' and cmd('ls')[0] == ''
        assert cmd(f'cd / && terraform -chdir="{Path(t).as_posix()}" validate')[0] == 'deny'
        assert write('variable "x" {}', 'variables.tf') == 'deny'
        assert cmd('terraform plan')[0] == ''  # after 3 blocks it lets go
        assert cmd('terraform destroy')[0] == 'deny'
    finally:
        os.environ.clear(); os.environ.update(env); shutil.rmtree(tf_hooks.mark({'session_id': sid}, 'x').parent, ignore_errors=True)
print('ok')
