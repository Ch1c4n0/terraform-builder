#!/usr/bin/env python3
"""Cria a estrutura de pastas de um projeto Terraform.

Uso:
  python3 scaffold.py PASTA --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds,ecs
  python3 scaffold.py PASTA --provider docker --envs dev --files containers

Dois ou mais ambientes: modules/<nome>/ com os recursos e environments/<ambiente>/ que o chama.
Um ambiente so: tudo na propria pasta. Arquivo que ja existe nunca e alterado, entao da para
rodar de novo com mais um ambiente ou mais um arquivo de recurso.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

from registry import RegistryError, latest, source

NAME = re.compile(r"[a-z][a-z0-9_-]*")
REGION = re.compile(r"[a-z0-9-]+")
VERSION = re.compile(r"\d+\.\d+\.\d+")
LOCAL_NAME = {"azure": "azurerm", "gcp": "google"}
NEEDS_REGION = ("aws", "gcp", "oci")
RESERVED = {"terraform", "providers", "main", "geral", "variables", "outputs", "backend", "override"}


def provider_block(provider, region, env):
    if provider == "aws":
        return (f'provider "aws" {{\n  region = "{region}"\n\n  default_tags {{\n    tags = {{\n'
                f'      Environment = "{env}"\n      ManagedBy   = "terraform"\n    }}\n  }}\n}}\n')
    if provider == "azure":
        return ("# A assinatura vem da variavel de ambiente ARM_SUBSCRIPTION_ID.\n"
                'provider "azurerm" {\n  features {}\n}\n')
    if provider == "gcp":
        return ("# O projeto vem da variavel de ambiente GOOGLE_PROJECT.\n"
                f'provider "google" {{\n  region = "{region}"\n\n  default_labels = {{\n'
                f'    environment = "{env}"\n  }}\n}}\n')
    if provider == "oci":
        return ("# As credenciais vem do perfil DEFAULT de ~/.oci/config.\n"
                f'provider "oci" {{\n  region = "{region}"\n}}\n')
    return 'provider "docker" {}\n'


def terraform_block(provider, terraform, version, operator):
    short = lambda full: ".".join(full.split(".")[:2])
    return (f'terraform {{\n  required_version = "{operator} {short(terraform)}"\n\n  required_providers {{\n'
            f'    {LOCAL_NAME.get(provider, provider)} = {{\n      source  = "{source(provider)}"\n'
            f'      version = "{operator} {short(version)}"\n    }}\n  }}\n}}\n')


def build(opts, terraform, version):
    files = {}
    resources = {f"{name}.tf": f"# Recursos de {name}.\n" for name in opts.files}
    if len(opts.envs) == 1:
        files["main.tf"] = (terraform_block(opts.provider, terraform, version, "~>") + "\n"
                            + provider_block(opts.provider, opts.region, opts.envs[0]))
        files.update(resources)
        return files
    module = f"modules/{opts.name}"
    files[f"{module}/terraform.tf"] = terraform_block(opts.provider, terraform, version, ">=")
    files[f"{module}/variables.tf"] = ('variable "environment" {\n  type        = string\n'
                                       '  description = "Nome do ambiente, usado nos nomes dos recursos."\n}\n')
    files.update({f"{module}/{name}": text for name, text in resources.items()})
    for env in opts.envs:
        folder = f"environments/{env}"
        files[f"{folder}/main.tf"] = (terraform_block(opts.provider, terraform, version, "~>") + "\n"
                                      + provider_block(opts.provider, opts.region, env))
        files[f"{folder}/{opts.name}.tf"] = (f'module "{opts.name}" {{\n  source = "../../{module}"\n\n'
                                      f'  environment = "{env}"\n}}\n')
    return files


def main():
    names = lambda text: list(dict.fromkeys(part.strip() for part in text.split(",") if part.strip()))
    parser = argparse.ArgumentParser(description="Cria a estrutura de um projeto Terraform.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--provider", required=True, choices=("aws", "azure", "gcp", "oci", "docker"))
    parser.add_argument("--envs", type=names, default=["dev", "prd"], help="padrao: dev,prd")
    parser.add_argument("--files", type=names, default=[], help="arquivos de recurso, ex.: vpc,rds,s3")
    parser.add_argument("--name", default="app", help="nome do modulo (padrao: app)")
    parser.add_argument("--region", help="obrigatorio para aws, gcp e oci")
    parser.add_argument("--provider-version", help="ex.: 6.75.0 (padrao: busca a ultima no Registry)")
    parser.add_argument("--terraform-version", help="ex.: 1.17.3 (padrao: busca a ultima)")
    opts = parser.parse_args()

    for name in (*opts.envs, *opts.files, opts.name):
        if not NAME.fullmatch(name):
            parser.error(f"nome invalido: {name!r} (use letras minusculas, numeros, - e _)")
    if not opts.envs:
        parser.error("informe ao menos um ambiente em --envs")
    if opts.name in RESERVED:
        parser.error(f"nome reservado em --name: {opts.name}")
    if reserved := RESERVED & set(opts.files):
        parser.error(f"nome reservado em --files: {', '.join(sorted(reserved))}")
    if opts.provider in NEEDS_REGION and not opts.region:
        parser.error(f"--region e obrigatorio para {opts.provider}")
    if opts.region and not REGION.fullmatch(opts.region):
        parser.error("regiao invalida")
    for version in (opts.provider_version, opts.terraform_version):
        if version and not VERSION.fullmatch(version):
            parser.error(f"versao invalida: {version} (use o formato 1.2.3)")
    if len(opts.envs) == 1 and (opts.folder / "environments").is_dir():
        parser.error("este projeto ja tem environments/; informe todos os ambientes em --envs")

    try:
        version = opts.provider_version or latest(opts.provider)
        terraform = opts.terraform_version or latest("terraform")
    except RegistryError as error:
        print(f"ERRO: {error}\nInforme --provider-version e --terraform-version "
              "(o MCP responde com get_latest_provider_version).")
        return 1

    for name, text in build(opts, terraform, version).items():
        path = opts.folder / name
        if path.exists():
            print(f"mantido  {name}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))  # sempre \n, inclusive no Windows
        print(f"criado   {name}")
    ignore = opts.folder / ".gitignore"
    if not ignore.exists():
        shutil.copyfile(Path(__file__).resolve().parent.parent / "assets" / "gitignore", ignore)
        print("criado   .gitignore")
    return 0


if __name__ == "__main__":
    sys.exit(main())
