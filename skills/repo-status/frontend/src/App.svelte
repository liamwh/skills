<script>
 import Table from './Table.svelte';
 let {data}=$props();
 const s=data.snapshot,a=data.analysis;
 const runs=s.active_runs;
 const jobs=runs==null||runs.some(r=>r.jobs==null)?null:runs.flatMap(r=>r.jobs.map(j=>({...j,run:r.id})));
 const tables=[['Pull requests',s.open_prs,['number','title','branch','draft','mergeable_state','head_sha','url']],['Worktrees',s.worktrees,['path','branch','HEAD','dirty','ahead_behind_default','ahead_behind_remote','last_commit']],['Active workflows',runs,['id','name','status','head_branch','created_at','html_url']],['Jobs',jobs,['run','name','status','runner_name','started_at','completed_at']],['Published releases',s.latest_releases,['tag_name','published_at','draft','prerelease','html_url']],['Runners',s.runners,['name','status','busy']]];
</script>
<main class="mx-auto min-h-screen max-w-screen-2xl bg-slate-50 p-4 text-slate-900 sm:p-8 dark:bg-slate-950 dark:text-slate-100">
 <header><p class="text-xs font-semibold uppercase tracking-widest text-slate-500">Point-in-time snapshot</p><h1 class="mt-2 text-3xl font-bold">{s.repository?.nameWithOwner??'Unknown repository'} · Engineering status</h1><p class="mt-2 break-all text-sm">{s.timestamp??'Unknown'} · {s.hostname??'Unknown'} · {s.default_sha??'Unknown'}</p></header>
 <div class="my-6 grid grid-cols-2 gap-3 md:grid-cols-4">{#each [['Open PRs',s.open_prs],['Worktrees',s.worktrees],['Active workflows',runs],['Runners',s.runners]] as metric}<div class="rounded-xl border border-slate-300 p-4 dark:border-slate-700"><p class="text-sm">{metric[0]}</p><p class="text-2xl font-semibold">{metric[1]?.length??'Unknown'}</p></div>{/each}</div>
 {#each a.sections as section}<section class="my-5"><h2 class="text-lg font-semibold">{section.title}</h2>{#each section.findings as f}<article class="my-2 rounded-lg border border-slate-300 p-3 dark:border-slate-700"><p class="text-xs font-semibold uppercase">{f.confidence}</p><p class="my-1 whitespace-pre-wrap">{f.text}</p><details><summary class="cursor-pointer text-sm">Evidence</summary><ul class="list-disc pl-5">{#each f.evidence as e}<li class="break-all">{e}</li>{/each}</ul></details></article>{/each}</section>{/each}
 {#each tables as t}<Table title={t[0]} rows={t[1]} columns={t[2]}/>{/each}
 {#if data.previous}<section><h2 class="text-lg font-semibold">Changes since previous snapshot</h2>{#each [['open_prs','number'],['worktrees','path'],['active_runs','id']] as pair}<p>{pair[0]}: {s[pair[0]]==null||data.previous[pair[0]]==null?'Comparison unavailable':JSON.stringify({added:s[pair[0]].filter(x=>!data.previous[pair[0]].some(y=>y[pair[1]]===x[pair[1]])).map(x=>x[pair[1]]),removed:data.previous[pair[0]].filter(x=>!s[pair[0]].some(y=>y[pair[1]]===x[pair[1]])).map(x=>x[pair[1]])})}</p>{/each}</section>{/if}
 <section class="my-6"><h2 class="text-lg font-semibold">Coverage and collection errors</h2><pre class="whitespace-pre-wrap break-all text-xs">{JSON.stringify({states:s.run_state_coverage,errors:s.errors},null,2)}</pre><details><summary>Full collected evidence</summary><pre class="whitespace-pre-wrap break-all text-xs">{JSON.stringify(s,null,2)}</pre></details></section>
</main>
