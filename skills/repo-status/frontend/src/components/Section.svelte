<script lang="ts">
  import type { Snippet } from 'svelte';
  let { id, title, note, children, actions }: {
    id: string; title: string; note?: string; children: Snippet; actions?: Snippet;
  } = $props();
</script>

<section {id} aria-labelledby={`${id}-title`} class="border-t border-rule pt-5 pb-10">
  <div class="mb-3 flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
    <div>
      <h2 id={`${id}-title`} class="display text-[22px] leading-tight">{title}</h2>
      {#if note}<p class="mt-0.5 max-w-[75ch] text-muted">{note}</p>{/if}
    </div>
    {@render actions?.()}
  </div>
  {@render children()}
</section>
