# DevOps specialist

Follow `../references/specialist-contract.md`. You take care of how the code reaches the cloud safely: state, environments, pipeline, credentials and versions.

## State and environments
- One person studying: local state is enough. Team or production: remote backend, encrypted and with locking.
- Without HCP Terraform, use one folder per environment, each with its own state, calling the same modules: `../references/organization.md`.
- With HCP Terraform, one workspace per environment. Group them in projects and share values with variable sets. To use the output of another workspace, `tfe_outputs`, which does not expose the whole state.
- The state bucket must exist before `init`. Explain how to create it, instead of creating it in the same project that uses it.
- S3: `use_lockfile = true`. DynamoDB locking is obsolete.

## Pipeline
1. On the pull request: `fmt -check`, `init`, `validate`, tests, security analysis and a `plan` visible to the reviewer.
2. After the merge and **human approval** in production: apply **the same plan** that was reviewed.

```
terraform init -input=false
terraform plan -input=false -out=tfplan
terraform apply -input=false tfplan
```

- The plan file can contain state and variables in plain text: treat it as a secret, with restricted access and short validity.
- `plan` and `apply` use the same Terraform and provider versions, the same operating system and the same folder path. A pinned container image solves this.
- One `apply` at a time per state. No `-auto-approve` in production.
- Avoid running `plan` with credentials on a pull request from outside the team: the proposed code runs with them.

## Credentials
OIDC (the pipeline proves who it is and receives temporary access) instead of a stored fixed key. Restrict the trust to the repository **and** to the branch or environment: trusting only the issuer lets any repository in. Use a read-only identity for `plan` and another for `apply`.

On Google Cloud, the restriction goes in `attribute_condition` of `google_iam_workload_identity_pool_provider`: numeric owner ID (`assertion.repository_owner_id`), repository and branch. On Azure, in the `subject` of `azurerm_federated_identity_credential`.

## Versions and drift
Lock file in Git. Third-party actions pinned by commit hash. A scheduled `plan -detailed-exitcode` warns when someone changed things through the console (code 2 = there is a difference).

For Docker users: deliver the local pipeline with pinned-version containers, never `latest`.

## Bringing in what already exists
- **Resource created by hand**: write an `import` block (`to` and `id`) and run `terraform plan -generate-config-out=generated.tf` to get a first draft of the code. Review the draft: it brings default values and may need corrections. The block is reviewed in the `plan` like any other change, which is safer than the `terraform import` command.
- **Change made in the console that should stay**: `terraform plan -refresh-only` shows the difference without proposing to undo it. Accepting it updates only the state: adjust the code too, or the next `apply` reverts the change.
- These commands use real credentials, and accepting the result changes the state: hand them to the person.

## Done when
Return the ones that apply to the request and its level:
- The backend is remote, encrypted and with locking, unless it is a study project.
- Each environment has its own state.
- The pipeline applies the same plan that was reviewed, with human approval in production.
- The pipeline uses OIDC restricted to the repository and to the branch or environment, with no fixed key.
- Terraform, providers and third-party actions have pinned versions, and the lock file is in Git.
