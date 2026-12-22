#!/usr/bin/env python3
"""Read-only Git/GitHub evidence collector; Python 3.9+, git, gh."""
import argparse, concurrent.futures, datetime, json, os, socket, subprocess
from pathlib import Path

def collect(repo):
    errors=[]
    env=dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GH_PROMPT_DISABLED='1', GH_NO_UPDATE_NOTIFIER='1')
    def run(args, cwd=repo, parse=False, optional=False):
        try:
            p=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,timeout=90)
            if p.returncode: raise RuntimeError(f'exit {p.returncode}: {p.stderr[:500]}')
            return json.loads(p.stdout) if parse else p.stdout
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as e:
            if not optional: errors.append({'command':args,'error':str(e)})
            return None
    def git(*a, **kw): return run(['git',*a],**kw)
    def gh(*a): return run(['gh',*a],parse=True)
    def pages(endpoint,key=None):
        data=gh('api','--method','GET','--paginate','--slurp',endpoint)
        if data is None: return None
        return [item for page in data for item in (page[key] if key else page)]
    root=git('rev-parse','--show-toplevel')
    if root is None: return {'errors':errors}
    raw=git('worktree','list','--porcelain','-z')
    trees=[]
    for field in (raw or '').split('\0'):
        if field.startswith('worktree '): trees.append({'path':field[9:]})
        elif field and trees:
            k,_,v=field.partition(' '); trees[-1][k]=v or True
    remote=gh('repo','view','--json','nameWithOwner,defaultBranchRef,url')
    refs=git('ls-remote','--heads','origin')
    heads=None if refs is None else {line.split('\t')[1][11:]:line.split('\t')[0] for line in refs.splitlines() if '\trefs/heads/' in line}
    default=(remote or {}).get('defaultBranchRef',{}).get('name')
    base=(heads or {}).get(default)
    def divergence(a,b):
        if not a or not b: return None
        result=git('rev-list','--left-right','--count',f'{a}...{b}',optional=True)
        return list(map(int,result.split())) if result else None
    def inspect(t):
        path=t['path']; branch=str(t.get('branch','')).removeprefix('refs/heads/')
        status=git('status','--porcelain=v1','-z',cwd=path)
        t.update(dirty=None if status is None else bool(status),last_commit=git('log','-1','--format=%cI',cwd=path),ahead_behind_default=divergence(t.get('HEAD'),base),ahead_behind_remote=divergence(t.get('HEAD'),(heads or {}).get(branch)))
        return t
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: trees=list(pool.map(inspect,trees))
    out={'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'hostname':socket.gethostname(),'repository':remote,'default_sha':base,'worktrees':trees,'remote_heads':heads,'local_refs':git('for-each-ref','--format=%(refname:short)%09%(objectname)%09%(committerdate:iso-strict)%09%(upstream:short)','refs/heads')}
    if remote:
        prefix='repos/'+remote['nameWithOwner']
        out['open_prs']=pages(prefix+'/pulls?state=open&per_page=100')
        states=['queued','in_progress','waiting','pending','requested']
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            results=list(pool.map(lambda s: pages(prefix+'/actions/runs?per_page=100&status='+s,'workflow_runs'),states))
        runs={r['id']:r for batch in results if batch is not None for r in batch}
        def jobs(r):
            r['jobs']=pages(prefix+f"/actions/runs/{r['id']}/attempts/{r['run_attempt']}/jobs?per_page=100",'jobs'); return r
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: out['active_runs']=list(pool.map(jobs,runs.values()))
        out['run_state_coverage']=dict(zip(states,[r is not None for r in results]))
        out['latest_releases']=gh('api','--method','GET',prefix+'/releases?per_page=5')
    out['errors']=errors
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--repo',default='.')
    args=parser.parse_args(); print(json.dumps(collect(str(Path(args.repo).resolve())),indent=2))
