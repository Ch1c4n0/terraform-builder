# Pesquisa com o Terraform MCP Server

Os nomes das ferramentas podem aparecer com prefixo, por exemplo `mcp__terraform__search_provider_docs`.

## Ordem das consultas

1. `get_latest_provider_version`: descobre a versão atual. Se o projeto já fixa uma versão, pesquise nela, não na última.
2. `get_provider_capabilities`: visão geral do que o provider oferece. Só se você não souber qual recurso usar.
3. `search_provider_docs`: acha a página e devolve o `provider_doc_id`. Passe:
   - `provider_name` (ex.: `aws`) e `provider_namespace` (ex.: `hashicorp`)
   - `service_slug`: uma palavra (ex.: `s3`, `rds`)
   - `provider_document_type`: `resources`, `data-sources`, `functions`, `guides`, `overview`, `actions` ou `list-resources`
   - `provider_version`: opcional
4. `get_provider_details`: lê a página com o `provider_doc_id` do passo 3. Não invente esse ID.

Na página, confira: argumentos obrigatórios, valores padrão, o que está *deprecated*, o que força recriação e se existe argumento *write-only* para segredos.

## Módulos prontos

`search_modules` → `get_module_details` → `get_latest_module_version`.

Um módulo público compensa quando substitui muito código que você teria de manter, como uma VPC completa ou um EKS. Para um ou dois recursos, escreva os recursos direto. Prefira publicadores conhecidos, com manutenção recente, e fixe a versão.

Com registry privado (`search_private_modules`, `search_private_providers`), procure lá primeiro: a empresa costuma ter padrões próprios.

## Políticas

`search_policies` → `get_policy_details`, só se a pessoa usa Sentinel ou pediu conformidade (CIS, por exemplo).

## Sem o MCP

Não trave. Em ordem:
1. O script da skill, que consulta o mesmo Registry:
   ```bash
   python3 scripts/registry.py version aws
   python3 scripts/registry.py docs aws s3_bucket
   python3 scripts/registry.py docs aws ami --type data-sources
   ```
   Aceita `aws`, `azure`, `gcp`, `oci`, `docker` ou o endereço completo (`cloudflare/cloudflare`). As páginas são longas: se a saída vier cortada, filtre pelo argumento que procura.
2. Documentação do provider no Terraform Registry, por busca na web. Outros endereços em `fontes-oficiais.md`.
3. Com o provider já baixado pelo `init`, o schema exato vem de `terraform providers schema -json`. A saída é enorme: filtre só o recurso desejado.
4. Sua memória, deixando a validação encontrar os erros. Diga na entrega que a documentação não foi consultada.

Sugira uma vez a instalação (exige Docker aberto):

```bash
claude mcp add terraform -s user -t stdio -- docker run -i --rm hashicorp/terraform-mcp-server
```
