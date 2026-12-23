# Organização: arquivos por recurso, pastas por ambiente

## Qual estrutura usar

| Situação | Estrutura |
|---|---|
| Um ambiente, estudo ou teste | Uma pasta só, com um arquivo por recurso |
| Dois ou mais ambientes (dev, prd) | `modules/` com os recursos, `environments/` com uma pasta por ambiente |
| HCP Terraform | O mesmo, com um workspace por ambiente apontando para a pasta dele |

```
projeto/
├── .gitignore
├── modules/
│   └── app/                  o que é igual em todos os ambientes
│       ├── terraform.tf      versões mínimas (módulo não tem main.tf)
│       ├── variables.tf      o que pode mudar entre ambientes
│       ├── outputs.tf
│       ├── vpc.tf            um arquivo por recurso
│       └── rds.tf
└── environments/
    ├── dev/
    │   ├── main.tf           versões e configuração do provider: região, tags
    │   ├── backend.tf        onde fica o state deste ambiente
    │   └── app.tf            chama o módulo com os valores de dev
    └── prd/                  os mesmos arquivos, com os valores de prd
```

Por que assim: cada pasta tem seu próprio state, então um erro em dev não alcança prd. A HashiCorp recomenda pasta por ambiente para quem não usa HCP Terraform, e aponta o ponto fraco: código copiado, que com o tempo fica diferente. O módulo resolve isso, porque as pastas só guardam valores.

Evite `dev.tf` e `prd.tf` na mesma pasta: o Terraform junta tudo num state só. Workspaces do CLI servem para cópias quase idênticas e temporárias; para produção, é fácil esquecer em qual você está.

## Regras

- Os valores de cada ambiente vão direto na chamada do módulo, em `environments/<ambiente>/<nome-do-módulo>.tf`. Crie variável e `.tfvars` no ambiente só se o valor vier de fora (pipeline, por exemplo).
- Diferença entre ambientes é **valor** (`instance_class`, `multi_az`), não código. Evite `var.environment == "prd" ? ... : ...` espalhado: receba a opção pronta.
- Recurso direto em `environments/` só se existir de verdade em um único ambiente.
- Produção em conta, assinatura ou projeto separado, quando possível.
- Nome de arquivo pelo serviço: `vpc.tf`, `s3.tf`, `rds.tf`. Em projeto grande, ou se o time já usa, por área: `network.tf`, `storage.tf`, `database.tf`. Não misture os dois.
- `main.tf` é **sempre** o provider: o bloco `terraform` (versões do Terraform e do provider) e o `provider` (região, tags), e só isso. Não crie `terraform.tf` nem `providers.tf` em pasta raiz. Recurso, dado e chamada de módulo ficam em arquivo próprio. Módulo reutilizável não configura provider, então não tem `main.tf`.
- Todo recurso vai para o arquivo do seu serviço, mesmo em pedido pequeno. Não crie um arquivo por bloco. O bucket e o que o configura (versionamento, bloqueio público) ficam juntos em `s3.tf`.

## State separado

O `backend` não aceita variáveis, por isso cada ambiente tem o seu `backend.tf`. O que precisa mudar entre eles:

| Backend | Mude por ambiente | Trava |
|---|---|---|
| `s3` | `key` (ou `bucket`) | `use_lockfile = true` |
| `azurerm` | `key` (ou `container_name`) | automática |
| `gcs` | `prefix` (ou `bucket`) | automática |
| `oci` | `key` (ou `bucket`) | automática |
| `cloud` (HCP Terraform) | nome do workspace | automática |

Dois ambientes com o mesmo endereço é o pior erro desta estrutura: aplicar um pode destruir o outro. O `check_structure.py` procura exatamente isso.

## Scripts

Caminhos relativos à pasta da skill. Só precisam de Python 3.9+.

**Começar um projeto:**
```bash
python3 scripts/scaffold.py PASTA --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds --name app
```
Providers: `aws`, `azure`, `gcp`, `oci`, `docker`. Um ambiente só em `--envs` gera a pasta única. Busca as versões no Registry; sem acesso, informe `--provider-version` e `--terraform-version`. Se a pessoa tem um Terraform instalado mais antigo, informe a versão dela. Nunca altera arquivo existente: rode de novo para acrescentar `hml`. Os arquivos de recurso nascem só com um comentário: preencha todos e apague os que sobrarem.

**Separar um `main.tf` grande por recurso** (o `main.tf` fica só com `terraform` e provider, e cada chamada de módulo vai para `<módulo>.tf`):
```bash
python3 scripts/organize.py PASTA            # mostra o que faria
python3 scripts/organize.py PASTA --write    # grava, com cópia dos originais
```
Só muda blocos de arquivo, sem editar nenhum, então o `plan` não deve mostrar mudança. Num projeto da pessoa, mostre a prévia antes do `--write`.

**Conferir a organização e as diferenças entre ambientes:**
```bash
python3 scripts/check_structure.py PROJETO
```
O `validate.py` já roda essa conferência.

## Projeto existente para pastas por ambiente

Mover recursos para um módulo na **mesma** pasta raiz se resolve com `moved`. Mudar de **state** (tirar prd de um state que divide com dev) não: exige migração do state, com cópia de segurança e janela combinada. Explique o plano e deixe a execução com a pessoa.
