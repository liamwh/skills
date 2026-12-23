<script lang="ts">
  import Copy from '@lucide/svelte/icons/copy';
  import Check from '@lucide/svelte/icons/check';
  import Text from '@lucide/svelte/icons/text';
  import X from '@lucide/svelte/icons/x';
  import type { Agent, Prompt } from '../lib/schema/analysis';
  import type { PullRequest } from '../lib/schema/snapshot';
  import { composePrompt, recipientName } from '../lib/prompt';

  let { prompt, agents, prs, snapshotAt, onSlip = false }: {
    prompt: Prompt; agents: Agent[]; prs: PullRequest[] | null; snapshotAt: string; onSlip?: boolean;
  } = $props();

  const uid = $props.id();
  const text = $derived(composePrompt(prompt, agents, prs, snapshotAt));
  const who = $derived(recipientName(prompt, agents));
  let dialog = $state<HTMLDialogElement>();
  let area = $state<HTMLTextAreaElement>();
  let copied = $state(false);
  let blocked = $state(false);

  function show() {
    dialog?.showModal();
    area?.focus();
    area?.select();
  }

  function legacyCopy() {
    area?.select();
    try {
      return document.execCommand('copy');
    } catch {
      return false;
    }
  }

  async function copy() {
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch {
      show();
      ok = legacyCopy();
    }
    copied = ok;
    blocked = !ok;
    if (ok) setTimeout(() => (copied = false), 2000);
    else show();
  }

  const button = $derived(onSlip ? 'btn border-slip-fg! bg-slip-fg! text-slip!' : 'btn');
</script>

<span class="inline-flex items-center gap-1.5 no-print">
  <button type="button" class={button} onclick={copy} aria-label={`Copy prompt for ${who}`}>
    {#if copied}<Check size={14} aria-hidden="true" />Prompt copied{:else}<Copy size={14} aria-hidden="true" />Copy prompt{/if}
  </button>
  <button type="button" class={['btn px-1.5!', onSlip && 'border-slip-muted! bg-transparent! text-slip-fg!']} onclick={show} aria-label={`Read the prompt for ${who}`} title="Read the prompt">
    <Text size={14} aria-hidden="true" />
  </button>
  <span class="sr-only" aria-live="polite">{copied ? 'Prompt copied' : ''}</span>
</span>

<dialog
  bind:this={dialog}
  aria-labelledby={`${uid}-title`}
  class="m-auto w-[min(44rem,calc(100vw-2rem))] rounded-lg border border-rule bg-surface p-0 text-left text-fg backdrop:bg-black/50"
>
  <div class="flex items-start justify-between gap-4 border-b border-line px-4 py-3">
    <h3 id={`${uid}-title`} class="text-base font-bold">Prompt for {who}</h3>
    <button type="button" class="btn px-1.5!" onclick={() => dialog?.close()} aria-label="Close"><X size={14} aria-hidden="true" /></button>
  </div>
  <div class="p-4">
    {#if blocked}<p class="mb-2 font-medium text-wait" role="alert">This browser blocked copying. The text is selected: press Ctrl+C or Cmd+C.</p>{/if}
    <textarea bind:this={area} readonly rows="16" class="field code w-full resize-y" aria-label="Prompt text" value={text}></textarea>
    <p class="mt-2 text-[12.5px] text-muted">The report never sends this. Paste it into the agent yourself.</p>
  </div>
</dialog>
