#!/usr/bin/env python3
"""Render offline HTML and Markdown from a snapshot and structured analysis."""
import argparse, html, json
from pathlib import Path
from urllib.parse import urlsplit

def esc(v): return html.escape(str(v), quote=True)
def display(v): return 'Unknown' if v is None else json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else str(v)
def link(v):
    return '<a href="'+esc(v)+'">Open ↗</a>' if isinstance(v,str) and urlsplit(v).scheme=='https' and urlsplit(v).netloc else esc(display(v))
def validate(a):
    if a.get('schema_version')!=2 or not isinstance(a.get('sections'),list): raise ValueError('Invalid analysis version or sections')
    for s in a['sections']:
        if not isinstance(s.get('title'),str) or not isinstance(s.get('findings'),list): raise ValueError('Invalid section')
        for f in s['findings']:
            if not isinstance(f.get('text'),str) or f.get('confidence') not in ('verified','reported','inferred','unknown') or not isinstance(f.get('evidence'),list) or not all(isinstance(e,str) for e in f['evidence']): raise ValueError('Invalid finding')
def render(s,a,previous=None,template=None):
    validate(a)
    if s.get('schema_version')!=2: raise ValueError('Invalid snapshot version')
    if previous and (previous.get('repository') or {}).get('nameWithOwner')!= (s.get('repository') or {}).get('nameWithOwner'): raise ValueError('Different repositories')
    h=[]; m=[]
    def heading(t): h.append('<h2>'+esc(t)+'</h2>'); m.append('\n## '+t)
    def table(title,rows,cols):
        heading(title)
        if rows is None: h.append('<p>Unknown — collection unavailable.</p>'); m.append('Unknown — collection unavailable.'); return
        if not rows: h.append('<p>None returned.</p>'); m.append('None returned.'); return
        h.append('<div class="scroll"><table><thead><tr>'+''.join('<th><button>'+esc(c)+'</button></th>' for c in cols)+'</tr></thead><tbody>')
        m.extend(['| '+' | '.join(cols)+' |','| '+' | '.join('---' for _ in cols)+' |'])
        for r in rows:
            h.append('<tr>'+''.join('<td>'+ (link(r.get(c)) if c in ('url','html_url') else esc(display(r.get(c))))+'</td>' for c in cols)+'</tr>')
            m.append('| '+' | '.join(display(r.get(c)).replace('|','\\|').replace('\n',' ') for c in cols)+' |')
        h.append('</tbody></table></div>')
    repo=(s.get('repository') or {}).get('nameWithOwner','Unknown repository'); stamp=s.get('timestamp','Unknown')
    h.append('<h1>'+esc(repo)+' · Engineering status</h1><p>'+esc(stamp)+' · '+esc(s.get('hostname'))+' · '+esc(s.get('default_sha'))+'</p>'); m.append('# '+repo+' · Engineering status\n'+stamp)
    for section in a['sections']:
        heading(section['title'])
        for f in section['findings']:
            h.append('<article><small>'+esc(f['confidence'])+'</small><p>'+esc(f['text'])+'</p><details><summary>Evidence</summary>'+esc('; '.join(f['evidence']))+'</details></article>'); m.append('- **'+f['confidence']+'**: '+f['text']+' (Evidence: '+ '; '.join(f['evidence'])+')')
    table('Pull requests',s.get('open_prs'),['number','title','branch','draft','mergeable_state','head_sha','url'])
    table('Worktrees',s.get('worktrees'),['path','branch','HEAD','dirty','ahead_behind_default','ahead_behind_remote','last_commit'])
    runs=s.get('active_runs'); table('Active workflows',runs,['id','name','status','head_branch','created_at','html_url'])
    table('Jobs',None if runs is None or any(r.get('jobs') is None for r in runs) else [dict(j,run=r['id']) for r in runs for j in r['jobs']],['run','name','status','runner_name','started_at','completed_at'])
    table('Published releases',s.get('latest_releases'),['tag_name','published_at','draft','prerelease','html_url'])
    table('Runners',s.get('runners'),['name','status','busy'])
    if previous:
        heading('Changes since previous snapshot')
        for key,idkey in [('open_prs','number'),('worktrees','path'),('active_runs','id')]:
            old,new=previous.get(key),s.get(key)
            msg=key+': comparison unavailable' if old is None or new is None else key+': added '+str(sorted(set(x[idkey] for x in new)-set(x[idkey] for x in old)))+'; no longer listed '+str(sorted(set(x[idkey] for x in old)-set(x[idkey] for x in new)))
            h.append('<p>'+esc(msg)+'</p>'); m.append(msg)
    heading('Coverage and collection errors'); h.append('<pre>'+esc(display({'states':s.get('run_state_coverage'),'errors':s.get('errors')}))+'</pre>'); m.append('```json\n'+json.dumps({'states':s.get('run_state_coverage'),'errors':s.get('errors')},indent=2)+'\n```')
    h.append('<details><summary>Full collected evidence</summary><pre>'+esc(json.dumps(s,indent=2,ensure_ascii=False))+'</pre></details>')
    template = Path(template) if template is not None else Path(__file__).resolve().parents[1] / 'templates' / 'index.html'
    if template.exists():
        source = template.read_text(encoding='utf-8')
        marker = '__REPO_STATUS_DATA__'
        if source.count(marker) != 1: raise ValueError('Invalid dashboard template marker')
        payload = json.dumps({'snapshot':s,'analysis':a,'previous':previous}, ensure_ascii=True).replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
        return source.replace(marker,payload), '\n'.join(m)+'\n'
    import warnings
    warnings.warn('Svelte dashboard not built; using v2 fallback. See frontend build instructions.')
    return TEMPLATE.replace('<!--BODY-->','\n'.join(h)), '\n'.join(m)+'\n' 
TEMPLATE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Repository status</title><style>:root{color-scheme:light dark;font:15px system-ui}body{max-width:1440px;margin:auto;padding:24px}h1{font-size:28px}h2{margin-top:32px;font-size:20px}article{border:1px solid #8885;border-radius:8px;padding:12px;margin:8px 0}article p{margin:6px 0}small{font-weight:bold;text-transform:uppercase}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}td,th{text-align:left;padding:9px;border-bottom:1px solid #8885;overflow-wrap:anywhere}th button{font:inherit;font-weight:bold;border:0;background:none;color:inherit;cursor:pointer}input{padding:10px;width:min(95%,420px)}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:inherit}summary{cursor:pointer}@media print{input{display:none}body{padding:0}table{font-size:10px}}</style><body><label>Filter tables <input id="filter" type="search"></label><!--BODY--><script>document.querySelector('#filter').addEventListener('input',e=>{let q=e.target.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))});document.querySelectorAll('th button').forEach(b=>b.addEventListener('click',()=>{let t=b.closest('table'),i=b.closest('th').cellIndex,d=b.dataset.dir==='1'?-1:1;b.dataset.dir=d;Array.from(t.tBodies[0].rows).sort((a,c)=>d*a.cells[i].textContent.localeCompare(c.cells[i].textContent,undefined,{numeric:true})).forEach(r=>t.tBodies[0].append(r))}));</script></body></html>'''
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--snapshot',required=True); p.add_argument('--analysis',required=True); p.add_argument('--previous'); p.add_argument('--out',required=True); x=p.parse_args(); load=lambda f:json.loads(Path(f).read_text()); h,m=render(load(x.snapshot),load(x.analysis),load(x.previous) if x.previous else None); out=Path(x.out); out.mkdir(parents=True,exist_ok=True); (out/'report.html').write_text(h); (out/'report.md').write_text(m)
