#!/usr/bin/env python3
"""Checks the organization of a Terraform project and the differences between environments.

Usage: python3 check_structure.py [FOLDER]

ERROR: a real problem (environments with the same state, provider inside a module).
WARNING: may be intentional; check it. Exit: 1 if there is an ERROR, 0 otherwise.
"""
import sys
from pathlib import Path

from hcl_blocks import HclError, parse, read, tf_files
from organize import target

LONG_FILE = 150
# The arguments that say where the state lives, per backend type.
STATE_PLACE = {"s3": ("bucket", "key", "workspace_key_prefix"), "gcs": ("bucket", "prefix"),
               "azurerm": ("storage_account_name", "container_name", "key"),
               "oci": ("namespace", "bucket", "key")}


def load(folder):
    """Returns [(file, block)] of a folder."""
    return [(path, item) for path in tf_files(folder) for item in parse(read(path)[0])]


def attributes(text):
    return {item.name: " ".join(item.body.split()) for item in parse(text) if item.kind == "attr"}


def terraform_settings(blocks):
    """Required versions and backend of a root folder."""
    versions, backend = {}, None
    for _, block in blocks:
        if block.name != "terraform":
            continue
        versions.update({k: v for k, v in attributes(block.body).items() if k == "required_version"})
        for item in parse(block.body):
            if item.name == "required_providers":
                versions.update(attributes(item.body))
            elif item.name == "backend":
                values = attributes(item.body)
                keep = STATE_PLACE.get(item.labels[0], values)
                backend = (item.labels[0], tuple(sorted((k, v) for k, v in values.items() if k in keep)))
            elif item.name == "cloud":
                backend = ("cloud", item.core)
    return versions, backend


def check_folder(root, folder, report):
    blocks = load(folder)
    for path in tf_files(folder):
        text, _ = read(path)
        own = [item for found, item in blocks if found == path]
        name = path.relative_to(root)
        if not own:
            report("WARNING", f"{name}: no block; fill it in or delete it")
        if path.name == "main.tf" and any(item.name in ("resource", "data", "module") for item in own):
            report("WARNING", f"{name}: main.tf only holds the provider configuration; split it with organize.py")
        if path.name in ("terraform.tf", "providers.tf") and any(item.name == "provider" for _, item in blocks):
            report("WARNING", f"{name}: in a root folder, versions and provider stay together in main.tf; split it with organize.py")
        kinds = {target(item, "service") for item in own if item.name in ("resource", "data")}
        if text.count("\n") > LONG_FILE and len(kinds) > 1:
            report("WARNING", f"{name}: more than {LONG_FILE} lines and several services; split it with organize.py")
    for path, item in blocks:
        if item.name == "variable":
            missing = {"type", "description"} - attributes(item.body).keys()
            if missing:
                report("WARNING", f"{path.relative_to(root)}: variable {item.labels[0]} without "
                                + " and ".join(sorted(missing)))
    return blocks


def compare(root, environments, report):
    settings = {name: terraform_settings(blocks) for name, blocks in environments.items()}
    modules = {name: {item.labels[0]: attributes(item.body) for _, item in blocks if item.name == "module"}
               for name, blocks in environments.items()}

    seen = {}
    for name, (versions, backend) in settings.items():
        if "required_version" not in versions or len(versions) < 2:
            report("WARNING", f"environments/{name}: missing required_version or required_providers")
        if backend is None:
            report("WARNING", f"environments/{name}: local state; for a team or production use a remote backend")
        elif backend[0] == "local":
            pass  # the path is relative to each folder
        elif not backend[1]:
            report("WARNING", f"environments/{name}: backend has no values; check whether -backend-config is "
                            "different in each environment")
        elif backend in seen:
            report("ERROR", f"environments/{name} and environments/{seen[backend]} use the same state; "
                           "applying one can destroy the other")
        else:
            seen[backend] = name
        for path, item in environments[name]:
            if item.name == "resource":
                report("WARNING", f"{path.relative_to(root)}: {'.'.join(item.labels)} exists only in this environment; "
                                "if the others need it, move it to the module")

    if len(environments) < 2:
        return
    first, *others = environments
    for other in others:
        for key in sorted(settings[first][0].keys() | settings[other][0].keys()):
            if settings[first][0].get(key) != settings[other][0].get(key):
                report("WARNING", f"version of {key} differs between {first} and {other}")
        for module in sorted(modules[first].keys() | modules[other].keys()):
            left, right = modules[first].get(module), modules[other].get(module)
            if left is None or right is None:
                report("WARNING", f"module {module} exists only in {first if right is None else other}")
                continue
            for key in ("source", "version"):
                if left.get(key) != right.get(key):
                    report("WARNING", f"module {module}: {key} differs between {first} and {other}")
            for key in sorted((left.keys() ^ right.keys()) - {"version"}):
                report("WARNING", f"module {module}: {key} is only set in {first if key in left else other}")


def check(root):
    """Returns the list of (level, message)."""
    found = []
    report = lambda level, message: found.append((level, message))
    folders = lambda name: sorted(p for p in (root / name).glob("*") if p.is_dir() and not p.name.startswith("."))
    try:
        if tf_files(root):
            check_folder(root, root, report)
        for folder in folders("modules"):
            for path, item in check_folder(root, folder, report):
                if item.name == "provider":
                    report("ERROR", f"{path.relative_to(root)}: module must not configure a provider; "
                                    "configure it in the caller")
        environments = {}
        for folder in folders("environments"):
            if not tf_files(folder):
                report("ERROR", f"environments/{folder.name}: no .tf files")
                continue
            environments[folder.name] = check_folder(root, folder, report)
        compare(root, environments, report)
    except (HclError, OSError, UnicodeDecodeError) as error:
        report("ERROR", f"could not read a .tf file: {error}")
    return found


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir() or not any(root.rglob("*.tf")):
        print(f"ERROR: no .tf file in {root}")
        return 1
    found = check(root)
    for level, message in sorted(found, key=lambda pair: pair[0] != "ERROR"):
        print(f"{level:<7} {message}")
    errors = sum(level == "ERROR" for level, _ in found)
    print(f"\n{errors} error(s), {len(found) - errors} warning(s)" if found else "Structure has no problems.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
