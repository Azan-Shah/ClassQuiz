<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import SearchCard, { type SearchHit } from '$lib/search-card.svelte';

	let term = $state('');
	let matches = $state<SearchHit[]>([]);
	let pending = $state(false);
	let failure = $state('');
	let can_advance = $state(false);
	const limit = 24;
	let query = $derived((page.url.searchParams.get('q') ?? '').trim());
	let offset = $derived(Math.max(0, Number.parseInt(page.url.searchParams.get('offset') ?? '0', 10) || 0));
	let request: AbortController | undefined;

	function search_url(value: string, start = 0) {
		const url = new URL('/search', page.url);
		if (value) url.searchParams.set('q', value);
		if (start) url.searchParams.set('offset', String(start));
		return url;
	}

	async function load_results(value: string, start: number) {
		request?.abort();
		const active = new AbortController();
		request = active;
		matches = [];
		can_advance = false;
		failure = '';
		pending = value.length >= 3;
		if (value.length < 3) return;
		try {
			const response = await fetch('/api/v1/search/', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ q: value, offset: start, limit }),
				signal: active.signal
			});
			if (!response.ok) throw new Error();
			const result: { hits: (SearchHit | null)[] } = await response.json();
			if (active.signal.aborted) return;
			matches = result.hits.filter((item): item is SearchHit => item !== null);
			can_advance = result.hits.length === limit;
		} catch {
			if (!active.signal.aborted) failure = 'Search is unavailable. Try again.';
		} finally {
			if (!active.signal.aborted) pending = false;
		}
	}

	$effect(() => {
		term = query;
		void load_results(query, offset);
		return () => request?.abort();
	});

	function submit(event: SubmitEvent) {
		event.preventDefault();
		const value = term.trim();
		if (value.length < 3) return;
		if (query === value && offset === 0) void load_results(value, 0);
		else void goto(search_url(value), { noScroll: true, keepFocus: true });
	}
</script>

<svelte:head><title>ClassQuiz - Search</title></svelte:head>

<main class="cq-workspace grid gap-4">
	<h1 class="cq-workspace-title">Search quizzes</h1>
	<form role="search" class="grid gap-2 max-w-xl" onsubmit={submit}>
		<label class="font-semibold" for="quiz-search">Search by keyword</label>
		<div class="flex flex-wrap gap-2">
			<input id="quiz-search" class="cq-input grow" type="search" bind:value={term}
				minlength="3" required aria-describedby="search-hint" />
			<button type="submit" class="cq-button cq-primary" disabled={term.trim().length < 3}>Search</button>
		</div>
		<p id="search-hint" class="cq-muted text-sm">Enter at least three characters.</p>
	</form>
	{#if query.length >= 3}
		<section class="grid gap-3" aria-label="Search results" aria-busy={pending}>
			<h2 class="font-bold text-lg cq-wrap">Results for “{query}”</h2>
			{#if pending}
				<p role="status">Searching…</p>
			{:else if failure}
				<p class="cq-error" role="alert">{failure}</p>
				<button class="cq-button cq-secondary justify-self-start" type="button"
					onclick={() => load_results(query, offset)}>Try again</button>
			{:else if matches.length === 0}
				<p class="cq-muted" role="status">No quizzes found. Try another keyword or <a class="underline" href="/explore">browse all quizzes</a>.</p>
			{:else}
				<div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
					{#each matches as quiz (quiz.id)}<SearchCard {quiz} />{/each}
				</div>
			{/if}
			{#if !pending && !failure && (offset > 0 || can_advance)}
				<nav class="flex flex-wrap gap-2" aria-label="Search pages">
					{#if offset > 0}<a class="cq-button cq-secondary" href={search_url(query, Math.max(0, offset - limit)).href}>Previous page</a>{/if}
					{#if can_advance}<a class="cq-button cq-secondary" href={search_url(query, offset + limit).href}>Next page</a>{/if}
				</nav>
			{/if}
		</section>
	{/if}
</main>
