<div align="center">

[![English](https://img.shields.io/badge/lang-English-blue?style=for-the-badge)](README.md)
[![Português](https://img.shields.io/badge/idioma-Português-green?style=for-the-badge)](README.pt-BR.md)

# terraform-builder

**An agent skill for Claude and GitHub Copilot that writes lean, secure and validated Terraform, with a team of specialist agents.**

</div>

---

## What it does

`terraform-builder` teaches your AI assistant to create, review, fix and refactor Terraform/OpenTofu code. It works in both **Claude** (Claude Code and the Claude app) and **GitHub Copilot** (agent mode in VS Code, Visual Studio and JetBrains, the Copilot CLI and the Copilot cloud agent), because it follows the open [Agent Skills](https://agentskills.io) standard. It aims for **the smallest code that solves your request**, correct for the current provider version and checked by real tools before it reaches you.

It fixes the two most common problems with AI-generated Terraform:

- **Made-up or outdated arguments.** The skill looks up the provider documentation (through the [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server) or the Terraform Registry) before writing.
- **Bloat.** Every block must answer one question: which part of the request does this serve? No unused variables, single-resource modules or resources nobody asked for.

What you get:

| | |
|---|---|
| ✅ **Validation** | `fmt`, `init`, `validate`, `terraform test`, TFLint and Trivy, using local tools or Docker |
| 📁 **Organization** | One `.tf` file per resource and one folder per environment (`dev`, `prd`) |
| 🧠 **Specialists** | Agents for AWS, Azure, GCP, Oracle Cloud, Docker, databases, infrastructure, DevOps and development |
| 🏛️ **Well-Architected** | AWS, Azure, Google Cloud and Oracle Cloud frameworks, applied at the level your request needs |
| 🔒 **Safety** | Never runs `apply` or `destroy`, never writes secrets in code and reports honestly what passed |

## Installation

There are two ways to install it. Pick **one**: if you install both, Claude sees the skill twice.

### Option 1: as a plugin (recommended)

The plugin gets updates with one command. Inside a Claude Code session:

```text
/plugin marketplace add Ch1c4n0/terraform-builder
/plugin install terraform-builder@terraform-builder
```

Or from your terminal, outside a session:

```bash
claude plugin marketplace add Ch1c4n0/terraform-builder
claude plugin install terraform-builder@terraform-builder
```

On Claude Code 2.1.275 or later, a single command does both steps:

```text
/plugin install terraform-builder --marketplace Ch1c4n0/terraform-builder
```

Restart Claude Code (or run `/reload-plugins`) to load it.

| Task | Command |
|---|---|
| Update | `claude plugin marketplace update terraform-builder` then `claude plugin update terraform-builder@terraform-builder` |
| Check | `claude plugin list` |
| Remove | `claude plugin uninstall terraform-builder@terraform-builder` |

### Marketplace, Claude CLI and Claude Desktop

The repository is a plugin marketplace named `terraform-builder` with two plugins:

| Plugin | What it brings |
|---|---|
| `terraform-builder` | the skill, the specialist agents, the hooks and `/board` |
| `board-buttons` | the Board, Details and Panel buttons and the Terraform Builder panel (needs Python 3 as `python` in the PATH) |

**Claude CLI**, from your terminal:

```bash
claude plugin marketplace add Ch1c4n0/terraform-builder
claude plugin install terraform-builder@terraform-builder
claude plugin install board-buttons@terraform-builder
```

Inside a session, use `/plugin marketplace add ...` and `/plugin install ...` with the same names, then `/reload-plugins`.

**Claude Desktop (Code tab, local sessions):**

1. Run the three commands above once in a terminal. Desktop's local sessions, the CLI and VS Code read the same settings on one computer, so the plugins show up in all of them.
2. To install or manage them from the app instead, add the marketplace with the first command, then click **+** next to the prompt box, choose **Add plugins** and pick each plugin.
3. Restart the session.

Cloud and WSL sessions do not get plugins installed this way. The buttons and the panel need Claude Code 2.1.287 or later (2.1.286 or later inside Desktop) and do not run over SSH or WSL.

**Cowork and claude.ai chat** do not read the CLI's plugins: add `Ch1c4n0/terraform-builder` under Plugins > Add > Add marketplace on claude.ai. The buttons and the panel are a Claude Code feature.

**Update:**

```bash
claude plugin marketplace update terraform-builder
claude plugin update terraform-builder@terraform-builder
claude plugin update board-buttons@terraform-builder
```

### What's new

- **Resource diagram per project:** in **Reports**, on the board, with the official AWS, Azure and Google Cloud icons (run `board.py --icons` once).
- **Purple frame on the collapsed band:** it brightens while the skill is in use.
- **Project-only install:** `npx github:Ch1c4n0/terraform-builder`.
- **Terraform Builder panel:** tabs for Overview, Agents, Terraform (ok/fail of init, validate, plan and apply) and Costs. It opens by itself in a folder with `.tf` files; open it anywhere with **◫ Panel** or `/tf-panel`.
- **Neon look and entry animation:** the panel types its title in color every time it is opened.
- **Opens by itself** when the skill or one of its specialists is used. Closed, it stays as a row above the prompt that opens it again.
- **PowerShell is protected:** the dangerous command and commit guards now check PowerShell as well as Bash.
- The Board also counts Terraform commands run through PowerShell.

### In this project only, with npx

In the project's root folder (needs Node 16.7 or newer):

```
npx github:Ch1c4n0/terraform-builder
```

It copies the `terraform-builder` and `board` skills into the project's `.claude/skills/`, without touching your personal skills. To update, run it again with `--force` (edits made in those two folders are lost). This mode does not install the safety hooks or the `/terraform-builder:<agent>` commands; use the plugin (Option 1) for those.

### Option 2: as a standalone skill

Copies only the skill folder into your personal skills.

**macOS, Linux or Git Bash:**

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

To update, delete `~/.claude/skills/terraform-builder` and run the commands again.

**Claude app:** zip the `skills/terraform-builder` folder and upload it as a skill in the app's settings, if your plan or organization allows it.

### Recommended: Terraform MCP Server

The [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server) is HashiCorp's official server that gives Claude live access to the Terraform Registry: current provider versions, resource documentation, modules and policies. With it, the skill confirms every argument in the official docs before writing, instead of relying on memory. The skill still works without it, using `scripts/registry.py`, but the MCP is faster and more complete.

Choose **one** of the options below. All of them use the name `terraform`, so remove the old one before switching: `claude mcp remove terraform -s user`.

| Option | Runs on | Needs | Best for |
|---|---|---|---|
| A. Local with Docker | Your computer | Docker running | Most people, public Registry only |
| B. Local with HCP Terraform | Your computer | Docker + HCP Terraform or Terraform Enterprise token | Reading your workspaces and private modules |
| C. Remote, hosted by HashiCorp | HashiCorp's servers | HCP Terraform token | No Docker on your machine |

**A. Local with Docker (public Registry, no token)**

```bash
claude mcp add terraform -s user -t stdio -- docker run -i --rm hashicorp/terraform-mcp-server
```

Only the `registry` toolset is on by default: public docs, versions and modules. Nothing in your cloud or HCP account is touched.

**B. Local with HCP Terraform or Terraform Enterprise**

Adds your private registry and workspaces. Create a token in HCP Terraform (User settings > Tokens), then:

```bash
export TFE_TOKEN="paste-your-token-in-your-own-terminal"

claude mcp add terraform -s user -e TFE_TOKEN=$TFE_TOKEN -t stdio -- \
  docker run -i --rm -e TFE_TOKEN hashicorp/terraform-mcp-server \
  --toolsets=registry,registry-private,terraform
```

For Terraform Enterprise, also pass your server address (with `https://`): add `-e TFE_ADDRESS=https://tfe.example.com` to `claude mcp add` and `-e TFE_ADDRESS` to `docker run`.

**C. Remote server hosted by HashiCorp**

```bash
claude mcp add terraform https://mcp.terraform.io/mcp -s user -t http \
  --header "Authorization: Bearer $TFE_TOKEN"
```

#### Build the MCP Docker image yourself (optional)

The commands above download HashiCorp's ready image, `hashicorp/terraform-mcp-server`, from Docker Hub. Build it from source instead when you want to read the code before running it, pin it to an exact release, or your company blocks Docker Hub. You only need Git and Docker: the Go compiler runs inside the build.

```bash
git clone https://github.com/hashicorp/terraform-mcp-server.git
cd terraform-mcp-server
git checkout v1.4.1        # a release tag; see the repository's Releases page for the latest
docker build --build-arg VERSION=dev -t terraform-mcp-server:dev .
```

If you have `make` (macOS, Linux), `make docker-build` does the same build.

Test it (stdio mode waits for input; press Ctrl+C to exit):

```bash
docker run -i --rm terraform-mcp-server:dev
```

Then use **`terraform-mcp-server:dev`** in place of `hashicorp/terraform-mcp-server` in any command in this README:

```bash
# Claude Code
claude mcp add terraform -s user -t stdio -- docker run -i --rm terraform-mcp-server:dev

# GitHub Copilot CLI
copilot mcp add terraform -- docker run -i --rm terraform-mcp-server:dev
```

In VS Code's `mcp.json`, change the last item of `args` to `"terraform-mcp-server:dev"`. To update, run `git pull` (or check out a newer tag) and build again.

**Check that it works**

```bash
claude mcp list
```

`terraform` should show as connected. Inside Claude Code, `/mcp` lists its tools. If the first start fails, run `docker pull hashicorp/terraform-mcp-server` and try again (the download may have timed out).

**Security**

- Never paste the token in a chat with Claude. Type it only in your own terminal.
- Claude Code saves the token in plain text in `~/.claude.json`. Don't share or commit that file.
- Tools that **change** HCP Terraform (create runs, apply, delete) stay off unless you set `ENABLE_TF_OPERATIONS=true`. Keep them off: the skill never runs `apply` anyway.
- HashiCorp advises against using the server with untrusted MCP clients or models.

**Requirements:** Python 3.9+. For validation, Terraform (or OpenTofu), TFLint and Trivy installed, **or** just Docker running.

## GitHub Copilot

The skill follows the open [Agent Skills](https://agentskills.io) standard, so it also works in GitHub Copilot: agent mode in VS Code, Visual Studio and JetBrains, the Copilot CLI and the Copilot cloud agent. Instructions, references and validation scripts work the same way. The specialist agents depend on subagents: where Copilot can't open them, the skill plays each role in sequence and says the review wasn't independent.

First, download the repository (macOS, Linux or Git Bash):

```bash
git clone --depth 1 https://github.com/Ch1c4n0/terraform-builder.git /tmp/terraform-builder
```

On Windows (PowerShell), clone to `$env:TEMP\terraform-builder` and use `Copy-Item -Recurse` in the steps below, as in Option 2 above.

### Copilot in VS Code (agent mode)

**Only in one project** (recommended, shared with your team through Git). From the project's root folder:

```bash
mkdir -p .github/skills
cp -r /tmp/terraform-builder/skills/terraform-builder .github/skills/
```

**In all your projects:** copy the folder into your personal skills folder, `~/.copilot/skills`:

```bash
mkdir -p ~/.copilot/skills
cp -r /tmp/terraform-builder/skills/terraform-builder ~/.copilot/skills/
```

**Check:** open a new chat in agent mode and type `/`: `terraform-builder` should be listed. You can also manage skills in **Chat: Open Customizations > Skills**.

**Terraform MCP Server in VS Code:** create `.vscode/mcp.json` in the project (or run **MCP: Open User Configuration** to use it everywhere):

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

Then start the server from the MCP view or from the `mcp.json` file itself, with Docker running.

### GitHub Copilot CLI

**In all your projects:**

```bash
mkdir -p ~/.copilot/skills
cp -r /tmp/terraform-builder/skills/terraform-builder ~/.copilot/skills/
```

**Only in one project:** use `.github/skills/` in the repository, the same as in VS Code.

**Check, inside `copilot`:**

```text
/skills reload
/skills list
/skills info terraform-builder
```

**Terraform MCP Server in the Copilot CLI** (saved in `~/.copilot/mcp-config.json`):

```bash
copilot mcp add terraform -- docker run -i --rm hashicorp/terraform-mcp-server
```

To use HCP Terraform or the remote server, run `/mcp add` inside `copilot` and fill in the form with the same values as options B or C above (token in an environment variable or header, never in a shared file).

> If you also use Claude Code, the Copilot CLI also reads `.claude/skills/` in a project, so a project skill installed there works in both.

## Board (usage dashboard)

`skills/board` ships with the plugin: run `/board` in Claude Code and a local page opens with tokens, cost, threads, plan/apply/validate, telemetry of the 15 agents and the final report of each project. It only counts sessions where this skill was used. Everything runs locally (Python 3, no packages).

Optional extras live in `board/`: terminal buttons for Claude Code (`board/mod`), a VS Code status bar extension (`board/vscode`) and a GitHub Copilot CLI skill (`board/copilot`, usage shown in AIU). Install steps are in [skills/board/README.md](skills/board/README.md).

### Show the buttons in Claude Code chats

The buttons **Terraform Builder**, **▣ Board** and **▸ Details** appear above the prompt in the Claude Code terminal and in the Claude Code panel in VS Code. They come from the `board-buttons` mod, published in the same marketplace as the skill, so two commands install everything (no copying, no environment variables):

```
/plugin marketplace add Ch1c4n0/terraform-builder
/plugin install terraform-builder@terraform-builder
/plugin install board-buttons@terraform-builder
```

Then run `/reload-plugins` (or restart) and open a new chat. **▣ Board** opens the dashboard in the browser and **▸ Details** shows the agents (the one running is colored and marked "working"). An `off / lite / full / ultra` selector next to them belongs to another plugin (ponytail), not to this mod.

**◫ Panel** (or `/tf-panel`) opens the Terraform Builder pane inside Claude, with the Overview, Agents, Terraform (ok/fail of init, validate, plan and apply) and Costs tabs. It opens by itself when a chat starts in a folder with `.tf` files (or one level down) and when the terraform-builder skill is used; closing it leaves a **▴ Terraform Builder panel** row above the prompt that opens it again.

**Purple frame.** The band and the panel have a purple frame: bright while the terraform-builder skill is working in the current turn or one of its agents is running (refreshed every 15 s).

### Resource diagram per project

In the board, open **Reports**: under each project name there is a diagram of the resources declared in its `.tf` files (subfolders such as `dev/` and `prd/` are drawn separately), with a line wherever one block refers to another. It shows what the code declares, not proof that it was applied. `data` blocks are left out.

The icons are the official AWS, Azure and Google Cloud ones. They are not in this repository: download them once to `~/.claude/board-icons` (about 17 MB), then open the board again:

```
python <skill folder>/board/scripts/board.py --icons
```

By downloading you accept each vendor's terms: [AWS](https://aws.amazon.com/architecture/icons/), [Azure](https://learn.microsoft.com/en-us/azure/architecture/icons/), [Google Cloud](https://cloud.google.com/icons). Without the icons, or for a type without one, the diagram shows a labelled box.

**Buttons don't show?** The mod needs Python 3 in the PATH (`python`) and the `terraform-builder` plugin installed. Check with `claude plugin list`. If Claude asks "Turn on the mods Claude writes in this session?", accept. Otherwise use `/board`. For a manual install from a clone, see [skills/board/README.md](skills/board/README.md).

### Calling an agent by name

Two ways to start, both from the plugin:

| You type | What happens |
|---|---|
| `/terraform-builder:terraform-builder <request>` | The skill decides: the agent of the provider always runs, even on a small request; larger ones get 2 to 4 specialists, then the reviewers. |
| `/terraform-builder:aws <request>` | Forces the `aws` specialist as a subagent, even on a small request. |

There is one command per agent, with the same name as its file in `agents/`: `aws`, `azure`, `gcp`, `oci`, `docker`, `database`, `infrastructure`, `devops`, `development`, `researcher`, and the reviewers `security-reviewer`, `simplicity-reviewer`, `architecture-reviewer`, `lifecycle-reviewer` and `plan-challenger`. Type `/terraform-builder:` to see the list.

```
/terraform-builder:azure API in a container with private PostgreSQL, folder: api
/terraform-builder:security-reviewer review the folder prod
```

The commands live in `commands/` and only ask the skill to call that agent, so the skill's rules still apply (validation, one author, the "Agents" line in the delivery). A shorter `/terraform-builder` alone is not documented by Claude Code; try it, and if it is not listed, use the full name.

## Usage examples

You don't need to call the skill by name. Just ask in plain language:

```text
Create a Terraform for a private S3 bucket for backups that deletes files after 90 days
```

```text
I want to learn Terraform using Docker on my PC. Bring up nginx and Postgres, split into dev and prd
```

```text
I have a Node API in a container and want to put it on Azure with a Postgres database, in production.
The database must not be open to the internet
```

```text
Deploy my API to Google Cloud Run with Cloud SQL Postgres, production, following Google's Well-Architected
```

```text
Review this main.tf and make it leaner. It's already in production, so the buckets must not be destroyed
```

Each answer ends with:

```
What was created:  short summary and folder tree
Validation:        each step as passed / failed / did not run
Assumptions:       choices you may want to change, including those that cost money
Well-Architected:  pillar decisions and trade-offs (production only)
Agents:            who was called, and which review findings were applied or discarded
How to use:        init, plan and apply commands, starting with dev
```

## How it works

The skill, agents and scripts are written in English so the plugin works anywhere. It answers in the language of your request: ask in Portuguese, Spanish or any other language and the delivery comes back in it. `README.pt-BR.md` is the Portuguese version of this file.

```
Understand → Choose size → Research → Organize → Write → Validate → Review → Deliver
```

1. **Understand:** reads your existing `.tf` files and asks only what changes the result.
2. **Choose size:** the agent of the provider always runs; larger requests call 2 to 4 specialists.
3. **Research:** confirms versions and arguments in the official documentation.
4. **Organize:** files per resource, folders per environment.
5. **Write:** follows HashiCorp's style guide and the cloud's best practices.
6. **Validate:** runs the validation script and fixes the cause, up to 3 rounds.
7. **Review:** independent reviewers that did not see the author's reasoning.
8. **Deliver:** files plus an honest report.

## Agents

> File paths below are relative to `skills/terraform-builder/`.
Agents are instructions for subagents. Specialists **only advise**: a single author writes the code, which keeps names and style consistent. The skill calls only the ones that matter for the request, because every agent costs tokens and tends to add things.

Each agent's color is the same one the Board shows in **▸ Details** (alphabetical order of the file name).

**Clouds and platforms**

| Agent | File | Role |
|---|---|---|
| ![aws](https://img.shields.io/badge/aws-34d399?style=flat-square) AWS | `agents/aws.md` | Service choice, provider traps, Well-Architected |
| ![azure](https://img.shields.io/badge/azure-fb923c?style=flat-square) Azure | `agents/azure.md` | Service choice, checklist codes (SE, RE, CO), service guides |
| ![gcp](https://img.shields.io/badge/gcp-60a5fa?style=flat-square) Google Cloud | `agents/gcp.md` | Service choice, IAM, Cloud SQL, Well-Architected |
| ![oci](https://img.shields.io/badge/oci-38bdf8?style=flat-square) Oracle Cloud | `agents/oci.md` | Compartments, networking, Autonomous Database |
| ![docker](https://img.shields.io/badge/docker-a78bfa?style=flat-square) Docker | `agents/docker.md` | Local containers, a cost-free way to learn |

**Areas**

| Agent | File | Role |
|---|---|---|
| ![database](https://img.shields.io/badge/database-f472b6?style=flat-square) Database | `agents/database.md` | Protection, backup, passwords, changes without data loss |
| ![infrastructure](https://img.shields.io/badge/infrastructure-f87171?style=flat-square) Infrastructure | `agents/infrastructure.md` | Network, availability, cost |
| ![devops](https://img.shields.io/badge/devops-facc15?style=flat-square) DevOps | `agents/devops.md` | State, environments, pipelines, OIDC credentials |
| ![development](https://img.shields.io/badge/development-2dd4bf?style=flat-square) Development | `agents/development.md` | What the app needs, modules, tests |
| ![researcher](https://img.shields.io/badge/researcher-fbbf24?style=flat-square) Researcher | `agents/researcher.md` | Providers without a specialist (Cloudflare, Kubernetes...) |

**Reviewers** (after validation passes)

| Agent | File | Role |
|---|---|---|
| ![security-reviewer](https://img.shields.io/badge/security--reviewer-a3e635?style=flat-square) Security | `agents/security-reviewer.md` | Exposure, secrets in state, data loss |
| ![simplicity-reviewer](https://img.shields.io/badge/simplicity--reviewer-d4a373?style=flat-square) Simplicity | `agents/simplicity-reviewer.md` | What can be removed, and whether the request was met |
| ![architecture-reviewer](https://img.shields.io/badge/architecture--reviewer-7c83ff?style=flat-square) Architecture | `agents/architecture-reviewer.md` | Pillar-by-pillar check against Well-Architected (production) |
| ![lifecycle-reviewer](https://img.shields.io/badge/lifecycle--reviewer-4ade80?style=flat-square) Lifecycle | `agents/lifecycle-reviewer.md` | What the plan will destroy or recreate (only with existing state or `destroy`/`replace`) |
| ![plan-challenger](https://img.shields.io/badge/plan--challenger-e879f9?style=flat-square) Plan challenger | `agents/plan-challenger.md` | Plan vs request, blind to the author's reasoning (only with a plan) |

## References

Loaded only when needed, to save context.

| File | Content |
|---|---|
| `references/best-practices.md` | Lean code rules, file layout, versions, naming, `count` vs `for_each`, `moved` |
| `references/security.md` | Network, IAM, secrets (`sensitive` vs write-only vs managed), per-cloud defaults |
| `references/organization.md` | Files per resource, folders per environment, separate state per environment |
| `references/well-architected.md` | How much of each pillar to apply, and what becomes code |
| `references/testing.md` | `terraform test` with `mock_provider`, no cloud account and no cost |
| `references/mcp.md` | Terraform MCP Server call order, with a fallback when it's not connected |
| `references/official-sources.md` | Official sources: developer.hashicorp.com, get-started tutorials, frameworks |
| `references/specialist-contract.md` | Shared response format for every specialist |

## Scripts

Plain Python, no external libraries.

| Script | What it does | Example |
|---|---|---|
| `validate.py` | Validates without creating resources or using cloud credentials; `--only trivy` rechecks a single step; lists any silenced alerts | `python3 scripts/validate.py my-project` |
| `scaffold.py` | Creates the module and environment folders; never overwrites | `python3 scripts/scaffold.py shop --provider aws --region sa-east-1 --envs dev,prd --files vpc,rds` |
| `organize.py` | Splits a large `main.tf` into one file per resource (`main.tf` keeps only `terraform` and the provider); previews first and keeps a backup | `python3 scripts/organize.py my-project --write` |
| `check_structure.py` | Finds environments sharing the same state, version differences, providers inside modules | `python3 scripts/check_structure.py my-project` |
| `registry.py` | Latest versions and docs from the Terraform Registry | `python3 scripts/registry.py docs aws s3_bucket` |
| `hcl_blocks.py` | Reads `.tf` block structure; shared by the other scripts | — |

The first validation downloads each provider once into a shared cache (`~/.cache/terraform-builder`, or the Docker volume `terraform-builder-cache` on Windows and macOS); later runs, environments and projects reuse it. Installing Terraform locally is faster than running it through Docker.

`validate.py` exit codes: `0` everything passed, `1` something failed, `2` nothing failed but some step could not run.

Example structure created by `scaffold.py`:

```
shop/
├── modules/app/        what is the same in every environment
│   ├── vpc.tf
│   └── rds.tf
└── environments/
    ├── dev/            main.tf (terraform + provider only) + app.tf (module call with dev values)
    └── prd/            the same files, with prd values and its own state
```

The rule is always the same: **`main.tf` is always the provider** (the `terraform` version block plus the `provider` block, no `terraform.tf` or `providers.tf`); each resource goes in the file of its service (`s3.tf`, `rds.tf`), even in a small request, and each module call in `<module>.tf`. `check_structure.py` warns when a resource ends up in `main.tf`.

## Hooks

The plugin ships hooks in `hooks/hooks.json` that run on their own (Python 3, no packages; no Python means they do nothing). They protect the project while Claude works and act on Terraform commands, `.tf` files and Terraform projects. The secret guard is the exception: it blocks `.tfvars` and `.env` in any project. Any unexpected error in a hook is ignored.

| Hook | Event | What it does |
|---|---|---|
| **Format** | After editing a `.tf` or `.tfvars` | Runs `terraform fmt` (or `tofu fmt`) on the file. Skips if neither is installed. |
| **Validate** | After editing a `.tf` | Runs `terraform validate` in that folder, only if it was already initialized (`.terraform/` exists), and hands the error back to Claude to fix right away. |
| **Secret in code** | After editing a `.tf`, `.tfvars` or `.tf.json` | Looks for AWS keys, private keys, GitHub tokens and literal values in `password`, `secret`, `token`, `api_key` fields. Reports the line, never the value. Add `# tf-hooks: ignore` to a line you checked. |
| **Dangerous command** | Before a Bash or PowerShell command | **Blocks** `destroy`, `apply -destroy`, `apply -auto-approve`, `force-unlock`, `state rm` and `state push`. **Asks you** before `apply`, `import`, `taint`, `untaint`, `state mv` and `workspace delete`. Works with `terraform`, `tofu`, `terraform.exe`, `docker run hashicorp/terraform`, `bash -c "..."`, `pwsh -Command "..."` and `Invoke-Expression "..."`. Text that only mentions a command (`echo`, `git commit -m`) passes. |
| **Mandatory agent** | Before editing a `.tf` and before a Terraform command | **Blocks** until the agent of the code's provider (`aws`, `azure`, `gcp`, `oci`, `docker`, or `researcher` for others) has run as a subagent for the current request; also `database` when a database or cache resource is written. `terraform version` passes. After 3 blocks in the same request it lets the action through, so a session without subagents is not stuck. |
| **Commit guard** | Before `git add` and `git commit` | **Blocks** state (`*.tfstate*`) and `.terraform/`. **Asks** for `*.tfvars` and `.env`. It also looks at what `git add -A`, `git add .` and `commit -a` would include. `.terraform.lock.hcl` and `*.example` files pass. |
| **Protected files** | Before editing or reading | **Blocks** editing state, `.terraform/` and `.terraform.lock.hcl` (use `terraform init -upgrade`). **Blocks** reading or searching state, `.tfvars`, `.env` and lines of `.tf` with a literal secret, through Read, Grep and the common shell readers, plus `state pull`, `output <name>/-json/-raw` and `show -json`. It reduces the risk, it is not a guarantee: scripts, `python -c`, bare `git diff` or `git log -p`, attached or `@` mentioned files and unknown secret formats get through. |
| **Context** | Session start, resume and after compaction | In a Terraform project, tells Claude the Terraform version, whether Docker exists, which folders have `.tf` and the safety rules. Because it also runs after compaction, the rules are not lost in a long session. |
| **Block a failed finish** | When Claude stops | If the last `terraform validate` failed, blocks the finish once and asks Claude to fix it or say it was not validated. |
| **Notify** | When Claude stops | Desktop notification (Windows, macOS with `osascript`, Linux with `notify-send`) in Terraform projects. |
| **Log agents** | When a subagent ends | Appends the agent, session and time to `~/.claude/terraform-builder/subagents.jsonl`. The Board does not read this file yet. |

**Windows:** the command and commit guards cover both shells Claude uses, Bash and PowerShell.

**Turn one off:** `/hooks` lists them, or disable the plugin. To run them without the plugin, copy `hooks/` and reference `hooks/run.sh <name>` from your `settings.json`.

**Limits:** the command guard reads the command text. It does not see a command hidden in a script (`./deploy.sh`) or built from variables, so it is a safety net, not a security boundary. For that, use credentials without permission to destroy. Tested on Windows with Git Bash; installed through `/plugin install`, the `sh ${CLAUDE_PLUGIN_ROOT}/hooks/run.sh` call is not yet tested on macOS and Linux.

Test: `python hooks/test_tf_hooks.py` (needs `sh` and `git`).

## Tests (evals)

The `evals/` folder has test cases in the `claude plugin eval` format: S3 bucket, private Postgres on AWS, refactoring without destroying, API with Postgres on Azure, dev/prd with Docker and Cloud Run in production. Each one lists what a good answer must contain.

```
claude plugin eval . --runs 1 -j 3 --ablation none --no-publish --scaffold --allow-tools Write Edit Agent
```

It uses your account and costs a few dollars per round. On Windows it only runs without a shell, as above, because there is no sandbox for it there: the code is graded but not validated. On Linux or macOS, add `Bash` to `--allow-tools`.

## Safety

- Never runs `apply`, `destroy`, `import` or `state` commands. It hands you the command instead.
- `plan` only when you ask, because it uses real credentials.
- `validate.py` hides cloud credentials from the tools and uses pinned Docker image versions, never `latest`.
- Reports a step as "passed" only when the script showed it passed.

## Status

The scripts were tested with simulated tools and against 756 `.tf` files from public modules. The skill hasn't yet been tested end to end with a real Terraform installation. Feedback and issues are welcome.

## Official sources

- [Terraform documentation](https://developer.hashicorp.com/terraform) and [style guide](https://developer.hashicorp.com/terraform/language/style)
- Get-started tutorials: [AWS](https://developer.hashicorp.com/terraform/tutorials/aws-get-started), [Azure](https://developer.hashicorp.com/terraform/tutorials/azure-get-started), [GCP](https://developer.hashicorp.com/terraform/tutorials/gcp-get-started), [OCI](https://developer.hashicorp.com/terraform/tutorials/oci-get-started), [Docker](https://developer.hashicorp.com/terraform/tutorials/docker-get-started), [HCP Terraform](https://developer.hashicorp.com/terraform/tutorials/cloud-get-started)
- Well-Architected: [AWS](https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.html), [Azure](https://learn.microsoft.com/en-us/azure/well-architected/), [Google Cloud](https://docs.cloud.google.com/architecture/framework)
- [Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server)

> The skill's instructions are written in Portuguese, but it answers in your language.
