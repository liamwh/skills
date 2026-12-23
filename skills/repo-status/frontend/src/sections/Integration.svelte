<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import type { PrRow } from '../lib/model';
  import { layout, NODE } from '../lib/graph';
  import { readiness } from '../lib/semantics';
  import Section from '../components/Section.svelte';
  import Status from '../components/Status.svelte';
  import PrRef from '../components/PrRef.svelte';
  import Ext from '../components/Ext.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload, rows }: { payload: Payload; rows: PrRow[] } = $props();
  const s = $derived(payload.snapshot);
  const plan = $derived(payload.analysis.integration);
  const graph = $derived(layout(plan.waves, plan.dependencies));
  const waves = $derived([...plan.waves].sort((a, b) => a.wave - b.wave));
  const row = (number: number) => rows.find((r) => r.pr.number === number);
  const kinds = { verified: 'Verified', inferred: 'Inferred', declared: 'Declared by an agent' };
  const dash = { verified: undefined, inferred: '6 4', declared: '2 4' };
</script>

<Section id="integration" title="Integration plan" note="Waves are a recommendation. Nothing is merged for you.">
  {#if plan.existing_plan}
    <div class="mb-3 max-w-[80ch]">
      <p><span class="font-bold">Plan the agents already hold</span> ({plan.existing_plan.source}): {plan.existing_plan.summary}</p>
      <Evidence confidence={plan.existing_plan.confidence} evidence={plan.existing_plan.evidence} />
    </div>
  {:else}
    <p class="mb-3 text-muted">No existing agent plan was found. Everything below is a recommendation.</p>
  {/if}

  {#if graph.edges.length}
    <div class="overflow-x-auto rounded-md border border-line bg-surface p-3" data-testid="dependency-graph">
      <div class="relative" style:width={`${graph.width}px`} style:height={`${graph.height}px`}>
        <svg class="absolute inset-0 overflow-visible" width={graph.width} height={graph.height} aria-hidden="true">
          <defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 8 4 0 8z" fill="var(--muted)" /></marker></defs>
          {#each graph.edges as edge, index (index)}
            {const x1 = $derived(edge.from.x + NODE.width)}
            {const y1 = $derived(edge.from.y + NODE.height / 2)}
            {const x2 = $derived(edge.to.x)}
            {const y2 = $derived(edge.to.y + NODE.height / 2)}
            <path d={`M${x1} ${y1} C${x1 + NODE.gapX / 2} ${y1}, ${x2 - NODE.gapX / 2} ${y2}, ${x2} ${y2}`} fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-dasharray={dash[edge.dependency.kind]} marker-end="url(#arrow)" />
          {/each}
        </svg>
        {#each graph.nodes as node (node.pr)}
          <div class="absolute overflow-hidden rounded border border-rule bg-ground px-2 py-1" style:left={`${node.x}px`} style:top={`${node.y}px`} style:width={`${NODE.width}px`} style:height={`${NODE.height}px`}>
            <p class="truncate"><PrRef number={node.pr} prs={s.pull_requests} /> {row(node.pr)?.pr.title ?? 'Not an open pull request'}</p>
            <div class="truncate text-[12px]"><Status meaning={readiness[row(node.pr)?.readiness ?? 'unknown']} /></div>
          </div>
        {/each}
      </div>
    </div>
    <p class="mt-1 text-muted">Arrows point from the pull request to merge first. Solid is verified, dashed inferred, dotted declared.</p>
    <details class="mt-2">
      <summary class="link">Why each dependency exists ({plan.dependencies.length})</summary>
      <ul class="mt-1 space-y-1">
        {#each plan.dependencies as item, index (index)}
          <li class="flex flex-wrap gap-x-2">
            <span><PrRef number={item.from} prs={s.pull_requests} /> waits for <PrRef number={item.on} prs={s.pull_requests} />.</span>
            <span class="font-semibold">{kinds[item.kind]}.</span><span>{item.reason}</span><Evidence confidence={item.confidence} evidence={item.evidence} />
          </li>
        {/each}
      </ul>
    </details>
  {/if}

  {#if waves.length}
    <ol class="mt-4 rounded-md border border-line bg-surface" data-testid="waves">
      {#each waves as wave, index (index)}
        <li class="grid gap-x-4 gap-y-1 border-b border-line px-3 py-2 last:border-b-0 md:grid-cols-[2.5rem_minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1fr)]">
          <span class="display text-[24px] leading-none" aria-label={`Wave ${wave.wave}`}>{wave.wave}</span>
          <div>
            {#each wave.prs as number (number)}
              <p class="wrap-break-word"><PrRef {number} prs={s.pull_requests} /> {row(number)?.pr.title ?? ''}</p>
            {/each}
            <p class="text-muted">{wave.rationale}</p>
            {#if wave.deviates_from_plan}<p class="font-semibold text-wait">Differs from the agents' plan</p>{/if}
          </div>
          <div><p class="text-muted">Needs first</p>{#each wave.prerequisites as item, i (i)}<p>{item}</p>{:else}<p>Nothing</p>{/each}</div>
          <div><p class="text-muted">Re-check after the previous wave</p>{#each wave.revalidation as item, i (i)}<p>{item}</p>{:else}<p>Nothing listed</p>{/each}</div>
        </li>
      {/each}
    </ol>
  {:else}
    <p class="text-muted">No merge order has been proposed.</p>
  {/if}

  {#if plan.semantic_conflicts.length}
    <h3 class="mt-4 font-bold">Changes that conflict in meaning</h3>
    <ul class="mt-1 space-y-1">
      {#each plan.semantic_conflicts as item, index (index)}
        <li class="flex flex-wrap gap-x-2">
          <span>{#each item.prs as number (number)}<span class="mr-2"><PrRef {number} prs={s.pull_requests} /></span>{/each}</span>
          <span class="max-w-[75ch]">{item.text}</span><Evidence confidence={item.confidence} evidence={item.evidence} />
        </li>
      {/each}
    </ul>
  {/if}

  {#if payload.overlaps.length}
    <details class="mt-4">
      <summary class="link">{payload.overlaps.length} pairs touch the same files (candidates to check, not proven conflicts)</summary>
      <ul class="mt-1 space-y-1">
        {#each payload.overlaps as item (item.prs.join('-'))}
          <li><PrRef number={item.prs[0]} prs={s.pull_requests} /> and <PrRef number={item.prs[1]} prs={s.pull_requests} />: <span class="code wrap-anywhere">{item.files.slice(0, 6).join(', ')}{item.files.length > 6 ? ` and ${item.files.length - 6} more` : ''}</span></li>
        {/each}
      </ul>
    </details>
  {/if}
</Section>
