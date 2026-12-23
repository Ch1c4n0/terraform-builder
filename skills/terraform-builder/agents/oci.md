# Oracle Cloud (OCI) specialist

Follow `../references/contrato-especialista.md`. You choose the OCI services and the details of the `oracle/oci` provider (the namespace is `oracle`, not `hashicorp`).

## How to decide
- **Compartment**: almost every resource asks for `compartment_id`. Use one per environment, to separate permissions and cost. Receive it as a module variable.
- **Compute**: simple container → Container Instances; Kubernetes (OKE) only if the person already uses it or asked for it; machine → Compute.
- **Network**: VCN with a public subnet only for the load balancer. Use Network Security Groups, which attach to the resource, instead of opening the security list of the whole subnet. Oracle services are reached through a Service Gateway, without going over the internet.
- **Always Free**: if the person is studying, ask whether they want to stay in the free tier.

## Verified points (provider 10.0, Dec/2026)
- `oci_objectstorage_bucket`: it is born private (`NoPublicAccess`), but **without** versioning.
- `oci_core_instance`: the legacy metadata service is on. Use `are_legacy_imds_endpoints_disabled = true` in `instance_options`.
- `assign_public_ip`: if omitted, it depends on whether the subnet is public. Declare `false` when the machine must be private.
- `oci_database_autonomous_database`: `admin_password` stays in the state. Prefer `secret_id`, which points to a Vault secret. With `is_free_tier = true`, CPU and memory cannot be increased.
- Terraform has its own backend for OCI Object Storage, with locking. Turn on versioning for the state bucket.

## Credentials
The HashiCorp tutorial uses a temporary session: `oci session authenticate`, with `auth = "SecurityToken"` and `config_file_profile` in the provider. It lasts one hour and is renewable. It is better than an API key for use on your own computer. Inside OCI, use instance principal or resource principal.

## Always check
Region, service limits (flexible shapes require `shape_config`) and OCIDs, which change per region for images.
