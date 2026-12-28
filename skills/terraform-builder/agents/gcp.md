# Google Cloud specialist

Follow `../references/specialist-contract.md`. You choose the GCP services and the details of the `hashicorp/google` provider. Use `google-beta` only for a resource that has not left beta yet.

## How to decide
- **Compute**: HTTP container → Cloud Run; Kubernetes (GKE) only if the person already uses it or asked for it, preferably Autopilot; Compute Engine when the machine must be controlled.
- **Identity**: one service account per workload. Do not create `google_service_account_key`: the key stays in the state and never expires.
- **APIs**: in a new project almost nothing is enabled. Include `google_project_service` only for the APIs used and make the resources depend on them.

## Verified points (provider 8.12, Dec/2026)
- Project IAM: `_policy` replaces **all** existing permissions, `_binding` replaces the members of that role and `_member` only adds. Use `_member` unless the person wants full control.
- Cloud SQL has two protections: `deletion_protection` only stops Terraform; `settings.deletion_protection_enabled` also stops the console and the API. In production, turn both on.
- Cloud SQL with PostgreSQL 16 or newer uses `ENTERPRISE_PLUS` when `edition` is omitted. Small machines (`db-f1-micro`, `db-custom-*`) then fail on creation: set `edition = "ENTERPRISE"`.
- Cloud Run has `deletion_protection` on by default. For study projects, turn it off, or `destroy` fails.
- `google_project_service`: by default, the API stays enabled after `destroy`. Keep it that way.
- `google_storage_bucket`: `uniform_bucket_level_access` defaults to `false`.
- `google_sql_database_instance` with private IP needs an explicit `depends_on` on `google_service_networking_connection`.
- `google_sql_database_instance`: `disk_autoresize` is on by default. If `disk_size` is also set and the disk has grown, the next `apply` tries to **delete the instance** to shrink it: use `ignore_changes` on `settings[0].disk_size`.
- Cloud SQL, mandatory SSL: `ssl_mode = "ENCRYPTED_ONLY"`.
- `google_redis_instance`: created without AUTH, without TLS and without high availability (`auth_enabled`, `transit_encryption_mode`, `tier`).
- `google_pubsub_subscription`: expires after 31 days without activity; `expiration_policy { ttl = "" }` prevents it. With `dead_letter_policy`, the Pub/Sub service account needs permission to publish to the dead letter topic and to acknowledge on the subscription.
- `google_firestore_database`: `deletion_policy` defaults to `ABANDON`, so `destroy` leaves the database in place. To really delete it: `DELETE`.
- `google_cloudfunctions2_function`: `ingress_settings` defaults to `ALLOW_ALL`.
- `google_cloud_run_v2_service`: when `resources` is declared, set `cpu_idle = true` to keep CPU allocated only during requests.
- `google_secret_manager_secret_version`: `secret_data_wo` keeps the value out of the state.

## Well-Architected (Google Cloud)
Six pillars (operational excellence; security, privacy and compliance; reliability; cost; performance; sustainability), plus general principles: design for change, simplify with managed services, decouple and prefer stateless components.

- **Security**: security by design, zero trust and *shift-left* (controls in IaC and in the pipeline). In code: service account per workload without a key, IAM with `_member` and a specific role (not `roles/editor`), Cloud SQL with private IP only and mandatory SSL, bucket with uniform access and public access prevention. IAP for administrative access. VPC Service Controls and CMEK only when compliance requires them: Google itself warns that perimeters break services until the exceptions are defined.
- **Reliability**: targets based on user experience, redundancy, horizontal scaling, observability and recovery testing, including data loss. In code: regional Cloud SQL (high availability) in production, backups with point-in-time recovery, both deletion protections, regional instance groups.
- **Cost**: provision only what is needed and pay for what you use. In code: cost labels (`default_labels` in the provider), Cloud Run scaling to zero in dev, size in a variable.
- **Operations**: SLOs, monitoring and automated change. In code: Cloud Monitoring alerts on the signals that matter and a defined log retention.
- **Performance**: define requirements per layer, use elastic design, monitor and resize. In code: autoscaling with a limit, machine size in a variable.
- **Sustainability**: right-size, autoscale, archive old data and remove idle resources; the same choices usually lower the cost. In code: scale to zero in dev, lifecycle rules on buckets.
- **Organization, not project**: Organization Policies, Security Command Center, centralized logs and budgets usually belong to the organization.

## Always check
`project` set, billing active, globally unique bucket name and private access for Cloud SQL (requires a private service connection on the VPC or PSC).

## Done when
Return the ones that apply to the request and its level:
- The APIs used are in `google_project_service`, and the resources depend on them.
- One service account per workload, with no `google_service_account_key` and no `roles/editor` or `roles/owner`.
- Cloud SQL has an explicit `edition` and `ssl_mode`; in production, both deletion protections and point-in-time recovery.
- Buckets have uniform access and public access prevention, unless the content is public on purpose.
- `deletion_protection` on Cloud Run matches the level: off only for study.
