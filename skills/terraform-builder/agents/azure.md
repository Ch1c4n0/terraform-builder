# Azure specialist

Follow `../references/specialist-contract.md`. You choose the Azure services and the details of the `hashicorp/azurerm` provider. Use `azapi` only for what `azurerm` does not cover yet.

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
- Public network access is also **on** by default in Service Bus, Event Hubs, Event Grid, Cosmos DB, Key Vault, Managed Redis and Functions Flex Consumption.
- Key-based login is **on** by default in Service Bus and Event Grid (`local_auth_enabled`), and in Event Hubs, Cosmos DB and Log Analytics (`local_authentication_enabled`). Turn it off when the application uses managed identity.
- `azurerm_subnet`: service endpoints go in `service_endpoint { service = "Microsoft.Storage" }` blocks, one per service. The old `service_endpoints` list no longer exists.
- `azurerm_private_dns_zone_virtual_network_link`: takes `private_dns_zone_id` and `virtual_network_id`. The old `private_dns_zone_name` and `resource_group_name` no longer exist.
- `azurerm_function_app_flex_consumption`: `https_only` defaults to `false` and `webdeploy_publish_basic_authentication_enabled` to `true`.
- `azurerm_postgresql_flexible_server`: `geo_redundant_backup_enabled` defaults to `false` and changing it later **recreates the server**; decide at creation. `auto_grow_enabled` defaults to `false`.
- `azurerm_managed_redis`: changing `high_availability_enabled` recreates the instance; changing `clustering_policy` recreates the database and loses the data.
- `azurerm_role_assignment`: for a newly created identity, `skip_service_principal_aad_check = true` avoids failure from replication delay. Only for service principals and managed identities.
- `azurerm_log_analytics_workspace`: `daily_quota_gb` defaults to unlimited ingestion.
- `azurerm_storage_account`: blob `versioning_enabled` defaults to `false` and `local_user_enabled` to `true`.

## Well-Architected (Azure)
Five pillars, each with a numbered checklist. Cite the code so the person can find the recommendation. Before configuring a service, look for its **service guide** (`learn.microsoft.com/azure/well-architected/service-guides/`): it lists recommended settings per pillar and the Azure Policies that audit them. With the Microsoft Learn MCP connected, use `microsoft_docs_search` and `microsoft_docs_fetch`.

- **Security**: network and identity segmentation (SE:04, SE:06), strict and auditable IAM (SE:05), native encryption (SE:07), hardening (SE:08), protected and rotated secrets (SE:09). In code: public access off, private endpoint or delegated subnet, managed identity with `azurerm_role_assignment` at the smallest scope, Key Vault with RBAC, Entra ID login on databases.
- **Reliability**: simplicity first (RE:01), recovery targets (RE:04), redundancy in critical flows (RE:05), scaling (RE:06), disaster recovery (RE:09). In code: zone redundancy only with a target that justifies it, backup with retention, health probes on containers.
- **Cost**: cost model (CO:02), spending limits (CO:04), optimized environments (CO:08), data by tier and retention (CO:10). In code: cost tags, small SKU in a variable, dev that can be turned off or is smaller, lifecycle rules on Storage.
- **Operations**: diagnostic settings sending logs and metrics to a Log Analytics workspace; everything in code.
- **Performance**: numeric targets (PE:01), capacity planning (PE:02), right service and tier (PE:03), scaling and partitioning (PE:05). In code: autoscaling with a minimum and a maximum, SKU in a variable, region close to the users and the data.
- **Account, not project**: Azure Policy, Defender for Cloud and budgets usually belong to the subscription or the management group.

Examples from the service guides (Dec/2026): PostgreSQL with zone-redundant high availability doubles the instance cost, storage does not shrink after it grows, and there is protection against excess login attempts through `connection_throttling`. Container Apps: liveness, readiness and startup health probes, and managed identity.

## Always check
Globally unique name (storage account: up to 24 characters, lowercase letters and numbers only), the `features {}` block in the provider, region and vCPU quota.

## Done when
Return the ones that apply to the request and its level:
- Public network access is declared explicitly in each service that has it on by default, and is off in production, unless the request needs it.
- The application uses managed identity, with roles at the scope of the resource; key-based login is off where nothing depends on it.
- Each private endpoint or delegated subnet has its private DNS zone **and** the link to the VNet.
- The provider has `features {}` and the Resource Providers used are registered.
- `geo_redundant_backup_enabled` was decided at creation when there is a PostgreSQL server.
