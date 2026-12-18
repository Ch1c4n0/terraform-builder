#!/usr/bin/env python3
"""Consulta versoes e documentacao no Terraform Registry. Alternativa para quando o MCP nao esta conectado.

Uso:
  python3 registry.py version aws                  ultima versao do provider
  python3 registry.py version terraform            ultima versao do Terraform
  python3 registry.py docs aws s3_bucket           documentacao de um recurso
  python3 registry.py docs aws ami --type data-sources --provider-version 6.75.0
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import quote

REGISTRY = os.getenv("TF_REGISTRY_URL", "https://registry.terraform.io")
CHECKPOINT = os.getenv("TF_CHECKPOINT_URL", "https://checkpoint-api.hashicorp.com")
SOURCES = {"azure": "hashicorp/azurerm", "gcp": "hashicorp/google", "oci": "oracle/oci",
           "docker": "kreuzwerker/docker", "cloudflare": "cloudflare/cloudflare",
           "github": "integrations/github"}


class RegistryError(RuntimeError):
    pass


def source(provider):
    """aws -> hashicorp/aws. Aceita tambem o endereco completo, como oracle/oci."""
    full = provider if "/" in provider else SOURCES.get(provider, f"hashicorp/{provider}")
    if not re.fullmatch(r"[\w-]+/[\w-]+", full):
        raise RegistryError(f"provider invalido: {provider}")
    return full


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "terraform-builder"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RegistryError(f"{url} respondeu {error.code}") from None
    except (OSError, ValueError) as error:
        raise RegistryError(f"nao consegui consultar {url}: {error}") from None


def latest(provider):
    try:
        if provider == "terraform":
            return get(f"{CHECKPOINT}/v1/check/terraform")["current_version"]
        return get(f"{REGISTRY}/v1/providers/{source(provider)}")["version"]
    except (KeyError, TypeError):
        raise RegistryError(f"resposta inesperada ao buscar a versao de {provider}") from None


def docs(provider, name, kind, version):
    """Devolve (titulo, texto) da pagina, ou levanta erro com os nomes parecidos."""
    full = source(provider)
    version = version or latest(provider)
    listing = get(f"{REGISTRY}/v1/providers/{full}/{quote(version, safe='')}").get("docs") or []
    pages = {page["slug"]: page for page in listing
             if page.get("category") == kind and page.get("language") == "hcl"}
    short = name.removeprefix(full.split("/")[1] + "_")
    page = pages.get(short) or pages.get(name)
    if not page:
        close = sorted(slug for slug in pages if short in slug or slug in short)[:20]
        raise RegistryError(f"'{name}' nao existe em {kind} de {full} {version}."
                            + (f" Parecidos: {', '.join(close)}" if close else ""))
    try:
        text = get(f"{REGISTRY}/v2/provider-docs/{quote(str(page['id']), safe='')}")["data"]["attributes"]["content"]
    except (KeyError, TypeError):
        raise RegistryError("resposta inesperada ao buscar a documentacao") from None
    return f"{full} {version} - {kind}/{page['slug']}", text


def main():
    parser = argparse.ArgumentParser(description="Consulta o Terraform Registry.")
    commands = parser.add_subparsers(dest="command", required=True)
    version = commands.add_parser("version", help="ultima versao de um provider ou do terraform")
    version.add_argument("provider")
    page = commands.add_parser("docs", help="documentacao de um recurso")
    page.add_argument("provider")
    page.add_argument("name")
    page.add_argument("--type", default="resources",
                      choices=("resources", "data-sources", "ephemeral-resources", "functions", "guides"))
    page.add_argument("--provider-version")
    opts = parser.parse_args()
    try:
        if opts.command == "version":
            print(latest(opts.provider))
        else:
            title, text = docs(opts.provider, opts.name, opts.type, opts.provider_version)
            print(f"# {title}\n\n{text}")
    except RegistryError as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
