"""Teste dos hooks: python hooks/test_tf_hooks.py (sem dependências, sem terraform)."""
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

# comandos perigosos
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
# o que deve passar
for ok in ('terraform plan', 'terraform plan -destroy', 'terraform validate', 'terraform fmt -check', 'terraform state list',
           'echo terraform destroy', 'git commit -m "terraform destroy docs"', 'cd terraform && ls', 'ls terraform/', 'grep destroy main.tf'):
    assert bash(ok) == '', ok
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
# arquivos
assert files('Write', 'a/terraform.tfstate') == 'deny'
assert files('Edit', 'a/.terraform/modules/x.tf') == 'deny'
assert files('Edit', 'a/.terraform.lock.hcl') == 'deny'
assert files('Edit', 'a/main.tf') == ''
assert files('Read', 'a/prd.tfvars') == 'ask'
assert files('Read', 'a/main.tf') == ''
# segredo depois de editar
with tempfile.TemporaryDirectory() as t:
    f = Path(t, 'main.tf')
    f.write_text('resource "x" "y" {\n  master_password = "S3nh4Forte!"\n}\n')
    d, r = call('after-edit', tool_name='Write', tool_input={'file_path': str(f)}, session_id='t1')
    assert d == 'exit2' and 'linha 2' in r.stderr and 'S3nh4Forte' not in r.stderr, r.stderr
    f.write_text('resource "x" "y" {\n  master_password = var.db_password\n  secret = "${var.a}-b"\n}\n')
    assert call('after-edit', tool_name='Write', tool_input={'file_path': str(f)}, session_id='t1')[0] == ''
# stop: bloqueia com validate falho, uma vez só
Path(tempfile.gettempdir(), 'tf-hooks-t2.json').write_text(json.dumps({'/p/prd': {'ok': False}}))
assert call('stop', session_id='t2', cwd='.')[0] == 'block'
assert call('stop', session_id='t2', cwd='.', stop_hook_active=True)[0] == ''
Path(tempfile.gettempdir(), 'tf-hooks-t2.json').unlink()
# contexto só em projeto Terraform
with tempfile.TemporaryDirectory() as t:
    assert call('context', cwd=t)[0] == ''
    Path(t, 'main.tf').write_text('')
    assert call('context', cwd=t)[0] == 'ctx'
print('ok')
