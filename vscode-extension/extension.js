'use strict';
const vscode = require('vscode');
const fs = require('node:fs');
const path = require('node:path');

function activate(context) {
  if (process.platform !== 'win32' || !process.env.LOCALAPPDATA) return;
  const folder = path.join(process.env.LOCALAPPDATA, 'ClawdDesktop');
  let last = 0, previous = '';
  function signal(type) {
    const now = Date.now();
    if (type === previous && now - last < 3500) return;
    last = now;
    previous = type;
    // Never store file names, commands, terminal output or diagnostic text.
    try {
      fs.mkdirSync(folder, { recursive: true });
      fs.writeFileSync(path.join(folder, 'reaction.txt'), type);
    } catch {}
  }
  // Only accept a direct commit command; do not retain command lines.
  function isCommit(text) {
    if (typeof text !== 'string') return false;
    const parts = text.trim().split(/\s+/);
    if (!/^(?:git|git\.exe)$/i.test(parts[0]) || parts[1] !== 'commit') return false;
    return !parts.slice(2).some(part => /^(?:--dry-run|--help|-h|--interactive|-i|--patch|-p)$/i.test(part) || /[;&|`\r\n]/.test(part));
  }
  const test = /\b(?:pytest|unittest|jest|vitest|mocha|ctest|cypress|playwright|tests?|testng)\b/i;
  const save = vscode.workspace.onDidSaveTextDocument(doc => {
    if (doc.uri.scheme !== 'file') return;
    setTimeout(() => {
      if (!doc.isClosed && vscode.languages.getDiagnostics(doc.uri)
        .some(d => d.severity === vscode.DiagnosticSeverity.Error)) signal('error');
    }, 850);
  });
  const task = vscode.tasks.onDidEndTaskProcess(e => {
    if (e.exitCode == null) return;
    const info = e.execution.task;
    if (e.exitCode !== 0) signal('error');
    else if (isCommit(info.execution?.commandLine) || (typeof info.execution?.command === 'string' && isCommit([info.execution.command, ...(info.execution.args || [])].join(' '))) || (typeof info.execution?.process === 'string' && isCommit([info.execution.process, ...(info.execution.args || [])].join(' ')))) signal('commit');
    else if (info.group === vscode.TaskGroup.Test || test.test(info.name)) signal('passed');
  });
  const shell = vscode.window.onDidEndTerminalShellExecution(e => {
    if (e.exitCode == null) return;
    const text = e.execution.commandLine.value.trim();
    const isTest = /^(?:(?:uv run |poetry run |pipenv run |npx |bunx |pdm run )?(?:(?:py(?:thon[\d.]*)?)\s+-m\s+)?(?:pytest|unittest|jest|vitest|mocha|ctest|playwright test)|(?:npm|yarn|pnpm|bun|cargo|go|dotnet|mvn|gradle|make)\s+(?:run\s+)?(?:test|t))\b/i.test(text);
    const isCode = /^(?:py(?:thon[\d.]*)?|node|tsc|gcc|g\+\+|javac|java|dotnet|cargo|go|make|cmake|ruff|mypy|npm|pnpm|yarn|uv|deno|bun)\b/i.test(text);
    if (e.exitCode === 0 && isCommit(text)) signal('commit');
    else if (isTest || (isCode && e.exitCode !== 0)) signal(e.exitCode === 0 ? 'passed' : 'error');
  });
  // Git is optional and may become available after this extension starts.
  const repositories = new Map();
  let gitApi = null, gitEvents = [];
  function disconnectGit() {
    for (const disposable of gitEvents) disposable.dispose();
    gitEvents = [];
    for (const disposable of repositories.values()) disposable.dispose();
    repositories.clear();
    gitApi = null;
  }
  function addRepository(repo) {
    if (!repositories.has(repo) && typeof repo.onDidCommit === 'function')
      repositories.set(repo, repo.onDidCommit(() => signal('commit')));
  }
  function connectGit() {
    try {
      const ext = vscode.extensions?.getExtension('vscode.git');
      if (!ext?.isActive) { if (gitApi) disconnectGit(); return; }
      const api = ext.exports?.getAPI(1);
      if (!api || api === gitApi) return;
      disconnectGit();
      gitApi = api;
      for (const repo of api.repositories || []) addRepository(repo);
      gitEvents.push(api.onDidOpenRepository(addRepository));
      gitEvents.push(api.onDidCloseRepository(repo => {
        repositories.get(repo)?.dispose();
        repositories.delete(repo);
      }));
    } catch { disconnectGit(); }
  }
  if (vscode.extensions) {
    connectGit();
    context.subscriptions.push(vscode.extensions.onDidChange(connectGit));
    context.subscriptions.push({ dispose: disconnectGit });
  }
  context.subscriptions.push(save, task, shell);
}
module.exports = {activate};
