<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import { worktreeGroups, type WorktreeGroup, type WorktreeRow } from '../lib/model';
  import { disposition, type Meaning } from '../lib/semantics';
  import { shortSha, branchName, plural } from '../lib/text';
  import Section from '../components/Section.svelte';
  import DataTable, { type Column } from '../components/DataTable.svelte';
  import Status from '../components/Status.svelte';
  import Time from '../components/Time.svelte';
  import PrRef from '../components/PrRef.svelte';
  import CopyText from '../components/CopyText.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload, rows }: { payload: Payload; rows: WorktreeRow[] } = $props();
  const s = $derived(payload.snapshot);
  let group = $state<WorktreeGroup | 'all'>('all');
  const shown = $derived(group === 'all' ? rows : rows.filter((r) => r.group === group));

  const clean: Meaning = { label: 'Clean', tone: 'pass', glyph: 'check' };
  const dirty: Meaning = { label: 'Dirty', tone: 'wait', glyph: 'draft' };
  const unknown: Meaning = { label: 'Unknown', tone: 'unknown', glyph: 'help' };
  const gone: Meaning = { label: 'Unavailable', tone: 'fail', glyph: 'x' };
  const fileState = (row: WorktreeRow) => (!row.tree.available ? gone : row.tree.dirty === null ? unknown : row.tree.dirty ? dirty : clean);
  const branchText = (row: WorktreeRow) => row.branch ?? (row.tree.detached ? 'Detached HEAD' : 'No branch');
  const divergence = (row: WorktreeRow) => row.tree.vs_default;

  const columns: Column<WorktreeRow>[] = [
    { id: 'name', label: 'Worktree', value: (r) => r.tree.name, size: 150, fixed: true },
    { id: 'branch', label: 'Branch', value: branchText, size: 220 },
    { id: 'pr', label: 'Pull request', value: (r) => r.pr ?? 0, size: 70 },
    { id: 'agent', label: 'Agent', value: (r) => r.agent ?? 'Unassigned', size: 100, facet: true },
    { id: 'state', label: 'Files', value: (r) => fileState(r).label, size: 92, facet: true },
    { id: 'unpushed', label: 'Unpushed', value: (r) => r.tree.vs_remote?.ahead ?? -1, size: 90, align: 'right' },
    { id: 'ahead', label: 'Ahead', value: (r) => r.tree.vs_default?.ahead ?? -1, size: 82, align: 'right' },
    { id: 'behind', label: 'Behind', value: (r) => r.tree.vs_default?.behind ?? -1, size: 82, align: 'right' },
    { id: 'activity', label: 'Last commit', value: (r) => r.tree.last_commit_at ?? '', size: 90 },
    { id: 'disposition', label: 'What to do with it', value: (r) => disposition[r.assessment?.disposition ?? 'unknown'].label, size: 170, facet: true },
  ];

  const branchesWithoutTree = $derived(s.branches?.filter((b) => !b.worktree) ?? null);
</script>

{#snippet cell(id: string, row: WorktreeRow)}
  {const tree = $derived(row.tree)}
  {#if id === 'name'}<span class="font-bold wrap-anywhere">{tree.name}</span>{#if tree.locked}<span class="ml-1 text-muted">locked</span>{/if}{#if tree.prunable}<span class="ml-1 text-wait">prunable</span>{/if}
  {:else if id === 'branch'}
    <span class={row.branch ? 'code line-clamp-2 wrap-anywhere' : 'font-semibold text-wait'} title={branchText(row)}>{branchText(row)}</span>
    {#if tree.remote_branch === 'missing'}<span class="block text-wait">No remote branch</span>{/if}
  {:else if id === 'pr'}{#if row.pr !== null}<PrRef number={row.pr} prs={s.pull_requests} />{:else}<span class="text-muted">None</span>{/if}
  {:else if id === 'agent'}<span class={row.agent ? 'font-medium' : 'text-muted'}>{row.agent ?? 'Unassigned'}</span>
  {:else if id === 'state'}<Status meaning={fileState(row)} />
  {:else if id === 'unpushed'}
    {#if tree.vs_remote}<span class={tree.vs_remote.ahead ? 'display text-[16px] text-wait' : 'text-muted'}>{tree.vs_remote.ahead}</span>
    {:else}<span class="text-muted">{tree.remote_branch === 'missing' || tree.remote_branch === 'none' ? 'No remote' : 'Unknown'}</span>{/if}
  {:else if id === 'ahead'}<span class={divergence(row)?.ahead ? '' : 'text-muted'}>{divergence(row)?.ahead ?? 'Unknown'}</span>
  {:else if id === 'behind'}<span class={divergence(row)?.behind ? '' : 'text-muted'}>{divergence(row)?.behind ?? 'Unknown'}</span>
  {:else if id === 'activity'}<Time value={tree.last_commit_at} snapshot={s.timestamp} />
  {:else if id === 'disposition'}<Status meaning={disposition[row.assessment?.disposition ?? 'unknown']} />
  {/if}
{/snippet}

{#snippet detail(row: WorktreeRow)}
  {const tree = $derived(row.tree)}
  <dl class="grid gap-x-8 gap-y-2 sm:grid-cols-2 xl:grid-cols-3" data-testid="worktree-detail">
    <div><dt class="text-muted">Full path</dt><dd class="code wrap-anywhere">{tree.path} <CopyText text={tree.path} label="Copy worktree path" /></dd></div>
    <div><dt class="text-muted">Branch ref</dt><dd class="code wrap-anywhere">{tree.branch ?? (tree.detached ? 'Detached HEAD' : 'None')}</dd></div>
    <div><dt class="text-muted">Head commit</dt><dd class="code wrap-anywhere">{tree.head ?? 'Unknown'}{#if tree.head} <CopyText text={tree.head} label="Copy head SHA" />{/if}<span class="block font-sans">{tree.last_commit_subject ?? ''}</span></dd></div>
    <div><dt class="text-muted">Uncommitted changes</dt><dd>{tree.changes ? `${tree.changes.staged} staged, ${tree.changes.unstaged} unstaged, ${tree.changes.untracked} untracked` : 'Could not be read'}</dd></div>
    <div><dt class="text-muted">Compared with its remote branch</dt><dd>{tree.vs_remote ? `${tree.vs_remote.ahead} ahead, ${tree.vs_remote.behind} behind` : tree.remote_branch === 'missing' ? 'The remote branch does not exist' : tree.remote_branch === 'none' ? 'No remote branch to compare' : 'Unknown: the commits are not available locally'}</dd></div>
    <div><dt class="text-muted">Why this advice</dt><dd>{row.assessment?.reason ?? 'Not assessed. Do not remove it on age or a merged pull request alone.'}</dd>{#if row.assessment}<Evidence confidence={row.assessment.confidence} evidence={row.assessment.evidence} />{/if}</div>
  </dl>
{/snippet}

<Section id="worktrees" title="Worktrees and branches" note="Ahead and behind are against the default branch. Unpushed is against the branch's own remote.">
  {#if s.worktrees === null}
    <p class="text-wait">Worktrees could not be collected.</p>
  {:else}
    <div class="mb-2 flex flex-wrap gap-1" role="group" aria-label="Worktree groups">
      {#each [['all', 'All'], ...Object.entries(worktreeGroups)] as [value, label] (value)}
        {const count = $derived(value === 'all' ? rows.length : rows.filter((r) => r.group === value).length)}
        <button type="button" class={['btn', group === value && 'bg-fg! text-ground!']} aria-pressed={group === value} disabled={!count} onclick={() => (group = value as WorktreeGroup | 'all')}>
          {label} <span class="display">{count}</span>
        </button>
      {/each}
    </div>
    <DataTable label="Worktrees" noun="worktree" rows={shown} {columns} rowKey={(r) => r.tree.path} rowName={(r) => r.tree.name} lamp={fileState} {cell} {detail} />
  {/if}

  <details class="mt-4" data-testid="branches">
    <summary class="link">{branchesWithoutTree === null ? 'Branches could not be collected' : `${plural(branchesWithoutTree.length, 'local branch', 'local branches')} without a worktree`}</summary>
    {#if branchesWithoutTree?.length}
      <ul class="mt-2 grid gap-x-6 gap-y-0.5 md:grid-cols-2">
        {#each branchesWithoutTree as branch (branch.name)}
          <li class="wrap-anywhere">
            <span class="code font-semibold">{branchName(branch.name)}</span>
            <span class="text-muted">
              {shortSha(branch.sha)},
              {#if branch.vs_remote}{branch.vs_remote.ahead} unpushed{:else if branch.remote_sha === null}no remote branch{:else}unknown divergence{/if},
              <Time value={branch.committed_at} snapshot={s.timestamp} missing="no date" />
            </span>
          </li>
        {/each}
      </ul>
    {/if}
  </details>
</Section>
