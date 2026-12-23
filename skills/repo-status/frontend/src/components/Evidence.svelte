<script lang="ts">
  import type { Confidence } from '../lib/schema/analysis';
  import { confidence as meanings } from '../lib/semantics';
  import { plural, safeHref } from '../lib/text';
  import Status from './Status.svelte';

  let { confidence, evidence }: { confidence: Confidence; evidence: string[] } = $props();
</script>

{#if evidence.length}
  <details class="text-[12.5px]" data-testid="evidence">
    <summary class="inline-flex items-center gap-2 rounded">
      <Status meaning={meanings[confidence]} />
      <span class="link text-muted">{plural(evidence.length, 'source')}</span>
    </summary>
    <ul class="mt-1 space-y-0.5 border-l-2 border-rule pl-2">
      {#each evidence as item, index (index)}
        <li class="code wrap-anywhere">
          {#if safeHref(item)}<a class="link" href={safeHref(item)} rel="noreferrer noopener" target="_blank">{item}</a>{:else}{item}{/if}
        </li>
      {/each}
    </ul>
  </details>
{:else}
  <span class="text-[12.5px]" data-testid="evidence" title="No supporting reference was given. Check before acting.">
    <Status meaning={meanings[confidence]} />
  </span>
{/if}
