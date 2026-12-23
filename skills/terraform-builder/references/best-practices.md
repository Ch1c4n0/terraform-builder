# Lean and idiomatic code

## The lean rule

Each block must answer "which part of the request does this serve?". Basic security and what the resource needs to work count as request; "maybe I'll need it someday" does not count.

- **Variable** only for what changes between environments or what the person will want to choose. A fixed value stays fixed.
- **Local** when the expression repeats or gains clarity with a name.
- **Output** only for what someone will use.
- **Own module** when the set will be used more than once. If the best name for it is the main resource's name, use the resource directly.
- **Do not repeat the provider's default values**. Exception: when they make a security decision explicit.
- **Do not create environments** dev/prd if only one was requested. If it makes sense, offer it in the delivery.
- **Comment** explains the why, never repeats the code.
- `depends_on` only when there is no reference between the resources. The reference already creates the order.

Lean is not compressed: a nested expression that is hard to read is worse than three clear lines.

## Files

| File | Content |
|---|---|
| `terraform.tf` | only in a reusable module: `required_version`, `required_providers` |
| `backend.tf` | where the state lives, if remote |
| `vpc.tf`, `s3.tf`, `rds.tf`... | one per main resource, with what configures it. Also applies to a small request |
| `main.tf` | **only** the provider: `terraform` block (`required_version`, `required_providers`) and `provider` (only in the root project; a reusable module has no `main.tf`) |
| `app.tf`... | module call, one file per module, named after it |
| `variables.tf`, `outputs.tf` | in alphabetical order, only if there is content |

Environment folders and the scripts that create this structure are in `organization.md`. The `.gitignore` comes from `assets/gitignore`; the `.terraform.lock.hcl` **must** go into Git.

## Versions

```hcl
terraform {
  required_version = "~> X.Y"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> X.Y"
    }
  }
}
```

Replace `X.Y` with the result of the research. `~> 6.2` accepts 6.3, but not 7.0. In a root project, the lock file guarantees the exact version. In a reusable module, declare the minimum version that has the resources used (`>= X.Y`), so it does not conflict with whoever calls it.

## Names and order

- `snake_case`, noun, without repeating the type: `aws_instance.web`, not `aws_instance.web_instance`. Single resource of its type: `this` or `main`.
- In the block: `count`/`for_each`, arguments, nested blocks, `lifecycle`, `depends_on`.
- Variable: always `type` and `description`, with a specific type (`object({...})`, not `any`); then `default`, `sensitive`, `validation`.

```hcl
variable "environment" {
  type        = string
  description = "Environment name, used in tags and names."

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "Use dev or prod."
  }
}
```

## count or for_each

- `for_each` for a list of things with names. Removing an item does not affect the others.
- `count` to turn things on/off (`count = var.enabled ? 1 : 0`) or for identical copies. With `count` over a list, removing the first item shifts the indexes and can **recreate** the others.

## Refactor without destroying

Renaming a resource, moving it to a module or switching `count` to `for_each` makes Terraform plan to destroy and recreate it. Avoid this with a `moved` block for each address:

```hcl
moved {
  from = aws_s3_bucket.logs[0]
  to   = aws_s3_bucket.logs["app"]
}
```

You can only write the `moved` if you know the old address. In the delivery, ask the person to check in the `plan` that `0 to destroy` appears.

To stop managing something without deleting it, use `removed` with `lifecycle { destroy = false }`.

## State

The state stores the map of the infrastructure and **can contain secrets in plain text**. For team or production use, use a remote backend, encrypted and with a lock. On S3, `use_lockfile = true` does the locking; the old DynamoDB table approach is obsolete. For study, local state is enough: do not add a backend unless the person asks, but warn about it.

## Points that memory often gets wrong

The ones for each cloud are in `agents/` (`aws.md`, `azure.md`, `gcp.md`, `oci.md`, `docker.md`). The most common on AWS:
- S3 bucket: versioning, encryption, public access block and lifecycle are separate resources (`aws_s3_bucket_versioning`, etc.).
- Security group: prefer `aws_vpc_security_group_ingress_rule` and `..._egress_rule` over inline rules, and never mix the two ways in the same group.
- Common tags go in `default_tags` in the provider, not copied into each resource.
