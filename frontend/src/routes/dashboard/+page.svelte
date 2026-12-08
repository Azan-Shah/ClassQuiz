<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import DownloadQuiz from '$lib/components/DownloadQuiz.svelte';
	import type { QuizData } from '$lib/quiz_types';
	import { getLocalization } from '$lib/i18n';
	import Footer from '$lib/footer.svelte';
	import { signedIn } from '$lib/stores';
	import { navbarVisible } from '$lib/stores.svelte';
	import Fuse from 'fuse.js';
	import type { PageData } from './$types';
	import StartGamePopup from '$lib/dashboard/start_game.svelte';
	import Analytics from './Analytics.svelte';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { replaceState } from '$app/navigation';

	interface Props {
		data: PageData;
	}

	let { data }: Props = $props();
	let search_term = $state('');
	let start_game = $state<string | null>(null);
	let download_id: string | null = $state(null);
	signedIn.set(true);
	navbarVisible.visible = true;
	const { t } = getLocalization();

	type DashboardItem = QuizData & { id: string; public?: boolean; type: 'quiz' | 'quiztivity' };
	let deletedItems = $state<string[]>([]);
	let deleteError = $state(false);
	const itemKey = (item: DashboardItem) => `${item.type}:${item.id}`;
	let all_items: DashboardItem[] = $derived(
		[
			...data.quizzes.map((item: DashboardItem) => ({ ...item, type: 'quiz' as const })),
			...data.quiztivities.map((item: DashboardItem) => ({ ...item, type: 'quiztivity' as const }))
		].filter((item) => !deletedItems.includes(itemKey(item)))
	);
	let fuse = $derived(
		new Fuse(all_items, { keys: ['title', 'description', 'questions.title'], findAllMatches: true })
	);
	let items_to_show = $derived(
		search_term.trim() ? fuse.search(search_term.trim()).map((result) => result.item) : all_items
	);

	onMount(() => {
		const launch_id = page.url.searchParams.get('present');
		if (launch_id && all_items.some((item) => item.id === launch_id && item.type === 'quiz')) {
			start_game = launch_id;
			const clean_url = new URL(page.url);
			clean_url.searchParams.delete('present');
			replaceState(clean_url, page.state);
		}
	});

	const deleteQuiz = async (item: DashboardItem) => {
		if (!confirm('Do you really want to delete this quiz?')) return;
		deleteError = false;
		const path = item.type === 'quiz' ? '/api/v1/quiz/delete/' : '/api/v1/quiztivity/';
		try {
			const response = await fetch(path + encodeURIComponent(item.id), { method: 'DELETE' });
			if (!response.ok) {
				deleteError = true;
				return;
			}
			deletedItems = [...deletedItems, itemKey(item)];
		} catch {
			deleteError = true;
		}
	};

	let analytics_quiz_selected: undefined | QuizData = $state(undefined);
</script>

<svelte:head>
	<title>ClassQuiz - Dashboard</title>
</svelte:head>
<Analytics bind:quiz={analytics_quiz_selected} />
<main class="cq-workspace min-h-screen flex flex-col">
	<h1 class="cq-workspace-title mb-5">{$t('words.dashboard')}</h1>
	{#if deleteError}
		<p role="alert" class="mb-3" style:color="var(--cq-danger)">Could not delete this item.</p>
	{/if}
	<div class="flex flex-col w-full mx-auto">
		<div class="cq-card p-3 flex flex-wrap gap-3 dashboard-actions">
			<a class="cq-button cq-primary" href="/create">{$t('dashboard.create_quiz')}</a>
			<a class="cq-button cq-secondary" href="/quiztivity/create">{$t('words.quiztivity')}</a>
			<a class="cq-button cq-secondary" href="/import">{$t('words.import')}</a>
			<a class="cq-button cq-secondary" href="/results">{$t('words.results')}</a>
			<div class="flex flex-wrap gap-2">
				<a class="cq-button cq-secondary" href="/edit/files">{$t('words.files_library')}</a>
				<a class="cq-button cq-secondary" href="/account/settings">{$t('words.settings')}</a>
			</div>
		</div>
		{#if all_items.length !== 0}
			<div class="pt-4 w-full">
				<div>
					<div>
						<input
							bind:value={search_term}
							aria-label="Search your quizzes" class="cq-input w-full sm:w-80"
							placeholder={$t('dashboard.search_for_own_quizzes')}
						/>
						<button
							title="Clear search input"
							onclick={() => {
								search_term = '';
							}}
						>
							<svg
								class="h-8 inline-block"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
								xmlns="http://www.w3.org/2000/svg"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M6 18L18 6M6 6l12 12"
								/>
							</svg>
						</button>
					</div>
				</div>
			</div>
			{#if items_to_show.length === 0}
				<p class="cq-muted mt-4">No matching items.</p>
			{/if}
			<div class="flex flex-col gap-3 mt-4">
				{#each items_to_show as quiz (itemKey(quiz))}
					<div
						class="cq-card dashboard-row"
					>
						<div class="hidden lg:flex min-h-16 items-center relative">
							{#if quiz.cover_image}
								<MediaComponent
									src={quiz.cover_image}
									css_classes="shrink-0 max-w-full max-h-full absolute rounded-sm"
								/>
							{/if}
						</div>
						<div class="min-w-0 overflow-hidden">
							<p class="text-lg font-bold break-words">{@html quiz.title}</p>
							<p class="text-sm cq-muted line-clamp-2">
								{@html quiz.description ?? ''}
							</p>
						</div>
						<div class="flex flex-wrap gap-2">
							<a class="cq-button cq-secondary" href={quiz.type === 'quiz'
								? `/edit?quiz_id=${quiz.id}` : `/quiztivity/edit?id=${quiz.id}`}>Edit</a>
							{#if quiz.type === 'quiz'}
								<button class="cq-button cq-primary" type="button" onclick={() => { start_game = quiz.id; }}>Present</button>
							{:else}
								<a class="cq-button cq-primary" href="/quiztivity/play?id={quiz.id}">{$t('words.play')}</a>
							{/if}
							<details class="row-actions">
								<summary class="cq-button cq-secondary">More</summary>
								<div class="cq-card">
									{#if quiz.public}<a class="cq-button cq-secondary" href="/view/{quiz.id}">View public quiz</a>{/if}
									<button class="cq-button cq-secondary" type="button" onclick={() => { analytics_quiz_selected = quiz; }}>Analytics</button>
									{#if quiz.type === 'quiz'}<button class="cq-button cq-secondary" type="button" onclick={() => { download_id = quiz.id; }}>Download</button>{/if}
									<button class="cq-button cq-secondary" type="button" style:color="var(--cq-danger)" onclick={() => deleteQuiz(quiz)}>Delete</button>
								</div>
							</details>
						</div>
					</div>
				{/each}
			</div>
		{:else}
			<p>
				{$t('overview_page.no_quizzes')}
			</p>
		{/if}
	</div>
</main>
<Footer />
{#if start_game !== null}
	<StartGamePopup bind:quiz_id={start_game} />
{/if}
<DownloadQuiz bind:quiz_id={download_id} />


<style>
	.row-actions { position: relative; }
	.row-actions summary { cursor: pointer; }
	.row-actions div { display: grid; padding: .3rem; gap: .3rem; position: absolute; inset-inline-end: 0; z-index: 5; min-width: max-content; box-shadow: var(--cq-shadow); }
	.dashboard-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1rem; align-items: center; padding: 1rem; }
	@media (min-width: 64rem) { .dashboard-row { grid-template-columns: 7rem minmax(0, 1fr) auto; } }
	@media (max-width: 36rem) { .dashboard-row { grid-template-columns: minmax(0, 1fr); } }
</style>
