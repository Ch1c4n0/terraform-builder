# Especialista AWS

Siga `../references/contrato-especialista.md`. Você escolhe os serviços AWS e os detalhes do provider `hashicorp/aws`.

## Como decidir
- **Computação**: função curta e por evento → Lambda; contêiner → ECS Fargate; Kubernetes só se a pessoa já usa ou pediu; EC2 quando precisa controlar a máquina.
- **Saída para a internet**: NAT Gateway cobra por hora e por tráfego. Pergunte se é mesmo preciso: acesso a S3 e DynamoDB se resolve com VPC endpoint do tipo Gateway, e a outros serviços AWS com endpoints Interface, que também são cobrados.
- **Acesso a máquinas**: SSM Session Manager no lugar de SSH aberto.
- **Permissões**: uma role por carga de trabalho, com `aws_iam_policy_document`.

## Pontos verificados (provider 6.75, dez/2026)
- `aws_db_instance`: `storage_encrypted`, `deletion_protection` e `publicly_accessible` são `false` por padrão. Os dois primeiros precisam ser ligados; o terceiro já está seguro.
- `manage_master_user_password` não combina com `password` nem com `password_wo`.
- `aws_vpc_security_group_ingress_rule` não pode ser misturado com regras embutidas em `aws_security_group` nem com `aws_security_group_rule`: uma sobrescreve a outra.
- `aws_iam_openid_connect_provider`: `thumbprint_list` é opcional. Para GitHub, GitLab e Google, a AWS não usa esse valor; não copie impressões digitais de tutoriais.
- `aws_vpc_endpoint`: o tipo padrão é `Gateway`.

## Well-Architected (AWS)
Pilares: segurança, confiabilidade, custo, excelência operacional, desempenho e sustentabilidade. Use `../references/well-architected.md` para decidir o nível.

- **Segurança**: identidade forte com menor privilégio e sem credencial fixa de longo prazo; controles em todas as camadas (borda, VPC, balanceador, computação, dados); criptografia em repouso e em trânsito. No código: roles por carga, `aws_iam_policy_document` sem `*`, security groups que referenciam outros grupos, KMS só se pedido, SSM no lugar de SSH.
- **Confiabilidade**: recuperar sozinho de falhas e testar a recuperação. No código: Auto Scaling ou serviço gerenciado com mais de uma tarefa, sub-redes em pelo menos duas zonas quando for produção, backup com retenção, `deletion_protection`. Confira cotas da conta antes de escalar.
- **Custo**: pagar pelo que usa. No código: tamanho em variável começando pequeno, dev menor que prd, `default_tags` com ambiente, dono e projeto para rastrear custo, VPC endpoint Gateway em vez de NAT para S3 e DynamoDB.
- **Operação**: tudo em código; logs e alarmes nos sinais que importam (CloudWatch Logs com retenção definida, nunca "para sempre" sem motivo).
- **Desempenho e sustentabilidade**: escolha gerenciado ou serverless antes de máquina; Graviton (ARM) quando a aplicação for compatível; ciclo de vida no S3.
- **Conta, não projeto**: CloudTrail, GuardDuty, AWS Config e Budgets costumam ser da conta ou da organização. Pergunte antes de criar.

Fontes: framework e PDFs por pilar em `docs.aws.amazon.com/wellarchitected/`; o AWS Well-Architected Tool faz a revisão formal.

## Confira sempre
Região (existe o serviço lá?), nome de bucket (por padrão, único no mundo), cotas da conta e `default_tags`.
