# Board · Terraform Builder

Local usage dashboard for the **Terraform Builder** skill: tokens, cost, threads, plan/apply/validate, telemetry for the 15 agents and the final conclusions of each project.

## How to open it

- In the terminal: the **▣ Board** button (opens the page in the browser) and **▸ Details** (opens the agents panel right below the prompt).
- Through the skill: `/board`.
- Page menu: **Dashboard**, **Agents** and **Reports**.

The agent of the provider runs as a subagent in every request. When an agent file was only read with `cat` or `sed`, the Board shows this as "N read" (and "read only" when it was never called), separate from subagent calls.

The Board only counts sessions where the Terraform Builder skill was invoked. Calling an agent outside the skill does not show up in it.

**Purple frame.** While the band is collapsed (Details closed) it has a purple frame: dim at rest, bright while the terraform-builder skill is working in the current turn or one of its agents is running (refreshed every 15 s).

### Resource diagram per project

In the board, open **Reports**: under each project name there is a diagram of the resources declared in its `.tf` files (subfolders such as `dev/` and `prd/` are drawn separately), with a line wherever one block refers to another. It shows what the code declares, not proof that it was applied. `data` blocks are left out.

The icons are the official AWS, Azure and Google Cloud ones. They are not in this repository: download them once to `~/.claude/board-icons` (about 17 MB), then open the board again:

```
python <this folder>/scripts/board.py --icons
```

By downloading you accept each vendor's terms: [AWS](https://aws.amazon.com/architecture/icons/), [Azure](https://learn.microsoft.com/en-us/azure/architecture/icons/), [Google Cloud](https://cloud.google.com/icons). Without the icons, or for a type without one, the diagram shows a labelled box.

## When to use each agent

Ask for it by name, or describe the request and the skill picks 2 to 4 specialists. Each agent spends tokens, so for a small request (up to about 5 resources) the skill runs only the agent of the provider, which is always mandatory.

### Specialists (before writing the code)

| Agent | Use when | Example request |
|---|---|---|
| **aws** | The request involves AWS | `Terraform Builder, agent aws: VPC with 2 private subnets and an ECS Fargate service behind an ALB.` |
| **azure** | The request involves Azure | `Terraform Builder, agent azure: resource group, storage account with encryption and a private endpoint.` |
| **gcp** | The request involves Google Cloud | `Terraform Builder, agent gcp: Cloud Storage bucket with versioning and a read-only service account.` |
| **oci** | The request involves Oracle Cloud | `Terraform Builder, agent oci: compartment, VCN and an Always Free instance.` |
| **docker** | Local containers created by Terraform | `Terraform Builder, agent docker: run local nginx and redis with their own network and a volume.` |
| **database** | Create, migrate or change a database, cache or data that must not be lost | `Terraform Builder, agent database: managed PostgreSQL with backup, no public access and deletion protection.` |
| **infrastructure** | Network, compute, high availability and cost | `Terraform Builder, agent infrastructure: design the network and compute for 2 zones and tell me what costs the most.` |
| **devops** | Remote state, environments, pipeline, credentials, team work | `Terraform Builder, agent devops: remote state with locking, dev and prd folders and a GitHub Actions pipeline.` |
| **development** | Publish an application, create a reusable module, tests | `Terraform Builder, agent development: turn this into a reusable module with validated variables and a .tftest.hcl test.` |
| **researcher** | Provider without a specialist (Cloudflare, Kubernetes, GitHub...) | `Terraform Builder, agent researcher: DNS record and WAF rule on Cloudflare, confirming the current provider version.` |

### Reviewers (after validation passes)

| Agent | Use when | Example request |
|---|---|---|
| **security-reviewer** | Before applying: secrets, public access, encryption, permissions | `Terraform Builder, agent security-reviewer: review the current folder and list only real risks.` |
| **simplicity-reviewer** | The code got big: extra resources, variables or modules | `Terraform Builder, agent simplicity-reviewer: what can be removed or merged without changing the result?` |
| **architecture-reviewer** | Production on AWS, Azure or GCP: checks against the cloud's Well-Architected Framework | `Terraform Builder, agent architecture-reviewer: check this code against the Azure Well-Architected Framework.` |
| **lifecycle-reviewer** | State already exists or the plan shows destroy/replace: what will be deleted or recreated | `Terraform Builder, agent lifecycle-reviewer: what will this plan destroy or recreate?` |
| **plan-challenger** | You have the plan output and want to check it against the request, without the author's bias | `Terraform Builder, agent plan-challenger: does this plan do only what I asked?` |

The first two reviewers run together; in production include the architecture one.

## Common combinations

- Containerized API with Postgres on Azure: `azure` + `database` + `development`, then the reviewers.
- GitHub Actions pipeline for AWS Terraform: `aws` + `devops`.
- Same application on AWS and GCP: `aws` + `gcp` + `infrastructure`, one directory per cloud.
- Review existing Terraform: `terraform validate` first, then `security-reviewer` + `simplicity-reviewer`.

## To see everything working

1. Invoke the skill (for example, `Use the terraform-builder to ...`).
2. Click **▸ Details**: the running agent is highlighted and shows "working".
3. Click **▣ Board** and open **Agents** for the telemetry by color, and **Reports** to read the final conclusion.

## Files

- `SKILL.md`: instructions for the `/board` skill.
- `scripts/board.py`: reads the transcripts in `~/.claude/projects` and generates the data.
- `scripts/page.html`: the Board page.
- The terminal mod lives in `~/.claude/dev-mods/*/board-buttons/`.

Cost is an estimate from a fixed price table (`PRICES` in `board.py`). "Working" is inferred from recent activity of the agent file.

## Installation

Everything runs locally, only with Python 3 (no extra packages). The source folders live inside this skill: `mod/` (Claude Code buttons), `vscode/` (VS Code extension) and `scripts/`.

### 1. `/board` skill in Claude Code

With the `terraform-builder` plugin installed or updated (`/plugin update`), `skills/board` comes along. As a standalone skill, the folder `~/.claude/skills/board` is the skill. On another machine, copy the whole folder to `~/.claude/skills/board` and restart Claude Code. Test it with `/board`.

### 2. Buttons in the Claude Code terminal (mod)

The `board-buttons` mod draws "Terraform Builder", "▣ Board" and "▸ Details" above the prompt.

1. Copy `board/mod/board-buttons` (from this repository) to a fixed folder, for example `~/.claude/mods/board-buttons`.
2. Start Claude Code pointing to it:
   ```
   claude --plugin-dir ~/.claude/mods/board-buttons
   ```
   To avoid repeating the flag, set the environment variable `CLAUDE_CODE_PLUGIN_DIRS` to that path.
3. Confirm with `claude plugin validate ~/.claude/mods/board-buttons`. The README, LICENSE and icon warnings are only from the catalog and can be ignored.

The mod looks for the script at `~/.claude/skills/board/scripts/board.py` and, if it does not find it, in the `board` skill of the `terraform-builder` plugin, so the skill must be installed (step 1).

During development, a session mods folder (`~/.claude/dev-mods/<session-id>/`) is reloaded automatically when Claude Code asks "Turn on the mods Claude writes in this session?" and you accept.

### 3. Claude Code inside VS Code

The Claude Code extension for VS Code uses the same engine, so the `--plugin-dir` above should also work there. Set `CLAUDE_CODE_PLUGIN_DIRS` in the environment that starts VS Code (or in the user environment variables on Windows) and restart. I have not tested the buttons on this surface; if they do not appear, use the extension in step 5 or `/board`.

## GitHub Copilot

### 4. Copilot CLI skill

Copy `board/copilot` to `~/.copilot/skills/board` (or run `/skills reload` if your Copilot CLI has that command). Ask "open the board". It reads `~/.copilot/session-state`. Usage appears in AIU, Copilot's unit.

### 5. VS Code extension (status bar buttons)

The extension adds three items to the status bar, at the bottom of VS Code: **Terraform Builder** (purple), **Board** (green) and **Details** (orange). "Board" opens the full panel inside VS Code and "Details" opens directly on the Agents screen. The panel updates itself every 5 seconds, without losing filters or open cards.

It reads the **GitHub Copilot CLI** sessions (`~/.copilot/session-state`), not the Claude Code ones, and shows usage in AIU, Copilot's unit.

**Requirements**

- VS Code 1.80 or newer.
- Python 3 on the PATH (command `python`). No extra packages.
- For the panel to have data: the Terraform Builder skill installed in Copilot and used in at least one session. Without it the panel opens empty.

**Install (Windows, PowerShell)**

1. Download the repository, if you do not have it yet:
   ```powershell
   git clone https://github.com/Ch1c4n0/terraform-builder.git "$env:USERPROFILE\src\terraform-builder"
   ```
2. Copy the extension folder to the VS Code extensions folder, with this exact name:
   ```powershell
   Copy-Item -Recurse -Force "$env:USERPROFILE\src\terraform-builder\board\vscode\terraform-board" "$env:USERPROFILE\.vscode\extensions\local.terraform-board-0.1.0"
   ```
   If the destination folder already exists, delete it first (`Remove-Item -Recurse -Force`). Otherwise `Copy-Item` creates a `terraform-board` folder inside it and the extension does not load.
3. Close **all** VS Code windows and open it again (or run "Developer: Reload Window" in each open window).

On macOS and Linux, copy `board/vscode/terraform-board` to `~/.vscode/extensions/local.terraform-board-0.1.0` with `cp -r` and restart VS Code.

**Check that it works**

1. Press `Ctrl+Shift+P` and type "Terraform Builder". "Terraform Builder: Open Board" and "Terraform Builder: Open Details (agents)" should appear. If they do, the extension is active.
2. Look at the status bar. If the items are not visible, right-click the bar and check "Terraform Builder", "Board" and "Details": items get hidden when the bar is full or when they were unchecked.
3. In `Ctrl+Shift+X`, search for `@installed local`: "Terraform Builder Board" should be enabled.

**Configuration**

- `terraformBoard.python`: Python executable used to generate the panel (default `python`). Change it to `py` or to the full path if the `python` command does not exist.

**Common problems**

- **Nothing appears after copying:** a VS Code window was open before the copy. Close all of them and open again.
- **The commands exist, but the bar does not show the items:** right-click the status bar and enable the three items.
- **"Terraform Builder Board: ..." in red when clicking:** Python was not found or failed. Adjust `terraformBoard.python` and test in the terminal: `python "%USERPROFILE%\.vscode\extensions\local.terraform-board-0.1.0\scripts\board_copilot.py" --json`.
- **The panel opens empty:** there is no Copilot CLI session with the Terraform Builder skill loaded. Install the skill in Copilot (repository README, "GitHub Copilot" section) and use it in a session.
- **The error "Failed to parse package.json" in the VS Code logs:** the copy was interrupted and the file was left empty. Delete the extension folder and copy again.
- **The Copilot chat says the context does not fit:** that comes from the chosen model, not from the extension. Switch to a model with a larger window or turn off MCP servers. The extension buttons do not use the chat.

**Update:** delete the `local.terraform-board-0.1.0` folder, copy the new version and restart VS Code.

**Uninstall:** delete the `local.terraform-board-0.1.0` folder and restart VS Code.

**Limits:** the extension only reads Copilot CLI sessions, not the VS Code chat ones. The names of the Copilot skill and subagent tools it looks for (`skill`, `task`, `runSubagent`) are assumptions and have not yet been seen in real sessions. "Working" is inferred from recent activity, since Copilot does not expose an official signal.
