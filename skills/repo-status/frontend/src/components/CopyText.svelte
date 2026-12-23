<script lang="ts">
  import Copy from '@lucide/svelte/icons/copy';
  import Check from '@lucide/svelte/icons/check';
  let { text, label }: { text: string; label: string } = $props();
  let copied = $state(false);
  let failed = $state(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
      setTimeout(() => (copied = false), 1600);
    } catch {
      failed = true;
    }
  }
</script>

<button type="button" class="inline-flex items-center gap-1 rounded text-muted hover:text-fg" onclick={copy} aria-label={label}>
  {#if copied}<Check size={13} aria-hidden="true" />{:else}<Copy size={13} aria-hidden="true" />{/if}
</button>
<span class="sr-only" aria-live="polite">{copied ? 'Copied' : ''}</span>
{#if failed}<input class="field code w-full" readonly value={text} aria-label={label} onfocus={(e) => e.currentTarget.select()} />{/if}
