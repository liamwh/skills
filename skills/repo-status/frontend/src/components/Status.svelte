<script lang="ts">
  import type { Meaning, Tone } from '../lib/semantics';
  import Icon from './Icon.svelte';

  let { meaning, label, soft = false }: { meaning: Meaning; label?: string; soft?: boolean } = $props();

  const tones: Record<Tone, string> = {
    pass: 'text-pass', run: 'text-run', wait: 'text-wait', fail: 'text-fail', draft: 'text-draft', unknown: 'text-unknown',
  };
</script>

<span
  class={['inline-flex items-start gap-1.5 font-medium', tones[meaning.tone], soft && 'rounded bg-current/10 px-1.5 py-0.5']}
  data-tone={meaning.tone}
>
  <span class="mt-0.5"><Icon glyph={meaning.glyph} size={14} /></span>
  <span>{label ?? meaning.label}</span>
</span>
