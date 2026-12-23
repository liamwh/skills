<script lang="ts">
  import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
  import type { Payload } from '../lib/schema/payload';
  import type { RunRow } from '../lib/ci';
  import { runnerSummary } from '../lib/ci';
  import type { Blocker, PrRow } from '../lib/model';
  import type { Coverage } from '../lib/schema/snapshot';
  import { coverageSource, interaction } from '../lib/semantics';
  import { absolute, duration } from '../lib/time';
  import { plural, shortSha } from '../lib/text';
  import { recipientName } from '../lib/prompt';
  import Priority from '../components/Priority.svelte';
  import CopyPrompt from '../components/CopyPrompt.svelte';
  import PrRef from '../components/PrRef.svelte';
  import Status from '../components/Status.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload, prs, runs, blocking, gaps }: {
    payload: Payload; prs: PrRow[]; runs: RunRow[]; blocking: Blocker[]; gaps: Coverage[];
  } = $props();

  const s = $derived(payload.snapshot);
  const a = $derived(payload.analysis);
  const next = $derived(a.attention.find((i) => i.id === a.summary.next_action_id));
  const ready = $derived(prs.filter((p) => p.readiness === 'ready'));
  const alone = $derived(a.agents.filter((g) => g.interaction === 'leave_alone'));
  const waiting = $derived(runs.filter((r) => r.state === 'queued' || r.state === 'waiting'));
  const runners = $derived(runnerSummary(s.runners));
  const red = $derived(prs.filter((p) => p.ci === 'failing').length);
  const longest = $derived(Math.max(0, ...waiting.map((r) => r.seconds ?? 0)));

  const verb = $derived.by(() => {
    if (!next) return '';
    const who = next.prompt ? recipientName(next.prompt, a.agents) : (next.owner.name ?? 'the owner');
    return {
      existing_agent: `Tell ${who}`,
      new_agent: 'Start a new agent',
      decide: 'Your decision',
      wait: 'Wait',
      leave_alone: 'Leave it running',
    }[next.interaction];
  });
</script>

<section id="overview" aria-labelledby="overview-title" class="pt-4 pb-8">
  <p class="text-muted">
    Snapshot of <span class="font-semibold text-fg">{s.repository?.name_with_owner ?? 'an unverified repository'}</span>
    taken <time datetime={s.timestamp} class="font-semibold text-fg">{absolute(s.timestamp) ?? s.timestamp}</time>.
    It does not update{s.default_sha ? `; default branch at ${shortSha(s.default_sha)}` : ''}.
  </p>
  <h1 id="overview-title" class="display mt-2 max-w-[48ch] text-[26px] leading-[1.15] text-balance sm:text-[30px]">{a.summary.headline}</h1>

  {#if gaps.length}
    <p class="mt-3 flex items-start gap-2 text-wait" role="status">
      <TriangleAlert size={16} class="mt-0.5 shrink-0" aria-hidden="true" />
      <span>Collected partially. Missing data is not good news: {gaps.map((g) => coverageSource[g.source].toLowerCase()).join(', ')}. <a class="link" href="#evidence">See coverage</a></span>
    </p>
  {/if}

  <div class="mt-4 rounded-lg bg-slip px-4 py-4 text-slip-fg sm:px-5" data-testid="next-action">
    {#if next}
      <div class="grid gap-x-8 gap-y-3 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <div>
          <p class="flex flex-wrap items-center gap-2 font-semibold">
            <span class="display rounded-sm bg-slip-fg px-1.5 text-slip">{next.priority}</span>
            <span>{verb}</span>
            <span class="text-slip-muted">
              {#each next.refs.prs as number (number)}<span class="mr-2 text-slip-fg"><PrRef {number} prs={s.pull_requests} /></span>{/each}
            </span>
          </p>
          <h2 class="display mt-1 text-[24px] leading-[1.12] text-balance sm:text-[28px]">{next.title}</h2>
          <p class="mt-2 max-w-[68ch]">{next.reason}</p>
          <p class="mt-1 max-w-[68ch] text-slip-muted">If left: {next.consequence}</p>
        </div>
        <div class="flex min-w-0 flex-col gap-3 xl:border-l xl:border-slip-muted/50 xl:pl-6">
          {#if next.prompt}
            <dl class="space-y-1.5">
              <div><dt class="text-slip-muted">Ask for</dt><dd class="max-w-[60ch]">{next.prompt.proposed_solution}</dd></div>
              <div><dt class="text-slip-muted">Done when</dt><dd class="max-w-[60ch]">{next.prompt.expected_outcome}</dd></div>
            </dl>
            <div><CopyPrompt prompt={next.prompt} agents={a.agents} prs={s.pull_requests} snapshotAt={s.timestamp} onSlip /></div>
          {:else}
            <p class="max-w-[60ch] text-[16px] font-semibold">{next.action}</p>
            <p class="text-slip-muted">{interaction[next.interaction].label}. No prompt is needed.</p>
          {/if}
          <p class="text-[13px]"><a class="link" href={`#item-${next.id}`}>Evidence and detail</a>{#if a.summary.next_action_rationale}<span class="text-slip-muted">. Why first: {a.summary.next_action_rationale}</span>{/if}</p>
        </div>
      </div>
    {:else if payload.legacy_analysis}
      <h2 class="display text-[24px]">This report has no coordination analysis</h2>
      <p class="mt-1 max-w-[70ch]">It was built from a version 2 analysis, which holds prose only. Run scaffold.py, complete the version 3 analysis and render again to get priorities, owners and prompts.</p>
    {:else}
      <h2 class="display text-[24px]">{gaps.length ? 'No action identified, but the evidence is incomplete' : 'Nothing needs you right now'}</h2>
      <p class="mt-1 max-w-[70ch]">{gaps.length ? 'Some sources could not be collected, so problems may be hidden. Check coverage before relying on this.' : 'No attention item was raised from the collected evidence.'}</p>
    {/if}
  </div>

  <div class="mt-5 grid gap-x-6 gap-y-5 sm:grid-cols-2 xl:grid-cols-4">
    <div data-testid="answer-merge">
      <h2 class="flex items-baseline justify-between border-b-2 border-pass pb-1 font-bold">Ready to merge <span class="display text-[22px]">{s.pull_requests === null ? '?' : ready.length}</span></h2>
      <ul class="mt-1.5 space-y-1">
        {#each ready.slice(0, 4) as row (row.pr.number)}
          <li class="line-clamp-2"><PrRef number={row.pr.number} prs={s.pull_requests} /> {row.pr.title}</li>
        {:else}
          <li class="text-muted">{s.pull_requests === null ? 'Pull requests could not be collected.' : 'None are verified ready.'}</li>
        {/each}
        {#if ready.length > 4}<li><a class="link" href="#pull-requests">{ready.length - 4} more</a></li>{/if}
      </ul>
    </div>
    <div data-testid="answer-leave">
      <h2 class="flex items-baseline justify-between border-b-2 border-run pb-1 font-bold">Leave running <span class="display text-[22px]">{alone.length}</span></h2>
      <ul class="mt-1.5 space-y-1">
        {#each alone.slice(0, 4) as agent (agent.id)}
          <li class="truncate" title={agent.interaction_reason}><a class="link font-semibold" href={`#agent-${agent.id}`}>{agent.name}</a> {agent.task}</li>
        {:else}
          <li class="text-muted">No agent is assessed as on track.</li>
        {/each}
        {#if alone.length > 4}<li><a class="link" href="#agents">{alone.length - 4} more</a></li>{/if}
      </ul>
    </div>
    <div data-testid="answer-blocking">
      <h2 class="flex items-baseline justify-between border-b-2 border-fail pb-1 font-bold">Blocking <span class="display text-[22px]">{blocking.length}</span></h2>
      <ul class="mt-1.5 space-y-1">
        {#each blocking.slice(0, 4) as blocker, index (index)}
          <li class="line-clamp-2" title={blocker.detail}><a class="link" href={blocker.href}>{blocker.label}</a></li>
        {:else}
          <li class="text-muted">{gaps.length ? 'None identified in partial evidence.' : 'Nothing is blocking integration or release.'}</li>
        {/each}
        {#if blocking.length > 4}<li><a class="link" href="#attention">{blocking.length - 4} more</a></li>{/if}
      </ul>
    </div>
    <div data-testid="answer-ci">
      <h2 class="flex items-baseline justify-between border-b-2 border-wait pb-1 font-bold">CI <span class="display text-[22px]">{s.active_runs === null ? '?' : runs.filter((r) => r.state === 'running').length} running</span></h2>
      <ul class="mt-1.5 space-y-1">
        {#if s.active_runs === null}
          <li class="text-muted">Active runs could not be collected.</li>
        {:else}
          <li>{waiting.length ? `${plural(waiting.length, 'run')} waiting, longest ${duration(longest)}` : 'Nothing is waiting'}</li>
          <li class={red ? 'font-semibold text-fail' : ''}>{red ? `${plural(red, 'pull request')} with failing checks` : 'No pull request has failing checks'}</li>
        {/if}
        <li>{runners ? (runners.total ? `${runners.busy} of ${runners.online} online runners busy` : 'No self-hosted runners') : 'Runner use unknown'}</li>
        {#if a.ci.bottlenecks[0]}<li class="line-clamp-2 text-muted" title={a.ci.bottlenecks[0].text}>{a.ci.bottlenecks[0].text}</li>{/if}
      </ul>
    </div>
  </div>
</section>
