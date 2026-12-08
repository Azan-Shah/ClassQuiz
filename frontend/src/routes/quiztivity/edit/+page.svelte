<script lang="ts">
	import Editor from '$lib/quiztivity/editor.svelte';
	import type { PageData } from './$types';
	let { data }: { data: PageData } = $props();
	let activity = $state(data.quiztivity);
</script>
<Editor bind:data={activity} />
