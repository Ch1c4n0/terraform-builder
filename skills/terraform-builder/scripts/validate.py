#!/usr/bin/env python3
"""Validates a Terraform project without creating resources and without using cloud credentials.

Usage: python3 validate.py [FOLDER] [--check] [--root FOLDER]

Each tool runs with the installed version or, if missing, with Docker.
Exit: 0 = all passed | 1 = something failed | 2 = nothing failed, but something did not run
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

# Fixed versions: repeatable result and protection against a tampered image. Do not use `latest`
# (in March 2026 the Trivy `latest` tag was replaced with a malicious image).
# To change them, use the environment variable.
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
# On Windows and macOS, computer folders mounted in Docker are slow, and unpacking
# a large provider (such as azurerm) there can take many minutes. A Docker volume is fast.
DOCKER_VOLUME = os.getenv("TF_BUILDER_VOLUME", "terraform-builder-cache")
USE_VOLUME = sys.platform != "linux"
STEPS = ("terraform", "tflint", "trivy")  # terraform = formatting, init, validate and tests
TIMEOUTS = {"init": 1800}  # init downloads providers; the rest should be fast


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
        # Outside the project, so it does not touch the .terraform the person already uses.
        self.key = key
        self.cache = CACHE / key
        for name in ("tf", "tflint", "trivy"):
            (self.cache / name).mkdir(parents=True, exist_ok=True)
        # Downloaded providers live in a single cache, shared by all environments and projects.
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
                if isolated:  # hides ~/.aws, ~/.azure, ~/.config/gcloud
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
                else:  # Linux: local folder and same user, so the files do not become owned by root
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
                return 124, f"Timed out ({minutes} minutes). Check the internet connection and Docker."


@lru_cache(maxsize=None)
def prepare_volume():
    """Creates, in the Docker volume, the providers cache folder, which Terraform requires to exist."""
    try:
        subprocess.run(["docker", "run", "--rm", "-v", f"{DOCKER_VOLUME}:/cache", "--entrypoint", "/bin/sh",
                        IMAGES["terraform"], "-c", "mkdir -p /cache/plugins"],
                       capture_output=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        pass  # without the folder Terraform just does not reuse downloads


def provider_sources(folder):
    """Sources of the providers required in a folder, e.g.: {'hashicorp/azurerm'}."""
    found = set()
    for path in folder.glob("*.tf"):
        text = path.read_text(encoding="utf-8", errors="replace")
        found.update(s.lower() for s in re.findall(r'source\s*=\s*"([\w.-]+/[\w.-]+(?:/[\w.-]+)?)"', text))
    return {s.split("/", 1)[1] if s.count("/") == 2 else s for s in found}


def locked_sources(lock):
    return {s.split("/", 1)[1] for s in re.findall(r'provider\s+"([^"]+)"', lock.read_text(encoding="utf-8"))}


def borrow_lock(folder, donors):
    """Copies the lock file from another folder with the same providers, so init uses the cache.

    Without a lock file, Terraform downloads the provider again even if it is in the cache.
    The copied lock came from the Registry, with the signatures for all operating systems.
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
    """Lines with trivy:ignore or tflint-ignore: alerts that someone decided to silence."""
    found = []
    for path in sorted(project.rglob("*.tf")):
        if ".terraform" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "trivy:ignore" in line or "tflint-ignore" in line:
                found.append(f"{path.relative_to(project).as_posix()}:{number}: {line.strip()}")
    return found


def find_root(project):
    """Folder that also contains the local modules (../../modules)."""
    for folder in (project, *project.parents):
        if (folder / ".git").exists():
            return folder
    return project.parents[1] if project.parent.name in ("environments", "modules") else project


def targets(project):
    """Folders with .tf to validate: the folder itself, or each environment and module of the project."""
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
            self.record(name, "DID NOT RUN", f"install {tool} or open Docker")
            return False
        start = time.monotonic()
        print(f"...        {name}" + ("  (may take a few minutes the first time)" if args[0] == "init" else ""))
        code, output = runner.run(tool, args, **kwargs)
        self.elapsed = time.monotonic() - start
        if code == 125 and runner.source(tool) == "docker":  # the container never even started
            self.record(name, "DID NOT RUN", f"Docker could not use {IMAGES[tool]}")
            print("\n".join("    " + line for line in output[-MAX_OUTPUT:].splitlines()))
            return False
        self.record(name, "PASSED" if code == 0 else "FAILED", "" if code == 0 else output, show=True)
        return code == 0

    def finish(self, partial=False):
        failed = [n for n, s in self.results if s == "FAILED"]
        skipped = [n for n, s in self.results if s == "DID NOT RUN"]
        print()
        if failed:
            print("RESULT: FAILED in " + ", ".join(failed))
        elif skipped:
            print("RESULT: INCOMPLETE, no failures, but did not run: " + ", ".join(skipped))
        elif partial:
            print("RESULT: PARTIAL, passed in what was run")
        else:
            print("RESULT: PASSED in all steps")
        return 1 if failed else 2 if skipped else 0


def validate_folder(report, runner, prefix, keep_lock, donors=(), restore=None, only=STEPS):
    """init, validate, tests and tflint of a folder."""
    folder = runner.project
    tests = [path for pattern in ("*.tftest.hcl", "*.tftest.json") for place in ("", "tests/")
             for path in folder.glob(place + pattern)]
    is_module = folder.parent.name == "modules"
    # A module without tests is already validated through the environment that calls it.
    if "terraform" in only and (not is_module or tests):
        lock = folder / ".terraform.lock.hcl"
        before = lock.read_bytes() if lock.exists() else None
        init = ["init", "-backend=false", "-input=false", "-no-color"]
        if borrow_lock(folder, donors):
            code, _ = runner.run("terraform", init, registry_tokens=True)
            if code != 0:  # different versions: back to the normal init
                lock.unlink(missing_ok=True)
                ready = report.step(runner, prefix + "init", "terraform", init, registry_tokens=True)
            else:
                ready = True
                report.record(prefix + "init", "PASSED", "providers reused from the cache")
        else:
            ready = report.step(runner, prefix + "init", "terraform", init, registry_tokens=True)
        if ready:
            report.step(runner, prefix + "validate", "terraform", ["validate", "-no-color"])
        else:
            report.record(prefix + "validate", "DID NOT RUN", "depends on init")
        if tests:
            real = [t.name for t in tests if "mock_provider" not in t.read_text(encoding="utf-8")]
            if real:
                report.record(prefix + "tests", "DID NOT RUN",
                              "would create real resources, missing mock_provider in: " + ", ".join(real))
            elif ready:
                report.step(runner, prefix + "tests", "terraform", ["test", "-no-color"], isolated=True)
            else:
                report.record(prefix + "tests", "DID NOT RUN", "depends on init")
        if not keep_lock or is_module:  # undone at the end: other folders still use this lock
            restore.append((lock, before))

    if "tflint" not in only:
        return
    config = folder / ".tflint.hcl"
    if config.exists() and 'plugin "' in config.read_text(encoding="utf-8") and runner.source("tflint"):
        report.step(runner, prefix + "tflint (plugins)", "tflint", ["--init"])
    report.step(runner, prefix + "tflint", "tflint", ["--no-color", "--minimum-failure-severity=warning"])


def main():
    sys.stdout.reconfigure(line_buffering=True)  # shows progress even when the output goes to a file
    parser = argparse.ArgumentParser(description="Validates a Terraform project without creating resources.")
    parser.add_argument("project", nargs="?", default=".",
                        help="folder with .tf files, or the folder that contains environments/ and modules/")
    parser.add_argument("--check", action="store_true",
                        help="does not change files: only checks formatting and does not touch the lock file")
    parser.add_argument("--root", help="folder that contains the local modules (default: Git root)")
    parser.add_argument("--only", type=lambda v: set(v.split(",")), default=set(STEPS),
                        help="runs only these steps, to check one fix: " + ",".join(STEPS)
                        + ". Before delivering, run without --only.")
    opts = parser.parse_args()
    if opts.only - set(STEPS):
        parser.error("--only accepts: " + ",".join(STEPS))

    project = Path(opts.project).resolve()
    root = Path(opts.root).resolve() if opts.root else find_root(project)
    folders = targets(project) if project.is_dir() else []
    if not folders:
        print(f"ERROR: no .tf file in {project}")
        return 1
    if root != project and root not in project.parents:
        print("ERROR: --root must contain the project folder")
        return 1

    report, whole = Report(), Runner(project, root)
    print(f"Project: {project}")
    print("Tools: " + ", ".join(f"{t}={whole.source(t) or 'missing'}" for t in IMAGES) + "\n")

    structure = check(project)
    report.record("structure", "FAILED" if any(level == "ERROR" for level, _ in structure) else "PASSED",
                  "\n".join(f"{level}: {message}" for level, message in structure), show=True)
    silenced = silenced_alerts(project)
    if silenced:
        print("SILENCED ALERTS (report them in the delivery and confirm with the person):")
        print("\n".join("    " + line for line in silenced))
    if "terraform" in opts.only:
        report.step(whole, "format", "terraform",
                    ["fmt", "-recursive"] + (["-check", "-diff"] if opts.check else []))
    done, restore = [], []
    try:
        for folder in folders:
            prefix = "" if folder == project else folder.relative_to(project).as_posix() + ": "
            validate_folder(report, Runner(folder, root), prefix, keep_lock=not opts.check,
                            donors=done, restore=restore, only=opts.only)
            done.append(folder)
    finally:
        for lock, before in restore:  # the lock file goes back to what it was
            if before is None:
                lock.unlink(missing_ok=True)
            elif not lock.exists() or lock.read_bytes() != before:
                lock.write_bytes(before)
    if "trivy" in opts.only:
        report.step(whole, "trivy (security)", "trivy",
                    ["fs", "--quiet", "--scanners", "misconfig,secret", "--severity", "HIGH,CRITICAL",
                     "--exit-code", "1", "--skip-dirs", "**/.terraform", "."])
    partial = opts.only != set(STEPS)
    code = report.finish(partial)
    if partial:
        print("Only ran: " + ",".join(sorted(opts.only)) + ". Run without --only before delivering.")
        return code or 2
    return code


if __name__ == "__main__":
    sys.exit(main())
