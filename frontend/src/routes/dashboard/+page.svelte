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
	// import Spinner from "$lib/Spinner.svelte";
	import Fuse from 'fuse.js';
	import type { PageData } from './$types';
	import StartGamePopup from '$lib/dashboard/start_game.svelte';
	import Analytics from './Analytics.svelte';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { replaceState } from '$app/navigation';

	interface Props {
		// import GrayButton from "$lib/components/buttons/gray.svelte";
		data: PageData;
	}

	let { data }: Props = $props();
	let search_term = $state('');
	let start_game = $state<string | null>(null);
	let download_id: string | null = $state(null);
	signedIn.set(true);
	navbarVisible.visible = true;
	const { t } = getLocalization();

	let items_to_show = $state([]);
	let all_items: Array<any> = $state();
	let fuse;
	let id_to_position_map = {};

	type DashboardItem = QuizData & { id: string; type: 'quiz' | 'quiztivity' };
	const getData = async (): Promise<{ items: DashboardItem[]; fuse: Fuse<DashboardItem> }> => {
		const items: DashboardItem[] = [];

		for (const q of data.quizzes) items.push({ ...q, type: 'quiz' });
		for (const q of data.quiztivities) items.push({ ...q, type: 'quiztivity' });

		const f = new Fuse(items, {
			keys: ['title', 'description', 'questions.title'],
			findAllMatches: true
		});

		// return *all* derived data instead of mutating directly
		return { items, fuse: f };
	};

	const search = () => {
		if (search_term === '') {
			items_to_show = all_items;
			return;
		}

		const res = fuse.search(search_term);
		items_to_show = res.map((r) => r.item);
	};
	onMount(async () => {
		const { items, fuse: f } = await getData();
		all_items = items;
		items_to_show = items;
		fuse = f;
		const launch_id = page.url.searchParams.get('present');
		if (launch_id && items.some((item) => item.id === launch_id && item.type === 'quiz')) {
			start_game = launch_id;
			const clean_url = new URL(page.url);
			clean_url.searchParams.delete('present');
			replaceState(clean_url, page.state);
		}

		// fill id_to_position_map
		id_to_position_map = {};
		for (let i = 0; i < items.length; i++) {
			id_to_position_map[items[i].id] = i;
		}
		search_term;
		search();
	});

	const deleteQuiz = async (to_delete: string, type: 'quiz' | 'quiztivity') => {
		if (!confirm('Do you really want to delete this quiz?')) {
			return;
		}
		if (type === 'quiz') {
			await fetch(`/api/v1/quiz/delete/${to_delete}`, {
				method: 'DELETE'
			});
		} else {
			await fetch(`/api/v1/quiztivity/${to_delete}`, {
				method: 'DELETE'
			});
		}
		window.location.reload();
	};
	

	let analytics_quiz_selected: undefined | QuizData = $state(undefined);
</script>

<svelte:head>
	<title>ClassQuiz - Dashboard</title>
</svelte:head>
<Analytics bind:quiz={analytics_quiz_selected} />
<main class="cq-workspace min-h-screen flex flex-col">
	<h1 class="mb-5">{$t('words.dashboard')}</h1>
	{#if !all_items}
		<svg class="h-8 w-8 animate-spin mx-auto my-20" viewBox="3 3 18 18">
			<path
				class="fill-black"
				d="M12 5C8.13401 5 5 8.13401 5 12C5 15.866 8.13401 19 12 19C15.866 19 19 15.866 19 12C19 8.13401 15.866 5 12 5ZM3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12Z"
			/>
			<path
				class="fill-blue-100"
				d="M16.9497 7.05015C14.2161 4.31648 9.78392 4.31648 7.05025 7.05015C6.65973 7.44067 6.02656 7.44067 5.63604 7.05015C5.24551 6.65962 5.24551 6.02646 5.63604 5.63593C9.15076 2.12121 14.8492 2.12121 18.364 5.63593C18.7545 6.02646 18.7545 6.65962 18.364 7.05015C17.9734 7.44067 17.3403 7.44067 16.9497 7.05015Z"
			/>
		</svg>
	{:else}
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
									items_to_show = all_items;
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
				<div class="flex flex-col gap-3 mt-4">
					{#each items_to_show as quiz}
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
										<button class="cq-button cq-secondary" type="button" style:color="var(--cq-danger)" onclick={() => deleteQuiz(quiz.id, quiz.type)}>Delete</button>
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
	{/if}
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
