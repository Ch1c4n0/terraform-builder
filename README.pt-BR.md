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
| 🧠 **Especialistas** | Agentes de AWS, Azure, GCP, Oracle Cloud, Docker, banco de dados, infrastructure, DevOps e development |
| 🏛️ **Well-Architected** | Frameworks da AWS, Azure, Google Cloud e Oracle Cloud, aplicados no nível que o pedido exige |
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

### Marketplace, Claude CLI e Claude Desktop

O repositório é um marketplace de plugins chamado `terraform-builder`, com dois plugins:

| Plugin | O que traz |
|---|---|
| `terraform-builder` | a skill, os agentes especialistas, os hooks e o `/board` |
| `board-buttons` | os botões Board, Details e Panel e o painel do Terraform Builder (precisa do Python 3 como `python` no PATH) |

**Claude CLI**, no terminal:

```bash
claude plugin marketplace add Ch1c4n0/terraform-builder
claude plugin install terraform-builder@terraform-builder
claude plugin install board-buttons@terraform-builder
```

Dentro de uma sessão, use `/plugin marketplace add ...` e `/plugin install ...` com os mesmos nomes e depois `/reload-plugins`.

**Claude Desktop (aba Code, sessões locais):**

1. Rode os três comandos acima uma vez no terminal. As sessões locais do Desktop, o CLI e o VS Code leem as mesmas configurações no computador, então os plugins aparecem em todos.
2. Para instalar ou gerenciar pelo app, adicione o marketplace com o primeiro comando, clique no **+** ao lado da caixa de prompt, escolha **Add plugins** e selecione cada plugin.
3. Reinicie a sessão.

Sessões na nuvem e no WSL não recebem plugins instalados assim. Os botões e o painel pedem Claude Code 2.1.287 ou mais novo (2.1.286 ou mais novo no Desktop) e não rodam via SSH ou WSL.

**Cowork e chat do claude.ai** não leem os plugins do CLI: adicione `Ch1c4n0/terraform-builder` em Plugins > Add > Add marketplace no claude.ai. Os botões e o painel são um recurso do Claude Code.

**Atualizar:**

```bash
claude plugin marketplace update terraform-builder
claude plugin update terraform-builder@terraform-builder
claude plugin update board-buttons@terraform-builder
```

### Novidades

- **Diagrama de recursos por projeto:** em **Reports**, no board, com os ícones oficiais de AWS, Azure e Google Cloud (rode `board.py --icons` uma vez).
- **Borda roxa na faixa minimizada:** brilha enquanto a skill está em uso.
- **Instalação só no projeto:** `npx github:Ch1c4n0/terraform-builder`.
- **Painel do Terraform Builder:** abas Overview, Agents, Terraform (ok/falha de init, validate, plan e apply) e Costs. Ele abre sozinho em pasta com arquivos `.tf`; em qualquer lugar, abra com **◫ Panel** ou `/tf-panel`.
- **Visual neon e animação de entrada:** o painel digita o título em cores sempre que é aberto.
- **Abre sozinho** quando a skill ou um dos especialistas é usado. Fechado, fica uma linha acima do prompt para reabrir.
- **PowerShell protegido:** as travas de comando perigoso e de commit agora verificam PowerShell além de Bash.
- O Board também conta os comandos Terraform rodados pelo PowerShell.

### Só neste projeto, com npx

Na pasta raiz do projeto (precisa do Node 16.7 ou mais novo):

```
npx github:Ch1c4n0/terraform-builder
```

Copia as skills `terraform-builder` e `board` para `.claude/skills/` do projeto, sem tocar nas suas skills pessoais. Para atualizar, rode de novo com `--force` (apaga edições feitas nessas duas pastas). Este modo não instala os hooks de proteção nem os comandos `/terraform-builder:<agente>`; para isso, use o plugin (Opção 1).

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

`skills/board` vem junto com o plugin: rode `/board` no Claude Code e abre uma página local com tokens, custo, threads, plan/apply/validate, telemetria dos 15 agentes e a conclusão final de cada projeto. Só conta sessões em que esta skill foi usada. Tudo roda local (Python 3, sem pacotes).

Os extras opcionais ficam em `board/`: botões no terminal do Claude Code (`board/mod`), extensão para a barra de status do VS Code (`board/vscode`) e skill do GitHub Copilot CLI (`board/copilot`, uso em AIU). Os passos de instalação estão em [skills/board/README.md](skills/board/README.md).

### Mostrar os botões nos chats do Claude Code

Os botões **Terraform Builder**, **▣ Board** e **▸ Details** aparecem acima do prompt no terminal do Claude Code e no painel do Claude Code no VS Code. Eles vêm do mod `board-buttons`, publicado no mesmo marketplace da skill, então dois comandos instalam tudo (sem copiar pasta e sem variável de ambiente):

```
/plugin marketplace add Ch1c4n0/terraform-builder
/plugin install terraform-builder@terraform-builder
/plugin install board-buttons@terraform-builder
```

Depois rode `/reload-plugins` (ou reinicie) e abra um chat novo. **▣ Board** abre o painel no navegador e **▸ Details** mostra os agentes (o que está rodando fica colorido e com "trabalhando"). Um seletor `off / lite / full / ultra` ao lado deles é de outro plugin (ponytail), não deste mod.

**◫ Panel** (ou `/tf-panel`) abre o painel do Terraform Builder dentro do Claude, com as abas Overview, Agents, Terraform (ok/falha de init, validate, plan e apply) e Costs. Ele abre sozinho quando um chat começa em uma pasta com arquivos `.tf` (ou um nível abaixo) e quando a skill terraform-builder é usada; ao fechar, fica uma linha **▴ Terraform Builder panel** acima do prompt para reabrir.

**Borda roxa.** A faixa e o painel têm uma borda roxa: brilhante enquanto a skill terraform-builder trabalha na resposta atual ou um agente dela está rodando (atualizado a cada 15 s).

### Diagrama de recursos por projeto

No board, abra **Reports**: abaixo do nome de cada projeto aparece um diagrama dos recursos declarados nos arquivos `.tf` (subpastas como `dev/` e `prd/` são desenhadas em separado), com uma linha onde um bloco referencia outro. Ele mostra o que o código declara, não é prova de que foi aplicado. Blocos `data` ficam de fora.

Os ícones são os oficiais da AWS, do Azure e do Google Cloud. Eles não estão neste repositório: baixe uma vez para `~/.claude/board-icons` (cerca de 17 MB) e abra o board de novo:

```
python <pasta da skill>/board/scripts/board.py --icons
```

Ao baixar, você aceita os termos de cada fornecedor: [AWS](https://aws.amazon.com/architecture/icons/), [Azure](https://learn.microsoft.com/en-us/azure/architecture/icons/), [Google Cloud](https://cloud.google.com/icons). Sem os ícones, ou para um tipo sem ícone, o diagrama mostra uma caixa com o nome do tipo.

**Os botões não aparecem?** O mod precisa de Python 3 no PATH (`python`) e do plugin `terraform-builder` instalado. Confira com `claude plugin list`. Se o Claude perguntar "Turn on the mods Claude writes in this session?", aceite. Se nada funcionar, use `/board`. Para instalar à mão a partir de um clone, veja [skills/board/README.md](skills/board/README.md).

### Chamar um agente pelo nome

Duas formas de começar, as duas vindas do plugin:

| Você digita | O que acontece |
|---|---|
| `/terraform-builder:terraform-builder <pedido>` | A skill decide: o agente do provider sempre roda, mesmo em pedido pequeno; os maiores têm de 2 a 4 especialistas e depois os revisores. |
| `/terraform-builder:aws <pedido>` | Força o especialista `aws` como subagente, mesmo em pedido pequeno. |

Há um comando por agente, com o mesmo nome do arquivo em `agents/`: `aws`, `azure`, `gcp`, `oci`, `docker`, `database`, `infrastructure`, `devops`, `development`, `researcher`, e os revisores `security-reviewer`, `simplicity-reviewer`, `architecture-reviewer`, `lifecycle-reviewer` e `plan-challenger`. Digite `/terraform-builder:` para ver a lista.

```
/terraform-builder:azure API em contêiner com PostgreSQL privado, pasta: api
/terraform-builder:security-reviewer revise a pasta prod
```

Os comandos ficam em `commands/` e só pedem à skill que chame aquele agente, então as regras da skill continuam valendo (validação, um autor só, a linha "Agentes" na entrega). Um `/terraform-builder` sozinho, mais curto, não está documentado pelo Claude Code; teste, e se não aparecer na lista, use o nome completo.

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

A skill, os agentes e os scripts são escritos em inglês para o plugin funcionar em qualquer lugar. Ela responde na língua do seu pedido: peça em português e a entrega volta em português. Este arquivo é a versão em português do `README.md`.

```
Entender → Escolher o tamanho → Pesquisar → Organizar → Escrever → Validar → Revisar → Entregar
```

1. **Entender:** lê os seus `.tf` existentes e pergunta só o que muda o resultado.
2. **Escolher o tamanho:** o agente do provider sempre roda; pedidos maiores chamam de 2 a 4 especialistas.
3. **Pesquisar:** confirma versões e argumentos na documentação oficial.
4. **Organizar:** arquivos por recurso, pastas por ambiente.
5. **Escrever:** segue o guia de estilo da HashiCorp e as boas práticas da nuvem.
6. **Validar:** roda o script de validação e corrige a causa, em até 3 rodadas.
7. **Revisar:** revisores independentes, que não viram o raciocínio do autor.
8. **Entregar:** arquivos mais um relatório honesto.

## Agentes

> Os caminhos abaixo são relativos a `skills/terraform-builder/`.
Agentes são instruções para subagentes. Os especialistas **só opinam**: um único autor escreve o código, o que mantém nomes e estilo consistentes. A skill chama só os que importam para o pedido, porque cada agente gasta tokens e tende a acrescentar coisas.

A cor de cada agente é a mesma que o Board mostra em **▸ Details** (ordem alfabética do nome do arquivo).

**Nuvens e plataformas**

| Agente | Arquivo | Papel |
|---|---|---|
| ![aws](https://img.shields.io/badge/aws-34d399?style=flat-square) AWS | `agents/aws.md` | Escolha de serviços, armadilhas do provider, Well-Architected |
| ![azure](https://img.shields.io/badge/azure-fb923c?style=flat-square) Azure | `agents/azure.md` | Escolha de serviços, códigos do checklist (SE, RE, CO), guias por serviço |
| ![gcp](https://img.shields.io/badge/gcp-60a5fa?style=flat-square) Google Cloud | `agents/gcp.md` | Escolha de serviços, IAM, Cloud SQL, Well-Architected |
| ![oci](https://img.shields.io/badge/oci-38bdf8?style=flat-square) Oracle Cloud | `agents/oci.md` | Compartments, rede, Autonomous Database |
| ![docker](https://img.shields.io/badge/docker-a78bfa?style=flat-square) Docker | `agents/docker.md` | Contêineres locais, um jeito sem custo de aprender |

**Áreas**

| Agente | Arquivo | Papel |
|---|---|---|
| ![database](https://img.shields.io/badge/database-f472b6?style=flat-square) Banco de dados | `agents/database.md` | Proteção, backup, senhas, mudanças sem perder dados |
| ![infrastructure](https://img.shields.io/badge/infrastructure-f87171?style=flat-square) Infraestrutura | `agents/infrastructure.md` | Rede, disponibilidade, custo |
| ![devops](https://img.shields.io/badge/devops-facc15?style=flat-square) DevOps | `agents/devops.md` | State, ambientes, pipelines, credenciais OIDC |
| ![development](https://img.shields.io/badge/development-2dd4bf?style=flat-square) Desenvolvimento | `agents/development.md` | O que a aplicação precisa, módulos, testes |
| ![researcher](https://img.shields.io/badge/researcher-fbbf24?style=flat-square) Pesquisador | `agents/researcher.md` | Providers sem especialista (Cloudflare, Kubernetes...) |

**Revisores** (depois que a validação passa)

| Agente | Arquivo | Papel |
|---|---|---|
| ![security-reviewer](https://img.shields.io/badge/security--reviewer-a3e635?style=flat-square) Segurança | `agents/security-reviewer.md` | Exposição, segredos no state, perda de dados |
| ![simplicity-reviewer](https://img.shields.io/badge/simplicity--reviewer-d4a373?style=flat-square) Simplicidade | `agents/simplicity-reviewer.md` | O que dá para remover e se o pedido foi atendido |
| ![architecture-reviewer](https://img.shields.io/badge/architecture--reviewer-7c83ff?style=flat-square) Arquitetura | `agents/architecture-reviewer.md` | Conferência pilar por pilar contra o Well-Architected (produção) |
| ![lifecycle-reviewer](https://img.shields.io/badge/lifecycle--reviewer-4ade80?style=flat-square) Ciclo de vida | `agents/lifecycle-reviewer.md` | O que o plan vai destruir ou recriar (só com state existente ou `destroy`/`replace`) |
| ![plan-challenger](https://img.shields.io/badge/plan--challenger-e879f9?style=flat-square) Desafiante do plano | `agents/plan-challenger.md` | Plano contra o pedido, sem ver o raciocínio do autor (só com plan) |

## Referências

Carregadas só quando necessário, para economizar contexto.

| Arquivo | Conteúdo |
|---|---|
| `references/best-practices.md` | Regras de código enxuto, arquivos, versões, nomes, `count` ou `for_each`, `moved` |
| `references/security.md` | Rede, IAM, segredos (`sensitive`, write-only ou gerenciado), padrões por nuvem |
| `references/organization.md` | Arquivos por recurso, pastas por ambiente, state separado por ambiente |
| `references/well-architected.md` | Quanto aplicar de cada pilar e o que vira código |
| `references/testing.md` | `terraform test` com `mock_provider`, sem conta na nuvem e sem custo |
| `references/mcp.md` | Ordem de consultas no Terraform MCP Server, com alternativa sem ele |
| `references/official-sources.md` | Fontes oficiais: developer.hashicorp.com, tutoriais de início, frameworks |
| `references/specialist-contract.md` | Formato de resposta comum a todos os especialistas |

## Scripts

Python puro, sem bibliotecas externas.

| Script | O que faz | Exemplo |
|---|---|---|
| `validate.py` | Valida sem criar recursos nem usar credenciais da nuvem; `--only trivy` reconfere uma etapa só; lista alertas silenciados | `python3 scripts/validate.py meu-projeto` |
| `scaffold.py` | Cria as pastas de módulo e ambientes; nunca sobrescreve | `python3 scripts/scaffold.py loja --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds` |
| `organize.py` | Separa um `main.tf` grande em um arquivo por recurso (o `main.tf` fica só com `terraform` e o provider); mostra a prévia e guarda cópia | `python3 scripts/organize.py meu-projeto --write` |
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
    ├── dev/            main.tf (só terraform + provider) + app.tf (chama o módulo com os valores de dev)
    └── prd/            os mesmos arquivos, com os valores de prd e state próprio
```

A regra é sempre a mesma: **o `main.tf` é sempre o provider** (o bloco `terraform` com as versões e o bloco `provider`, sem `terraform.tf` nem `providers.tf`); cada recurso vai para o arquivo do seu serviço (`s3.tf`, `rds.tf`), mesmo em pedido pequeno, e cada chamada de módulo para `<módulo>.tf`. O `check_structure.py` avisa quando um recurso fica no `main.tf`.

## Hooks

O plugin traz hooks em `hooks/hooks.json` que rodam sozinhos (Python 3, sem pacotes; sem Python eles não fazem nada). Eles protegem o projeto enquanto o Claude trabalha e agem em comandos Terraform, arquivos `.tf` e projetos Terraform. A exceção é a proteção de segredos: ela bloqueia `.tfvars` e `.env` em qualquer projeto. Qualquer erro inesperado de um hook é ignorado.

| Hook | Evento | O que faz |
|---|---|---|
| **Formatar** | Depois de editar `.tf` ou `.tfvars` | Roda `terraform fmt` (ou `tofu fmt`) no arquivo. Pula se nenhum dos dois estiver instalado. |
| **Validar** | Depois de editar `.tf` | Roda `terraform validate` naquela pasta, só se ela já foi inicializada (existe `.terraform/`), e devolve o erro ao Claude para corrigir na hora. |
| **Segredo no código** | Depois de editar `.tf`, `.tfvars` ou `.tf.json` | Procura chaves da AWS, chaves privadas, tokens do GitHub e valores literais em campos `password`, `secret`, `token`, `api_key`. Informa a linha, nunca o valor. Coloque `# tf-hooks: ignore` na linha que você já conferiu. |
| **Comando perigoso** | Antes de um comando Bash ou PowerShell | **Bloqueia** `destroy`, `apply -destroy`, `apply -auto-approve`, `force-unlock`, `state rm` e `state push`. **Pergunta a você** antes de `apply`, `import`, `taint`, `untaint`, `state mv` e `workspace delete`. Vale para `terraform`, `tofu`, `terraform.exe`, `docker run hashicorp/terraform`, `bash -c "..."`, `pwsh -Command "..."` e `Invoke-Expression "..."`. Texto que só cita o comando (`echo`, `git commit -m`) passa. |
| **Agente obrigatório** | Antes de editar um `.tf` e antes de um comando do Terraform | **Bloqueia** até o agente do provider do código (`aws`, `azure`, `gcp`, `oci`, `docker`, ou `researcher` para os outros) rodar como subagente no pedido atual; também o `database`, quando se escreve um recurso de banco ou cache. `terraform version` passa. Depois de 3 bloqueios no mesmo pedido, libera a ação, para não travar uma sessão sem subagentes. |
| **Guarda do commit** | Antes de `git add` e `git commit` | **Bloqueia** state (`*.tfstate*`) e `.terraform/`. **Pergunta** para `*.tfvars` e `.env`. Olha também o que `git add -A`, `git add .` e `commit -a` incluiriam. `.terraform.lock.hcl` e arquivos `*.example` passam. |
| **Arquivos protegidos** | Antes de editar ou ler | **Bloqueia** editar state, `.terraform/` e `.terraform.lock.hcl` (use `terraform init -upgrade`). **Bloqueia** ler ou buscar state, `.tfvars`, `.env` e linhas de `.tf` com segredo literal, pelo Read, Grep e leitores comuns do terminal, além de `state pull`, `output <nome>/-json/-raw` e `show -json`. Reduz o risco, mas não é garantia: scripts, `python -c`, `git diff` ou `git log -p` sem arquivo, arquivos anexados ou citados com `@` e formatos de segredo desconhecidos passam. |
| **Contexto** | Início da sessão, retomada e depois da compactação | Em projeto Terraform, informa ao Claude a versão do Terraform, se há Docker, quais pastas têm `.tf` e as regras de segurança. Como roda também depois da compactação, as regras não se perdem em sessão longa. |
| **Não terminar com erro** | Quando o Claude para | Se o último `terraform validate` falhou, barra o fim uma vez e pede para corrigir ou dizer que não foi validado. |
| **Avisar** | Quando o Claude para | Notificação na área de trabalho (Windows, macOS com `osascript`, Linux com `notify-send`) em projetos Terraform. |
| **Registrar agentes** | Quando um subagente termina | Grava agente, sessão e hora em `~/.claude/terraform-builder/subagents.jsonl`. O Board ainda não lê esse arquivo. |

**Windows:** as guardas de comando e de commit cobrem os dois shells que o Claude usa, Bash e PowerShell.

**Desligar um:** `/hooks` lista todos, ou desative o plugin. Para usar sem o plugin, copie `hooks/` e chame `hooks/run.sh <nome>` no seu `settings.json`.

**Limites:** o guarda de comandos lê o texto do comando. Ele não enxerga um comando escondido num script (`./deploy.sh`) ou montado com variáveis, então é uma rede de segurança, não uma barreira. Para isso, use credenciais sem permissão de destruir. Testado no Windows com Git Bash; instalado por `/plugin install`, a chamada `sh ${CLAUDE_PLUGIN_ROOT}/hooks/run.sh` ainda não foi testada no macOS e no Linux.

Teste: `python hooks/test_tf_hooks.py` (precisa de `sh` e `git`).

## Testes (evals)

A pasta `evals/` tem casos de teste no formato do `claude plugin eval`: bucket S3, Postgres privado na AWS, refatoração sem destruir, API com Postgres no Azure, dev/prd com Docker e Cloud Run em produção. Cada um lista o que uma boa resposta precisa ter.

```
claude plugin eval . --runs 1 -j 3 --ablation none --no-publish --scaffold --allow-tools Write Edit Agent
```

Usa a sua conta e custa alguns dólares por rodada. No Windows só roda sem terminal, como acima, porque lá não há isolamento para ele: o código recebe nota, mas não é validado. No Linux ou macOS, acrescente `Bash` em `--allow-tools`.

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
