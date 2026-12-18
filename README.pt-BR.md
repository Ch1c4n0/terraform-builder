<div align="center">

[![English](https://img.shields.io/badge/lang-English-blue?style=for-the-badge)](README.md)
[![Português](https://img.shields.io/badge/idioma-Português-green?style=for-the-badge)](README.pt-BR.md)

# terraform-builder

**Uma skill para o Claude e o GitHub Copilot que escreve Terraform enxuto, seguro e validado, com um time de agentes especialistas.**

</div>

---

## O que faz

A `terraform-builder` ensina o seu assistente de IA a criar, revisar, corrigir e refatorar código Terraform/OpenTofu. Ela funciona tanto no **Claude** (Claude Code e app Claude) quanto no **GitHub Copilot** (modo agente no VS Code, Visual Studio e JetBrains, Copilot CLI e Copilot cloud agent), porque segue o padrão aberto de [Agent Skills](https://agentskills.io). O objetivo é **o menor código que resolve o seu pedido**, correto para a versão atual do provider e conferido por ferramentas reais antes de chegar até você.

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

O [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server) é o servidor oficial da HashiCorp que dá ao Claude acesso ao vivo ao Terraform Registry: versões atuais dos providers, documentação de cada recurso, módulos e políticas. Com ele, a skill confere cada argumento na documentação oficial antes de escrever, em vez de confiar na memória. Sem ele a skill continua funcionando, com o `scripts/registry.py`, mas o MCP é mais rápido e completo.

Escolha **uma** das opções abaixo. Todas usam o nome `terraform`, então remova a anterior antes de trocar: `claude mcp remove terraform -s user`.

| Opção | Roda em | Precisa de | Melhor para |
|---|---|---|---|
| A. Local com Docker | Seu computador | Docker aberto | A maioria das pessoas, só Registry público |
| B. Local com HCP Terraform | Seu computador | Docker + token do HCP Terraform ou Terraform Enterprise | Ler seus workspaces e módulos privados |
| C. Remoto, hospedado pela HashiCorp | Servidores da HashiCorp | Token do HCP Terraform | Quem não tem Docker |

**A. Local com Docker (Registry público, sem token)**

```bash
claude mcp add terraform -s user -t stdio -- docker run -i --rm hashicorp/terraform-mcp-server
```

Por padrão, só o conjunto `registry` vem ligado: documentação, versões e módulos públicos. Nada da sua nuvem ou conta HCP é acessado.

**B. Local com HCP Terraform ou Terraform Enterprise**

Acrescenta o registry privado e os workspaces. Crie um token no HCP Terraform (User settings > Tokens) e rode:

```bash
export TFE_TOKEN="cole-o-token-no-seu-proprio-terminal"

claude mcp add terraform -s user -e TFE_TOKEN=$TFE_TOKEN -t stdio -- \
  docker run -i --rm -e TFE_TOKEN hashicorp/terraform-mcp-server \
  --toolsets=registry,registry-private,terraform
```

No Terraform Enterprise, informe também o endereço do seu servidor (com `https://`): acrescente `-e TFE_ADDRESS=https://tfe.exemplo.com` no `claude mcp add` e `-e TFE_ADDRESS` no `docker run`.

**C. Servidor remoto hospedado pela HashiCorp**

```bash
claude mcp add terraform https://mcp.terraform.io/mcp -s user -t http \
  --header "Authorization: Bearer $TFE_TOKEN"
```

#### Criar a imagem Docker do MCP você mesmo (opcional)

Os comandos acima baixam a imagem pronta da HashiCorp, `hashicorp/terraform-mcp-server`, do Docker Hub. Crie a imagem a partir do código-fonte quando quiser ler o código antes de rodar, fixar uma versão exata ou quando a sua empresa bloqueia o Docker Hub. Só precisa de Git e Docker: o compilador Go roda dentro do próprio build.

```bash
git clone https://github.com/hashicorp/terraform-mcp-server.git
cd terraform-mcp-server
git checkout v1.4.1        # uma versão publicada; veja a mais nova em Releases no repositório
docker build --build-arg VERSION=dev -t terraform-mcp-server:dev .
```

Se você tem `make` (macOS, Linux), `make docker-build` faz o mesmo build.

Teste (no modo stdio ele fica esperando entrada; aperte Ctrl+C para sair):

```bash
docker run -i --rm terraform-mcp-server:dev
```

Depois use **`terraform-mcp-server:dev`** no lugar de `hashicorp/terraform-mcp-server` em qualquer comando deste README:

```bash
# Claude Code
claude mcp add terraform -s user -t stdio -- docker run -i --rm terraform-mcp-server:dev

# GitHub Copilot CLI
copilot mcp add terraform -- docker run -i --rm terraform-mcp-server:dev
```

No `mcp.json` do VS Code, troque o último item de `args` por `"terraform-mcp-server:dev"`. Para atualizar, rode `git pull` (ou mude para uma versão mais nova) e faça o build de novo.

**Conferir se funcionou**

```bash
claude mcp list
```

O `terraform` deve aparecer como conectado. Dentro do Claude Code, `/mcp` lista as ferramentas. Se falhar na primeira vez, rode `docker pull hashicorp/terraform-mcp-server` e tente de novo (o download pode ter demorado demais).

**Segurança**

- Nunca cole o token num chat com o Claude. Digite só no seu terminal.
- O Claude Code guarda o token em texto puro no `~/.claude.json`. Não compartilhe nem faça commit desse arquivo.
- As ferramentas que **alteram** o HCP Terraform (criar runs, aplicar, apagar) ficam desligadas, a menos que você defina `ENABLE_TF_OPERATIONS=true`. Mantenha desligadas: a skill nunca roda `apply` mesmo.
- A HashiCorp desaconselha usar o servidor com clientes MCP ou modelos que você não confia.

**Requisitos:** Python 3.9+. Para validar, Terraform (ou OpenTofu), TFLint e Trivy instalados, **ou** apenas o Docker aberto.

## GitHub Copilot

A skill segue o padrão aberto de [Agent Skills](https://agentskills.io), então também funciona no GitHub Copilot: modo agente no VS Code, Visual Studio e JetBrains, Copilot CLI e Copilot cloud agent. Instruções, referências e scripts de validação funcionam igual. Os agentes especialistas dependem de subagentes: onde o Copilot não consegue abri-los, a skill faz cada papel em sequência e avisa que a revisão não foi independente.

Primeiro, baixe o repositório (macOS, Linux ou Git Bash):

```bash
git clone --depth 1 https://github.com/Ch1c4n0/terraform-builder.git /tmp/terraform-builder
```

No Windows (PowerShell), clone em `$env:TEMP\terraform-builder` e use `Copy-Item -Recurse` nos passos abaixo, como na Opção 2 acima.

### Copilot no VS Code (modo agente)

**Só em um projeto** (recomendado, vai junto para o time pelo Git). Na pasta raiz do projeto:

```bash
mkdir -p .github/skills
cp -r /tmp/terraform-builder/skills/terraform-builder .github/skills/
```

**Em todos os seus projetos:** copie a pasta para a sua pasta pessoal de skills, `~/.copilot/skills`:

```bash
mkdir -p ~/.copilot/skills
cp -r /tmp/terraform-builder/skills/terraform-builder ~/.copilot/skills/
```

**Conferir:** abra um chat novo no modo agente e digite `/`: a `terraform-builder` deve aparecer na lista. Também dá para gerenciar em **Chat: Open Customizations > Skills**.

**Terraform MCP Server no VS Code:** crie `.vscode/mcp.json` no projeto (ou rode **MCP: Open User Configuration** para valer em todos):

```json
{
  "servers": {
    "terraform": {
      "type": "stdio",
      "command": "docker",
      "args": ["run", "-i", "--rm", "hashicorp/terraform-mcp-server"]
    }
  }
}
```

Depois inicie o servidor pela visão de MCP ou pelo próprio arquivo `mcp.json`, com o Docker aberto.

### GitHub Copilot CLI

**Em todos os seus projetos:**

```bash
mkdir -p ~/.copilot/skills
cp -r /tmp/terraform-builder/skills/terraform-builder ~/.copilot/skills/
```

**Só em um projeto:** use `.github/skills/` no repositório, igual ao VS Code.

**Conferir, dentro do `copilot`:**

```text
/skills reload
/skills list
/skills info terraform-builder
```

**Terraform MCP Server no Copilot CLI** (fica salvo em `~/.copilot/mcp-config.json`):

```bash
copilot mcp add terraform -- docker run -i --rm hashicorp/terraform-mcp-server
```

Para usar o HCP Terraform ou o servidor remoto, rode `/mcp add` dentro do `copilot` e preencha o formulário com os mesmos valores das opções B ou C acima (token em variável de ambiente ou cabeçalho, nunca num arquivo compartilhado).

> Se você também usa o Claude Code, o Copilot CLI também lê `.claude/skills/` dentro do projeto, então uma skill de projeto instalada ali funciona nos dois.

## Board (painel de uso)

`skills/board` vem junto com o plugin: rode `/board` no Claude Code e abre uma página local com tokens, custo, threads, plan/apply/validate, telemetria dos 13 agentes especialistas e a conclusão final de cada projeto. Só conta sessões em que esta skill foi usada. Tudo roda local (Python 3, sem pacotes).

Os extras opcionais ficam em `board/`: botões no terminal do Claude Code (`board/mod`), extensão para a barra de status do VS Code (`board/vscode`) e skill do GitHub Copilot CLI (`board/copilot`, uso em AIU). Os passos de instalação estão em [skills/board/README.md](skills/board/README.md).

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
Agentes:           quem foi chamado e quais achados da revisão foram aplicados ou descartados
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
| `validate.py` | Valida sem criar recursos nem usar credenciais da nuvem; `--only trivy` reconfere uma etapa só; lista alertas silenciados | `python3 scripts/validate.py meu-projeto` |
| `scaffold.py` | Cria as pastas de módulo e ambientes; nunca sobrescreve | `python3 scripts/scaffold.py loja --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds` |
| `organize.py` | Separa um `main.tf` grande em um arquivo por recurso; mostra a prévia e guarda cópia | `python3 scripts/organize.py meu-projeto --write` |
| `check_structure.py` | Acha ambientes com o mesmo state, versões diferentes, provider dentro de módulo | `python3 scripts/check_structure.py meu-projeto` |
| `registry.py` | Últimas versões e documentação do Terraform Registry | `python3 scripts/registry.py docs aws s3_bucket` |
| `hcl_blocks.py` | Lê a estrutura de blocos dos `.tf`; usado pelos outros scripts | — |

A primeira validação baixa cada provider uma vez para um cache compartilhado (`~/.cache/terraform-builder`, ou o volume Docker `terraform-builder-cache` no Windows e no macOS); as rodadas, ambientes e projetos seguintes reaproveitam. Ter o Terraform instalado na máquina é mais rápido que rodar pelo Docker.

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
