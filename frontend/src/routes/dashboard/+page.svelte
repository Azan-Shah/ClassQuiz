<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { signedIn } from '$lib/stores';
	import { navbarVisible } from '$lib/stores.svelte';
	import { getLocalization } from '$lib/i18n';
	import DownloadQuiz from '$lib/components/DownloadQuiz.svelte';
	import StartGamePopup from '$lib/dashboard/start_game.svelte';
	import Modal from '$lib/components/Modal.svelte';
	import Footer from '$lib/footer.svelte';
	import Analytics from './Analytics.svelte';
	import type { WorkspaceQuiz } from './+page';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();
	const { t } = getLocalization();
	signedIn.set(true);
	navbarVisible.visible = true;

	type Item = (WorkspaceQuiz & { type: 'quiz' }) |
		({ id: string; title: string; updated_at: string; type: 'activity' });
	let query = $state('');
	let filter = $state('all');
	let sort = $state('recent');
	let page_number = $state(1);
	const requested_quiz = page.url.searchParams.get('present');
    let start_game = $state<string | null>(data.quizzes.some((quiz) => quiz.id === requested_quiz) ? requested_quiz : null);
	let download_id = $state<string | null>(null);
	let analytics = $state<WorkspaceQuiz>();
	let deleted = $state<string[]>([]);
	let delete_item = $state<Item>();
	let delete_open = $state(false);
	let deleting = $state(false);
	let delete_error = $state('');
	const per_page = 24;
	const key = (item: Item) => `${item.type}:${item.id}`;
	const plain_title = (item: Item) => item.type === 'quiz' ? item.title.replace(/<[^>]*>/g, ' ') : item.title;
	let items: Item[] = $derived([
		...data.quizzes.map((quiz) => ({ ...quiz, type: 'quiz' as const })),
		...data.activities.map((activity) => ({ ...activity, type: 'activity' as const }))
	].filter((item) => !deleted.includes(key(item))));
	let results = $derived.by(() => {
		const words = query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
		return items.filter((item) => {
			if (filter !== 'all' && filter !== item.type &&
				!(item.type === 'quiz' && (filter === 'public' ? item.public : filter === 'private' && !item.public))) return false;
			const searchable = (plain_title(item) + ' ' + (item.type === 'quiz' ? item.description?.replace(/<[^>]*>/g, ' ') ?? '' : '')).toLocaleLowerCase();
			return words.every((word) => searchable.includes(word));
		}).sort((a, b) => {
			if (sort === 'title') return plain_title(a).localeCompare(plain_title(b));
			if (sort === 'oldest') return a.updated_at.localeCompare(b.updated_at);
			return b.updated_at.localeCompare(a.updated_at);
		});
	});
	let pages = $derived(Math.max(1, Math.ceil(results.length / per_page)));
	let current = $derived(Math.min(page_number, pages));
	let shown = $derived(results.slice((current - 1) * per_page, current * per_page));

    function close_presenter(value: string | null) {
        start_game = value;
        if (value === null && page.url.searchParams.has('present')) {
            const clean = new URL(page.url);
            clean.searchParams.delete('present');
            void goto(clean, { replaceState: true, noScroll: true, keepFocus: true });
        }
    }

	function confirm_delete(item: Item) {
		delete_item = item;
		delete_error = '';
		delete_open = true;
	}

	async function remove_item() {
		if (!delete_item || deleting) return;
		const item = delete_item;
		deleting = true;
		delete_error = '';
		try {
			const path = item.type === 'quiz' ? '/api/v1/quiz/delete/' : '/api/v1/quiztivity/';
			const response = await fetch(path + encodeURIComponent(item.id), { method: 'DELETE' });
			if (!response.ok && response.status !== 404) throw new Error();
			deleted = [...deleted, key(item)];
			delete_open = false;
		} catch { delete_error = 'Could not delete this item. Try again.'; }
		finally { deleting = false; }
	}
</script>

<svelte:head><title>ClassQuiz - Dashboard</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<h1 class="cq-workspace-title">{$t('words.dashboard')}</h1>
	<nav class="cq-card p-3 flex flex-wrap gap-2" aria-label="Workspace actions">
		<a class="cq-button cq-primary" href="/create">Create quiz</a>
		<a class="cq-button cq-secondary" href="/quiztivity/create">Create activity</a>
		<a class="cq-button cq-secondary" href="/import">Import quiz</a>
		<a class="cq-button cq-secondary" href="/results">Results</a>
		<a class="cq-button cq-secondary" href="/edit/files">Files library</a>
		<a class="cq-button cq-secondary" href="/account/settings">Settings</a>
	</nav>
	{#if items.length}
		<div class="cq-card grid gap-3 p-4 sm:grid-cols-[minmax(0,2fr)_1fr_1fr]">
			<label class="grid gap-1">Search your workspace
				<input type="search" class="cq-input w-full" bind:value={query} oninput={() => (page_number = 1)} />
			</label>
			<label class="grid gap-1">Show
				<select class="cq-input w-full" aria-label="Show" bind:value={filter} onchange={() => (page_number = 1)}>
					<option value="all">All items</option><option value="quiz">Quizzes</option>
					<option value="activity">Activities</option><option value="public">Public quizzes</option>
					<option value="private">Private quizzes</option>
				</select>
			</label>
			<label class="grid gap-1">Sort by
				<select class="cq-input w-full" aria-label="Sort by" bind:value={sort} onchange={() => (page_number = 1)}>
					<option value="recent">Most recent</option><option value="oldest">Oldest first</option><option value="title">Title A–Z</option>
				</select>
			</label>
		</div>
		<p class="cq-muted" role="status">{results.length} {results.length === 1 ? 'item' : 'items'}</p>
		{#each shown as item (key(item))}
			<article class="cq-card p-4 grid gap-3 md:grid-cols-[minmax(0,1fr)_auto] items-start">
				<div class="flex gap-3 min-w-0">
					{#if item.type === 'quiz' && item.cover_image}
						<img class="size-16 rounded-lg object-cover shrink-0" src="/api/v1/storage/download/{item.cover_image}" alt="" loading="lazy" />
					{/if}
					<div class="cq-wrap">
						<h2 class="text-lg font-bold">{#if item.type === 'quiz'}{@html item.title}{:else}{item.title}{/if}</h2>
						<p class="cq-muted text-sm">{item.type === 'activity' ? 'Activity' : item.public ? 'Public quiz' : 'Private quiz'}</p>
						{#if item.type === 'quiz' && item.description}<div class="text-sm cq-muted line-clamp-2">{@html item.description}</div>{/if}
					</div>
				</div>
				<div class="flex flex-wrap gap-2">
					<a class="cq-button cq-secondary" href={item.type === 'quiz' ? `/edit?quiz_id=${item.id}` : `/quiztivity/edit?id=${item.id}`}>Edit</a>
					{#if item.type === 'quiz'}
						<button class="cq-button cq-primary" type="button" onclick={() => (start_game = item.id)}>Present</button>
					{:else}
						<a class="cq-button cq-primary" href="/quiztivity/play?id={item.id}">Play activity</a>
					{/if}
					<details class="min-w-0">
						<summary class="cq-button cq-secondary cursor-pointer">More</summary>
						<div class="grid gap-2 mt-2">
							{#if item.type === 'quiz'}
								{#if item.public}<a class="cq-button cq-secondary" href="/view/{item.id}">View public quiz</a>{/if}
								<a class="cq-button cq-secondary" href="/results?quiz_id={item.id}">Saved results</a>
								<button class="cq-button cq-secondary" type="button" onclick={() => (analytics = item)}>Analytics</button>
								<button class="cq-button cq-secondary" type="button" onclick={() => (download_id = item.id)}>Download</button>
							{/if}
							<button class="cq-button cq-secondary cq-error" type="button" onclick={() => confirm_delete(item)}>Delete</button>
						</div>
					</details>
				</div>
			</article>
		{:else}
			<p class="cq-muted">No items match your search and filters.</p>
		{/each}
		{#if pages > 1}
			<nav class="flex flex-wrap items-center gap-2" aria-label="Workspace pages">
				<button class="cq-button cq-secondary" type="button" disabled={current === 1} onclick={() => (page_number = current - 1)}>Previous</button>
				<span>Page {current} of {pages}</span>
				<button class="cq-button cq-secondary" type="button" disabled={current === pages} onclick={() => (page_number = current + 1)}>Next</button>
			</nav>
		{/if}
	{:else}
		<p class="cq-muted">Create or import a quiz to get started.</p>
	{/if}
</main>
<Footer />
{#if start_game !== null}<StartGamePopup bind:quiz_id={() => start_game, close_presenter} />{/if}
<DownloadQuiz bind:quiz_id={download_id} />
<Analytics bind:quiz={analytics} />
<Modal bind:open={delete_open} title="Delete this item?" busy={deleting}>
	{#if delete_item}
		<p class="cq-wrap">{plain_title(delete_item)}</p>
		{#if delete_error}<p class="cq-error mt-2" role="alert">{delete_error}</p>{/if}
		<div class="flex flex-wrap gap-2 mt-4">
			<button class="cq-button cq-secondary" type="button" disabled={deleting} onclick={() => (delete_open = false)}>Cancel</button>
			<button class="cq-button cq-primary" type="button" disabled={deleting} onclick={remove_item}>{deleting ? 'Deleting…' : 'Delete item'}</button>
		</div>
	{/if}
</Modal>
