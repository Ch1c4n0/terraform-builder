# Fontes oficiais

Ordem de confiança: MCP/Registry na versão usada (argumentos de recursos) → developer.hashicorp.com (Terraform em si) → documentação da nuvem (comportamento do serviço) → blogs e fóruns só como pista.

Abra só a página do assunto em dúvida. Base: `https://developer.hashicorp.com/terraform`

| Assunto | Página |
|---|---|
| Estilo, nomes, versões, ambientes | `/language/style` |
| Quando criar módulo | `/language/modules/develop` |
| Estrutura de módulo | `/language/modules/develop/structure` |
| Composição de módulos | `/language/modules/develop/composition` |
| Providers em módulos, `configuration_aliases` | `/language/modules/develop/providers` |
| Refatorar com `moved` | `/language/modules/develop/refactoring` |
| Segredos, `ephemeral`, write-only | `/language/manage-sensitive-data` |
| Trava do state | `/language/state/locking` |
| Backend S3 | `/language/backend/s3` |
| Testes | `/language/tests` |
| Terraform em CI/CD | `/tutorials/automation/automate-terraform` |
| GitHub Actions | `/tutorials/automation/github-actions` |
| Credenciais temporárias no HCP Terraform | `/cloud-docs/dynamic-provider-credentials` |
| Fases de adoção (time, escala, governança) | `/intro/phases` |
| Servidor MCP | `/mcp-server` |

## Well-Architected por nuvem

| Nuvem | Página | Melhor para |
|---|---|---|
| AWS | `docs.aws.amazon.com/wellarchitected/latest/framework/framework.html` | Princípios por pilar |
| Azure | `learn.microsoft.com/azure/well-architected/` | Checklists numerados e guias por serviço |
| Google | `docs.cloud.google.com/architecture/framework` | Princípios e recomendações por pilar |

Como aplicar sem exagero: `well-architected.md`.

## Tutoriais oficiais de início

| Plataforma | Página | Especialista |
|---|---|---|
| AWS | `/tutorials/aws-get-started` | `aws.md` |
| Azure | `/tutorials/azure-get-started` | `azure.md` |
| Google Cloud | `/tutorials/gcp-get-started` | `gcp.md` |
| Oracle Cloud | `/tutorials/oci-get-started` | `oci.md` |
| Docker | `/tutorials/docker-get-started` | `docker.md` |
| HCP Terraform | `/tutorials/cloud-get-started` | `devops.md` |
| Separar dev e prd | `/tutorials/modules/organize-configuration` | `devops.md` |

Use-os para a ordem dos passos, a autenticação e para indicar leitura a quem está começando. Não copie o código como está, porque ele é didático:
- **Versões antigas.** Em dezembro de 2026, o da AWS fixa `~> 5.92` (a atual é 6.x), o do Docker `~> 4.2.0` e o da Oracle mostra a 5.7.0. Pegue a versão com o MCP ou com `scripts/registry.py`.
- **Simplificações** que não servem para produção: chave de acesso em variável de ambiente, imagem `latest`, state local, tudo no `main.tf`.

## Quando as páginas discordam

Vale a página de **referência** do recurso, não o texto introdutório. Exemplo conferido em dezembro de 2026: a introdução (`/intro/phases/collaborate`) ainda cita tabela DynamoDB para a trava no S3, mas a referência do backend S3 diz que esse modo está obsoleto e indica `use_lockfile`.
