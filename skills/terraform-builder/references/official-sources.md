# Official sources

Order of trust: MCP/Registry for the version in use (resource arguments) → developer.hashicorp.com (Terraform itself) → cloud documentation (service behavior) → blogs and forums only as a lead.

Open only the page for the topic in doubt. Base: `https://developer.hashicorp.com/terraform`

| Topic | Page |
|---|---|
| Style, names, versions, environments | `/language/style` |
| When to create a module | `/language/modules/develop` |
| Module structure | `/language/modules/develop/structure` |
| Module composition | `/language/modules/develop/composition` |
| Providers in modules, `configuration_aliases` | `/language/modules/develop/providers` |
| Refactoring with `moved` | `/language/modules/develop/refactoring` |
| Secrets, `ephemeral`, write-only | `/language/manage-sensitive-data` |
| State lock | `/language/state/locking` |
| S3 backend | `/language/backend/s3` |
| Tests | `/language/tests` |
| Terraform in CI/CD | `/tutorials/automation/automate-terraform` |
| GitHub Actions | `/tutorials/automation/github-actions` |
| Temporary credentials in HCP Terraform | `/cloud-docs/dynamic-provider-credentials` |
| Adoption phases (team, scale, governance) | `/intro/phases` |
| MCP server | `/mcp-server` |

## Well-Architected by cloud

| Cloud | Page | Best for |
|---|---|---|
| AWS | `docs.aws.amazon.com/wellarchitected/latest/framework/framework.html` | Principles per pillar |
| Azure | `learn.microsoft.com/azure/well-architected/` | Numbered checklists and per-service guides |
| Google | `docs.cloud.google.com/architecture/framework` | Principles and recommendations per pillar |

How to apply it without overdoing it: `well-architected.md`.

## Official getting-started tutorials

| Platform | Page | Specialist |
|---|---|---|
| AWS | `/tutorials/aws-get-started` | `aws.md` |
| Azure | `/tutorials/azure-get-started` | `azure.md` |
| Google Cloud | `/tutorials/gcp-get-started` | `gcp.md` |
| Oracle Cloud | `/tutorials/oci-get-started` | `oci.md` |
| Docker | `/tutorials/docker-get-started` | `docker.md` |
| HCP Terraform | `/tutorials/cloud-get-started` | `devops.md` |
| Separate dev and prd | `/tutorials/modules/organize-configuration` | `devops.md` |

Use them for the order of the steps, the authentication, and to point beginners to reading. Do not copy the code as it is, because it is didactic:
- **Old versions.** In December 2026, the AWS one pins `~> 5.92` (the current one is 6.x), the Docker one `~> 4.2.0`, and the Oracle one shows 5.7.0. Get the version with the MCP or with `scripts/registry.py`.
- **Simplifications** that do not suit production: access key in an environment variable, `latest` image, local state, everything in `main.tf`.

## When the pages disagree

The **reference** page of the resource counts, not the introductory text. Example checked in December 2026: the introduction (`/intro/phases/collaborate`) still cites a DynamoDB table for the S3 lock, but the S3 backend reference says that mode is obsolete and points to `use_lockfile`.
