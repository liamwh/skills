<script lang="ts">
  import type { Priority } from '../lib/schema/analysis';
  let { level }: { level: Priority } = $props();
  const styles: Record<Priority, string> = {
    P0: 'bg-fail text-ground border-fail',
    P1: 'border-fail text-fail',
    P2: 'border-wait text-wait',
    P3: 'border-rule text-muted',
  };
</script>

<span class={['display inline-block w-8 rounded-sm border-[1.5px] text-center text-[13px] leading-5', styles[level]]}>{level}</span>
