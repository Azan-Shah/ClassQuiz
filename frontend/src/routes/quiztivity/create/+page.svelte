<script lang="ts">
	import { page } from '$app/state';
	import Editor from '$lib/quiztivity/editor.svelte';
	import type { Data } from '$lib/quiztivity/types';
	let data = $state<Data>({ pages: [], title: page.url.searchParams.get('title') ?? '' });
</script>
<Editor bind:data />
