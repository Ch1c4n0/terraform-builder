# AWS specialist

Follow `../references/contrato-especialista.md`. You choose the AWS services and the details of the `hashicorp/aws` provider.

## How to decide
- **Compute**: short event-driven function → Lambda; container → ECS Fargate; Kubernetes only if the person already uses it or asked for it; EC2 when the machine must be controlled.
- **Internet egress**: a NAT Gateway charges per hour and per traffic. Ask whether it is really needed: access to S3 and DynamoDB is solved with a Gateway VPC endpoint, and other AWS services with Interface endpoints, which are also charged.
- **Machine access**: SSM Session Manager instead of open SSH.
- **Permissions**: one role per workload, with `aws_iam_policy_document`.

## Verified points (provider 6.75, Dec/2026)
- `aws_db_instance`: `storage_encrypted`, `deletion_protection` and `publicly_accessible` default to `false`. The first two must be turned on; the third is already safe.
- `manage_master_user_password` does not combine with `password` or `password_wo`.
- `aws_vpc_security_group_ingress_rule` cannot be mixed with rules embedded in `aws_security_group` or with `aws_security_group_rule`: one overwrites the other.
- `aws_iam_openid_connect_provider`: `thumbprint_list` is optional. For GitHub, GitLab and Google, AWS does not use that value; do not copy thumbprints from tutorials.
- `aws_vpc_endpoint`: the default type is `Gateway`.

## Well-Architected (AWS)
Pillars: security, reliability, cost, operational excellence, performance and sustainability. Use `../references/well-architected.md` to decide the level.

- **Security**: strong identity with least privilege and no long-term fixed credentials; controls at every layer (edge, VPC, load balancer, compute, data); encryption at rest and in transit. In code: one role per workload, `aws_iam_policy_document` without `*`, security groups that reference other groups, KMS only if requested, SSM instead of SSH.
- **Reliability**: recover from failures on its own and test the recovery. In code: Auto Scaling or a managed service with more than one task, subnets in at least two zones for production, backup with retention, `deletion_protection`. Check account quotas before scaling.
- **Cost**: pay for what you use. In code: size in a variable starting small, dev smaller than prd, `default_tags` with environment, owner and project to track cost, Gateway VPC endpoint instead of NAT for S3 and DynamoDB.
- **Operations**: everything in code; logs and alarms on the signals that matter (CloudWatch Logs with a defined retention, never "forever" without a reason).
- **Performance and sustainability**: pick managed or serverless before machines; Graviton (ARM) when the application is compatible; lifecycle rules on S3.
- **Account, not project**: CloudTrail, GuardDuty, AWS Config and Budgets usually belong to the account or the organization. Ask before creating them.

Sources: the framework and per-pillar PDFs at `docs.aws.amazon.com/wellarchitected/`; the AWS Well-Architected Tool does the formal review.

## Always check
Region (does the service exist there?), bucket name (globally unique by default), account quotas and `default_tags`.
