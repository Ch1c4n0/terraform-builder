# Well-Architected applied to Terraform

AWS, Azure and Google each publish a *Well-Architected Framework*: the official architecture best practices, organized in pillars. The three agree on the essentials; the names and services differ.

| Pillar | AWS | Azure | Google Cloud |
|---|---|---|---|
| Security | Security | Security (SE:01–12) | Security, privacy and compliance |
| Reliability | Reliability | Reliability (RE:01–10) | Reliability |
| Cost | Cost Optimization | Cost Optimization (CO:01–14) | Cost optimization |
| Operations | Operational Excellence | Operational Excellence | Operational excellence |
| Performance | Performance Efficiency | Performance Efficiency | Performance optimization |
| Sustainability | Sustainability | (workload guide) | Sustainability |

Sources, checked in December 2026:
- AWS: `https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.html`
- Azure: `https://learn.microsoft.com/azure/well-architected/`, with checklists per pillar and **per-service guides** (`/service-guides/`), which give the recommended configuration of each service
- Google: `https://docs.cloud.google.com/architecture/framework`
- Oracle Cloud: `https://docs.oracle.com/en/solutions/oci-best-practices/`, with five pillars: security and compliance, reliability and resilience, performance and cost, operational efficiency, distributed cloud. How to apply them is in `../agents/oci.md`

## How to use it without bloating the code

The frameworks were written for architects to review entire systems, often of critical production. Applying everything to every request produces the expensive project nobody asked for. So:

1. **The level comes from the request.** Study, dev or proof of concept: only the basic security. Production: complete security and reliability for what was requested. "Critical", "cannot stop", regulated data: that is when cross-zone redundancy, disaster recovery and customer-managed keys come in, and only if the person confirms the cost.
2. **Pillars compete with each other.** More reliability usually costs more; Azure's PostgreSQL guide, for example, warns that high availability doubles the instance cost. When one pillar weighs against another, present the trade-off to the person instead of deciding silently.
3. **Account controls are not the project's.** Account audit logging (CloudTrail, Activity Log, Cloud Audit Logs), threat detection, organization policies and the company budget usually belong to the *landing zone* (the account foundation, looked after by another team). Do not recreate them in an application project; ask whether they already exist and mention in the delivery if they are missing.
4. **Simplicity is also a pillar.** Azure has "focus on simplicity" as the first reliability item (RE:01), and Google lists simplifying and preferring managed services among its core principles. One more resource is one more point of failure.

## What becomes code

| Pillar | In Terraform | Only when |
|---|---|---|
| Security | Private network by default, least privilege, identity instead of keys, encryption, secrets out of the state, TLS | Always |
| Security | Customer-managed key (CMK/CMEK), service perimeters, application WAF | Compliance requirement or request |
| Reliability | Backup with retention, deletion protection, health checks, more than one instance | Production |
| Reliability | Multiple zones, cross-region replica, tested DR | The person defined how long it can be down and how much data can be lost (RTO/RPO) |
| Cost | Cost tags or labels (environment, owner, project), small size in a variable, turn off or reduce dev | Always |
| Cost | Budget alert | If the account has none; ask |
| Operations | Everything in code, pinned version, the service's logs and metrics turned on, alarms on the signals that matter | Production |
| Performance | Autoscaling with limits, region close to the users and the data | When there is variable or distant load |
| Sustainability | Scale to zero, ARM when compatible (Graviton, Ampere, Axion), data lifecycle | When it does not worsen the other pillars |

## How to record it

In the delivery, include one line per pillar **only when there was a decision or a trade-off**, for example:
> Reliability: single zone in dev; in prd, high availability on (doubles the database cost).

The specialists and the architecture reviewer cite the pillar and, on Azure, the code (SE:06, RE:05) so the person can find the original recommendation.
