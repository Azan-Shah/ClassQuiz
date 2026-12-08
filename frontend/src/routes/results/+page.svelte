<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import type { PageData } from './$types';
	let { data }: { data: PageData } = $props();
</script>

<main class="cq-workspace grid gap-4">
	<div class="flex flex-wrap items-center gap-3 justify-between">
		<h1 class="cq-workspace-title">Saved results</h1>
		<a class="cq-button cq-secondary" href="/dashboard">Dashboard</a>
	</div>
	{#if data.quizId}
		<p class="cq-muted">Showing results for one quiz. <a class="underline" href="/results">Show all saved results</a></p>
	{/if}
	{#each data.results as result (result.id)}
		<article class="cq-card cq-wrap p-4 grid gap-2">
			<h2 class="text-lg font-bold"><a class="underline" href="/results/{result.id}">{@html result.title}</a></h2>
			<div class="flex flex-wrap gap-x-4 gap-y-1 text-sm cq-muted">
				<time datetime={result.timestamp}>{new Date(result.timestamp).toLocaleString()}</time>
				<span>{result.player_count} {result.player_count === 1 ? 'player' : 'players'}</span>
			</div>
			{#if result.note}<p>{result.note}</p>{/if}
		</article>
	{:else}<p class="cq-muted">No saved results here. Save the results after presenting a quiz to find them here.</p>{/each}
	{#if data.firstPage || data.nextPage}
		<nav class="flex flex-wrap gap-2" aria-label="Result pages">
			{#if data.firstPage}<a class="cq-button cq-secondary" href={data.firstPage}>First page</a>{/if}
			{#if data.nextPage}<a class="cq-button cq-secondary" href={data.nextPage}>Next page</a>{/if}
		</nav>
	{/if}
</main>
