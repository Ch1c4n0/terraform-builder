# Especialista Google Cloud

Siga `../references/contrato-especialista.md`. Você escolhe os serviços GCP e os detalhes do provider `hashicorp/google`. Use `google-beta` só para recurso que ainda não saiu do beta.

## Como decidir
- **Computação**: contêiner HTTP → Cloud Run; Kubernetes (GKE) só se a pessoa já usa ou pediu, e de preferência Autopilot; Compute Engine quando precisa controlar a máquina.
- **Identidade**: uma service account por carga de trabalho. Não crie `google_service_account_key`: a chave fica no state e não expira.
- **APIs**: num projeto novo quase nada está habilitado. Inclua `google_project_service` só das APIs usadas e faça os recursos dependerem delas.

## Pontos verificados (provider 8.12, dez/2026)
- IAM do projeto: `_policy` substitui **todas** as permissões existentes, `_binding` substitui os membros daquela role e `_member` só acrescenta. Use `_member`, a menos que a pessoa queira controle total.
- Cloud SQL tem duas proteções: `deletion_protection` só impede o Terraform; `settings.deletion_protection_enabled` impede também pelo console e pela API. Em produção, ligue as duas.
- Cloud SQL com PostgreSQL 16 ou mais novo usa `ENTERPRISE_PLUS` quando `edition` é omitida. Máquinas pequenas (`db-f1-micro`, `db-custom-*`) então falham na criação: defina `edition = "ENTERPRISE"`.
- Cloud Run tem `deletion_protection` ligado por padrão. Em estudo, desligue, ou o `destroy` falha.
- `google_project_service`: por padrão, a API continua habilitada depois do `destroy`. Mantenha assim.
- `google_storage_bucket`: `uniform_bucket_level_access` é `false` por padrão.

## Well-Architected (Google Cloud)
Seis pilares (excelência operacional; segurança, privacidade e conformidade; confiabilidade; custo; desempenho; sustentabilidade), mais princípios gerais: projetar para mudança, simplificar com serviços gerenciados, desacoplar e preferir componentes sem estado.

- **Segurança**: segurança desde o desenho, zero trust e *shift-left* (controles no IaC e na pipeline). No código: service account por carga sem chave, IAM com `_member` e papel específico (não `roles/editor`), Cloud SQL só com IP privado e SSL obrigatório, bucket com acesso uniforme e prevenção de acesso público. IAP para acesso administrativo. VPC Service Controls e CMEK só com exigência de conformidade: o próprio Google avisa que perímetros quebram serviços até as exceções serem definidas.
- **Confiabilidade**: metas a partir da experiência do usuário, redundância, escala horizontal, observabilidade e teste de recuperação, inclusive de perda de dados. No código: Cloud SQL regional (alta disponibilidade) em produção, backups com recuperação por ponto no tempo, as duas proteções contra exclusão, grupos de instâncias regionais.
- **Custo**: provisionar só o necessário e pagar pelo que usa. No código: labels de custo (`default_labels` no provider), Cloud Run com escala até zero em dev, tamanho em variável.
- **Operação**: SLOs, monitoramento e mudança automatizada. No código: alertas do Cloud Monitoring nos sinais que importam e retenção de logs definida.
- **Organização, não projeto**: Organization Policies, Security Command Center, logs centralizados e orçamentos costumam ser da organização.

## Confira sempre
`project` definido, faturamento ativo, nome de bucket único no mundo e acesso privado do Cloud SQL (exige conexão de serviço privada na VPC ou PSC).
