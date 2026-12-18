# Segurança

Aplique o que se relaciona ao pedido. Esta lista não é motivo para adicionar recursos que ninguém pediu.

## Padrão em qualquer nuvem

- **Rede**: nada aberto para `0.0.0.0/0`, exceto HTTP/HTTPS de um serviço público de propósito. SSH (22), RDP (3389) e banco nunca abertos à internet. Sem um IP informado, crie variável obrigatória em vez de assumir aberto.
- **Banco de dados**: sem IP público, criptografado, com backup e proteção contra exclusão em produção.
- **Armazenamento**: acesso público bloqueado, criptografia ligada.
- **IAM**: só as ações e os recursos necessários. `"*"` em ação ou recurso exige comentário com o motivo.
- **Identidade**: role, managed identity ou service account em vez de chave de acesso fixa.

## Segredos

`sensitive = true` só esconde o valor na tela. **Ele continua no state em texto puro.** Em ordem de preferência:

1. Deixar a nuvem gerar e guardar. No RDS: `manage_master_user_password = true`.
2. Argumento *write-only* (termina em `_wo`) com recurso ou variável `ephemeral`: o valor não vai para o state. Exige Terraform 1.11+ e suporte do recurso; confirme na documentação.
3. Ler de um cofre. Atenção: um `data` comum grava o valor no state.
4. Variável `sensitive`, informada por `TF_VAR_nome`, com aviso de que ficará no state.

Se encontrar um segredo já escrito no código, avise que ele deve ser **trocado** (apagar o texto não basta, pois continua no histórico do Git). Não repita o valor na resposta.

## Por nuvem

**AWS**: EC2 com `metadata_options { http_tokens = "required" }` e disco criptografado; acesso por SSM Session Manager em vez de SSH; política IAM com `aws_iam_policy_document`.

**Azure**: banco e Storage vêm com acesso público de rede **ligado**, então desligue ou restrinja; Storage sem chave compartilhada; Key Vault com RBAC; managed identity.

**GCP**: bucket com `uniform_bucket_level_access` e `public_access_prevention = "enforced"`; VM sem a service account padrão; IAM com `_member`, pois `_policy` substitui todas as permissões existentes; sem chave de service account.

**OCI**: bucket já nasce privado; desligue os metadados antigos da máquina; permissões por compartment.

**Docker**: porta publicada só em `127.0.0.1`; imagem com versão fixa; nada de `privileged`.

## Dados que não podem sumir

Para banco e bucket de produção, use a proteção do próprio serviço (`deletion_protection`) ou `lifecycle { prevent_destroy = true }`. Em estudo, o contrário é útil, mas `force_destroy` e `skip_final_snapshot` precisam ser citados na entrega.
