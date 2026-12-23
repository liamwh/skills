<script lang="ts">
  import type { Snippet } from 'svelte';
  import { safeHref } from '../lib/text';
  let { href, children, title }: { href: string | null | undefined; children: Snippet; title?: string } = $props();
  const safe = $derived(safeHref(href));
</script>

{#if safe}<a class="link" href={safe} {title} rel="noreferrer noopener" target="_blank">{@render children()}</a>{:else}<span {title}>{@render children()}</span>{/if}
