<script lang="ts">
  import Down from '@lucide/svelte/icons/chevron-down';
  import type { Payload } from '../lib/schema/payload';
  import type { AttentionItem, Lane } from '../lib/schema/analysis';
  import { attentionSorted } from '../lib/model';
  import { interaction, lane as lanes, laneOrder } from '../lib/semantics';
  import { branchName } from '../lib/text';
  import Section from '../components/Section.svelte';
  import Priority from '../components/Priority.svelte';
  import Status from '../components/Status.svelte';
  import CopyPrompt from '../components/CopyPrompt.svelte';
  import PrRef from '../components/PrRef.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload }: { payload: Payload } = $props();

  let grouping = $state<'lane' | 'agent'>('lane');
  const a = $derived(payload.analysis);
  const items = $derived(attentionSorted(a.attention));
  const ownerName = (item: AttentionItem) =>
    item.owner.kind === 'unknown' ? 'Unknown owner' : (a.agents.find((g) => g.id === item.owner.id)?.name ?? item.owner.name ?? item.owner.id ?? 'Unknown owner');

  interface Group { key: string; title: string; laneKey: Lane | null; items: AttentionItem[] }
  const groups = $derived.by((): Group[] => {
    if (grouping === 'lane') {
      const rank = (g: Group) => (quiet(g) ? 'Z' : g.items[0]!.priority);
      return laneOrder
        .map((key) => ({ key, title: lanes[key].label, laneKey: key, items: items.filter((i) => i.lane === key) }))
        .filter((g) => g.items.length)
        .sort((x, y) => rank(x).localeCompare(rank(y)));
    }
    const byPriority = [...items].sort((x, y) => x.priority.localeCompare(y.priority));
    const names = [...new Set(byPriority.map(ownerName))];
    return names.map((name) => ({ key: name, title: name, laneKey: null, items: byPriority.filter((i) => ownerName(i) === name) }));
  });

  const quiet = (group: Group) => group.laneKey === 'progressing' || group.laneKey === 'deferred';
  let open = $state<Record<string, boolean>>({});

  /** Following a link to an item opens it. */
  function openFromHash() {
    const id = decodeURIComponent(location.hash.replace(/^#item-/, ''));
    if (location.hash.startsWith('#item-')) open[id] = true;
  }
</script>

<svelte:window onhashchange={openFromHash} />

{#snippet row(item: AttentionItem, showLane: boolean)}
  <li id={`item-${item.id}`} class="border-b border-line last:border-b-0" data-testid="attention-item">
    <div class="grid grid-cols-[2.5rem_minmax(0,1fr)] items-start gap-x-3 gap-y-1 px-3 py-2 lg:grid-cols-[2.5rem_minmax(0,1.5fr)_minmax(0,0.7fr)_minmax(0,1.2fr)_auto]">
      <Priority level={item.priority} />
      <div class="min-w-0">
        <button type="button" class="flex items-start gap-1 rounded text-left font-bold" aria-expanded={open[item.id] ?? false} onclick={() => (open[item.id] = !open[item.id])}>
          <span>{item.title}</span><Down size={14} class={['mt-0.5 shrink-0 text-muted', open[item.id] && 'rotate-180']} aria-hidden="true" />
        </button>
        <p class="text-muted">{item.reason}</p>
        {#if showLane}<Status meaning={lanes[item.lane]} />{/if}
      </div>
      <div class="min-w-0 max-lg:col-start-2">
        <p class={['font-semibold', item.owner.kind === 'unknown' && 'text-wait']}>{ownerName(item)}</p>
        <p class="wrap-anywhere text-muted">
          {#each item.refs.prs as number (number)}<span class="mr-2"><PrRef {number} prs={payload.snapshot.pull_requests} /></span>{/each}
          {#each item.refs.branches as branch (branch)}<span class="code mr-2">{branchName(branch)}</span>{/each}
          {#each item.refs.runs as run (run)}<a class="link mr-2" href="#ci">run {run}</a>{/each}
          {#if item.refs.release}<a class="link mr-2" href="#release">{item.refs.release}</a>{/if}
        </p>
        {#if item.blocks.length}<p class="font-semibold text-fail">Blocks {item.blocks.join(' and ')}</p>{/if}
      </div>
      <div class="min-w-0 max-lg:col-start-2">
        <p class="font-medium">{item.action}</p>
        <Status meaning={interaction[item.interaction]} />
      </div>
      <div class="max-lg:col-start-2 lg:w-40 lg:text-right">
        {#if item.prompt}<CopyPrompt prompt={item.prompt} agents={a.agents} prs={payload.snapshot.pull_requests} snapshotAt={payload.snapshot.timestamp} />{/if}
      </div>
    </div>
    {#if open[item.id]}
      <dl class="grid gap-x-6 gap-y-2 bg-rail/40 px-3 py-3 sm:grid-cols-2 lg:pl-16">
        <div><dt class="text-muted">If it is not addressed</dt><dd class="max-w-[70ch]">{item.consequence}</dd></div>
        <div><dt class="text-muted">Recommended next action</dt><dd class="max-w-[70ch]">{item.action}</dd></div>
        <div><dt class="text-muted">Where it sits</dt><dd>{lanes[item.lane].label}. {item.blocks.length ? `Blocks ${item.blocks.join(' and ')}.` : 'Blocks neither integration nor release.'}</dd></div>
        <div><dt class="text-muted">Evidence</dt><dd><Evidence confidence={item.confidence} evidence={item.evidence} /></dd></div>
      </dl>
    {/if}
  </li>
{/snippet}

<Section id="attention" title="Attention and decisions" note="Ordered by what needs you first. Prompts are copied, never sent.">
  {#snippet actions()}
    <div class="flex gap-1 no-print" role="group" aria-label="Group attention items">
      {#each [['lane', 'By what it needs'], ['agent', 'By owner']] as const as [value, label] (value)}
        <button type="button" class={['btn', grouping === value && 'bg-fg! text-ground!']} aria-pressed={grouping === value} onclick={() => (grouping = value)}>{label}</button>
      {/each}
    </div>
  {/snippet}

  {#if !items.length}
    <p class="text-muted">{payload.legacy_analysis ? 'A version 2 analysis holds no attention items.' : 'No attention items. If this seems wrong, check coverage under Evidence.'}</p>
  {/if}
  <div class="space-y-4">
    {#each groups as group (group.key)}
      {#if quiet(group)}
        <details class="rounded-md border border-line bg-surface">
          <summary class="flex items-center gap-2 px-3 py-2">
            <Status meaning={lanes[group.laneKey!]} /><span class="display">{group.items.length}</span><span class="link ml-auto text-muted">Show</span>
          </summary>
          <ul class="border-t border-line">{#each group.items as item (item.id)}{@render row(item, false)}{/each}</ul>
        </details>
      {:else}
        <div>
          <h3 class="mb-1 flex items-center gap-2 font-bold">
            {#if group.laneKey}<Status meaning={lanes[group.laneKey]} />{:else}{group.title}{/if}
            <span class="display text-muted">{group.items.length}</span>
          </h3>
          <ul class="rounded-md border border-line bg-surface">{#each group.items as item (item.id)}{@render row(item, grouping === 'agent')}{/each}</ul>
        </div>
      {/if}
    {/each}
  </div>
</Section>
