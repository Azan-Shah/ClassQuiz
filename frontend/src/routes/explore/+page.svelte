<script lang="ts">
	import { invalidateAll } from '$app/navigation';
	import SearchCard from '$lib/search-card.svelte';
	import type { PageData } from './$types';
	let { data }: { data: PageData } = $props();
	let loading = $state(false);

	async function retry() {
		loading = true;
		try { await invalidateAll(); } finally { loading = false; }
	}
</script>

<svelte:head><title>ClassQuiz - Explore</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<header class="flex flex-wrap items-center justify-between gap-3">
		<h1 class="cq-workspace-title">Explore quizzes</h1>
		<a class="cq-button cq-secondary" href="/search">Search quizzes</a>
	</header>
	{#if data.failed}
		<p class="cq-error" role="alert">Could not load quizzes.</p>
		<button class="cq-button cq-secondary justify-self-start" type="button" disabled={loading} onclick={retry}>
			{loading ? 'Loading…' : 'Try again'}
		</button>
	{:else}
		<div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
			{#each data.quizzes as quiz (quiz.id)}<SearchCard {quiz} />{:else}
				<p class="cq-muted">No quizzes on this page.</p>
			{/each}
		</div>
		{#if data.page > 1 || data.hasMore}
			<nav class="flex flex-wrap items-center gap-2" aria-label="Explore pages">
				{#if data.page > 1}<a class="cq-button cq-secondary" href="?page={data.page - 1}">Previous page</a>{/if}
				<span>Page {data.page}</span>
				{#if data.hasMore && data.page < 1000}<a class="cq-button cq-secondary" href="?page={data.page + 1}">Next page</a>{/if}
			</nav>
		{/if}
	{/if}
</main>
