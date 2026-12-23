<script lang="ts">
  import type { Payload } from '../lib/schema/payload';
  import type { Change } from '../lib/schema/payload';
  import { absolute } from '../lib/time';
  import { plural } from '../lib/text';
  import Section from '../components/Section.svelte';

  let { payload }: { payload: Payload } = $props();
  const kinds: Record<Change['kind'], string> = {
    pr: 'Pull requests', run: 'Workflow runs', release: 'Releases', default_branch: 'Default branch', worktree: 'Worktrees', branch: 'Branches',
  };
  const groups = $derived(
    (Object.keys(kinds) as Change['kind'][])
      .map((kind) => ({ kind, items: (payload.changes ?? []).filter((c) => c.kind === kind) }))
      .filter((g) => g.items.length),
  );
  const words = { added: 'New', removed: 'Gone', changed: 'Changed' };
</script>

<Section id="changes" title="Changes since previous snapshot">
  {#if payload.changes === null}
    <p class="text-muted">No previous snapshot was given. Pass --previous to render.py with an earlier snapshot.json to see what moved.</p>
  {:else}
    <p class="mb-2 text-muted">Compared with {absolute(payload.previous?.timestamp) ?? 'the previous snapshot'}. {plural(payload.changes.length, 'change')}.</p>
    <div class="grid gap-x-8 gap-y-4 lg:grid-cols-2">
      {#each groups as group (group.kind)}
        <div>
          <h3 class="font-bold">{kinds[group.kind]} <span class="display text-muted">{group.items.length}</span></h3>
          <ul class="mt-1">
            {#each group.items as item, index (index)}
              <li class="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-2 border-b border-line py-1">
                <span class={['font-semibold', item.change === 'added' ? 'text-run' : item.change === 'removed' ? 'text-unknown' : 'text-wait']}>{words[item.change]}</span>
                <span class="wrap-anywhere">{item.label}{#if item.field}<span class="block text-muted">{item.field}: {item.before ?? 'none'} to {item.after ?? 'none'}</span>{/if}</span>
              </li>
            {/each}
          </ul>
        </div>
      {:else}<p class="text-muted">Nothing changed.</p>{/each}
    </div>
  {/if}
</Section>
