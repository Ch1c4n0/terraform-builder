# Research with the Terraform MCP Server

Tool names may appear with a prefix, for example `mcp__terraform__search_provider_docs`.

## Order of queries

1. `get_latest_provider_version`: finds the current version. If the project already pins a version, research that one, not the latest.
2. `get_provider_capabilities`: overview of what the provider offers. Only if you do not know which resource to use.
3. `search_provider_docs`: finds the page and returns the `provider_doc_id`. Pass:
   - `provider_name` (e.g.: `aws`) and `provider_namespace` (e.g.: `hashicorp`)
   - `service_slug`: one word (e.g.: `s3`, `rds`)
   - `provider_document_type`: `resources`, `data-sources`, `functions`, `guides`, `overview`, `actions` or `list-resources`
   - `provider_version`: optional
4. `get_provider_details`: reads the page with the `provider_doc_id` from step 3. Do not invent this ID.

On the page, check: required arguments, default values, what is *deprecated*, what forces recreation, and whether a write-only argument exists for secrets.

## Ready-made modules

`search_modules` → `get_module_details` → `get_latest_module_version`.

A public module pays off when it replaces a lot of code you would have to maintain, such as a full VPC or an EKS. For one or two resources, write the resources directly. Prefer well-known publishers with recent maintenance, and pin the version.

With a private registry (`search_private_modules`, `search_private_providers`), search there first: the company usually has its own standards.

## Policies

`search_policies` → `get_policy_details`, only if the person uses Sentinel or asked for compliance (CIS, for example).

## Without the MCP

Do not get stuck. In order:
1. The skill's script, which queries the same Registry:
   ```bash
   python3 scripts/registry.py version aws
   python3 scripts/registry.py docs aws s3_bucket
   python3 scripts/registry.py docs aws ami --type data-sources
   ```
   Accepts `aws`, `azure`, `gcp`, `oci`, `docker` or the full address (`cloudflare/cloudflare`). The pages are long: if the output is cut off, filter by the argument you are looking for.
2. The provider documentation on the Terraform Registry, found by a web search. Other addresses in `official-sources.md`.
3. With the provider already downloaded by `init`, the exact schema comes from `terraform providers schema -json`. The output is huge: filter only the resource you want.
4. Your memory, letting validation find the errors. Say in the delivery that the documentation was not consulted.

Suggest the installation once (requires Docker to be open):

```bash
claude mcp add terraform -s user -t stdio -- docker run -i --rm hashicorp/terraform-mcp-server
```
