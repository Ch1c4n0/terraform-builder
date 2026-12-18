<div align="center">

[![English](https://img.shields.io/badge/lang-English-blue?style=for-the-badge)](README.md)
[![Português](https://img.shields.io/badge/idioma-Português-green?style=for-the-badge)](README.pt-BR.md)

# terraform-builder

**Uma skill para o Claude que escreve Terraform enxuto, seguro e validado, com um time de agentes especialistas.**

</div>

---

## O que faz

A `terraform-builder` ensina o Claude (Claude Code ou o app Claude) a criar, revisar, corrigir e refatorar código Terraform/OpenTofu. O objetivo é **o menor código que resolve o seu pedido**, correto para a versão atual do provider e conferido por ferramentas reais antes de chegar até você.

Ela ataca os dois problemas mais comuns do Terraform gerado por IA:

- **Argumentos inventados ou antigos.** A skill consulta a documentação do provider (pelo [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server) ou pelo Terraform Registry) antes de escrever.
- **Excesso.** Cada bloco precisa responder a uma pergunta: qual parte do pedido ele atende? Nada de variáveis sem uso, módulos com um recurso só ou recursos que ninguém pediu.

O que você recebe:

| | |
|---|---|
| ✅ **Validação** | `fmt`, `init`, `validate`, `terraform test`, TFLint e Trivy, com as ferramentas instaladas ou pelo Docker |
| 📁 **Organização** | Um arquivo `.tf` por recurso e uma pasta por ambiente (`dev`, `prd`) |
| 🧠 **Especialistas** | Agentes de AWS, Azure, GCP, Oracle Cloud, Docker, banco de dados, infraestrutura, DevOps e desenvolvimento |
| 🏛️ **Well-Architected** | Frameworks da AWS, Azure e Google Cloud, aplicados no nível que o pedido exige |
| 🔒 **Segurança** | Nunca roda `apply` nem `destroy`, não escreve segredos no código e informa com honestidade o que passou |

## Instalação

Há dois jeitos de instalar. Escolha **um**: se instalar os dois, o Claude vê a skill duas vezes.

### Opção 1: como plugin (recomendado)

O plugin recebe atualizações com um comando. Dentro de uma sessão do Claude Code:

```text
/plugin marketplace add Ch1c4n0/terraform-builder
/plugin install terraform-builder@terraform-builder
```

Ou no terminal, fora de uma sessão:

```bash
claude plugin marketplace add Ch1c4n0/terraform-builder
claude plugin install terraform-builder@terraform-builder
```

No Claude Code 2.1.275 ou mais novo, um comando só faz os dois passos:

```text
/plugin install terraform-builder --marketplace Ch1c4n0/terraform-builder
```

Reinicie o Claude Code (ou rode `/reload-plugins`) para carregar.

| Tarefa | Comando |
|---|---|
| Atualizar | `claude plugin marketplace update terraform-builder` e depois `claude plugin update terraform-builder@terraform-builder` |
| Conferir | `claude plugin list` |
| Remover | `claude plugin uninstall terraform-builder@terraform-builder` |

### Opção 2: como skill avulsa

Copia só a pasta da skill para as suas skills pessoais.

**macOS, Linux ou Git Bash:**

```bash
git clone --depth 1 https://github.com/Ch1c4n0/terraform-builder.git /tmp/terraform-builder
mkdir -p ~/.claude/skills
cp -r /tmp/terraform-builder/skills/terraform-builder ~/.claude/skills/
```

**Windows (PowerShell):**

```powershell
git clone --depth 1 https://github.com/Ch1c4n0/terraform-builder.git $env:TEMP\terraform-builder
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse "$env:TEMP\terraform-builder\skills\terraform-builder" "$HOME\.claude\skills\"
```

Para atualizar, apague `~/.claude/skills/terraform-builder` e rode os comandos de novo.

**App Claude:** compacte a pasta `skills/terraform-builder` em .zip e envie como skill nas configurações do app, se o seu plano ou organização permitir.

### Recomendado: Terraform MCP Server

Dá à skill a documentação oficial dos providers (exige o Docker aberto):

```bash
claude mcp add terraform -s user -t stdio -- docker run -i --rm hashicorp/terraform-mcp-server
```

**Requisitos:** Python 3.9+. Para validar, Terraform (ou OpenTofu), TFLint e Trivy instalados, **ou** apenas o Docker aberto.

## Exemplos de uso

Não precisa chamar a skill pelo nome. Basta pedir em linguagem natural:

```text
Cria um Terraform de um bucket S3 privado para backup, que apague os arquivos depois de 90 dias
```

```text
Quero aprender Terraform usando o Docker no meu PC. Sobe um nginx e um Postgres, separando em dev e prd
```

```text
Tenho uma API em Node num container e quero colocar no Azure com um banco Postgres, em produção.
O banco não pode ficar aberto na internet
```

```text
Sobe minha API no Google Cloud Run com um Cloud SQL Postgres, em produção, seguindo o Well-Architected do Google
```

```text
Revisa esse main.tf e deixa mais enxuto. Ele já está em produção, então não pode perder os buckets
```

Toda resposta termina com:

```
O que foi criado:  resumo curto e árvore de pastas
Validação:         cada etapa como passou / falhou / não rodou
Assumi que:        escolhas que você pode querer mudar, incluindo as que custam dinheiro
Well-Architected:  decisões e trocas por pilar (só em produção)
Para usar:         comandos init, plan e apply, começando por dev
```

## Como funciona

```
Entender → Escolher o tamanho → Pesquisar → Organizar → Escrever → Validar → Revisar → Entregar
```

1. **Entender:** lê os seus `.tf` existentes e pergunta só o que muda o resultado.
2. **Escolher o tamanho:** pedidos pequenos rodam sozinhos; os maiores chamam de 2 a 4 especialistas.
3. **Pesquisar:** confirma versões e argumentos na documentação oficial.
4. **Organizar:** arquivos por recurso, pastas por ambiente.
5. **Escrever:** segue o guia de estilo da HashiCorp e as boas práticas da nuvem.
6. **Validar:** roda o script de validação e corrige a causa, em até 3 rodadas.
7. **Revisar:** revisores independentes, que não viram o raciocínio do autor.
8. **Entregar:** arquivos mais um relatório honesto.

## Agentes

> Os caminhos abaixo são relativos a `skills/terraform-builder/`.
Agentes são instruções para subagentes. Os especialistas **só opinam**: um único autor escreve o código, o que mantém nomes e estilo consistentes. A skill chama só os que importam para o pedido, porque cada agente gasta tokens e tende a acrescentar coisas.

**Nuvens e plataformas**

| Agente | Arquivo | Papel |
|---|---|---|
| AWS | `agents/aws.md` | Escolha de serviços, armadilhas do provider, Well-Architected |
| Azure | `agents/azure.md` | Escolha de serviços, códigos do checklist (SE, RE, CO), guias por serviço |
| Google Cloud | `agents/gcp.md` | Escolha de serviços, IAM, Cloud SQL, Well-Architected |
| Oracle Cloud | `agents/oci.md` | Compartments, rede, Autonomous Database |
| Docker | `agents/docker.md` | Contêineres locais, um jeito sem custo de aprender |

**Áreas**

| Agente | Arquivo | Papel |
|---|---|---|
| Banco de dados | `agents/banco-de-dados.md` | Proteção, backup, senhas, mudanças sem perder dados |
| Infraestrutura | `agents/infraestrutura.md` | Rede, disponibilidade, custo |
| DevOps | `agents/devops.md` | State, ambientes, pipelines, credenciais OIDC |
| Desenvolvimento | `agents/desenvolvimento.md` | O que a aplicação precisa, módulos, testes |
| Pesquisador | `agents/pesquisador.md` | Providers sem especialista (Cloudflare, Kubernetes...) |

**Revisores** (depois que a validação passa)

| Agente | Arquivo | Papel |
|---|---|---|
| Segurança | `agents/revisor-seguranca.md` | Exposição, segredos no state, perda de dados |
| Simplicidade | `agents/revisor-simplicidade.md` | O que dá para remover e se o pedido foi atendido |
| Arquitetura | `agents/revisor-arquitetura.md` | Conferência pilar por pilar contra o Well-Architected (produção) |

## Referências

Carregadas só quando necessário, para economizar contexto.

| Arquivo | Conteúdo |
|---|---|
| `references/boas-praticas.md` | Regras de código enxuto, arquivos, versões, nomes, `count` ou `for_each`, `moved` |
| `references/seguranca.md` | Rede, IAM, segredos (`sensitive`, write-only ou gerenciado), padrões por nuvem |
| `references/organizacao.md` | Arquivos por recurso, pastas por ambiente, state separado por ambiente |
| `references/well-architected.md` | Quanto aplicar de cada pilar e o que vira código |
| `references/testes.md` | `terraform test` com `mock_provider`, sem conta na nuvem e sem custo |
| `references/mcp.md` | Ordem de consultas no Terraform MCP Server, com alternativa sem ele |
| `references/fontes-oficiais.md` | Fontes oficiais: developer.hashicorp.com, tutoriais de início, frameworks |
| `references/contrato-especialista.md` | Formato de resposta comum a todos os especialistas |

## Scripts

Python puro, sem bibliotecas externas.

| Script | O que faz | Exemplo |
|---|---|---|
| `validate.py` | Valida sem criar recursos nem usar credenciais da nuvem | `python3 scripts/validate.py meu-projeto` |
| `scaffold.py` | Cria as pastas de módulo e ambientes; nunca sobrescreve | `python3 scripts/scaffold.py loja --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds` |
| `organize.py` | Separa um `main.tf` grande em um arquivo por recurso; mostra a prévia e guarda cópia | `python3 scripts/organize.py meu-projeto --write` |
| `check_structure.py` | Acha ambientes com o mesmo state, versões diferentes, provider dentro de módulo | `python3 scripts/check_structure.py meu-projeto` |
| `registry.py` | Últimas versões e documentação do Terraform Registry | `python3 scripts/registry.py docs aws s3_bucket` |
| `hcl_blocks.py` | Lê a estrutura de blocos dos `.tf`; usado pelos outros scripts | — |

Saída do `validate.py`: `0` tudo passou, `1` algo falhou, `2` nada falhou, mas alguma etapa não rodou.

Exemplo de estrutura criada pelo `scaffold.py`:

```
loja/
├── modules/app/        o que é igual em todos os ambientes
│   ├── vpc.tf
│   └── rds.tf
└── environments/
    ├── dev/            só os valores de dev e o state dele
    └── prd/            só os valores de prd e o state dele
```

## Testes (evals)

A pasta `skills/terraform-builder/evals/` tem casos de teste no formato do `claude plugin eval`: bucket S3, Postgres privado na AWS, refatoração sem destruir, API com Postgres no Azure, dev/prd com Docker e Cloud Run em produção. Cada um lista o que uma boa resposta precisa ter.

## Segurança

- Nunca roda `apply`, `destroy`, `import` nem comandos de `state`. Entrega o comando para você.
- `plan` só se você pedir, porque usa credenciais reais.
- O `validate.py` esconde as credenciais da nuvem das ferramentas e usa imagens Docker com versão fixa, nunca `latest`.
- Só informa "passou" para a etapa que o script mostrou como aprovada.

## Situação

Os scripts foram testados com ferramentas simuladas e com 756 arquivos `.tf` de módulos públicos. A skill ainda não passou por um teste completo com uma instalação real do Terraform. Sugestões e issues são bem-vindas.

## Fontes oficiais

- [Documentação do Terraform](https://developer.hashicorp.com/terraform) e [guia de estilo](https://developer.hashicorp.com/terraform/language/style)
- Tutoriais de início: [AWS](https://developer.hashicorp.com/terraform/tutorials/aws-get-started), [Azure](https://developer.hashicorp.com/terraform/tutorials/azure-get-started), [GCP](https://developer.hashicorp.com/terraform/tutorials/gcp-get-started), [OCI](https://developer.hashicorp.com/terraform/tutorials/oci-get-started), [Docker](https://developer.hashicorp.com/terraform/tutorials/docker-get-started), [HCP Terraform](https://developer.hashicorp.com/terraform/tutorials/cloud-get-started)
- Well-Architected: [AWS](https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.html), [Azure](https://learn.microsoft.com/en-us/azure/well-architected/), [Google Cloud](https://docs.cloud.google.com/architecture/framework)
- [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server)

> As instruções da skill estão em português, mas ela responde no seu idioma.
