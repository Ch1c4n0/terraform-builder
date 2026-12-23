#!/usr/bin/env python3
"""Creates the folder structure of a Terraform project.

Usage:
  python3 scaffold.py FOLDER --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds,ecs
  python3 scaffold.py FOLDER --provider docker --envs dev --files containers

Two or more environments: modules/<name>/ with the resources and environments/<environment>/ that call it.
One environment only: everything in the folder itself. A file that already exists is never changed, so you can
run it again with one more environment or one more resource file.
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
RESERVED = {"terraform", "providers", "main", "general", "variables", "outputs", "backend", "override"}


def provider_block(provider, region, env):
    if provider == "aws":
        return (f'provider "aws" {{\n  region = "{region}"\n\n  default_tags {{\n    tags = {{\n'
                f'      Environment = "{env}"\n      ManagedBy   = "terraform"\n    }}\n  }}\n}}\n')
    if provider == "azure":
        return ("# The subscription comes from the ARM_SUBSCRIPTION_ID environment variable.\n"
                'provider "azurerm" {\n  features {}\n}\n')
    if provider == "gcp":
        return ("# The project comes from the GOOGLE_PROJECT environment variable.\n"
                f'provider "google" {{\n  region = "{region}"\n\n  default_labels = {{\n'
                f'    environment = "{env}"\n  }}\n}}\n')
    if provider == "oci":
        return ("# The credentials come from the DEFAULT profile in ~/.oci/config.\n"
                f'provider "oci" {{\n  region = "{region}"\n}}\n')
    return 'provider "docker" {}\n'


def terraform_block(provider, terraform, version, operator):
    short = lambda full: ".".join(full.split(".")[:2])
    return (f'terraform {{\n  required_version = "{operator} {short(terraform)}"\n\n  required_providers {{\n'
            f'    {LOCAL_NAME.get(provider, provider)} = {{\n      source  = "{source(provider)}"\n'
            f'      version = "{operator} {short(version)}"\n    }}\n  }}\n}}\n')


def build(opts, terraform, version):
    files = {}
    resources = {f"{name}.tf": f"# Resources for {name}.\n" for name in opts.files}
    if len(opts.envs) == 1:
        files["main.tf"] = (terraform_block(opts.provider, terraform, version, "~>") + "\n"
                            + provider_block(opts.provider, opts.region, opts.envs[0]))
        files.update(resources)
        return files
    module = f"modules/{opts.name}"
    files[f"{module}/terraform.tf"] = terraform_block(opts.provider, terraform, version, ">=")
    files[f"{module}/variables.tf"] = ('variable "environment" {\n  type        = string\n'
                                       '  description = "Environment name, used in resource names."\n}\n')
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
    parser = argparse.ArgumentParser(description="Creates the structure of a Terraform project.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--provider", required=True, choices=("aws", "azure", "gcp", "oci", "docker"))
    parser.add_argument("--envs", type=names, default=["dev", "prd"], help="default: dev,prd")
    parser.add_argument("--files", type=names, default=[], help="resource files, e.g.: vpc,rds,s3")
    parser.add_argument("--name", default="app", help="module name (default: app)")
    parser.add_argument("--region", help="required for aws, gcp and oci")
    parser.add_argument("--provider-version", help="e.g.: 6.75.0 (default: fetches the latest from the Registry)")
    parser.add_argument("--terraform-version", help="e.g.: 1.17.3 (default: fetches the latest)")
    opts = parser.parse_args()

    for name in (*opts.envs, *opts.files, opts.name):
        if not NAME.fullmatch(name):
            parser.error(f"invalid name: {name!r} (use lowercase letters, numbers, - and _)")
    if not opts.envs:
        parser.error("provide at least one environment in --envs")
    if opts.name in RESERVED:
        parser.error(f"reserved name in --name: {opts.name}")
    if reserved := RESERVED & set(opts.files):
        parser.error(f"reserved name in --files: {', '.join(sorted(reserved))}")
    if opts.provider in NEEDS_REGION and not opts.region:
        parser.error(f"--region is required for {opts.provider}")
    if opts.region and not REGION.fullmatch(opts.region):
        parser.error("invalid region")
    for version in (opts.provider_version, opts.terraform_version):
        if version and not VERSION.fullmatch(version):
            parser.error(f"invalid version: {version} (use the format 1.2.3)")
    if len(opts.envs) == 1 and (opts.folder / "environments").is_dir():
        parser.error("this project already has environments/; provide all environments in --envs")

    try:
        version = opts.provider_version or latest(opts.provider)
        terraform = opts.terraform_version or latest("terraform")
    except RegistryError as error:
        print(f"ERROR: {error}\nProvide --provider-version and --terraform-version "
              "(the MCP answers with get_latest_provider_version).")
        return 1

    for name, text in build(opts, terraform, version).items():
        path = opts.folder / name
        if path.exists():
            print(f"kept     {name}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))  # always \n, including on Windows
        print(f"created  {name}")
    ignore = opts.folder / ".gitignore"
    if not ignore.exists():
        shutil.copyfile(Path(__file__).resolve().parent.parent / "assets" / "gitignore", ignore)
        print("created  .gitignore")
    return 0


if __name__ == "__main__":
    sys.exit(main())
