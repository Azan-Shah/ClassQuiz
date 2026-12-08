<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { tick } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import ActivityPage from '$lib/quiztivity/ActivityPage.svelte';
	import type { PageData } from './$types';
	import NavigationBar from './navigation_bar.svelte';

	let { data }: { data: PageData } = $props();
	const { t } = getLocalization();

	let current_slide_index = $state(0);
	let current_slide = $derived(data.quiztivity.pages[current_slide_index]);
	let finished = $state(false);
	let content = $state<HTMLElement>();

	$effect.pre(() => {
		data.quiztivity;
		current_slide_index = 0;
		finished = false;
	});

	function navigate(index: number) {
		if (index < 0 || index >= data.quiztivity.pages.length) return;
		current_slide_index = index;
		finished = false;
		void tick().then(() => content?.focus());
	}

	function finish() {
		finished = true;
		void tick().then(() => content?.focus());
	}
</script>

<svelte:head>
	<title>{data.quiztivity.title} - ClassQuiz</title>
</svelte:head>

<main class="cq-workspace grid content-start gap-4">
	<h1 class="cq-workspace-title wrap-anywhere">{data.quiztivity.title}</h1>
	<section class="cq-slide grid gap-4 min-w-0 wrap-anywhere" tabindex="-1" bind:this={content}>
		{#if finished}
			<h2 class="cq-slide-title">Activity complete</h2>
			<p class="cq-muted">You reached the end of the activity.</p>
			<div class="flex flex-wrap gap-2">
				<button class="cq-button cq-primary" type="button" onclick={() => navigate(0)}
					>Start again</button
				>
				<a class="cq-button cq-secondary" href={data.share ? '/' : '/dashboard'}>
					{data.share ? 'Home' : $t('words.dashboard')}
				</a>
			</div>
		{:else if !current_slide}
			<p class="cq-muted" role="status">This activity has no pages yet.</p>
			<a
				class="cq-button cq-secondary justify-self-start"
				href={data.share ? '/' : '/dashboard'}
			>
				{data.share ? 'Home' : $t('words.dashboard')}
			</a>
		{:else}
			{#key current_slide_index}<ActivityPage page={current_slide} />{/key}
		{/if}
	</section>
	{#if !finished && current_slide}
		<NavigationBar
			index={current_slide_index}
			count={data.quiztivity.pages.length}
			onNavigate={navigate}
			onFinish={finish}
		/>
	{/if}
</main>
