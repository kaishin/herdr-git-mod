#!/usr/bin/env python3
"""Exercise populated native descriptions, including deferred rows, without network or Git writes.

--preview installs an isolated synthetic mod, opens it as a window, and leaves it
for a screenshot. Run --clean-preview afterward. It never writes a layout.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("HERDR_APP_HOME", "~/.config/herdr-app")).expanduser()
PREVIEW = HOME / "mods/Git-Development-Preview"
FIXTURE = '''import Git from "./view.js";
import { v_flex } from "gpui-base";
import { layoutLanes } from "./lanes.js";
import { slimPR, prProblem } from "./model.js";
const hash = n => String(n).repeat(40);
const commits = [
  {hash:hash(1),parents:[hash(2),hash(3)],subject:"Merge pull request #42: preserve branch context",author:"Alex",time:Date.now()/1000-1800,refs:["HEAD -> refs/heads/main","refs/remotes/origin/main"]},
  {hash:hash(2),parents:[hash(4)],subject:"Keep the active checkout when focus moves",author:"Sam",time:Date.now()/1000-3600,refs:[]},
  {hash:hash(3),parents:[hash(5)],subject:"Refuse stale branch switches",author:"Alex",time:Date.now()/1000-7200,refs:["refs/heads/fix/context"]},
  {hash:hash(4),parents:[hash(6)],subject:"Add keyboard navigation to pull requests",author:"Sam",time:Date.now()/1000-9000,refs:[]},
  {hash:hash(5),parents:[hash(6)],subject:"Validate checkout before a Git operation",author:"Alex",time:Date.now()/1000-10000,refs:[]},
  {hash:hash(6),parents:[hash(7)],subject:"Show review decisions separately from CI",author:"River",time:Date.now()/1000-14000,refs:["tag: refs/tags/v0.2.0"]},
  {hash:hash(7),parents:[],subject:"Introduce the Git panel",author:"River",time:Date.now()/1000-16000,refs:[]},
];
const prs = [
  {number:43,title:"Keep branch switching tied to the checkout",author:{login:"alex"},headRefName:"fix/context",headRefOid:hash(3),baseRefName:"main",reviewDecision:"APPROVED",statusCheckRollup:[{conclusion:"SUCCESS"},{conclusion:"SUCCESS"}]},
  {number:44,title:"Add a compact commit inspector",author:{login:"sam"},headRefName:"feature/commit-details",headRefOid:hash(4),baseRefName:"main",reviewDecision:"REVIEW_REQUIRED",statusCheckRollup:[{status:"IN_PROGRESS"},{conclusion:"SUCCESS"}]},
  {number:45,title:"Handle linked worktrees without guessing",author:{login:"river"},headRefName:"fix/worktrees",headRefOid:hash(5),baseRefName:"main",reviewDecision:"CHANGES_REQUESTED",statusCheckRollup:[{conclusion:"FAILURE"}]},
  {number:46,title:"Explore history search",author:{login:"alex"},headRefName:"experiment/search",headRefOid:hash(6),baseRefName:"main",isDraft:true,statusCheckRollup:[]},
].map(p=>slimPR({...p,url:"https://github.com/example/synthetic/pull/"+p.number}));
const mergedPR = {...prs[0],number:42,state:"MERGED",title:"Preserve branch context",headRefName:"fix/merged",headRefOid:hash(7),url:"https://github.com/example/synthetic/pull/42"};
export default class Fixture extends Git {
  // No production I/O. Fixture data never comes from or changes a user's repository.
  enter() {}
  refresh() {}
  loadPRs() {}
  perform() {}
  visible() { return false; }
  // A click in the preview selects without reading Git, and View diff opens nothing.
  select(item, kind, cx) { this.selected={item,kind}; this.detail=null; cx.notify(); }
  openCommitDiff() {}
  init(p, cx) {
    super.init(p,cx);
    this.fixed=true;
    this.where={cwd:"/synthetic/git-panel",on:null};
    this.width=WIDTH; this.height=HEIGHT;
    this.data={root:this.where.cwd,head:hash(1),branch:"main",upstream:"origin/main",upstreamRemote:"origin",upstreamRef:"refs/heads/main",ahead:2,behind:1,dirty:0,conflicts:0,remotes:["origin"],remoteUrls:{origin:"git@github.com:example/synthetic.git"},commits,more:true,
      branches:[{ref:"refs/heads/main",name:"main",hash:hash(1),upstream:"origin/main"},{ref:"refs/heads/fix/context",name:"fix/context",hash:hash(3)},{ref:"refs/heads/fix/worktrees",name:"fix/worktrees",hash:hash(5),worktree:"/synthetic/other-checkout"},{ref:"refs/remotes/origin/feature/commit-details",name:"origin/feature/commit-details",hash:hash(4),remote:true}]};
    this.graph=layoutLanes(commits); this.prs=prs;
    this.notice="Synthetic preview · no repository operations";
    this.mode="MODE";
    EXTRA
  }
  EAGER
}
'''

# --preview opens with a populated selection, so a capture needs no pointer or key input.
PREVIEW_STATE = {
    "history": 'this.codewalker=true; this.selected={kind:"commit",item:commits[0]}; this.detail={...commits[0],email:"alex@example.invalid",committer:"Alex",committerTime:commits[0].time,body:"Keep repository operations attached to the checkout that was confirmed, even when focus moves to another terminal.",bodyTruncated:false,files:[{path:"mods/Git/main.js",status:"M",additions:184,deletions:69,binary:false},{path:"mods/Git/model.js",status:"M",additions:3,deletions:1,binary:false},{path:"tests/git.test.mjs",status:"A",additions:41,deletions:0,binary:false},{path:"docs/history.png",status:"M",additions:null,deletions:null,binary:true}],totalFiles:4,additions:228,deletions:70};',
    "prs": 'this.prMerged={recent:[mergedPR]};this.data.remotes.push("upstream");this.data.remoteUrls.upstream="git@github.com:team/synthetic.git";this.selected={kind:"pr",item:prs[0]}; this.detail={...prs[0],body:"Keep repository operations attached to the checkout that was confirmed.\\n\\n- Refuse local changes before switching.\\n- Reject a stale HEAD.",bodyTruncated:false,changedFiles:3,additions:42,deletions:8,checksList:[{name:"Unit tests",state:"SUCCESS",url:"https://github.com/example/synthetic"},{name:"Native UI",state:"SUCCESS",url:"https://github.com/example/synthetic"}]};this.comments={number:43,truncated:false,items:[{kind:"thread",author:"sam",bot:false,body:"This should **revalidate** the head before the switch.",createdAt:new Date(Date.now()-5400000).toISOString(),url:"https://github.com/example/synthetic/pull/43#discussion_r1",anchor:"mods/Git/client.js:88-92",resolved:false,outdated:false,replies:[{author:"alex",bot:false,body:"Done in the next commit.",createdAt:new Date(Date.now()-3600000).toISOString(),url:""}]},{kind:"review",author:"river",bot:false,body:"",state:"APPROVED",createdAt:new Date(Date.now()-7200000).toISOString(),url:"https://github.com/example/synthetic/pull/43#pullrequestreview-1"},{kind:"comment",author:"ci-reporter",bot:true,body:"Synthetic coverage report: 82%.",createdAt:new Date(Date.now()-86400000).toISOString(),url:""}]};',
    "branches": "",
    "push": 'this.pending={action:{kind:"push",remote:"origin",target:"refs/heads/main"},snapshot:this.data};',
}


def write_fixture(destination, mode, width, extra="", eager=False, height=720):
    destination.mkdir(parents=True, exist_ok=True)
    for file in (ROOT / "mods/Git").glob("*.js"):
        shutil.copy2(file, destination / ("view.js" if file.name == "main.js" else file.name))
    (destination / "mod.json").write_text(f'{{"place":"none","title":"Git · synthetic preview","overlay":{{"kind":"window","width":{width},"height":{height}}}}}\n')
    # `check` does not enter deferred list rows. Eager rendering exercises those
    # same render callbacks through native controls and PathBuilder, with no stub UI.
    method = 'list(id,rows,height,render) { return v_flex().flex_1().children(rows.map((row,i)=>render(row,i))); }' if eager else ""
    text = FIXTURE.replace("WIDTH", str(width)).replace("HEIGHT", str(height)).replace("MODE", mode).replace("EXTRA", extra).replace("EAGER", method)
    (destination / "main.js").write_text(text)


def check_error_actions(destination):
    # Capture the actions supplied to the native buttons in this temporary fixture only.
    # Call them with an in-memory clipboard; never touch the person's clipboard or window.
    write_fixture(destination, "prs", 368, r'''
      const raw = "  HTTP 401: sign in\n" + "診断 ".repeat(900) + "\nend\n";
      this.prs=null; this.prError=prProblem(raw, ["origin"]);
      const dockError="Restore did not finish. Try Restore again.";
      this.expansion=()=>({expanded:true,error:dockError});
      const render=this.render.bind(this);
      this.render=cx=>{
        const actions=globalThis.fixtureActions;
        this.dismissedDockError=null; actions.clear(); render(cx);
        const clicks={notify(){},write_to_clipboard(text){this.text=text;}};
        for (const [id, expected] of [["copy-pr-list-error",raw],["copy-command","gh auth login"],["copy-banner-error",dockError]]) {
          clicks.text=null; actions.get(id)(clicks);
          if (clicks.text!==expected) throw Error("Wrong clipboard payload: "+id);
        }
        actions.get("dismiss-error")(clicks);
        this.notice="Fixture copy and dismiss actions passed";
        actions.clear(); const dismissed=render(cx);
        if (actions.has("copy-banner-error") || actions.has("dismiss-error") || !actions.has("expand")) throw Error("Dismiss must hide the error but keep Restore");
        return dismissed;
      };
    ''')
    ui = destination / "ui.js"
    ui.rename(destination / "native-ui.js")
    ui.write_text('''export * from "./native-ui.js";
import { button as nativeButton } from "./native-ui.js";
globalThis.fixtureActions = new Map();
export function button(id, label, action, options) {
  globalThis.fixtureActions.set(id, action);
  return nativeButton(id, label, action, options);
}
''')
    result = subprocess.run(["herdr-app", "check", str(destination), "--print-spec"], capture_output=True, text=True)
    if result.returncode or "Fixture copy and dismiss actions passed" not in result.stdout:
        raise SystemExit(result.stderr or "Copy and dismiss actions did not run")
    print("Copy payloads, command copy, and dock error dismissal: passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", choices=["history", "prs", "branches", "push"])
    parser.add_argument("--size", default="1100x720", help="preview window WIDTHxHEIGHT")
    parser.add_argument("--clean-preview", action="store_true")
    args = parser.parse_args()
    if args.clean_preview:
        if PREVIEW.exists() and (PREVIEW / ".development-fixture").exists():
            shutil.rmtree(PREVIEW)
        return
    if args.preview:
        if PREVIEW.exists() and not (PREVIEW / ".development-fixture").exists():
            raise SystemExit(f"Refusing to overwrite {PREVIEW}")
        width, height = (int(n) for n in args.size.split("x"))
        write_fixture(PREVIEW, "history" if args.preview == "push" else args.preview, width, PREVIEW_STATE[args.preview], height=height)
        (PREVIEW / ".development-fixture").write_text(str(ROOT))
        subprocess.run(["herdr-app", "check", str(PREVIEW)], check=True)
        subprocess.run(["herdr-app", "do", "mod.open", "--name", PREVIEW.name], check=True)
        print("Synthetic preview opened; close its overlay before --clean-preview.")
        return
    with tempfile.TemporaryDirectory(prefix="herdr-git-native-") as temp:
        destination = Path(temp) / "mod"
        for mode, width, extra in [
            ("history", 368, ""),
            ("history", 1100, 'this.selected={kind:"commit",item:commits[0]}; this.detail={...commits[0],email:"alex@example.invalid",committer:"Alex",committerTime:commits[0].time,body:"Keep the confirmed checkout.",bodyTruncated:false,files:[{path:"mods/Git/main.js",status:"M",additions:12,deletions:4,binary:false},{path:"docs/history.png",status:"M",additions:null,deletions:null,binary:true}],totalFiles:2,additions:12,deletions:4};'),
            ("prs", 368, 'this.data.remotes.push("upstream");this.data.remoteUrls.upstream="git@github.com:team/synthetic.git";'),
            ("prs", 1100, 'this.data.remotes.push("upstream");this.data.remoteUrls.upstream="git@github.com:team/synthetic.git";this.prRemote="upstream";'),
            ("prs", 1100, 'this.selected={kind:"pr",item:prs[0]}; this.detail={...prs[0],body:"Synthetic **PR description**.",changedFiles:3,additions:42,deletions:8,checksList:[{name:"Unit tests",state:"SUCCESS",url:"https://github.com/example/synthetic"}]};this.comments={number:43,truncated:false,items:[{kind:"thread",author:"sam",bot:false,body:"This should **revalidate** the head before the switch.",createdAt:new Date(Date.now()-5400000).toISOString(),url:"https://github.com/example/synthetic/pull/43#discussion_r1",anchor:"mods/Git/client.js:88-92",resolved:false,outdated:false,replies:[{author:"alex",bot:false,body:"Done in the next commit.",createdAt:new Date(Date.now()-3600000).toISOString(),url:""}]},{kind:"review",author:"river",bot:false,body:"",state:"APPROVED",createdAt:new Date(Date.now()-7200000).toISOString(),url:"https://github.com/example/synthetic/pull/43#pullrequestreview-1"},{kind:"comment",author:"ci-reporter",bot:true,body:"Synthetic coverage report: 82%.",createdAt:new Date(Date.now()-86400000).toISOString(),url:""}]};'),
            ("prs", 368, 'this.selected={kind:"pr",item:prs[1]}; this.detail={...prs[1],body:"",changedFiles:1,additions:1,deletions:0,checksList:[]}; this.comments={number:44,error:"HTTP 502"};'),
            ("prs", 368, 'this.prMerged={recent:[mergedPR]};this.data.branch=mergedPR.headRefName;this.data.head=mergedPR.headRefOid;this.selected={kind:"pr",item:mergedPR};this.detail={...mergedPR,body:"Synthetic description.",changedFiles:1,additions:3,deletions:1,checksList:[]};'),
            ("history", 368, 'this.error="Could not read HEAD"; this.selected={kind:"commit",item:commits[0]}; this.detailError="Could not load commit";'),
            ("prs", 368, 'this.prs=null; this.prError=prProblem("HTTP 401: gh auth login", ["origin"]); this.operationError="Checkout failed";'),
            ("prs", 368, 'this.prs=null; this.prError=prProblem("HTTP 502: Bad Gateway", ["origin"]);'),
            ("prs", 368, 'this.prs=null; this.prError=prProblem("no git remotes found", []);'),
            ("branches", 280, ""),
            ("history", 368, 'const savedPerform=this.perform;let calls=0;this.perform=()=>{calls++;if(this.pending.snapshot!==this.data||this.pending.client!==this.client)throw Error("Pull lost its checkout snapshot");};this.ask({kind:"pull"},cx);if(calls!==1)throw Error("Pull must run directly");this.pending=null;this.ask({kind:"push"},cx);if(calls!==1||this.pending?.action.kind!=="push")throw Error("Push must wait for approval");this.pending=null;this.busy=true;this.ask({kind:"pull"},cx);if(calls!==1||this.pending)throw Error("Busy pull must be ignored");this.busy=false;this.perform=savedPerform;'),
            ("prs", 368, 'this.selected={kind:"pr",item:prs[0]};this.pending={action:{kind:"pr",pr:prs[0]},snapshot:this.data};'),
            ("branches", 280, 'this.pending={action:{kind:"branch",branch:this.data.branches[1]},snapshot:this.data};'),
            ("history", 368, 'this.pending={action:{kind:"push",remote:"origin",target:"refs/heads/main"},snapshot:this.data};'),
            ("history", 1100, 'this.codewalker=false; this.selected={kind:"commit",item:commits[1]};'),
            ("history", 1100, 'this.codewalker=true; this.selected={kind:"commit",item:commits[1]};'),
            # A checkout without a GitHub remote: no History/Pull requests toggle, no GitHub button.
            ("history", 368, 'this.data={...this.data,remoteUrls:{origin:"git@gitlab.com:team/app.git"}};'),
            # Docked expand states. Only expansion() is replaced; the button and its tooltip are the real ones.
            ("history", 368, 'this.loading=true; this.fetching=true;'),
            ("history", 368, 'this.expansion=()=>({supported:true,expanded:false,restoring:false,mode:"max",max:900,reason:null,error:null});'),
            ("history", 368, 'this.expansion=()=>({supported:true,expanded:true,restoring:false,mode:"max",max:900,reason:null,error:null});'),
            ("history", 368, 'this.expansion=()=>({supported:true,expanded:true,restoring:false,error:"Restore failed"});'),
        ]:
            for eager in (False, True):
                write_fixture(destination, mode, width, extra, eager)
                result = subprocess.run(["herdr-app", "check", str(destination), "--print-spec"], capture_output=True, text=True)
                # Newer hosts report disposed fixture timers at shutdown; this is
                # not a render warning. Keep all other warnings fatal.
                warnings = "\n".join(line for line in result.stderr.splitlines() if "scheduler: a reload stranded script tasks" not in line)
                if result.returncode or "WARN" in warnings:
                    raise SystemExit(result.stdout + result.stderr)
                if not eager and "this.prs=null" not in extra:
                    virtual = next(line for line in result.stdout.splitlines() if "v_virtual_list " in line)
                    assert ".size_full" in virtual and ":on_item_click(fn)" in virtual, "The native list must fill its parent and own row events"
                    scrollbar = next(line for line in result.stdout.splitlines() if 'Scrollbar "' in line)
                    assert ".absolute" in scrollbar and ".inset_0" in scrollbar, "The scrollbar must overlay, not take the list's width"
                # Native descriptions must contain the populated graph/PR controls
                # when deferred rows are made eager, rather than passing on an empty state.
                if eager and mode == "history":
                    assert "path stroke" in result.stdout, "Graph paths were not rendered"
                if "this.comments={number:43" in extra:
                    assert 'Button "open-comment-43-0"' in result.stdout, "PR comments must render with their GitHub link"
                if "this.comments={number:44" in extra:
                    assert "Comments did not load" in result.stdout, "A comment failure must be stated"
                if "this.codewalker=false" in extra:
                    assert "Install the Codewalker mod" in result.stdout, "Missing Codewalker must be explained"
                    assert 'Button "open-diff"' not in result.stdout, "View diff must be hidden without Codewalker"
                elif "this.codewalker=true" in extra:
                    assert 'Button "open-diff"' in result.stdout, "View diff must be offered for a commit"
                lines = result.stdout.splitlines()
                at = lambda name: next((i for i, line in enumerate(lines) if f'Button "{name}"' in line), None)
                if 'this.error=' in extra or 'this.operationError=' in extra:
                    assert at("copy-banner-error") is not None and at("dismiss-error") is not None
                if 'this.detailError=' in extra:
                    assert at("copy-detail-error") is not None and at("copy-hash") is not None and at("close-detail") is not None
                if 'this.comments={number:44' in extra:
                    assert at("copy-comments-error") is not None
                if 'this.prError=' in extra:
                    assert at("copy-pr-list-error") is not None
                    assert at("refresh-pr" if "no git remotes" in extra else "retry-pr") is not None
                    assert (at("copy-command") is not None) == ("HTTP 502" not in extra)
                if 'error:"Restore failed"' in extra:
                    assert at("copy-banner-error") is not None and at("expand") is not None
                if "this.pending={action:" in extra:
                    assert at("confirm-action") is not None, "Writes other than pull must ask"
                    assert 'text "/synthetic/git-panel"' not in result.stdout, "Confirmation must not print the checkout path"
                    assert '.h[Number(22.0)]' in lines[at("confirm-action")], "Confirmation uses compact controls"
                    if 'kind:"pr"' in extra:
                        assert at("checkout-pr") < at("confirm-action"), "PR confirmation follows its detail actions"
                        assert next(i for i, line in enumerate(lines) if 'git-detail-43' in line) > at("confirm-action"), "PR confirmation precedes detail content"
                    elif not eager:
                        assert at("confirm-action") < next(i for i, line in enumerate(lines) if 'v_virtual_list ' in line or 'path stroke' in line), "Confirmation precedes the list, not below the panel"
                if "gitlab.com" in extra:
                    assert at("open-github") is None, "No GitHub button without a GitHub remote"
                    assert at("mode-history") is None and at("mode-prs") is None, "No History/Pull requests toggle without pull requests"
                else:
                    expected_repo = "team/synthetic" if 'this.prRemote="upstream"' in extra else "example/synthetic"
                    assert at("open-github") is not None and expected_repo in result.stdout, "GitHub button must show the selected repository"
                    if 'remotes.push("upstream")' in extra:
                        assert at("pr-remote-origin") is not None and at("pr-remote-upstream") is not None, "Each remote must be selectable"
                    assert at("open-github") < at("refresh"), "The GitHub button sits just before Refresh"
                    assert at("mode-history") is not None and at("mode-prs") is not None, "The toggle shows for a GitHub checkout"
                if "this.fetching=true" in extra:
                    assert 'text "Fetching remotes…"' in result.stdout, "Fetching state must show in the footer"
                if "expansion=" in extra:
                    assert at("refresh") < at("expand"), "Expand must be the last control after Refresh"
                if "expanded:false" in extra:
                    assert 'Button "expand"' in result.stdout and "Widen to the layout's maximum width (900px)" in result.stdout, "Expand button must show"
                elif "expanded:true" in extra and "Restore failed" not in extra:
                    assert 'Button "expand"' in result.stdout and "Restore panel width" in result.stdout, "Restore state must show"
                elif "expansion=" not in extra:
                    assert 'Button "expand"' not in result.stdout, "No expand button outside a dock"
                if eager and mode == "prs" and "this.prs=null" not in extra:
                    assert "Keep branch switching" in result.stdout, "Populated PR list was not rendered"
                if 'this.selected={kind:"pr",item:mergedPR}' in extra:
                    assert 'text "Merged"' in result.stdout, "Merged state must show in the details"
                    if eager:
                        open_row = result.stdout.index('text "Keep branch switching tied to the checkout"')
                        merged_row = result.stdout.index('text "Preserve branch context"')
                        detail = result.stdout.index('git-detail-42')
                        assert open_row < merged_row < detail, "Merged rows must follow open rows"
                        assert 'text "Merged"' in result.stdout[merged_row:detail] and 'text "Current"' in result.stdout[merged_row:detail]
                if eager and mode == "branches":
                    assert "other-checkout" in result.stdout, "Occupied worktree branch was not rendered"
                print(f"{mode} {width}px {'eager rows' if eager else 'virtual list'}: passed")
        check_error_actions(destination)
    print("Native descriptions passed; this does not prove pixel layout or live interaction.")


if __name__ == "__main__":
    main()
