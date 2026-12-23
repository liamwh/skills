<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import type { ReleaseStage } from '../lib/schema/analysis';
  import { gate, type Meaning } from '../lib/semantics';
  import { shortSha } from '../lib/text';
  import Section from '../components/Section.svelte';
  import Status from '../components/Status.svelte';
  import Time from '../components/Time.svelte';
  import Ext from '../components/Ext.svelte';
  import PrRef from '../components/PrRef.svelte';
  import CopyText from '../components/CopyText.svelte';
  import Evidence from '../components/Evidence.svelte';

  let { payload }: { payload: Payload } = $props();
  const s = $derived(payload.snapshot);
  const release = $derived(payload.analysis.release);

  const stageNames: Record<ReleaseStage, string> = {
    merged: 'Merged', version_bumped: 'Version bumped', tagged: 'Tagged', built: 'Built', published: 'Published', deployed: 'Deployed', verified: 'Verified in production',
  };
  const stageState: Record<'done' | 'pending' | 'blocked' | 'unknown', Meaning> = {
    done: { label: 'Done', tone: 'pass', glyph: 'check' },
    pending: { label: 'Not yet', tone: 'wait', glyph: 'clock' },
    blocked: { label: 'Blocked', tone: 'fail', glyph: 'alert' },
    unknown: { label: 'Unknown', tone: 'unknown', glyph: 'help' },
  };
  const tagState = {
    ok: { label: 'Matches', tone: 'pass', glyph: 'check' },
    mismatch: { label: 'Mismatch', tone: 'fail', glyph: 'x' },
    missing: { label: 'Missing', tone: 'wait', glyph: 'alert' },
    unknown: { label: 'Unchecked', tone: 'unknown', glyph: 'help' },
  } satisfies Record<string, Meaning>;
  const severity = { low: 'unknown', medium: 'wait', high: 'fail' } as const;
  const stageOrder = ['merge', 'build', 'publish', 'deploy', 'verify'] as const;
  const gates = $derived([...(release?.gates ?? [])].sort((a, b) => stageOrder.indexOf(a.stage) - stageOrder.indexOf(b.stage)));

  /** Where each tag points locally and on the remote, as collected. */
  const tagTargets = (tag: string) => ({
    local: s.local_tags === null ? 'not collected' : (shortSha(s.local_tags.find((t) => t.name === tag)?.commit) ?? 'none'),
    remote: s.remote_tags === null ? 'not collected' : (shortSha(s.remote_tags.find((t) => t.name === tag)?.commit) ?? 'none'),
  });
  const published = $derived(s.releases?.find((r) => !r.draft && !r.prerelease));
</script>

<Section id="release" title="Release readiness" note="A version bump, a tag, a build, a published release and a verified deployment are separate facts.">
  {#if !release}
    <p class="text-muted">
      The analysis did not assess a release.
      {#if published}The newest published release on GitHub is <Ext href={published.url}>{published.tag_name}</Ext>, which says nothing about what is deployed.{:else if s.releases === null}Releases could not be collected.{:else}No published release was found.{/if}
    </p>
  {:else}
    <ol class="mb-4 grid grid-cols-2 gap-y-3 sm:grid-cols-4 xl:grid-cols-7" data-testid="progression" aria-label="Release progression">
      {#each release.progression as step, index (index)}
        {const meaning = $derived(stageState[step.state])}
        <li class={['mr-1.5 border-t-4 pt-1 pr-2', step.state === 'done' ? 'border-pass' : step.state === 'blocked' ? 'border-fail' : step.state === 'pending' ? 'border-wait' : 'border-dashed border-rule']}>
          <p class="font-bold">{stageNames[step.stage]}</p>
          <Status {meaning} />
          {#if step.detail}<p class="text-muted">{step.detail}</p>{/if}
          {#if step.evidence.length}<Evidence confidence={step.confidence} evidence={step.evidence} />{/if}
        </li>
      {:else}<li class="col-span-full text-muted">No progression was recorded.</li>{/each}
    </ol>

    <dl class="grid gap-x-8 gap-y-3 sm:grid-cols-3">
      <div>
        <dt class="text-muted">Latest published</dt>
        <dd class="display text-[24px]">{release.latest_published ? release.latest_published.version : published?.tag_name ?? (s.releases === null ? 'Unknown' : 'None')}</dd>
        <dd class="text-muted"><Time value={release.latest_published?.at ?? published?.published_at} snapshot={s.timestamp} missing="" /> {#if release.latest_published?.url ?? published?.url}<Ext href={release.latest_published?.url ?? published?.url}>Release notes</Ext>{/if}</dd>
      </div>
      <div>
        <dt class="text-muted">Latest verified deployed</dt>
        {#if release.latest_deployed?.state === 'verified'}
          <dd class="display text-[24px]">{release.latest_deployed.version ?? 'Version unknown'}</dd>
          <dd class="text-muted">{release.latest_deployed.environment ?? ''} <Time value={release.latest_deployed.at} snapshot={s.timestamp} missing="" /></dd>
        {:else}
          <dd class="display text-[24px] text-unknown">Not verified</dd>
          <dd class="text-muted">{release.latest_deployed?.state === 'deployed_unverified' ? `${release.latest_deployed.version ?? 'A version'} was deployed to ${release.latest_deployed.environment ?? 'an environment'} but not checked afterwards.` : 'No deployment evidence.'}</dd>
        {/if}
        {#if release.latest_deployed}<dd>{release.latest_deployed.note}<Evidence confidence={release.latest_deployed.confidence} evidence={release.latest_deployed.evidence} /></dd>{/if}
      </div>
      <div>
        <dt class="text-muted">Intended next release</dt>
        <dd class="display text-[24px]">{release.intended?.version ?? (release.scope === 'not_planned' ? 'Not planned' : 'Not decided')}</dd>
        {#if release.intended?.commit}<dd class="code wrap-anywhere">{shortSha(release.intended.commit)} <CopyText text={release.intended.commit} label="Copy intended commit SHA" /></dd>{:else}<dd class="text-muted">No release commit chosen</dd>{/if}
        {#if release.intended?.note}<dd class="text-muted">{release.intended.note}</dd>{/if}
      </div>
    </dl>

    <div class="mt-5 grid gap-x-8 gap-y-5 xl:grid-cols-2">
      <div>
        <h3 class="mb-1 font-bold">Gates</h3>
        <ul class="rounded-md border border-line bg-surface" data-testid="gates">
          {#each gates as item (item.id)}
            <li class="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-3 border-b border-line px-3 py-1.5 last:border-b-0">
              <Status meaning={gate[item.state]} />
              <div>
                <p class="font-semibold">{item.label}</p>
                {#if item.detail}<p class="text-muted">{item.detail}</p>{/if}
                {#if item.owner}<p class="text-muted">Owner: {item.owner}</p>{/if}
                <Evidence confidence={item.confidence} evidence={item.evidence} />
              </div>
            </li>
          {:else}<li class="px-3 py-2 text-muted">No gates were listed. That is not the same as all gates passing.</li>{/each}
        </ul>

        {#if release.tag_checks.length}
          <h3 class="mt-4 mb-1 font-bold">Tag targets</h3>
          <ul class="rounded-md border border-line bg-surface" data-testid="tags">
            {#each release.tag_checks as check, index (index)}
              {const target = $derived(tagTargets(check.tag))}
              <li class="border-b border-line px-3 py-1.5 last:border-b-0">
                <p class="flex flex-wrap items-center gap-x-3"><span class="code font-bold">{check.tag}</span><Status meaning={tagState[check.state]} /><span class="text-muted">Local: <span class="code">{target.local}</span></span><span class="text-muted">Remote: <span class="code">{target.remote}</span></span></p>
                <p>{check.text}</p>
                <Evidence confidence={check.confidence} evidence={check.evidence} />
              </li>
            {/each}
          </ul>
        {/if}
      </div>

      <div class="space-y-4">
        <div>
          <h3 class="font-bold">Scope</h3>
          <p><span class="text-muted">Included:</span> {#each release.included_prs as number (number)}<span class="mr-2"><PrRef {number} prs={s.pull_requests} /></span>{:else}nothing listed{/each}</p>
          <ul>
            {#each release.excluded_prs as item (item.number)}<li><span class="text-muted">Left out:</span> <PrRef number={item.number} prs={s.pull_requests} /> {item.reason}</li>{/each}
          </ul>
        </div>
        <div>
          <h3 class="font-bold">Migration and compatibility risks</h3>
          <ul class="space-y-1">
            {#each release.risks as item, index (index)}
              <li class="flex flex-wrap items-start gap-x-2">
                <Status meaning={{ label: `${item.severity[0]!.toUpperCase()}${item.severity.slice(1)} ${item.kind}`, tone: severity[item.severity], glyph: 'alert' }} />
                <span>{item.text}</span><Evidence confidence={item.confidence} evidence={item.evidence} />
              </li>
            {:else}<li class="text-muted">None identified. Check the migration directory if this release touches data.</li>{/each}
          </ul>
        </div>
        {#if release.sequence.length}
          <div>
            <h3 class="font-bold">Release sequence</h3>
            <ol class="list-decimal pl-5">
              {#each release.sequence as item, index (index)}<li><span class="font-semibold">{item.step}</span>{#if item.detail} <span class="text-muted">{item.detail}</span>{/if}</li>{/each}
            </ol>
          </div>
        {/if}
        <div>
          <h3 class="font-bold">After merging, validate</h3>
          <ul class="list-disc pl-5">
            {#each release.post_merge_validation as item, index (index)}<li>{item}</li>{:else}<li class="text-muted">No validation steps listed.</li>{/each}
          </ul>
        </div>
      </div>
    </div>
  {/if}
</Section>
