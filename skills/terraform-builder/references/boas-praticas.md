# Código enxuto e idiomático

## Regra do enxuto

Cada bloco precisa responder "qual parte do pedido isto atende?". Segurança básica e o que o recurso exige para funcionar contam como pedido; "talvez um dia precise" não conta.

- **Variável** só para o que muda entre ambientes ou o que a pessoa vai querer escolher. Valor fixo fica fixo.
- **Local** quando a expressão se repete ou ganha clareza com um nome.
- **Output** só para o que alguém vai usar.
- **Módulo próprio** quando o conjunto será usado mais de uma vez. Se o melhor nome para ele é o do recurso principal, use o recurso direto.
- **Não repita valores padrão** do provider. Exceção: quando deixam explícita uma decisão de segurança.
- **Não crie ambientes** dev/prd se só um foi pedido. Se fizer sentido, ofereça na entrega.
- **Comentário** explica o porquê, nunca repete o código.
- `depends_on` só quando não existe referência entre os recursos. A referência já cria a ordem.

Enxuto não é compactado: expressão aninhada difícil de ler é pior que três linhas claras.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `terraform.tf` | só em módulo reutilizável: `required_version`, `required_providers` |
| `backend.tf` | onde fica o state, se for remoto |
| `vpc.tf`, `s3.tf`, `rds.tf`... | um por recurso principal, com o que o configura. Vale também num pedido pequeno |
| `main.tf` | **só** o provider: bloco `terraform` (`required_version`, `required_providers`) e `provider` (só no projeto raiz; módulo reutilizável não tem `main.tf`) |
| `app.tf`... | chamada de módulo, um arquivo por módulo, com o nome dele |
| `variables.tf`, `outputs.tf` | em ordem alfabética, só se houver conteúdo |

Pastas por ambiente e os scripts que criam essa estrutura estão em `organizacao.md`. O `.gitignore` sai de `assets/gitignore`; o `.terraform.lock.hcl` **deve** ir para o Git.

## Versões

```hcl
terraform {
  required_version = "~> X.Y"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> X.Y"
    }
  }
}
```

Troque `X.Y` pelo resultado da pesquisa. `~> 6.2` aceita 6.3, mas não 7.0. Num projeto raiz, o lock file garante a versão exata. Num módulo reutilizável, declare a versão mínima que tem os recursos usados (`>= X.Y`), para não conflitar com quem o chama.

## Nomes e ordem

- `snake_case`, substantivo, sem repetir o tipo: `aws_instance.web`, não `aws_instance.web_instance`. Recurso único do tipo: `this` ou `main`.
- No bloco: `count`/`for_each`, argumentos, blocos internos, `lifecycle`, `depends_on`.
- Variável: `type` e `description` sempre, com tipo específico (`object({...})`, não `any`); depois `default`, `sensitive`, `validation`.

```hcl
variable "environment" {
  type        = string
  description = "Nome do ambiente, usado em tags e nomes."

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "Use dev ou prod."
  }
}
```

## count ou for_each

- `for_each` para uma lista de coisas com nome. Remover um item não afeta os outros.
- `count` para ligar/desligar (`count = var.enabled ? 1 : 0`) ou cópias idênticas. Com `count` sobre lista, remover o primeiro item desloca os índices e pode **recriar** os demais.

## Refatorar sem destruir

Renomear um recurso, mover para módulo ou trocar `count` por `for_each` faz o Terraform planejar destruir e recriar. Evite com um bloco `moved` para cada endereço:

```hcl
moved {
  from = aws_s3_bucket.logs[0]
  to   = aws_s3_bucket.logs["app"]
}
```

Só dá para escrever o `moved` sabendo o endereço antigo. Na entrega, peça que a pessoa confira no `plan` se aparece `0 to destroy`.

Para parar de gerenciar algo sem apagar, use `removed` com `lifecycle { destroy = false }`.

## State

O state guarda o mapa da infraestrutura e **pode conter segredos em texto puro**. Para uso em equipe ou produção, backend remoto, criptografado e com trava. No S3, `use_lockfile = true` faz a trava e a tabela DynamoDB, o jeito antigo, está obsoleta. Para estudo, state local basta: não acrescente backend sem a pessoa pedir, mas avise.

## Pontos que a memória costuma errar

Os de cada nuvem estão em `agents/` (`aws.md`, `azure.md`, `gcp.md`, `oci.md`, `docker.md`). Os mais comuns na AWS:
- Bucket S3: versionamento, criptografia, bloqueio público e lifecycle são recursos separados (`aws_s3_bucket_versioning` etc.).
- Security group: prefira `aws_vpc_security_group_ingress_rule` e `..._egress_rule` a regras embutidas, e nunca misture os dois jeitos no mesmo grupo.
- Tags comuns vão em `default_tags` no provider, não copiadas em cada recurso.
