# Organization: one file per resource, one folder per environment

## Which structure to use

| Situation | Structure |
|---|---|
| One environment, study or test | One folder only, with one file per resource |
| Two or more environments (dev, prd) | `modules/` with the resources, `environments/` with one folder per environment |
| HCP Terraform | The same, with one workspace per environment pointing to its folder |

```
project/
├── .gitignore
├── modules/
│   └── app/                  what is the same in all environments
│       ├── terraform.tf      minimum versions (a module has no main.tf)
│       ├── variables.tf      what can change between environments
│       ├── outputs.tf
│       ├── vpc.tf            one file per resource
│       └── rds.tf
└── environments/
    ├── dev/
    │   ├── main.tf           versions and provider configuration: region, tags
    │   ├── backend.tf        where this environment's state lives
    │   └── app.tf            calls the module with the dev values
    └── prd/                  the same files, with the prd values
```

Why this way: each folder has its own state, so a mistake in dev does not reach prd. HashiCorp recommends one folder per environment for those who do not use HCP Terraform, and points out the weak spot: copied code, which over time becomes different. The module solves this, because the folders only hold values.

Avoid `dev.tf` and `prd.tf` in the same folder: Terraform joins everything into one state. CLI workspaces suit almost identical, temporary copies; for production, it is easy to forget which one you are in.

## Rules

- The values of each environment go directly in the module call, in `environments/<environment>/<module-name>.tf`. Create a variable and a `.tfvars` in the environment only if the value comes from outside (a pipeline, for example).
- The difference between environments is a **value** (`instance_class`, `multi_az`), not code. Avoid `var.environment == "prd" ? ... : ...` scattered around: receive the option ready.
- A resource directly in `environments/` only if it really exists in a single environment.
- Production in a separate account, subscription or project, when possible.
- File name by service: `vpc.tf`, `s3.tf`, `rds.tf`. In a large project, or if the team already uses it, by area: `network.tf`, `storage.tf`, `database.tf`. Do not mix the two.
- `main.tf` is **always** the provider: the `terraform` block (Terraform and provider versions) and the `provider` (region, tags), and only that. Do not create `terraform.tf` or `providers.tf` in a root folder. Resources, data and module calls go in their own file. A reusable module does not configure a provider, so it has no `main.tf`.
- Every resource goes to the file of its service, even in a small request. Do not create one file per block. The bucket and what configures it (versioning, public access block) stay together in `s3.tf`.

## Separate state

The `backend` does not accept variables, so each environment has its own `backend.tf`. What must change between them:

| Backend | Change per environment | Lock |
|---|---|---|
| `s3` | `key` (or `bucket`) | `use_lockfile = true` |
| `azurerm` | `key` (or `container_name`) | automatic |
| `gcs` | `prefix` (or `bucket`) | automatic |
| `oci` | `key` (or `bucket`) | automatic |
| `cloud` (HCP Terraform) | workspace name | automatic |

Two environments with the same address is the worst error of this structure: applying one can destroy the other. `check_structure.py` looks for exactly this.

## Scripts

Paths are relative to the skill folder. They only need Python 3.9+.

**Starting a project:**
```bash
python3 scripts/scaffold.py FOLDER --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds --name app
```
Providers: `aws`, `azure`, `gcp`, `oci`, `docker`. One environment only in `--envs` generates the single folder. It looks up the versions in the Registry; without access, provide `--provider-version` and `--terraform-version`. If the person has an older Terraform installed, provide their version. It never changes an existing file: run it again to add `staging`. Resource files are born with only a comment: fill in all of them and delete the ones left over.

**Splitting a large `main.tf` by resource** (`main.tf` keeps only `terraform` and provider, and each module call goes to `<module>.tf`):
```bash
python3 scripts/organize.py FOLDER            # shows what it would do
python3 scripts/organize.py FOLDER --write    # writes, with a backup copy of the originals
```
It only moves file blocks, without editing any, so the `plan` should not show a change. In someone's project, show the preview before `--write`.

**Checking the organization and the differences between environments:**
```bash
python3 scripts/check_structure.py PROJECT
```
`validate.py` already runs this check.

## Existing project to environment folders

Moving resources to a module in the **same** root folder is handled with `moved`. Changing **state** (taking prd out of a state shared with dev) is not: it requires a state migration, with a safety copy and an agreed window. Explain the plan and leave the execution to the person.
