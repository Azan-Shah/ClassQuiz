<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { answer_palette } from '$lib/play/answer-palette';
	import type { Question as QuizQuestion } from '$lib/quiz_types';
	import { getLocalization } from '$lib/i18n';
	import { onSocket, socket } from './socket';
	import { QuizQuestionType } from '$lib/quiz_types';
	import Spinner from '$lib/Spinner.svelte';
	import Controls from '$lib/play/admin/controls.svelte';
	import Question from '$lib/play/admin/question.svelte';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { IGameState } from '$lib/play/admin/game_state.ts';

	const { t } = getLocalization();
	const default_colors = answer_palette;

	let final_results_clicked = $state(false);
	let timer_interval: NodeJS.Timeout;

	function resume_timer() {
		clearInterval(timer_interval);
		if (game_state.timer_res && Number(game_state.timer_res) > 0) timer(game_state.timer_res);
	}
	onMount(() => {
		resume_timer();
		return () => clearInterval(timer_interval);
	});
	onSocket('registered_as_admin', resume_timer);

	interface Props {
		game_token: string;
		game_state: IGameState;
		selected_language?: string;
		available_languages?: string[];
		show_final_results: boolean
	}

	let {
		game_token,
		game_state = $bindable(),
		selected_language = $bindable(),
		available_languages,
		show_final_results
	}: Props = $props();

	onSocket('get_question_results', () => {
		console.log('get_question_results');
	});
	onSocket('set_question_number', (data) => {
		game_state.timer_res = '0';
		game_state.question_results = null;
		game_state.shown_question_now = data.question_index;
		game_state.timer_res = game_state.quiz_data.questions[data.question_index].time;
		game_state.selected_question = data.question_index;
		game_state.answer_count = 0;
		game_state.poll_counts = {};

		clearInterval(timer_interval);
		timer(game_state.timer_res);
	});

	onSocket('solutions', (_) => {
		game_state.timer_res = '0';
		clearInterval(timer_interval);
	});

	onSocket('final_results', (data) => {
		final_results_clicked = true;
		game_state.timer_res = '0';
		game_state.final_results = data;
		const rebuilt: Record<string, number> = {};
		for (const answers of Object.values(data)) {
			for (const answer of answers as Array<{ username: string; score: number }>) {
				rebuilt[answer.username] = (rebuilt[answer.username] ?? 0) + (answer.score ?? 0);
			}
		}
		game_state.player_scores = rebuilt;
	});

	onSocket('everyone_answered', (_) => {
		game_state.timer_res = '0';
	});

	onSocket('question_results', (data) => {
		game_state.question_results = data;
		game_state.timer_res = '0';
	});

	onSocket('player_answer', (_) => {
		game_state.answer_count += 1;
	});

	onSocket('poll_response', ({ question_index, answer, count }) => {
		if (question_index !== game_state.selected_question) return;
		const current = Object.hasOwn(game_state.poll_counts, answer) ? game_state.poll_counts[answer] : 0;
		if (count > current) game_state.poll_counts = { ...game_state.poll_counts, [answer]: count };
	});

	const timer = (time: string) => {
		const ends_at = Date.now() + Number(time) * 1000;
		timer_interval = setInterval(() => {
			if (game_state.timer_res === '0') {
				clearInterval(timer_interval);
				return;
			}
			game_state.timer_res = String(Math.max(0, Math.ceil((ends_at - Date.now()) / 1000)));
		}, 250);
	};

	const socket_game_controls: SocketGameControls = new SocketGameControls(socket);
</script>

<section class="cq-slide stage">

	{#if game_state.timer_res !== undefined && !final_results_clicked && !game_state.question_results}
		<!-- Question is shown -->
		{#if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.SLIDE}
			{#key game_state.selected_question}
			{#await import('$lib/play/admin/slide.svelte')}
				<Spinner my_20={false} />
			{:then c}
				<c.default
					question={game_state.quiz_data.questions[game_state.selected_question]}
				/>
			{/await}
			{/key}
		{:else}
			<Question
				quiz_data={game_state.quiz_data}
				selected_question={game_state.selected_question}
				timer_res={game_state.timer_res}
				answer_count={game_state.answer_count}
				poll_counts={game_state.poll_counts}
				{default_colors}
				{selected_language}
			/>
		{/if}
	{/if}
	
	{#if game_state.timer_res === '0' && JSON.stringify(game_state.final_results) === JSON.stringify( [null] ) && game_state.quiz_data.questions[game_state.selected_question].type !== QuizQuestionType.SLIDE && game_state.question_results !== null && game_state.quiz_data.questions[game_state.selected_question]?.hide_results !== true}
		{@const translations = (() => {
			if (!game_state.quiz_data.translations) {
				return undefined;
			}
			const questionTranslations: Record<string, QuizQuestion> = {};
			for (const lng in game_state.quiz_data.translations) {
				questionTranslations[lng] =
					game_state.quiz_data.translations[lng][game_state.selected_question];
			}
			return questionTranslations;
		})()}
		<header class="grid gap-3 mb-6">
			<span class="cq-status justify-self-start">{game_state.answer_count} {game_state.answer_count === 1 ? 'response' : 'responses'}</span>
			<h1 class="cq-slide-title">{@html translations?.[selected_language ?? '']?.question ?? game_state.quiz_data.questions[game_state.selected_question].question}</h1>
		</header>
		{#if game_state.question_results === undefined}
			{#if !final_results_clicked}
				<div class="w-full flex justify-center">
					<h1 class="text-3xl">{$t('admin_page.no_answers')}</h1>
				</div>
			{/if}
		{:else if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.VOTING}
			{#await import('$lib/play/admin/voting_results.svelte')}
				<Spinner />
			{:then c}
				<c.default
					data={game_state.question_results}
					question={game_state.quiz_data.questions[game_state.selected_question]}
					{selected_language}
					{translations}
				/>
			{/await}
		{:else}
			{#await import('$lib/play/admin/results.svelte')}
				<Spinner />
			{:then c}
				<c.default
					bind:data={game_state.player_scores}
					question={game_state.quiz_data.questions[game_state.selected_question]}
					new_data={game_state.question_results}
					{selected_language}
					{translations}
				/>
			{/await}
		{/if}
	{/if}
	
	{#if game_state.selected_question === -1}
		<div class="grid justify-items-center gap-4 text-center">
			<h1 class="cq-slide-title">{@html game_state.quiz_data.title}</h1>
			<p class="cq-muted text-xl">{@html game_state.quiz_data.description}</p>
			{#if game_state.quiz_data.cover_image}
				<div class="flex justify-center align-middle items-center">
					<div class="h-[30vh] m-auto w-auto mt-12">
						<img
							class="max-h-full max-w-full block"
							src="/api/v1/storage/download/{game_state.quiz_data.cover_image}"
							alt="Not provided"
						/>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</section>

{#if game_state.control_visible && !show_final_results}
	<Controls
		{socket_game_controls}
		{game_token}
		bind:game_state
		bind:selected_language
		{available_languages}
	/>
{/if}

<style>.stage { min-height: clamp(22rem, 64dvh, 55rem); display: grid; align-content: start; }</style>
