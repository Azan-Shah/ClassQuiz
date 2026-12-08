<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { page } from '$app/state';
	import { tick } from 'svelte';
	import type { PublicQuiz, Question as QuizQuestion } from '$lib/quiz_types';
	import Spinner from '$lib/Spinner.svelte';
	import TitleScreen from '$lib/practice/title_screen.svelte';
	import Question from '$lib/practice/question.svelte';
	import { is_id } from '$lib/ids';

	let quiz_id = $derived(page.url.searchParams.get('quiz_id'));
	let selected_question = $state(-1);
	let selected_language = $state<string>();
	let finished = $state(false);
	let content = $state<HTMLElement>();

	async function get_quiz(id: string | null): Promise<PublicQuiz> {
		if (!is_id(id)) throw 404;
		const response = await fetch(`/api/v1/quiz/get/public/${id}`);
		if (!response.ok) throw response.status;
		return response.json();
	}

	let quiz = $derived(get_quiz(quiz_id));

	$effect.pre(() => {
		page.url.searchParams.get('quiz_id');
		selected_question = -1;
		selected_language = undefined;
		finished = false;
	});

	function select_question(index: number) {
		selected_question = index;
		finished = false;
		void tick().then(() => content?.focus());
	}

	function finish() {
		finished = true;
		void tick().then(() => content?.focus());
	}

	function translations_for(question_index: number, quiz: PublicQuiz) {
		const translations: Record<string, QuizQuestion> = {};
		for (const [language, questions] of Object.entries(quiz.translations ?? {})) {
			if (questions[question_index]) translations[language] = questions[question_index];
		}
		return translations;
	}
</script>

<svelte:head>
	<title>ClassQuiz - Practice</title>
</svelte:head>

<main class="cq-workspace grid content-start gap-4">
	{#await quiz}
		<Spinner />
	{:then q}
		{#if finished}
			<section class="cq-slide grid gap-4" tabindex="-1" bind:this={content}>
				<h1 class="cq-slide-title">Practice complete</h1>
				<p class="cq-muted">You reached the end of the quiz.</p>
				<div class="flex flex-wrap gap-2">
					<button
						class="cq-button cq-primary"
						type="button"
						onclick={() => select_question(0)}
					>
						Practice again
					</button>
					<a class="cq-button cq-secondary" href="/view/{q.id}">Back to quiz</a>
				</div>
			</section>
		{:else}
			<a class="underline justify-self-start" href="/view/{q.id}">← Back to quiz</a>
			{#if q.default_language}
				<label class="flex flex-wrap items-center gap-2">
					<span class="font-semibold">Question language</span>
					<select bind:value={selected_language} class="cq-input">
						<option value={undefined}>{q.default_language}</option>
						{#each Object.keys(q.meta_translations ?? {}) as language}
							{#if language !== q.default_language}
								<option value={language}>{language}</option>
							{/if}
						{/each}
					</select>
				</label>
			{/if}
			<div tabindex="-1" bind:this={content}>
				{#if selected_question < 0}
					<TitleScreen data={q} {selected_language} />
				{:else}
					{#key selected_question}
						<Question
							question={q.questions[selected_question]}
							{selected_language}
							translations={translations_for(selected_question, q)}
						/>
					{/key}
				{/if}
			</div>

			{#if q.questions.length === 0}
				<p class="cq-muted" role="status">This quiz has no questions to practise.</p>
			{:else if selected_question < 0}
				<button
					class="cq-button cq-primary justify-self-start"
					type="button"
					onclick={() => select_question(0)}
				>
					Start practice
				</button>
			{:else}
				<nav
					class="cq-card flex flex-wrap items-center justify-between gap-3 p-3"
					aria-label="Practice questions"
				>
					<button
						class="cq-button cq-secondary"
						type="button"
						onclick={() => select_question(selected_question - 1)}
					>
						{selected_question === 0 ? 'Back to introduction' : 'Previous question'}
					</button>
					<p class="cq-muted cq-numeric">
						Question {selected_question + 1} of {q.questions.length}
					</p>
					{#if selected_question === q.questions.length - 1}
						<button class="cq-button cq-primary" type="button" onclick={finish}
							>Finish practice</button
						>
					{:else}
						<button
							class="cq-button cq-primary"
							type="button"
							onclick={() => select_question(selected_question + 1)}
						>
							Next question
						</button>
					{/if}
				</nav>
			{/if}
		{/if}
	{:catch error}
		<section class="cq-slide grid gap-4">
			<h1 class="cq-slide-title">
				{error === 404 || error === 400 ? 'Quiz not found' : 'Practice unavailable'}
			</h1>
			<p class="cq-muted">Open a quiz from Explore to start practice.</p>
			<a class="cq-button cq-secondary justify-self-start" href="/explore">Explore quizzes</a>
		</section>
	{/await}
</main>
