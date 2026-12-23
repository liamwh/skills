<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import type { PrRow } from '../lib/model';
  import { ci, readiness, review, risk, gate } from '../lib/semantics';
  import { plural, shortSha } from '../lib/text';
  import { age } from '../lib/time';
  import Section from '../components/Section.svelte';
  import DataTable, { type Column } from '../components/DataTable.svelte';
  import Status from '../components/Status.svelte';
  import Time from '../components/Time.svelte';
  import Ext from '../components/Ext.svelte';
  import PrRef from '../components/PrRef.svelte';
  import CopyText from '../components/CopyText.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload, rows }: { payload: Payload; rows: PrRow[] } = $props();
  const s = $derived(payload.snapshot);

  const releaseLabel = { included: 'In next release', excluded: 'Left out', undecided: 'Undecided', not_applicable: 'Not applicable' };
  const riskRank = { high: 0, medium: 1, unknown: 2, low: 3 };

  // Actionability is the default order; it is a hidden column so it can be restored from any other sort.
  const columns: Column<PrRow>[] = [
    { id: 'pr', label: 'Pull request', value: (r) => `#${r.pr.number} ${r.pr.title}`, size: 250, fixed: true },
    { id: 'readiness', label: 'Readiness', value: (r) => readiness[r.readiness].label, size: 154, facet: true },
    { id: 'ci', label: 'CI', value: (r) => ci[r.ci].label, size: 88, facet: true },
    { id: 'owner', label: 'Agent or owner', value: (r) => r.owner, size: 100, facet: true },
    { id: 'review', label: 'Review', value: (r) => review[r.review].label, size: 108, facet: true },
    { id: 'depends', label: 'Depends on', value: (r) => r.dependsOn.length, size: 92 },
    { id: 'risk', label: 'Risk', value: (r) => riskRank[r.risk], size: 76 },
    { id: 'activity', label: 'Last activity', value: (r) => r.lastActivity ?? '', size: 84 },
    { id: 'next', label: 'Next action', value: (r) => r.nextAction, size: 180 },
    { id: 'draft', label: 'Draft', value: (r) => (r.pr.draft ? 'Draft' : 'Not draft'), size: 80, facet: true, hidden: true },
    { id: 'release', label: 'Release', value: (r) => releaseLabel[r.release], size: 110, facet: true, hidden: true },
  ];
</script>

{#snippet cell(id: string, row: PrRow)}
  {#if id === 'pr'}
    <Ext href={row.pr.url}><span class="font-bold">#{row.pr.number}</span> <span class="font-medium">{row.pr.title}</span></Ext>
    {#if row.pr.draft}<span class="ml-1 font-semibold text-draft">Draft</span>{/if}
  {:else if id === 'readiness'}<Status meaning={readiness[row.readiness]} soft />
  {:else if id === 'ci'}<Status meaning={ci[row.ci]} />
  {:else if id === 'owner'}<span class={row.owner === 'Unknown owner' ? 'text-wait' : 'font-medium'}>{row.owner}</span>
  {:else if id === 'review'}<Status meaning={review[row.review]} />
  {:else if id === 'depends'}
    {#each row.dependsOn as number (number)}<span class="mr-1.5 inline-block"><PrRef {number} prs={s.pull_requests} /></span>{:else}<span class="text-muted">None</span>{/each}
  {:else if id === 'risk'}<Status meaning={risk[row.risk]} />
  {:else if id === 'activity'}<Time value={row.lastActivity} snapshot={s.timestamp} />
  {:else if id === 'next'}{row.nextAction}
  {:else if id === 'draft'}{row.pr.draft ? 'Draft' : 'Not draft'}
  {:else if id === 'release'}{releaseLabel[row.release]}
  {/if}
{/snippet}

{#snippet detail(row: PrRow)}
  {const pr = $derived(row.pr)}
  <div class="grid gap-x-8 gap-y-3 lg:grid-cols-3" data-testid="pr-detail">
    <dl class="space-y-2">
      <div><dt class="text-muted">Why this readiness</dt><dd>{row.assessment?.readiness_reason ?? 'Not assessed by the analysis.'}</dd></div>
      {#if row.assessment?.purpose}<div><dt class="text-muted">Purpose</dt><dd>{row.assessment.purpose}</dd></div>{/if}
      {#if row.assessment?.risk_reason}<div><dt class="text-muted">Integration risk</dt><dd>{row.assessment.risk_reason}</dd></div>{/if}
      <div><dt class="text-muted">Branch</dt><dd class="code wrap-anywhere">{pr.branch} <span class="text-muted">into {pr.base}</span> <CopyText text={pr.branch} label="Copy branch name" /></dd></div>
      <div><dt class="text-muted">Head commit</dt><dd class="code wrap-anywhere">{pr.head_sha} <CopyText text={pr.head_sha} label="Copy commit SHA" /></dd></div>
      <div><dt class="text-muted">Author and release</dt><dd>{pr.author ?? 'Unknown author'}. {releaseLabel[row.release]}.</dd></div>
      {#if row.assessment}<Evidence confidence={row.assessment.confidence} evidence={row.assessment.evidence} />{/if}
    </dl>
    <dl class="space-y-2">
      <div>
        <dt class="text-muted">Checks on this head</dt>
        <dd>
          {#if pr.checks === null}Could not be collected.
          {:else}
            <ul class="space-y-0.5">
              {#each pr.checks as check, index (index)}
                <li class="flex items-start gap-2">
                  <Status meaning={check.status !== 'completed' ? gate.pending : ['success', 'neutral', 'skipped'].includes(check.conclusion ?? '') ? gate.passed : gate.failed} label="" />
                  <span class="wrap-anywhere"><Ext href={check.url}>{check.name}</Ext>{#if check.required} <span class="font-semibold">required</span>{/if}</span>
                </li>
              {:else}<li>No checks reported.</li>{/each}
            </ul>
          {/if}
          <p class="mt-1 text-muted">{pr.required_checks === null ? 'Required checks could not be read.' : pr.required_checks.length ? `Branch rules require: ${pr.required_checks.join(', ')}` : 'Branch rules require no checks.'}</p>
        </dd>
      </div>
      <div>
        <dt class="text-muted">Review evidence</dt>
        <dd>
          {#if pr.reviews === null}Could not be collected.
          {:else}
            {#each pr.reviews as item, index (index)}
              <p>{item.author ?? 'Someone'}: {item.state.toLowerCase().replaceAll('_', ' ')}{item.commit_id && item.commit_id !== pr.head_sha ? ' on an older commit' : ''}{item.submitted_at ? `, ${age(item.submitted_at, s.timestamp)}` : ''}</p>
            {:else}<p>No reviews.</p>{/each}
          {/if}
          <p>{pr.unresolved_threads === null ? 'Unresolved threads unknown.' : plural(pr.unresolved_threads, 'unresolved thread')}</p>
        </dd>
      </div>
    </dl>
    <dl>
      <dt class="text-muted">Changed files {pr.changed_files ? `(${pr.changed_files.length}${pr.additions !== null ? `, +${pr.additions} / -${pr.deletions}` : ''})` : ''}</dt>
      <dd>
        {#if pr.changed_files === null}Could not be collected.
        {:else}<ul class="code max-h-56 overflow-auto">{#each pr.changed_files as file (file)}<li class="wrap-anywhere">{file}</li>{/each}</ul>{/if}
      </dd>
    </dl>
  </div>
{/snippet}

<Section id="pull-requests" title="Pull requests" note="Most actionable first. Ready means branch policy was checked for the current commit, not only that GitHub can merge it.">
  {#if s.pull_requests === null}
    <p class="text-wait">Open pull requests could not be collected. This is not the same as having none.</p>
  {:else}
    <DataTable label="Pull requests" noun="pull request" {rows} {columns} rowKey={(r) => String(r.pr.number)} rowName={(r) => `#${r.pr.number}`} lamp={(r) => readiness[r.readiness]} {cell} {detail} />
  {/if}
</Section>
