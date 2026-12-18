#!/usr/bin/env python3
"""Valida um projeto Terraform sem criar recursos e sem usar credenciais de nuvem.

Uso: python3 validate.py [PASTA] [--check] [--root PASTA]

Cada ferramenta roda pela versao instalada ou, se nao houver, pelo Docker.
Saida: 0 = tudo passou | 1 = algo falhou | 2 = nada falhou, mas algo nao rodou
"""
import argparse
import re
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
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
CACHE = Path.home() / ".cache" / "terraform-builder"
# No Windows e no macOS, pastas do computador montadas no Docker sao lentas, e descompactar
# um provider grande (como o azurerm) nelas pode levar muitos minutos. Um volume do Docker e rapido.
DOCKER_VOLUME = os.getenv("TF_BUILDER_VOLUME", "terraform-builder-cache")
USE_VOLUME = sys.platform != "linux"
STEPS = ("terraform", "tflint", "trivy")  # terraform = formatacao, init, validate e testes
TIMEOUTS = {"init": 1800}  # o init baixa providers; o resto deve ser rapido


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
        self.key = key
        self.cache = CACHE / key
        for name in ("tf", "tflint", "trivy"):
            (self.cache / name).mkdir(parents=True, exist_ok=True)
        # Providers baixados ficam num cache so, usado por todos os ambientes e projetos.
        (CACHE / "plugins").mkdir(parents=True, exist_ok=True)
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
        if local:
            base, plugins = str(self.cache), str(CACHE / "plugins")
        else:
            base = f"/cache/{self.key}" if USE_VOLUME else "/cache"
            plugins = "/cache/plugins" if USE_VOLUME else "/plugins"
        settings.update(TF_DATA_DIR=f"{base}/tf", TFLINT_PLUGIN_DIR=f"{base}/tflint",
                        TRIVY_CACHE_DIR=f"{base}/trivy", TF_PLUGIN_CACHE_DIR=plugins)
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
                cmd = ["docker", "run", "--rm", "-v", mount, "-w", workdir, "-e", "HOME=/tmp"]
                if USE_VOLUME:
                    prepare_volume()
                    cmd += ["-v", f"{DOCKER_VOLUME}:/cache"]
                else:  # Linux: pasta local e mesmo usuario, para os arquivos nao virarem do root
                    cmd += ["-v", f"{self.cache}:/cache", "-v", f"{CACHE / 'plugins'}:/plugins",
                            "--user", f"{os.getuid()}:{os.getgid()}"]
                for key, value in settings.items():
                    cmd += ["-e", f"{key}={value}"]
                if registry_tokens:
                    for key in os.environ:
                        if key.startswith("TF_TOKEN_"):
                            cmd += ["-e", key]
                cmd += [IMAGES[tool], *args]
            try:
                done = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, timeout=TIMEOUTS.get(args[0], 900),
                                      encoding="utf-8", errors="replace")
                return done.returncode, done.stdout.strip()
            except subprocess.TimeoutExpired:
                minutes = TIMEOUTS.get(args[0], 900) // 60
                return 124, f"Tempo esgotado ({minutes} minutos). Confira a internet e o Docker."


@lru_cache(maxsize=None)
def prepare_volume():
    """Cria no volume do Docker a pasta do cache de providers, que o Terraform exige existir."""
    try:
        subprocess.run(["docker", "run", "--rm", "-v", f"{DOCKER_VOLUME}:/cache", "--entrypoint", "/bin/sh",
                        IMAGES["terraform"], "-c", "mkdir -p /cache/plugins"],
                       capture_output=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        pass  # sem a pasta o Terraform so nao reaproveita downloads


def provider_sources(folder):
    """Enderecos dos providers exigidos numa pasta, ex.: {'hashicorp/azurerm'}."""
    found = set()
    for path in folder.glob("*.tf"):
        text = path.read_text(encoding="utf-8", errors="replace")
        found.update(s.lower() for s in re.findall(r'source\s*=\s*"([\w.-]+/[\w.-]+(?:/[\w.-]+)?)"', text))
    return {s.split("/", 1)[1] if s.count("/") == 2 else s for s in found}


def locked_sources(lock):
    return {s.split("/", 1)[1] for s in re.findall(r'provider\s+"([^"]+)"', lock.read_text(encoding="utf-8"))}


def borrow_lock(folder, donors):
    """Copia o lock file de outra pasta com os mesmos providers, para o init usar o cache.

    Sem lock file, o Terraform baixa o provider de novo mesmo que ele esteja no cache.
    O lock copiado veio do Registry, com as assinaturas de todos os sistemas operacionais.
    """
    lock = folder / ".terraform.lock.hcl"
    if lock.exists():
        return False
    needed = provider_sources(folder)
    for donor in donors:
        donor_lock = donor / ".terraform.lock.hcl"
        if needed and donor_lock.exists() and needed <= locked_sources(donor_lock):
            shutil.copyfile(donor_lock, lock)
            return True
    return False


def silenced_alerts(project):
    """Linhas com trivy:ignore ou tflint-ignore: alertas que alguem decidiu calar."""
    found = []
    for path in sorted(project.rglob("*.tf")):
        if ".terraform" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "trivy:ignore" in line or "tflint-ignore" in line:
                found.append(f"{path.relative_to(project).as_posix()}:{number}: {line.strip()}")
    return found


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
        self.results, self.elapsed = [], 0

    def record(self, name, status, detail="", show=False):
        self.results.append((name, status))
        took, self.elapsed = (f"  [{self.elapsed:.0f}s]" if self.elapsed >= 5 else ""), 0
        print(f"{status:<10} {name}{took}" + (f"  ({detail.splitlines()[0]})" if detail and not show else ""))
        if show and detail:
            print("\n".join("    " + line for line in detail[-MAX_OUTPUT:].splitlines()))

    def step(self, runner, name, tool, args, **kwargs):
        if not runner.source(tool):
            self.record(name, "NAO RODOU", f"instale {tool} ou abra o Docker")
            return False
        start = time.monotonic()
        print(f"...        {name}" + ("  (pode levar alguns minutos na primeira vez)" if args[0] == "init" else ""))
        code, output = runner.run(tool, args, **kwargs)
        self.elapsed = time.monotonic() - start
        if code == 125 and runner.source(tool) == "docker":  # o container nem chegou a abrir
            self.record(name, "NAO RODOU", f"o Docker nao conseguiu usar {IMAGES[tool]}")
            print("\n".join("    " + line for line in output[-MAX_OUTPUT:].splitlines()))
            return False
        self.record(name, "PASSOU" if code == 0 else "FALHOU", "" if code == 0 else output, show=True)
        return code == 0

    def finish(self, partial=False):
        failed = [n for n, s in self.results if s == "FALHOU"]
        skipped = [n for n, s in self.results if s == "NAO RODOU"]
        print()
        if failed:
            print("RESULTADO: FALHOU em " + ", ".join(failed))
        elif skipped:
            print("RESULTADO: INCOMPLETO, sem falhas, mas nao rodou: " + ", ".join(skipped))
        elif partial:
            print("RESULTADO: PARCIAL, passou no que rodou")
        else:
            print("RESULTADO: PASSOU em todas as etapas")
        return 1 if failed else 2 if skipped else 0


def validate_folder(report, runner, prefix, keep_lock, donors=(), restore=None, only=STEPS):
    """init, validate, testes e tflint de uma pasta."""
    folder = runner.project
    tests = [path for pattern in ("*.tftest.hcl", "*.tftest.json") for place in ("", "tests/")
             for path in folder.glob(place + pattern)]
    is_module = folder.parent.name == "modules"
    # Modulo sem teste ja e validado por meio do ambiente que o chama.
    if "terraform" in only and (not is_module or tests):
        lock = folder / ".terraform.lock.hcl"
        before = lock.read_bytes() if lock.exists() else None
        init = ["init", "-backend=false", "-input=false", "-no-color"]
        if borrow_lock(folder, donors):
            code, _ = runner.run("terraform", init, registry_tokens=True)
            if code != 0:  # versoes diferentes: volta ao init normal
                lock.unlink(missing_ok=True)
                ready = report.step(runner, prefix + "init", "terraform", init, registry_tokens=True)
            else:
                ready = True
                report.record(prefix + "init", "PASSOU", "providers reaproveitados do cache")
        else:
            ready = report.step(runner, prefix + "init", "terraform", init, registry_tokens=True)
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
        if not keep_lock or is_module:  # desfaz depois, ao final: outras pastas ainda usam este lock
            restore.append((lock, before))

    if "tflint" not in only:
        return
    config = folder / ".tflint.hcl"
    if config.exists() and 'plugin "' in config.read_text(encoding="utf-8") and runner.source("tflint"):
        report.step(runner, prefix + "tflint (plugins)", "tflint", ["--init"])
    report.step(runner, prefix + "tflint", "tflint", ["--no-color", "--minimum-failure-severity=warning"])


def main():
    sys.stdout.reconfigure(line_buffering=True)  # mostra o progresso mesmo com a saida num arquivo
    parser = argparse.ArgumentParser(description="Valida um projeto Terraform sem criar recursos.")
    parser.add_argument("project", nargs="?", default=".",
                        help="pasta com .tf, ou a pasta que contem environments/ e modules/")
    parser.add_argument("--check", action="store_true",
                        help="nao altera arquivos: so confere a formatacao e nao toca no lock file")
    parser.add_argument("--root", help="pasta que contem os modulos locais (padrao: raiz do Git)")
    parser.add_argument("--only", type=lambda v: set(v.split(",")), default=set(STEPS),
                        help="roda so estas etapas, para conferir uma correcao: " + ",".join(STEPS)
                        + ". Antes de entregar, rode sem --only.")
    opts = parser.parse_args()
    if opts.only - set(STEPS):
        parser.error("--only aceita: " + ",".join(STEPS))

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
    silenced = silenced_alerts(project)
    if silenced:
        print("ALERTAS SILENCIADOS (informe na entrega e confirme com a pessoa):")
        print("\n".join("    " + line for line in silenced))
    if "terraform" in opts.only:
        report.step(whole, "formatacao", "terraform",
                    ["fmt", "-recursive"] + (["-check", "-diff"] if opts.check else []))
    done, restore = [], []
    try:
        for folder in folders:
            prefix = "" if folder == project else folder.relative_to(project).as_posix() + ": "
            validate_folder(report, Runner(folder, root), prefix, keep_lock=not opts.check,
                            donors=done, restore=restore, only=opts.only)
            done.append(folder)
    finally:
        for lock, before in restore:  # o lock file volta a ser o que era
            if before is None:
                lock.unlink(missing_ok=True)
            elif not lock.exists() or lock.read_bytes() != before:
                lock.write_bytes(before)
    if "trivy" in opts.only:
        report.step(whole, "trivy (seguranca)", "trivy",
                    ["fs", "--quiet", "--scanners", "misconfig,secret", "--severity", "HIGH,CRITICAL",
                     "--exit-code", "1", "--skip-dirs", "**/.terraform", "."])
    partial = opts.only != set(STEPS)
    code = report.finish(partial)
    if partial:
        print("So rodou: " + ",".join(sorted(opts.only)) + ". Rode sem --only antes de entregar.")
        return code or 2
    return code


if __name__ == "__main__":
    sys.exit(main())
