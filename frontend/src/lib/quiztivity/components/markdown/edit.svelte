<script lang="ts">
	import type { Markdown } from '$lib/quiztivity/types';
	import Preview from './play.svelte';
	let { data = $bindable() }: { data?: Markdown } = $props();
	data ??= { markdown: '' };
</script>
<div class="grid gap-3 lg:grid-cols-2">
	<label class="grid gap-1">Instructions (Markdown)<textarea class="cq-input w-full" rows="8" bind:value={data.markdown}></textarea></label>
	<div class="cq-card cq-wrap p-3"><h3 class="font-semibold">Text preview</h3><Preview {data} /></div>
</div>
