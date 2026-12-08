<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { QuizQuestionType, type PlayGame, type Answer } from '$lib/quiz_types';
	import { get_foreground_color } from '$lib/helpers';
	import { kahoot_icons } from '$lib/play/kahoot_mode_assets/kahoot_icons';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import { getLocalization } from '$lib/i18n';
	import VotingResults from './voting_results.svelte';

	interface Props {
		quiz_data: PlayGame;
		selected_question: number;
		timer_res: string;
		answer_count: number;
		poll_counts: Record<string, number>;
		default_colors: string[];
		selected_language?: string;
	}

	let {
		quiz_data,
		selected_question,
		timer_res,
		answer_count,
		poll_counts,
		default_colors,
		selected_language
	}: Props = $props();
	const { t } = getLocalization();
	let question = $derived(quiz_data.questions[selected_question]);
	let localized = $derived(
		selected_language
			? quiz_data.translations?.[selected_language]?.[selected_question]
			: undefined
	);
	let options = $derived(Array.isArray(question.answers) ? (question.answers as Answer[]) : []);
	let type = $derived(question.type ?? QuizQuestionType.ABCD);
	let progress = $derived(
		Number(question.time) > 0
			? Math.min(100, Math.max(0, (Number(timer_res) / Number(question.time)) * 100))
			: 0
	);
</script>

<header class="grid gap-4 mb-5">
	<div class="flex flex-wrap items-center justify-between gap-2">
		<div class="flex flex-wrap items-center gap-2">
			{#if question.score_multiplier && question.score_multiplier !== 1}
				<span class="cq-status">×{question.score_multiplier} points</span>
			{/if}
			<span class="cq-status">{timer_res}s</span>
		</div>
		<span class="cq-status">{answer_count} {answer_count === 1 ? 'response' : 'responses'}</span
		>
	</div>
	<div class="cq-progress" aria-hidden="true"><span style:width={`${progress}%`}></span></div>
	<h1 class="cq-slide-title">{@html localized?.question ?? question.question}</h1>
</header>
{#if question.image}
	<MediaComponent
		src={question.image}
		muted={false}
		css_classes="max-h-[24dvh] object-contain mb-5 rounded-lg"
	/>
{/if}
{#if type === QuizQuestionType.VOTING && !question.hide_results}
	<VotingResults {question} counts={poll_counts} {localized} />
{:else if type === QuizQuestionType.ABCD || type === QuizQuestionType.VOTING || type === QuizQuestionType.CHECK}
	<div class="grid gap-3 sm:grid-cols-2">
		{#each options as answer, i}
			{@const color = answer.color || default_colors[i % default_colors.length]}
			<div class="cq-answer">
				<span
					class="cq-answer-key"
					style:--option-color={color}
					style:--option-ink={get_foreground_color(color)}
				>
					{#if quiz_data.game_mode === 'kahoot' && kahoot_icons[i]}
						<img class="size-5" alt="" src={kahoot_icons[i]} />
					{:else}{String.fromCharCode(65 + i)}{/if}
				</span>
				<span class="text-lg font-semibold"
					>{(localized?.answers as Answer[] | undefined)?.[i]?.answer ??
						answer.answer}</span
				>
				{#if type === QuizQuestionType.ABCD && timer_res === '0' && answer.right}
					<span class="ms-auto font-semibold" style:color="var(--cq-success)"
						>Correct</span
					>
				{/if}
			</div>
		{/each}
	</div>
{:else if type === QuizQuestionType.TEXT}
	{#if timer_res === '0'}
		<ul class="grid gap-2 sm:grid-cols-2">
			{#each options as answer}
				<li class="cq-answer">{answer.answer}</li>
			{/each}
		</ul>
	{:else}
		<p class="cq-muted">{$t('admin_page.enter_answer_into_field')}</p>
	{/if}
{/if}
