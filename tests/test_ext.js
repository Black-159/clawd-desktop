const assert = require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path');
const f=path.join(__dirname,'ext_test');
process.env.LOCALAPPDATA=f;
const signal=path.join(f,'ClawdDesktop','reaction.txt');
const hooks={};
let commitHandler, disposed = false, openHandler, closeHandler;
const repo = {onDidCommit(fn){commitHandler=fn; return {dispose(){disposed=true}}}};
const api = {repositories:[repo], onDidOpenRepository(fn){openHandler=fn; return {dispose(){}}}, onDidCloseRepository(fn){closeHandler=fn; return {dispose(){}}}};
const vscode={
  extensions:{getExtension(){return {isActive:true,exports:{getAPI(){return api}}}},onDidChange(){return {dispose(){}}}},
  workspace:{onDidSaveTextDocument(fn){hooks.save=fn}},
  languages:{getDiagnostics(){return [{severity:1}]}},DiagnosticSeverity:{Error:1},
  tasks:{onDidEndTaskProcess(fn){hooks.task=fn}},TaskGroup:{Test:42},
  window:{onDidEndTerminalShellExecution(fn){hooks.end=fn}}
};
const Module=require('node:module');const load=Module._load;
Module._load=function(id,...args){return id==='vscode'?vscode:load.call(this,id,...args)};
Date.now=(()=>{let now=0;return ()=>now+=4000})();
const read=()=>fs.readFileSync(signal,'utf8');
require('../vscode-extension/extension.js').activate({subscriptions:[]});
hooks.task({exitCode:0,execution:{task:{name:"test",group:42}}});
assert.equal(read(),'passed');
for(const [val,code,result] of [['py x.py',1,'error'],['echo test',0,'error'],['py -m pytest -q',0,'passed'],['pytest',1,'error'],['npm test',0,'passed'],['git status',1,'passed']]){
  hooks.end({exitCode:code,execution:{commandLine:{value:val}}});
  assert.equal(read(),result);
}
for (const [cmd, code, expected] of [['git commit -m hello', 0, 'commit'], ['git commit --dry-run', 0, 'passed'], ['git commit --help', 0, 'passed'], ['git commit -m hello', 1, 'passed']]) {
  hooks.task({exitCode:0,execution:{task:{name:'test',group:42}}});
  hooks.end({exitCode:code,execution:{commandLine:{value:cmd}}});
  assert.equal(read(),expected);
}
hooks.task({exitCode:0,execution:{task:{name:'build',execution:{commandLine:'git commit -m ok'}}}});
assert.equal(read(),'commit');
commitHandler();
assert.equal(read(),'commit');
openHandler(repo);
closeHandler(repo);
assert.equal(disposed,true);
hooks.save({uri:{scheme:'file'}});
setTimeout(()=>{assert.equal(read(),'error'); console.log("VS Code event simulations passed")},1020);

