const vscode = require('vscode'), cp = require('child_process'), path = require('path'), fs = require('fs')

let panel, timer

function py(ctx, args) {
  const exe = vscode.workspace.getConfiguration('terraformBoard').get('python', 'python')
  return new Promise((res, rej) =>
    cp.execFile(exe, [path.join(ctx.extensionPath, 'scripts', 'board_copilot.py'), ...args], { maxBuffer: 64e6, timeout: 20000 },
      (e, out, err) => (e ? rej(new Error(err || e.message)) : res(out))))
}

async function open(ctx, view) {
  try {
    const dir = ctx.globalStorageUri.fsPath
    fs.mkdirSync(dir, { recursive: true })
    const file = path.join(dir, 'board.html')
    await py(ctx, ['--once', file, '--view', view])
    if (!panel) {
      panel = vscode.window.createWebviewPanel('terraformBoard', 'Terraform Builder · Board', vscode.ViewColumn.Active, { enableScripts: true, retainContextWhenHidden: true })
      panel.onDidDispose(() => { panel = undefined; clearInterval(timer) })
      // Live refresh: send fresh data to the page without reloading it, so filters and open cards stay.
      timer = setInterval(async () => {
        if (panel && panel.visible) try { panel.webview.postMessage(JSON.parse(await py(ctx, ['--json']))) } catch { /* next tick */ }
      }, 5000)
    }
    panel.webview.html = fs.readFileSync(file, 'utf8')
    panel.reveal()
  } catch (e) {
    vscode.window.showErrorMessage('Terraform Builder Board: ' + e.message)
  }
}

function item(text, color, command, priority, tooltip) {
  const s = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, priority)
  Object.assign(s, { text, color, command, tooltip })
  s.show()
  return s
}

exports.activate = (ctx) => {
  ctx.subscriptions.push(
    vscode.commands.registerCommand('terraformBoard.board', () => open(ctx, 'dashboard')),
    vscode.commands.registerCommand('terraformBoard.details', () => open(ctx, 'agentes')),
    item('Terraform Builder', '#a47be0', 'terraformBoard.board', 1003, 'Terraform Builder'),
    item('$(graph) Board', '#34d399', 'terraformBoard.board', 1002, 'Abrir o Board'),
    item('$(list-unordered) Details', '#fb923c', 'terraformBoard.details', 1001, 'Agentes: chamadas, tokens e consumo')
  )
}
exports.deactivate = () => clearInterval(timer)
