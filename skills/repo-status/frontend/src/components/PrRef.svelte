<script lang="ts">
  import type { PullRequest } from '../lib/schema/snapshot';
  import Ext from './Ext.svelte';
  let { number, prs }: { number: number; prs: PullRequest[] | null } = $props();
  const pr = $derived(prs?.find((p) => p.number === number));
</script>

<Ext href={pr?.url} title={pr?.title}><span class="font-semibold">#{number}</span></Ext>
