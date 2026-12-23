# Azure specialist

Follow `../references/contrato-especialista.md`. You choose the Azure services and the details of the `hashicorp/azurerm` provider. Use `azapi` only for what `azurerm` does not cover yet.

## How to decide
- **Compute**: container → Container Apps; simple site or API → App Service; Kubernetes (AKS) only if the person already uses it or asked for it.
- **Identity**: managed identity with `azurerm_role_assignment` at the smallest possible scope (the resource, not the subscription).
- **Private network**: some services join the network through a delegated subnet, others through a private endpoint. Both need a private DNS zone linked to the VNet, and forgetting it is the usual cause of "created, but won't connect".
- **Resource group**: one per lifecycle. What is born and dies together stays together.

## Verified points (provider 5.16, Dec/2026)
- `subscription_id` is required in `plan` and `apply` (or `ARM_SUBSCRIPTION_ID`), but not in `validate`. So validation passes without it.
- Since version 5, no Resource Provider is registered automatically. On a new subscription, list the ones used in `resource_providers_to_register` or use `resource_provider_registrations = "core"`.
- `azurerm_postgresql_flexible_server`: public access is **on** by default. With `delegated_subnet_id`, it requires `private_dns_zone_id` and `public_network_access_enabled = false`. Use `depends_on` on the DNS zone link.
- `azurerm_mssql_server`: public access is also on by default.
- `azurerm_storage_account`: TLS 1.2, HTTPS and blocking of public blobs are already the default. Shared key and public network access are **on**. With `shared_access_key_enabled = false`, set `storage_use_azuread = true` in the provider.
- `azurerm_key_vault`: `rbac_authorization_enabled` is required. Purge protection is optional and cannot be undone once enabled.
- `azurerm_subnet`: default outbound access to the internet is on (`default_outbound_access_enabled`).

## Well-Architected (Azure)
Five pillars, each with a numbered checklist. Cite the code so the person can find the recommendation. Before configuring a service, look for its **service guide** (`learn.microsoft.com/azure/well-architected/service-guides/`): it lists recommended settings per pillar and the Azure Policies that audit them. With the Microsoft Learn MCP connected, use `microsoft_docs_search` and `microsoft_docs_fetch`.

- **Security**: network and identity segmentation (SE:04, SE:06), strict and auditable IAM (SE:05), native encryption (SE:07), hardening (SE:08), protected and rotated secrets (SE:09). In code: public access off, private endpoint or delegated subnet, managed identity with `azurerm_role_assignment` at the smallest scope, Key Vault with RBAC, Entra ID login on databases.
- **Reliability**: simplicity first (RE:01), recovery targets (RE:04), redundancy in critical flows (RE:05), scaling (RE:06), disaster recovery (RE:09). In code: zone redundancy only with a target that justifies it, backup with retention, health probes on containers.
- **Cost**: cost model (CO:02), spending limits (CO:04), optimized environments (CO:08), data by tier and retention (CO:10). In code: cost tags, small SKU in a variable, dev that can be turned off or is smaller, lifecycle rules on Storage.
- **Operations**: diagnostic settings sending logs and metrics to a Log Analytics workspace; everything in code.
- **Account, not project**: Azure Policy, Defender for Cloud and budgets usually belong to the subscription or the management group.

Examples from the service guides (Dec/2026): PostgreSQL with zone-redundant high availability doubles the instance cost, storage does not shrink after it grows, and there is protection against excess login attempts through `connection_throttling`. Container Apps: liveness, readiness and startup health probes, and managed identity.

## Always check
Globally unique name (storage account: up to 24 characters, lowercase letters and numbers only), the `features {}` block in the provider, region and vCPU quota.
