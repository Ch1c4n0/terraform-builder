# Board · Terraform Builder

Painel local de uso da skill **Terraform Builder**: tokens, custo, threads, plan/apply/validate, telemetria dos 15 agentes e as conclusões finais de cada projeto.

## Como abrir

- No terminal: botão **▣ Board** (abre a página no navegador) e **▸ Details** (abre o painel dos agentes logo abaixo do prompt).
- Pela skill: `/board`.
- Menu da página: **Dashboard**, **Agentes** e **Reports**.

Em pedido pequeno a skill não abre subagente: lê o arquivo do agente com `cat` ou `sed`. O Board mostra isso como "N lido" (e "só lido" quando nunca foi chamado), separado das chamadas de subagente.

O Board só conta sessões em que a skill Terraform Builder foi chamada. Chamar um agente fora da skill não aparece nele.

## Quando usar cada agente

Peça pelo nome, ou descreva o pedido que a skill escolhe de 2 a 4 especialistas. Cada agente gasta tokens, então num pedido pequeno (até uns 5 recursos) a skill lê o arquivo sozinha, sem abrir agente.

### Especialistas (antes de escrever o código)

| Agente | Use quando | Exemplo de pedido |
|---|---|---|
| **aws** | O pedido envolve AWS | `Use o terraform-builder com o especialista aws: VPC com 2 subnets privadas e um ECS Fargate atrás de ALB.` |
| **azure** | O pedido envolve Azure | `Terraform Builder, agente azure: resource group, storage account com criptografia e private endpoint.` |
| **gcp** | O pedido envolve Google Cloud | `Terraform Builder, agente gcp: bucket no Cloud Storage com versionamento e uma service account só de leitura.` |
| **oci** | O pedido envolve Oracle Cloud | `Terraform Builder, agente oci: compartimento, VCN e uma instância Always Free.` |
| **docker** | Contêineres locais criados pelo Terraform | `Terraform Builder, agente docker: suba nginx e redis locais com rede própria e volume.` |
| **banco-de-dados** | Criar, migrar ou alterar banco, cache ou dado que não pode sumir | `Terraform Builder, agente banco-de-dados: PostgreSQL gerenciado com backup, sem acesso público e proteção contra exclusão.` |
| **infraestrutura** | Rede, computação, alta disponibilidade e custo | `Terraform Builder, agente infraestrutura: desenhe a rede e a computação para 2 zonas e me diga o que custa mais.` |
| **devops** | State remoto, ambientes, pipeline, credenciais, trabalho em time | `Terraform Builder, agente devops: state remoto com lock, pastas dev e prd e pipeline no GitHub Actions.` |
| **desenvolvimento** | Publicar uma aplicação, criar módulo reutilizável, testes | `Terraform Builder, agente desenvolvimento: transforme isso em módulo reutilizável com variáveis validadas e um teste .tftest.hcl.` |
| **pesquisador** | Provider sem especialista (Cloudflare, Kubernetes, GitHub...) | `Terraform Builder, agente pesquisador: registro DNS e regra de WAF na Cloudflare, confirmando a versão atual do provider.` |

### Revisores (depois que a validação passar)

| Agente | Use quando | Exemplo de pedido |
|---|---|---|
| **revisor-seguranca** | Antes de aplicar: segredos, acesso público, criptografia, permissões | `Terraform Builder, agente revisor-seguranca: revise a pasta atual e liste só o que é risco real.` |
| **revisor-simplicidade** | O código ficou grande: recursos, variáveis ou módulos a mais | `Terraform Builder, agente revisor-simplicidade: o que dá para remover ou juntar sem mudar o resultado?` |
| **revisor-arquitetura** | Produção na AWS, Azure ou GCP: confere contra o Well-Architected da nuvem | `Terraform Builder, agente revisor-arquitetura: confira este código contra o Well-Architected da Azure.` |
| **revisor-ciclo-de-vida** | Já existe state ou o plan mostra destroy/replace: o que será apagado ou recriado | `Terraform Builder, agente revisor-ciclo-de-vida: o que este plan vai destruir ou recriar?` |
| **desafiante-de-plano** | Você tem a saída do plan e quer conferir contra o pedido, sem viés do autor | `Terraform Builder, agente desafiante-de-plano: este plan faz só o que pedi?` |

Os dois primeiros revisores rodam juntos; em produção inclua o de arquitetura.

## Combinações comuns

- API em contêiner com Postgres no Azure: `azure` + `banco-de-dados` + `desenvolvimento`, depois os revisores.
- Pipeline no GitHub Actions para o Terraform da AWS: `aws` + `devops`.
- Mesma aplicação na AWS e no GCP: `aws` + `gcp` + `infraestrutura`, um diretório por nuvem.
- Revisar um Terraform existente: `terraform validate` primeiro, depois `revisor-seguranca` + `revisor-simplicidade`.

## Para ver tudo funcionando

1. Chame a skill (por exemplo, `Use o terraform-builder para ...`).
2. Clique em **▸ Details**: o agente em execução fica colorido e com "trabalhando".
3. Clique em **▣ Board** e abra **Agentes** para ver a telemetria por cor e **Reports** para ler a conclusão final.

## Arquivos

- `SKILL.md`: instruções da skill `/board`.
- `scripts/board.py`: lê os transcritos em `~/.claude/projects` e gera os dados.
- `scripts/page.html`: a página do Board.
- O mod do terminal fica em `~/.claude/dev-mods/*/board-buttons/`.

Custo é estimativa por tabela fixa de preço (`PRICES` em `board.py`). "Trabalhando" é inferido de atividade recente do arquivo do agente.

## Instalação

Tudo roda local, só com Python 3 (sem pacotes extras). As pastas de origem ficam dentro desta skill: `mod/` (botões do Claude Code), `vscode/` (extensão do VS Code) e `scripts/`.

### 1. Skill `/board` no Claude Code

Com o plugin `terraform-builder` instalado ou atualizado (`/plugin update`), `skills/board` já vem junto. Como skill avulsa, a pasta `~/.claude/skills/board` já é a skill. Em outra máquina, copie a pasta inteira para `~/.claude/skills/board` e reinicie o Claude Code. Teste com `/board`.

### 2. Botões no terminal do Claude Code (mod)

O mod `board-buttons` desenha "Terraform Builder", "▣ Board" e "▸ Details" acima do prompt.

1. Copie `board/mod/board-buttons` (deste repositório) para uma pasta fixa, por exemplo `~/.claude/mods/board-buttons`.
2. Inicie o Claude Code apontando para ela:
   ```
   claude --plugin-dir ~/.claude/mods/board-buttons
   ```
   Para não repetir a flag, defina a variável de ambiente `CLAUDE_CODE_PLUGIN_DIRS` com esse caminho.
3. Confirme com `claude plugin validate ~/.claude/mods/board-buttons`. Os avisos de README, LICENSE e ícone são só do catálogo e podem ser ignorados.

O mod procura o script em `~/.claude/skills/board/scripts/board.py` e, se não achar, na skill `board` do plugin `terraform-builder`, então a skill precisa estar instalada (passo 1).

Durante o desenvolvimento, uma pasta de mods da sessão (`~/.claude/dev-mods/<id-da-sessão>/`) é recarregada sozinha quando o Claude Code pergunta "Turn on the mods Claude writes in this session?" e você aceita.

### 3. Claude Code dentro do VS Code

A extensão do Claude Code no VS Code usa o mesmo motor, então o `--plugin-dir` acima deve valer também. Defina `CLAUDE_CODE_PLUGIN_DIRS` no ambiente que inicia o VS Code (ou nas variáveis de ambiente do usuário no Windows) e reinicie. Não testei os botões nessa superfície; se não aparecerem, use a extensão do passo 5 ou o `/board`.

## GitHub Copilot

### 4. Skill do Copilot CLI

Copie `board/copilot` para `~/.copilot/skills/board` (ou rode `/skills reload` se o seu Copilot CLI tiver o comando). Peça "abra o board". Ela lê `~/.copilot/session-state`. O consumo aparece em AIU, a unidade do Copilot.

### 5. Extensão do VS Code (botões na barra de status)

A extensão adiciona três itens na barra de status, na parte de baixo do VS Code: **Terraform Builder** (roxo), **Board** (verde) e **Details** (laranja). "Board" abre o painel completo dentro do VS Code e "Details" abre direto na tela Agentes. O painel atualiza sozinho a cada 5 segundos, sem perder filtros nem cards abertos.

Ela lê as sessões do **GitHub Copilot CLI** (`~/.copilot/session-state`), não as do Claude Code, e mostra o consumo em AIU, a unidade do Copilot.

**Requisitos**

- VS Code 1.80 ou mais novo.
- Python 3 no PATH (comando `python`). Sem pacotes extras.
- Para o painel ter dados: a skill Terraform Builder instalada no Copilot e usada em pelo menos uma sessão. Sem isso o painel abre vazio.

**Instalar (Windows, PowerShell)**

1. Baixe o repositório, se ainda não tiver:
   ```powershell
   git clone https://github.com/Ch1c4n0/terraform-builder.git "$env:USERPROFILE\src\terraform-builder"
   ```
2. Copie a pasta da extensão para a pasta de extensões do VS Code, com este nome exato:
   ```powershell
   Copy-Item -Recurse -Force "$env:USERPROFILE\src\terraform-builder\board\vscode\terraform-board" "$env:USERPROFILE\.vscode\extensions\local.terraform-board-0.1.0"
   ```
   Se a pasta de destino já existir, apague-a antes (`Remove-Item -Recurse -Force`). Do contrário o `Copy-Item` cria uma pasta `terraform-board` dentro dela e a extensão não carrega.
3. Feche **todas** as janelas do VS Code e abra de novo (ou rode "Developer: Reload Window" em cada janela aberta).

No macOS e no Linux, copie `board/vscode/terraform-board` para `~/.vscode/extensions/local.terraform-board-0.1.0` com `cp -r` e reinicie o VS Code.

**Conferir que funcionou**

1. Aperte `Ctrl+Shift+P` e digite "Terraform Builder". Devem aparecer "Terraform Builder: Abrir Board" e "Terraform Builder: Abrir Details (agentes)". Se aparecerem, a extensão está ativa.
2. Olhe a barra de status. Se os itens não estiverem visíveis, clique com o botão direito na barra e marque "Terraform Builder", "Board" e "Details": itens ficam escondidos quando a barra está cheia ou quando foram desmarcados.
3. Em `Ctrl+Shift+X`, busque `@installed local`: "Terraform Builder Board" deve estar habilitada.

**Configuração**

- `terraformBoard.python`: executável do Python usado para gerar o painel (padrão `python`). Mude para `py` ou para o caminho completo se o comando `python` não existir.

**Problemas comuns**

- **Nada aparece depois de copiar:** havia uma janela do VS Code aberta antes da cópia. Feche todas e abra de novo.
- **Os comandos existem, mas a barra não mostra os itens:** clique com o botão direito na barra de status e ative os três itens.
- **"Terraform Builder Board: ..." em vermelho ao clicar:** o Python não foi encontrado ou falhou. Ajuste `terraformBoard.python` e teste no terminal: `python "%USERPROFILE%\.vscode\extensions\local.terraform-board-0.1.0\scripts\board_copilot.py" --json`.
- **O painel abre vazio:** não há sessão do Copilot CLI com a skill Terraform Builder carregada. Instale a skill no Copilot (README do repositório, seção "GitHub Copilot") e use-a numa sessão.
- **O erro "Failed to parse package.json" nos logs do VS Code:** a cópia foi interrompida e o arquivo ficou vazio. Apague a pasta da extensão e copie de novo.
- **O chat do Copilot diz que o contexto não cabe:** isso vem do modelo escolhido, não da extensão. Troque para um modelo de janela maior ou desligue servidores MCP. Os botões da extensão não usam o chat.

**Atualizar:** apague a pasta `local.terraform-board-0.1.0`, copie a versão nova e reinicie o VS Code.

**Desinstalar:** apague a pasta `local.terraform-board-0.1.0` e reinicie o VS Code.

**Limites:** a extensão lê só as sessões do Copilot CLI, não as do chat do VS Code. Os nomes das ferramentas de skill e subagente do Copilot que ela procura (`skill`, `task`, `runSubagent`) são suposições e ainda não foram vistos em sessões reais. "Trabalhando" é inferido da atividade recente, pois o Copilot não expõe um sinal oficial.
