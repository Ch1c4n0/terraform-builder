#!/usr/bin/env python3
"""Confere a organizacao de um projeto Terraform e as diferencas entre ambientes.

Uso: python3 check_structure.py [PASTA]

ERRO: causa problema real (ambientes com o mesmo state, provider dentro de modulo).
AVISO: pode ser de proposito; confira. Saida: 1 se houver ERRO, 0 nos outros casos.
"""
import sys
from pathlib import Path

from hcl_blocks import HclError, parse, read, tf_files
from organize import target

LONG_FILE = 150
# Os argumentos que dizem onde o state fica, por tipo de backend.
STATE_PLACE = {"s3": ("bucket", "key", "workspace_key_prefix"), "gcs": ("bucket", "prefix"),
               "azurerm": ("storage_account_name", "container_name", "key"),
               "oci": ("namespace", "bucket", "key")}


def load(folder):
    """Devolve [(arquivo, bloco)] de uma pasta."""
    return [(path, item) for path in tf_files(folder) for item in parse(read(path)[0])]


def attributes(text):
    return {item.name: " ".join(item.body.split()) for item in parse(text) if item.kind == "attr"}


def terraform_settings(blocks):
    """Versoes exigidas e backend de uma pasta raiz."""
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
            report("AVISO", f"{name}: sem nenhum bloco; preencha ou apague")
        if path.name == "main.tf" and any(item.name in ("resource", "data", "module") for item in own):
            report("AVISO", f"{name}: main.tf e so da configuracao do provider; separe com organize.py")
        if path.name in ("terraform.tf", "providers.tf") and any(item.name == "provider" for _, item in blocks):
            report("AVISO", f"{name}: em pasta raiz, versoes e provider ficam juntos em main.tf; separe com organize.py")
        kinds = {target(item, "service") for item in own if item.name in ("resource", "data")}
        if text.count("\n") > LONG_FILE and len(kinds) > 1:
            report("AVISO", f"{name}: mais de {LONG_FILE} linhas e varios servicos; separe com organize.py")
    for path, item in blocks:
        if item.name == "variable":
            missing = {"type", "description"} - attributes(item.body).keys()
            if missing:
                report("AVISO", f"{path.relative_to(root)}: variavel {item.labels[0]} sem "
                                + " e ".join(sorted(missing)))
    return blocks


def compare(root, environments, report):
    settings = {name: terraform_settings(blocks) for name, blocks in environments.items()}
    modules = {name: {item.labels[0]: attributes(item.body) for _, item in blocks if item.name == "module"}
               for name, blocks in environments.items()}

    seen = {}
    for name, (versions, backend) in settings.items():
        if "required_version" not in versions or len(versions) < 2:
            report("AVISO", f"environments/{name}: falta required_version ou required_providers")
        if backend is None:
            report("AVISO", f"environments/{name}: state local; para time ou producao use backend remoto")
        elif backend[0] == "local":
            pass  # o caminho e relativo a cada pasta
        elif not backend[1]:
            report("AVISO", f"environments/{name}: backend sem valores; confira se o -backend-config e "
                            "diferente em cada ambiente")
        elif backend in seen:
            report("ERRO", f"environments/{name} e environments/{seen[backend]} usam o mesmo state; "
                           "aplicar um pode destruir o outro")
        else:
            seen[backend] = name
        for path, item in environments[name]:
            if item.name == "resource":
                report("AVISO", f"{path.relative_to(root)}: {'.'.join(item.labels)} esta so neste ambiente; "
                                "se os outros precisam, mova para o modulo")

    if len(environments) < 2:
        return
    first, *others = environments
    for other in others:
        for key in sorted(settings[first][0].keys() | settings[other][0].keys()):
            if settings[first][0].get(key) != settings[other][0].get(key):
                report("AVISO", f"versao de {key} diferente entre {first} e {other}")
        for module in sorted(modules[first].keys() | modules[other].keys()):
            left, right = modules[first].get(module), modules[other].get(module)
            if left is None or right is None:
                report("AVISO", f"modulo {module} so existe em {first if right is None else other}")
                continue
            for key in ("source", "version"):
                if left.get(key) != right.get(key):
                    report("AVISO", f"modulo {module}: {key} diferente entre {first} e {other}")
            for key in sorted((left.keys() ^ right.keys()) - {"version"}):
                report("AVISO", f"modulo {module}: {key} so e informado em {first if key in left else other}")


def check(root):
    """Devolve a lista de (nivel, mensagem)."""
    found = []
    report = lambda level, message: found.append((level, message))
    folders = lambda name: sorted(p for p in (root / name).glob("*") if p.is_dir() and not p.name.startswith("."))
    try:
        if tf_files(root):
            check_folder(root, root, report)
        for folder in folders("modules"):
            for path, item in check_folder(root, folder, report):
                if item.name == "provider":
                    report("ERRO", f"{path.relative_to(root)}: modulo nao deve configurar provider; "
                                   "configure em quem chama")
        environments = {}
        for folder in folders("environments"):
            if not tf_files(folder):
                report("ERRO", f"environments/{folder.name}: sem arquivos .tf")
                continue
            environments[folder.name] = check_folder(root, folder, report)
        compare(root, environments, report)
    except (HclError, OSError, UnicodeDecodeError) as error:
        report("ERRO", f"nao consegui ler um arquivo .tf: {error}")
    return found


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir() or not any(root.rglob("*.tf")):
        print(f"ERRO: nenhum arquivo .tf em {root}")
        return 1
    found = check(root)
    for level, message in sorted(found, key=lambda pair: pair[0] != "ERRO"):
        print(f"{level:<6} {message}")
    errors = sum(level == "ERRO" for level, _ in found)
    print(f"\n{errors} erro(s), {len(found) - errors} aviso(s)" if found else "Estrutura sem problemas.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
