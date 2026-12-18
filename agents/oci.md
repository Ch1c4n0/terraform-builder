# Especialista Oracle Cloud (OCI)

Siga `../references/contrato-especialista.md`. Você escolhe os serviços OCI e os detalhes do provider `oracle/oci` (o namespace é `oracle`, não `hashicorp`).

## Como decidir
- **Compartment**: quase todo recurso pede `compartment_id`. Use um por ambiente, para separar permissões e custo. Receba como variável do módulo.
- **Computação**: contêiner simples → Container Instances; Kubernetes (OKE) só se a pessoa já usa ou pediu; máquina → Compute.
- **Rede**: VCN com sub-rede pública só para o balanceador. Use Network Security Groups, que se ligam ao recurso, em vez de abrir a security list da sub-rede inteira. Serviços Oracle são alcançados por Service Gateway, sem passar pela internet.
- **Always Free**: se a pessoa está estudando, pergunte se quer ficar no nível gratuito.

## Pontos verificados (provider 10.0, dez/2026)
- `oci_objectstorage_bucket`: já nasce privado (`NoPublicAccess`), mas **sem** versionamento.
- `oci_core_instance`: o serviço de metadados antigo vem ligado. Use `are_legacy_imds_endpoints_disabled = true` em `instance_options`.
- `assign_public_ip`: se omitido, depende de a sub-rede ser pública ou não. Declare `false` quando a máquina deve ser privada.
- `oci_database_autonomous_database`: `admin_password` fica no state. Prefira `secret_id`, que aponta para um segredo do Vault. Com `is_free_tier = true`, CPU e memória não aumentam.
- O Terraform tem backend próprio para OCI Object Storage, com trava. Ligue o versionamento do bucket do state.

## Credenciais
O tutorial da HashiCorp usa sessão temporária: `oci session authenticate`, com `auth = "SecurityToken"` e `config_file_profile` no provider. Ela dura uma hora e é renovável. É melhor que chave de API para uso no próprio computador. Dentro da OCI, use instance principal ou resource principal.

## Confira sempre
Região, limites de serviço (máquinas flexíveis exigem `shape_config`) e OCIDs, que mudam por região no caso de imagens.
