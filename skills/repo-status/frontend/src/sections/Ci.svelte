<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import { runnerSummary, shortJob, timeline, type RunRow, type RunState } from '../lib/ci';
  import type { Meaning } from '../lib/semantics';
  import { duration } from '../lib/time';
  import { plural, shortSha } from '../lib/text';
  import Section from '../components/Section.svelte';
  import Status from '../components/Status.svelte';
  import Ext from '../components/Ext.svelte';
  import PrRef from '../components/PrRef.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload, runs }: { payload: Payload; runs: RunRow[] } = $props();
  const s = $derived(payload.snapshot);
  const analysis = $derived(payload.analysis.ci);

  const states: Record<RunState, Meaning> = {
    failed: { label: 'Failed', tone: 'fail', glyph: 'x' },
    running: { label: 'Running', tone: 'run', glyph: 'run' },
    queued: { label: 'Queued', tone: 'wait', glyph: 'clock' },
    waiting: { label: 'Waiting', tone: 'wait', glyph: 'pause' },
  };
  const order: RunState[] = ['failed', 'running', 'queued', 'waiting'];
  const groups = $derived(order.map((state) => ({ state, rows: runs.filter((r) => r.state === state) })));
  const runners = $derived(runnerSummary(s.runners));
  const chart = $derived(timeline(s));
  const redundant = (id: number) => analysis.redundant_runs.find((r) => r.run_id === id);
  const elapsedLabel: Record<RunState, string> = { failed: 'since it failed', running: 'elapsed', queued: 'queued', waiting: 'waiting' };
</script>

<Section id="ci" title="CI and runners" note="Durations are measured to the snapshot. Estimates appear only with at least three successful runs of the same workflow.">
  {#if s.active_runs === null}
    <p class="text-wait">Active workflow runs could not be collected. CI may be busy or failing without it showing here.</p>
  {:else}
    <div class="mb-3 flex flex-wrap gap-x-6 gap-y-1" data-testid="ci-counts">
      {#each groups as group (group.state)}
        <p class="flex items-baseline gap-1.5"><span class="display text-[26px]">{group.rows.length}</span><Status meaning={states[group.state]} /></p>
      {/each}
      <p class="flex items-baseline gap-1.5">
        {#if runners}<span class="display text-[26px]">{runners.busy}/{runners.online}</span> online runners busy{#if runners.total > runners.online}, {runners.total - runners.online} offline{/if}
        {:else}<span class="text-unknown">Runner availability unknown</span>{/if}
      </p>
    </div>

    {#if analysis.bottlenecks.length}
      <ul class="mb-3 space-y-1.5">
        {#each analysis.bottlenecks as item, index (index)}
          <li class="flex flex-wrap items-start gap-x-3">
            <Status meaning={{ label: 'Bottleneck', tone: item.severity === 'high' ? 'fail' : 'wait', glyph: 'alert' }} />
            <span class="max-w-[75ch]">{item.text}</span><Evidence confidence={item.confidence} evidence={item.evidence} />
          </li>
        {/each}
      </ul>
    {/if}

    {#if runs.length}
      <div class="rounded-md border border-line bg-surface">
        {#each groups.filter((g) => g.rows.length) as group (group.state)}
          <h3 class="border-b border-rule bg-rail/50 px-3 py-1"><Status meaning={states[group.state]} /></h3>
          <ul>
            {#each group.rows as row (row.run.id)}
              <li class="grid gap-x-4 gap-y-0.5 border-b border-line px-3 py-2 last:border-b-0 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)_minmax(0,1.6fr)_minmax(0,0.9fr)]" data-testid="run-row">
                <div class="min-w-0">
                  <Ext href={row.run.url}><span class="font-bold">{row.run.name}</span></Ext>
                  <p class="wrap-anywhere text-muted">
                    {#if row.pr}<PrRef number={row.pr.number} prs={s.pull_requests} />{/if} <span class="code">{row.run.head_branch ?? shortSha(row.run.head_sha)}</span>
                  </p>
                </div>
                <div class="min-w-0">
                  <p class="wrap-break-word" title={row.job?.name}>{row.job ? shortJob(row.job.name) : 'No job listed'}</p>
                  <p class="wrap-anywhere text-muted">{row.job?.runner_name ?? (row.state === 'running' ? 'Runner not reported' : 'No runner assigned')}</p>
                </div>
                <div class="min-w-0">
                  {#if row.failedJobs.length}<p class="font-medium text-fail wrap-anywhere">{plural(row.failedJobs.length, 'job')} already failed: {row.failedJobs.map(shortJob).join(', ')}</p>{/if}
                  {#if row.reason}<p class={row.state === 'failed' ? 'font-medium text-fail' : ''}>{row.reason}</p>{/if}
                  {#if row.superseded}<p class="font-medium text-wait">Superseded: {row.superseded.toLowerCase()}</p>{/if}
                  {#if redundant(row.run.id)}
                    {const extra = $derived(redundant(row.run.id)!)}
                    <p class="text-wait">Redundant: {extra.reason} If cancelled: {extra.consequence}</p>
                    <Evidence confidence={extra.confidence} evidence={extra.evidence} />
                  {/if}
                </div>
                <div>
                  <p>{row.seconds === null ? 'Duration unknown' : `${duration(row.seconds)} ${elapsedLabel[row.state]}`}</p>
                  {#if row.eta}
                    <p class="text-muted">
                      {row.eta.remaining > 0 ? `About ${duration(row.eta.remaining)} left` : `Longer than the usual ${duration(row.eta.median)}`}
                      (median of {plural(row.eta.samples, 'run')})
                    </p>
                  {:else if row.state === 'running'}<p class="text-muted">No estimate: too little history</p>{/if}
                </div>
              </li>
            {/each}
          </ul>
        {/each}
      </div>
    {:else}
      <p class="text-muted">No runs are active and no current head has a failed run in the collected history.</p>
    {/if}

    {#if chart.lanes.length}
      <figure class="mt-4" data-testid="timeline">
        <figcaption class="mb-1 font-bold">Jobs on runners in the {duration(chart.span)} before the snapshot</figcaption>
        <div class="rounded-md border border-line bg-surface px-3 py-2">
          {#each chart.lanes as lane (lane.runner)}
            <div class="grid grid-cols-[minmax(5rem,11rem)_minmax(0,1fr)] items-start gap-3 py-1">
              <p class="truncate text-muted" title={lane.runner}>{lane.runner}</p>
              <ul class="space-y-0.5">
                {#each lane.bars as bar (bar.job.id)}
                  {const left = $derived(((chart.span - bar.start) / chart.span) * 100)}
                  {const width = $derived(Math.max(1.5, ((bar.start - bar.end) / chart.span) * 100))}
                  <li class="grid grid-cols-[minmax(7rem,15rem)_minmax(0,1fr)] items-center gap-2" title={`${bar.run.name}: ${bar.job.name}, ${bar.queued ? 'queued' : bar.job.status.replace('_', ' ')} ${duration(bar.start - bar.end)}`}>
                    <span class="truncate text-[12px]">{shortJob(bar.job.name)} <span class="text-muted">{bar.queued ? 'queued ' : ''}{duration(bar.start - bar.end)}</span></span>
                    <span class="relative block h-3">
                      <span
                        class={['absolute inset-y-0 rounded-sm', bar.queued ? 'border border-dashed border-wait bg-wait/10' : bar.job.conclusion === 'failure' ? 'bg-fail/45' : bar.job.status === 'completed' ? 'bg-unknown/35' : 'bg-run/55']}
                        style:left={`${Math.min(left, 98.5)}%`} style:width={`${width}%`}
                      ></span>
                    </span>
                  </li>
                {/each}
              </ul>
            </div>
          {/each}
        </div>
      </figure>
    {/if}
  {/if}

  <div class="mt-4">
    <h3 class="font-bold">Runners</h3>
    {#if s.runners === null}
      <p class="text-muted">Self-hosted runners could not be listed. This usually needs repository admin access.</p>
    {:else}
      <ul class="mt-1 flex flex-wrap gap-x-8 gap-y-1">
        {#each s.runners as runner (runner.name)}
          <li class="flex flex-wrap items-center gap-2">
            <span class="font-semibold">{runner.name}</span>
            <Status meaning={runner.status !== 'online' ? { label: 'Offline', tone: 'fail', glyph: 'x' } : runner.busy ? { label: 'Busy', tone: 'run', glyph: 'run' } : runner.busy === false ? { label: 'Idle', tone: 'pass', glyph: 'check' } : { label: 'Online', tone: 'unknown', glyph: 'help' }} />
            <span class="code text-muted">{runner.labels.join(' ')}</span>
          </li>
        {:else}<li class="text-muted">This repository has no self-hosted runners. GitHub-hosted capacity is not reported.</li>{/each}
      </ul>
    {/if}
  </div>
</Section>
