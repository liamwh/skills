<script lang="ts">
  let { issues }: { issues: string[] } = $props();
</script>

<main class="mx-auto max-w-2xl p-8">
  <h1 class="text-2xl font-bold">This report cannot be drawn</h1>
  <p class="mt-2">The embedded data does not match the dashboard. Regenerate the report with render.py from the same skill version.</p>
  <ul class="mt-4 list-disc pl-5 font-mono text-xs">
    {#each issues as issue, index (index)}<li class="wrap-anywhere">{issue}</li>{/each}
  </ul>
</main>
