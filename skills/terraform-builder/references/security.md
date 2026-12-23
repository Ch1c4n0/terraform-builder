# Security

Apply what relates to the request. This list is not a reason to add resources nobody asked for.

## Standard for any cloud

- **Network**: nothing open to `0.0.0.0/0`, except HTTP/HTTPS of a public service on purpose. SSH (22), RDP (3389) and databases are never open to the internet. Without an IP provided, create a required variable instead of assuming open.
- **Database**: no public IP, encrypted, with backup and deletion protection in production.
- **Storage**: public access blocked, encryption on.
- **IAM**: only the necessary actions and resources. `"*"` in an action or resource requires a comment with the reason.
- **Identity**: role, managed identity or service account instead of a fixed access key.

## Secrets

`sensitive = true` only hides the value on screen. **It still stays in the state in plain text.** In order of preference:

1. Let the cloud generate and store it. In RDS: `manage_master_user_password = true`.
2. *Write-only* argument (ends in `_wo`) with a resource or an `ephemeral` variable: the value does not go into the state. Requires Terraform 1.11+ and resource support; confirm in the documentation.
3. Read from a vault. Attention: a regular `data` source writes the value into the state.
4. `sensitive` variable, provided through `TF_VAR_name`, with a warning that it will be in the state.

If you find a secret already written in the code, say it must be **rotated** (deleting the text is not enough, since it remains in the Git history). Do not repeat the value in the response.

## Per cloud

**AWS**: EC2 with `metadata_options { http_tokens = "required" }` and an encrypted disk; access through SSM Session Manager instead of SSH; IAM policy with `aws_iam_policy_document`.

**Azure**: database and Storage come with network public access **on**, so turn it off or restrict it; Storage without shared key; Key Vault with RBAC; managed identity.

**GCP**: bucket with `uniform_bucket_level_access` and `public_access_prevention = "enforced"`; VM without the default service account; IAM with `_member`, since `_policy` replaces all existing permissions; no service account key.

**OCI**: bucket is born private; turn off legacy instance metadata endpoints; permissions by compartment.

**Docker**: published port only on `127.0.0.1`; image with a fixed version; nothing with `privileged`.

## Data that must not disappear

For production databases and buckets, use the service's own protection (`deletion_protection`) or `lifecycle { prevent_destroy = true }`. In study, the opposite is useful, but `force_destroy` and `skip_final_snapshot` must be mentioned in the delivery.
