<script lang="ts">
	import { QuizTivityTypes, type QuizTivityPage } from './types';
	import MultipleChoice from './components/abcd/play.svelte';
	import Markdown from './components/markdown/play.svelte';
	import MatchingPairs from './components/memory/play.svelte';

	let { page }: { page: QuizTivityPage } = $props();
</script>
{#if page.title}<h2 class="text-xl font-bold">{page.title}</h2>{/if}
{#if page.type === QuizTivityTypes.MARKDOWN && page.data}
	<Markdown data={page.data} />
{:else if page.type === QuizTivityTypes.MEMORY && page.data}
	<MatchingPairs data={page.data} />
{:else if page.type === QuizTivityTypes.ABCD && page.data}
	<MultipleChoice data={page.data} />
{:else}
	<p class="cq-muted">This page is unavailable in the activity player.</p>
{/if}
