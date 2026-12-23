#!/usr/bin/env python3
"""Looks up versions and documentation in the Terraform Registry. Alternative for when the MCP is not connected.

Usage:
  python3 registry.py version aws                  latest version of the provider
  python3 registry.py version terraform            latest Terraform version
  python3 registry.py docs aws s3_bucket           documentation of a resource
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
    """aws -> hashicorp/aws. Also accepts the full address, such as oracle/oci."""
    full = provider if "/" in provider else SOURCES.get(provider, f"hashicorp/{provider}")
    if not re.fullmatch(r"[\w-]+/[\w-]+", full):
        raise RegistryError(f"invalid provider: {provider}")
    return full


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "terraform-builder"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RegistryError(f"{url} responded {error.code}") from None
    except (OSError, ValueError) as error:
        raise RegistryError(f"could not query {url}: {error}") from None


def latest(provider):
    try:
        if provider == "terraform":
            return get(f"{CHECKPOINT}/v1/check/terraform")["current_version"]
        return get(f"{REGISTRY}/v1/providers/{source(provider)}")["version"]
    except (KeyError, TypeError):
        raise RegistryError(f"unexpected response when fetching the version of {provider}") from None


def docs(provider, name, kind, version):
    """Returns (title, text) of the page, or raises an error with the similar names."""
    full = source(provider)
    version = version or latest(provider)
    listing = get(f"{REGISTRY}/v1/providers/{full}/{quote(version, safe='')}").get("docs") or []
    pages = {page["slug"]: page for page in listing
             if page.get("category") == kind and page.get("language") == "hcl"}
    short = name.removeprefix(full.split("/")[1] + "_")
    page = pages.get(short) or pages.get(name)
    if not page:
        close = sorted(slug for slug in pages if short in slug or slug in short)[:20]
        raise RegistryError(f"'{name}' does not exist in {kind} of {full} {version}."
                            + (f" Similar: {', '.join(close)}" if close else ""))
    try:
        text = get(f"{REGISTRY}/v2/provider-docs/{quote(str(page['id']), safe='')}")["data"]["attributes"]["content"]
    except (KeyError, TypeError):
        raise RegistryError("unexpected response when fetching the documentation") from None
    return f"{full} {version} - {kind}/{page['slug']}", text


def main():
    parser = argparse.ArgumentParser(description="Queries the Terraform Registry.")
    commands = parser.add_subparsers(dest="command", required=True)
    version = commands.add_parser("version", help="latest version of a provider or of terraform")
    version.add_argument("provider")
    page = commands.add_parser("docs", help="documentation of a resource")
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
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
