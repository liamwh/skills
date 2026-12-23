<script lang="ts">
  import Monitor from '@lucide/svelte/icons/monitor';
  import Sun from '@lucide/svelte/icons/sun';
  import Moon from '@lucide/svelte/icons/moon';
  import type { Payload } from './lib/schema/payload';
  import { theme, type ThemeMode } from './lib/theme.svelte';
  import { blockers, coverageGaps, prRows, worktreeRows } from './lib/model';
  import { runRows } from './lib/ci';
  import Overview from './sections/Overview.svelte';
  import Attention from './sections/Attention.svelte';
  import Agents from './sections/Agents.svelte';
  import PullRequests from './sections/PullRequests.svelte';
  import Ci from './sections/Ci.svelte';
  import Integration from './sections/Integration.svelte';
  import Release from './sections/Release.svelte';
  import Worktrees from './sections/Worktrees.svelte';
  import Changes from './sections/Changes.svelte';
  import Diagnostics from './sections/Diagnostics.svelte';

  let { payload }: { payload: Payload } = $props();

  const prs = $derived(prRows(payload));
  const trees = $derived(worktreeRows(payload));
  const runs = $derived(runRows(payload.snapshot, payload.analysis.ci));
  const blocking = $derived(blockers(payload));
  const gaps = $derived(coverageGaps(payload));
  const attention = $derived(payload.analysis.attention.filter((a) => a.lane !== 'progressing' && a.lane !== 'deferred'));
  const releaseGates = $derived(payload.analysis.release?.gates.filter((g) => g.state !== 'passed' && g.state !== 'not_applicable').length ?? 0);

  const nav = $derived([
    { id: 'overview', label: 'Overview', count: null, alert: false },
    { id: 'attention', label: 'Attention', count: attention.length, alert: attention.some((a) => a.priority === 'P0') },
    { id: 'agents', label: 'Agents', count: payload.analysis.agents.length, alert: false },
    { id: 'pull-requests', label: 'Pull requests', count: payload.snapshot.pull_requests?.length ?? null, alert: false },
    { id: 'ci', label: 'CI and runners', count: payload.snapshot.active_runs === null ? null : runs.length, alert: runs.some((r) => r.state === 'failed') },
    { id: 'integration', label: 'Integration', count: payload.analysis.integration.waves.length || null, alert: false },
    { id: 'release', label: 'Release', count: releaseGates || null, alert: payload.analysis.release?.gates.some((g) => g.state === 'failed' || g.state === 'blocked') ?? false },
    { id: 'worktrees', label: 'Worktrees', count: payload.snapshot.worktrees?.length ?? null, alert: false },
    { id: 'changes', label: 'Changes', count: payload.changes?.length ?? null, alert: false },
    { id: 'evidence', label: 'Evidence', count: gaps.length || null, alert: gaps.length > 0 },
  ]);

  let current = $state('overview');

  /** Marks the section nearest the top of the viewport in the navigation. */
  function spy(node: HTMLElement) {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) if (entry.isIntersecting) current = entry.target.id;
      },
      { rootMargin: '0px 0px -75% 0px' },
    );
    for (const section of node.querySelectorAll('section[id]')) observer.observe(section);
    return () => observer.disconnect();
  }

  const modes: { mode: ThemeMode; label: string; icon: typeof Sun }[] = [
    { mode: 'system', label: 'System theme', icon: Monitor },
    { mode: 'light', label: 'Light theme', icon: Sun },
    { mode: 'dark', label: 'Dark theme', icon: Moon },
  ];
</script>

<a href="#attention" class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-surface focus:p-2">Skip to attention queue</a>

<div class="lg:grid lg:grid-cols-[11.5rem_minmax(0,1fr)]">
  <nav aria-label="Report sections" class="sticky top-0 z-30 border-b border-rule bg-rail lg:h-screen lg:border-r lg:border-b-0">
    <div class="flex items-center justify-between gap-2 px-3 pt-2 lg:block lg:pt-4">
      <p class="truncate font-bold" title={payload.snapshot.repository?.name_with_owner}>
        <span class="display text-[17px]">{payload.snapshot.repository?.name_with_owner.split('/').at(-1) ?? 'Unverified repository'}</span>
      </p>
      <div class="flex gap-0.5 lg:mt-2" role="group" aria-label="Colour theme">
        {#each modes as { mode, label, icon: ModeIcon } (mode)}
          <button type="button" class={['rounded p-1', theme.mode === mode ? 'bg-fg text-ground' : 'text-muted hover:text-fg']} aria-pressed={theme.mode === mode} aria-label={label} title={label} onclick={() => theme.set(mode)}>
            <ModeIcon size={14} aria-hidden="true" />
          </button>
        {/each}
      </div>
    </div>
    <ul class="flex gap-0.5 overflow-x-auto px-2 py-2 lg:mt-2 lg:block">
      {#each nav as item (item.id)}
        <li class="shrink-0">
          <a href={`#${item.id}`} aria-current={current === item.id ? 'location' : undefined} class={['flex items-baseline justify-between gap-2 rounded px-2 py-1 whitespace-nowrap', current === item.id ? 'bg-surface font-bold' : 'hover:bg-surface/60']}>
            {item.label}
            {#if item.count !== null}
              <span class={['display text-[13px]', item.alert ? 'text-fail' : 'text-muted']}>{item.count}</span>
            {/if}
          </a>
        </li>
      {/each}
    </ul>
  </nav>

  <main class="min-w-0 px-4 pb-24 sm:px-6 xl:px-8" {@attach spy}>
    <Overview {payload} {prs} {runs} {blocking} {gaps} />
    <Attention {payload} />
    <Agents {payload} />
    <PullRequests {payload} rows={prs} />
    <Ci {payload} {runs} />
    <Integration {payload} rows={prs} />
    <Release {payload} />
    <Worktrees {payload} rows={trees} />
    <Changes {payload} />
    <Diagnostics {payload} />
  </main>
</div>
