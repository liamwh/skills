<script lang="ts">
  import Down from '@lucide/svelte/icons/chevron-down';
  import type { Payload } from '../lib/schema/payload';
  import { interaction, reported, verified } from '../lib/semantics';
  import { branchName } from '../lib/text';
  import Section from '../components/Section.svelte';
  import Status from '../components/Status.svelte';
  import Time from '../components/Time.svelte';
  import CopyPrompt from '../components/CopyPrompt.svelte';
  import PrRef from '../components/PrRef.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload }: { payload: Payload } = $props();
  const s = $derived(payload.snapshot);
  const agents = $derived(
    [...payload.analysis.agents].sort((a, b) => {
      const order = ['existing_agent', 'new_agent', 'decide', 'wait', 'leave_alone'];
      return order.indexOf(a.interaction) - order.indexOf(b.interaction) || a.name.localeCompare(b.name);
    }),
  );
  const nameOf = (id: string) => payload.analysis.agents.find((a) => a.id === id)?.name ?? id;
  let open = $state<Record<string, boolean>>({});

  const seen = $derived([
    ...(s.coordination_agents ?? []).filter((c) => !payload.analysis.agents.some((a) => a.name === c.name || a.id === c.name)).map((c) => ({
      key: `${c.source}:${c.name}`, text: `${c.name}${c.tool ? ` (${c.tool})` : ''}, reported ${c.status ?? 'no status'} to ${c.source}`, where: c.worktree,
    })),
    ...(s.processes ?? []).filter((p) => !payload.analysis.agents.some((a) => a.worktrees.includes(p.worktree))).map((p) => ({
      key: `pid:${p.pid}`, text: `${p.command} process ${p.pid}, not matched to any agent`, where: p.worktree,
    })),
  ]);
</script>

<Section id="agents" title="Agents" note="What each agent says is kept apart from what the report could observe.">
  {#if !agents.length}
    <p class="text-muted">No agents are described. Ownership is unknown unless the analysis names agents from coordination records or transcripts.</p>
  {:else}
    <div class="rounded-md border border-line bg-surface">
      <div class="grid grid-cols-[minmax(0,0.9fr)_minmax(0,1.5fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.3fr)_10rem] gap-3 border-b border-rule px-3 py-1.5 text-[12px] font-semibold text-muted max-lg:hidden">
        <span>Agent</span><span>Task</span><span>Reported status</span><span>Observed activity</span><span>What to do</span><span></span>
      </div>
      <ul>
        {#each agents as agent (agent.id)}
          <li id={`agent-${agent.id}`} class="border-b border-line last:border-b-0" data-testid="agent-row">
            <div class="grid gap-x-3 gap-y-1.5 px-3 py-2 sm:grid-cols-2 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.5fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.3fr)_10rem]">
              <div class="min-w-0">
                <button type="button" class="flex items-center gap-1 rounded text-left font-bold" aria-expanded={open[agent.id] ?? false} onclick={() => (open[agent.id] = !open[agent.id])}>
                  {agent.name}<Down size={14} class={['text-muted', open[agent.id] && 'rotate-180']} aria-hidden="true" />
                </button>
                <p class="code wrap-anywhere text-muted">{agent.id}{agent.kind ? ` ${agent.kind}` : ''}</p>
              </div>
              <div class="min-w-0">
                <p>{agent.task || 'Task not reported'}</p>
                <p class="text-muted">{#each agent.prs as number (number)}<span class="mr-2"><PrRef {number} prs={s.pull_requests} /></span>{/each}</p>
                {#if agent.blocker}<p class="font-medium text-fail">Blocker: {agent.blocker}</p>{/if}
              </div>
              <div>
                <Status meaning={reported[agent.reported.state]} />
                {#if agent.reported.at}<p class="text-muted"><Time value={agent.reported.at} snapshot={s.timestamp} />{agent.reported.source ? ` via ${agent.reported.source}` : ''}</p>{/if}
              </div>
              <div>
                <Status meaning={verified[agent.verified.state]} />
                {#if agent.verified.at}<p class="text-muted">Last seen <Time value={agent.verified.at} snapshot={s.timestamp} /></p>{/if}
              </div>
              <div class="min-w-0">
                <Status meaning={interaction[agent.interaction]} />
                <p class="text-muted">{agent.interaction_reason}</p>
              </div>
              <div class="lg:text-right">
                {#if agent.prompt}<CopyPrompt prompt={agent.prompt} agents={payload.analysis.agents} prs={s.pull_requests} snapshotAt={s.timestamp} />{/if}
              </div>
            </div>
            {#if open[agent.id]}
              <dl class="grid gap-x-6 gap-y-2 bg-rail/40 px-3 py-3 sm:grid-cols-2 xl:grid-cols-3">
                <div><dt class="text-muted">What it said</dt><dd>{agent.reported.text ?? 'Nothing recorded'}</dd></div>
                <div><dt class="text-muted">What was observed</dt><dd>{agent.verified.text ?? 'Nothing observed'}</dd><Evidence confidence={agent.verified.evidence.length ? 'verified' : 'unknown'} evidence={agent.verified.evidence} /></div>
                <div><dt class="text-muted">Waiting on agents</dt><dd>{agent.depends_on_agents.map(nameOf).join(', ') || 'None recorded'}</dd></div>
                <div><dt class="text-muted">Branches</dt><dd class="code wrap-anywhere">{agent.branches.map((b) => branchName(b)).join(', ') || 'None recorded'}</dd></div>
                <div><dt class="text-muted">Worktrees</dt><dd class="code wrap-anywhere">{agent.worktrees.join(', ') || 'None recorded'}</dd></div>
                <div><dt class="text-muted">Coordination evidence</dt><dd><Evidence confidence={agent.confidence} evidence={agent.evidence} /></dd></div>
              </dl>
            {/if}
          </li>
        {/each}
      </ul>
    </div>
  {/if}
  {#if seen.length}
    <details class="mt-3">
      <summary class="link">{seen.length} more seen on this machine but not assessed</summary>
      <ul class="mt-1 space-y-0.5">
        {#each seen as item (item.key)}<li>{item.text}{#if item.where}<span class="code wrap-anywhere text-muted"> in {item.where}</span>{/if}</li>{/each}
      </ul>
    </details>
  {/if}
</Section>
