#!/usr/bin/env python3
"""Valida um projeto Terraform sem criar recursos e sem usar credenciais de nuvem.

Uso: python3 validate.py [PASTA] [--check] [--root PASTA]

Cada ferramenta roda pela versao instalada ou, se nao houver, pelo Docker.
Saida: 0 = tudo passou | 1 = algo falhou | 2 = nada falhou, mas algo nao rodou
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from check_structure import check

# Versoes fixas: resultado repetivel e protecao contra imagem adulterada. Nao use `latest`
# (em marco de 2026 a `latest` do Trivy foi trocada por uma com malware).
# Para mudar, use a variavel de ambiente.
IMAGES = {
    "terraform": os.getenv("TF_IMAGE", "hashicorp/terraform:1.17.3"),
    "tflint": os.getenv("TFLINT_IMAGE", "ghcr.io/terraform-linters/tflint:v0.66.0"),
    "trivy": os.getenv("TRIVY_IMAGE", "aquasec/trivy:0.77.0"),
}
CLOUD_PREFIXES = ("AWS_", "ARM_", "AZURE_", "GOOGLE_", "GCLOUD_", "CLOUDSDK_",
                  "TFE_", "TF_TOKEN_", "TF_VAR_", "TF_CLI_ARGS", "DIGITALOCEAN_",
                  "CLOUDFLARE_", "KUBE", "VAULT_", "GITHUB_", "GH_", "DOCKER_")
MAX_OUTPUT = 6000


@lru_cache(maxsize=None)
def docker_available():
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class Runner:
    def __init__(self, project, root):
        self.project, self.root = project, root
        key = hashlib.sha256(str(project).encode()).hexdigest()[:12]
        # Fora do projeto, para nao mexer no .terraform que a pessoa ja usa.
        self.cache = Path.home() / ".cache" / "terraform-builder" / key
        for name in ("tf", "tflint", "trivy"):
            (self.cache / name).mkdir(parents=True, exist_ok=True)
        self.docker = docker_available()

    def binary(self, tool):
        if tool == "terraform":
            return shutil.which("terraform") or shutil.which("tofu")
        return shutil.which(tool)

    def source(self, tool):
        local = self.binary(tool)
        return Path(local).stem if local else "docker" if self.docker else None

    def run(self, tool, args, registry_tokens=False, isolated=False):
        local = self.binary(tool)
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(CLOUD_PREFIXES)
               or (registry_tokens and k.startswith("TF_TOKEN_"))}
        settings = {"TF_IN_AUTOMATION": "1", "TF_INPUT": "0", "CHECKPOINT_DISABLE": "1",
                    "AWS_EC2_METADATA_DISABLED": "true"}
        base = str(self.cache) if local else "/cache"
        settings.update(TF_DATA_DIR=f"{base}/tf", TFLINT_PLUGIN_DIR=f"{base}/tflint",
                        TRIVY_CACHE_DIR=f"{base}/trivy")
        with tempfile.TemporaryDirectory() as empty_home:
            if local:
                env.update(settings)
                if isolated:  # esconde ~/.aws, ~/.azure, ~/.config/gcloud
                    env.update(HOME=empty_home, USERPROFILE=empty_home, APPDATA=empty_home)
                cmd, cwd = [local, *args], self.project
            else:
                env, cwd = dict(os.environ), None
                workdir = "/work/" + self.project.relative_to(self.root).as_posix()
                mount = f"{self.root}:/work" + ("" if tool == "terraform" else ":ro")
                cmd = ["docker", "run", "--rm", "-v", mount,
                       "-v", f"{self.cache}:/cache", "-w", workdir, "-e", "HOME=/tmp"]
                if hasattr(os, "getuid"):
                    cmd += ["--user", f"{os.getuid()}:{os.getgid()}"]
                for key, value in settings.items():
                    cmd += ["-e", f"{key}={value}"]
                if registry_tokens:
                    for key in os.environ:
                        if key.startswith("TF_TOKEN_"):
                            cmd += ["-e", key]
                cmd += [IMAGES[tool], *args]
            try:
                done = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, timeout=900,
                                      encoding="utf-8", errors="replace")
                return done.returncode, done.stdout.strip()
            except subprocess.TimeoutExpired:
                return 124, "Tempo esgotado (15 minutos)."


def find_root(project):
    """Pasta que contem tambem os modulos locais (../../modules)."""
    for folder in (project, *project.parents):
        if (folder / ".git").exists():
            return folder
    return project.parents[1] if project.parent.name in ("environments", "modules") else project


def targets(project):
    """Pastas com .tf a validar: a propria pasta, ou cada ambiente e modulo do projeto."""
    if any(project.glob("*.tf")):
        return [project]
    return sorted({path.parent for kind in ("environments", "modules") for path in project.glob(f"{kind}/*/*.tf")})


class Report:
    def __init__(self):
        self.results = []

    def record(self, name, status, detail="", show=False):
        self.results.append((name, status))
        print(f"{status:<10} {name}" + (f"  ({detail.splitlines()[0]})" if detail and not show else ""))
        if show and detail:
            print("\n".join("    " + line for line in detail[-MAX_OUTPUT:].splitlines()))

    def step(self, runner, name, tool, args, **kwargs):
        if not runner.source(tool):
            self.record(name, "NAO RODOU", f"instale {tool} ou abra o Docker")
            return False
        code, output = runner.run(tool, args, **kwargs)
        if code == 125 and runner.source(tool) == "docker":  # o container nem chegou a abrir
            self.record(name, "NAO RODOU", f"o Docker nao conseguiu usar {IMAGES[tool]}")
            print("\n".join("    " + line for line in output[-MAX_OUTPUT:].splitlines()))
            return False
        self.record(name, "PASSOU" if code == 0 else "FALHOU", "" if code == 0 else output, show=True)
        return code == 0

    def finish(self):
        failed = [n for n, s in self.results if s == "FALHOU"]
        skipped = [n for n, s in self.results if s == "NAO RODOU"]
        print()
        if failed:
            print("RESULTADO: FALHOU em " + ", ".join(failed))
        elif skipped:
            print("RESULTADO: INCOMPLETO, sem falhas, mas nao rodou: " + ", ".join(skipped))
        else:
            print("RESULTADO: PASSOU em todas as etapas")
        return 1 if failed else 2 if skipped else 0


def validate_folder(report, runner, prefix, keep_lock):
    """init, validate, testes e tflint de uma pasta."""
    folder = runner.project
    tests = [path for pattern in ("*.tftest.hcl", "*.tftest.json") for place in ("", "tests/")
             for path in folder.glob(place + pattern)]
    is_module = folder.parent.name == "modules"
    # Modulo sem teste ja e validado por meio do ambiente que o chama.
    if not is_module or tests:
        lock = folder / ".terraform.lock.hcl"
        before = lock.read_bytes() if lock.exists() else None
        ready = report.step(runner, prefix + "init", "terraform",
                            ["init", "-backend=false", "-input=false", "-no-color"], registry_tokens=True)
        if ready:
            report.step(runner, prefix + "validate", "terraform", ["validate", "-no-color"])
        else:
            report.record(prefix + "validate", "NAO RODOU", "depende do init")
        if tests:
            real = [t.name for t in tests if "mock_provider" not in t.read_text(encoding="utf-8")]
            if real:
                report.record(prefix + "testes", "NAO RODOU",
                              "criaria recursos reais, falta mock_provider em: " + ", ".join(real))
            elif ready:
                report.step(runner, prefix + "testes", "terraform", ["test", "-no-color"], isolated=True)
            else:
                report.record(prefix + "testes", "NAO RODOU", "depende do init")
        if not keep_lock or is_module:  # desfaz o que o init escreveu no lock file
            if before is None:
                lock.unlink(missing_ok=True)
            elif not lock.exists() or lock.read_bytes() != before:
                lock.write_bytes(before)

    config = folder / ".tflint.hcl"
    if config.exists() and 'plugin "' in config.read_text(encoding="utf-8") and runner.source("tflint"):
        report.step(runner, prefix + "tflint (plugins)", "tflint", ["--init"])
    report.step(runner, prefix + "tflint", "tflint", ["--no-color", "--minimum-failure-severity=warning"])


def main():
    parser = argparse.ArgumentParser(description="Valida um projeto Terraform sem criar recursos.")
    parser.add_argument("project", nargs="?", default=".",
                        help="pasta com .tf, ou a pasta que contem environments/ e modules/")
    parser.add_argument("--check", action="store_true",
                        help="nao altera arquivos: so confere a formatacao e nao toca no lock file")
    parser.add_argument("--root", help="pasta que contem os modulos locais (padrao: raiz do Git)")
    opts = parser.parse_args()

    project = Path(opts.project).resolve()
    root = Path(opts.root).resolve() if opts.root else find_root(project)
    folders = targets(project) if project.is_dir() else []
    if not folders:
        print(f"ERRO: nenhum arquivo .tf em {project}")
        return 1
    if root != project and root not in project.parents:
        print("ERRO: --root precisa conter a pasta do projeto")
        return 1

    report, whole = Report(), Runner(project, root)
    print(f"Projeto: {project}")
    print("Ferramentas: " + ", ".join(f"{t}={whole.source(t) or 'ausente'}" for t in IMAGES) + "\n")

    structure = check(project)
    report.record("estrutura", "FALHOU" if any(level == "ERRO" for level, _ in structure) else "PASSOU",
                  "\n".join(f"{level}: {message}" for level, message in structure), show=True)
    report.step(whole, "formatacao", "terraform",
                ["fmt", "-recursive"] + (["-check", "-diff"] if opts.check else []))
    for folder in folders:
        prefix = "" if folder == project else folder.relative_to(project).as_posix() + ": "
        validate_folder(report, Runner(folder, root), prefix, keep_lock=not opts.check)
    report.step(whole, "trivy (seguranca)", "trivy",
                ["fs", "--quiet", "--scanners", "misconfig,secret", "--severity", "HIGH,CRITICAL",
                 "--exit-code", "1", "--skip-dirs", "**/.terraform", "."])
    return report.finish()


if __name__ == "__main__":
    sys.exit(main())
