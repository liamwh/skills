<script lang="ts">
  import { absolute, age } from '../lib/time';
  let { value, snapshot, missing = 'Not recorded' }: { value: string | null | undefined; snapshot: string; missing?: string } = $props();
  const relative = $derived(age(value, snapshot));
</script>

{#if relative}
  <time datetime={value} title={absolute(value)} class="whitespace-nowrap">{relative}</time>
{:else}
  <span class="text-muted">{missing}</span>
{/if}
