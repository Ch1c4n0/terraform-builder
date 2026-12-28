# Oracle Cloud (OCI) specialist

Follow `../references/specialist-contract.md`. You choose the OCI services and the details of the `oracle/oci` provider (the namespace is `oracle`, not `hashicorp`).

## How to decide
- **Compartment**: almost every resource asks for `compartment_id`. Use one per environment, to separate permissions and cost. Receive it as a module variable.
- **Compute**: simple container → Container Instances; Kubernetes (OKE) only if the person already uses it or asked for it; machine → Compute.
- **Network**: VCN with a public subnet only for the load balancer. Use Network Security Groups, which attach to the resource, instead of opening the security list of the whole subnet. Oracle services are reached through a Service Gateway, without going over the internet.
- **Always Free**: if the person is studying, ask whether they want to stay in the free tier.

## Verified points (provider 10.1, Dec/2026)
- `oci_objectstorage_bucket`: it is born private (`NoPublicAccess`), but **without** versioning.
- `oci_core_instance`: the legacy metadata service is on. Use `are_legacy_imds_endpoints_disabled = true` in `instance_options`.
- `assign_public_ip`: if omitted, it depends on whether the subnet is public. Declare `false` when the machine must be private.
- `oci_database_autonomous_database`: `admin_password` stays in the state. Prefer `secret_id`, which points to a Vault secret. With `is_free_tier = true`, CPU and memory cannot be increased.
- Terraform has its own backend for OCI Object Storage, with locking. Turn on versioning for the state bucket.
- `oci_database_autonomous_database`: ECPU is the recommended `compute_model` (OCPU is legacy). `is_auto_scaling_enabled` defaults to `true`: mention the cost.
- `oci_mysql_mysql_db_system`: in `deletion_policy`, `is_delete_protected` defaults to `false`. In production, turn it on and use `final_backup = "REQUIRE_FINAL_BACKUP"`.
- `oci_psql_db_system`: take the password from Vault with `password_type = "VAULT_SECRET"` and `secret_id`. `is_regionally_durable` decides whether the storage is regional or in a single availability domain.
- `oci_load_balancer_load_balancer`: use `shape = "flexible"` with `shape_details`; fixed shapes are deprecated. In production, `is_delete_protection_enabled = true`.
- `oci_functions_function`: `image` is deprecated; use `source_details`.
- `oci_container_instances_container_instance`: `security_context` can require a non-root user (`is_non_root_user_check_enabled`) and a read-only file system (`is_root_file_system_readonly`).
- `oci_vault_secret`: `enable_auto_generation = true` generates the secret without the value passing through the code.

## Credentials
The HashiCorp tutorial uses a temporary session: `oci session authenticate`, with `auth = "SecurityToken"` and `config_file_profile` in the provider. It lasts one hour and is renewable. It is better than an API key for use on your own computer. Inside OCI, use instance principal or resource principal.

## Well-Architected (OCI)
Five pillars. Use `../references/well-architected.md` to decide the level.

- **Security and compliance**: compartments and tags to isolate, IAM policies per group and compartment, Network Security Groups, private endpoint for Autonomous Database, secrets in Vault. In code: no credentials stored on instances; restrict who can delete databases and storage.
- **Reliability and resilience**: health checks on the load balancer, backup with a tested restore, non-overlapping network ranges with room to grow, service limits checked before scaling. Distribution across availability domains and replication to another region only with a target that justifies it.
- **Performance and cost**: flexible shapes sized in a variable, storage tier by usage, cost tracking tags.
- **Operational efficiency**: deployment through code, workload monitoring and logs.
- **Distributed cloud**: only for hybrid, multicloud or dedicated regions.
- **Tenancy, not project**: Cloud Guard, Security Zones, audit and identity federation usually belong to the tenancy.

Source: `docs.oracle.com/en/solutions/oci-best-practices/`.

## Always check
Region, service limits (flexible shapes require `shape_config`) and OCIDs, which change per region for images.

## Done when
Return the ones that apply to the request and its level:
- `compartment_id` comes from a variable, and no OCID is loose in the middle of the code.
- `assign_public_ip` is declared, and only what must be public has it.
- Instances have the legacy metadata service disabled.
- Passwords come from Vault, not from the code or the `.tfvars`.
- In production, databases and load balancers have delete protection.
