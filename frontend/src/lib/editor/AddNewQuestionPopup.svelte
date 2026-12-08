<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { Answers, Question } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';
	import { onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';

	interface Props {
		questions: Question[];
		open: boolean;
		selected_question: number;
	}

	let {
		questions = $bindable(),
		open = $bindable(),
		selected_question = $bindable()
	}: Props = $props();

	const { t } = getLocalization();
	let dialog: HTMLDialogElement;
	onMount(() => {
		dialog.showModal();
	});

	const question_types: {
		name: string;
		description: string;
		answers: Answers;
		type: QuizQuestionType;
	}[] = [
		{
			name: $t('words.multiple_choice'),
			description: $t('editor.abcd_description'),
			answers: [],
			type: QuizQuestionType.ABCD
		},
		{
			name: $t('words.voting'),
			description: $t('editor.voting_description'),
			answers: [],
			type: QuizQuestionType.VOTING
		},
		{
			name: $t('words.check_choice'),
			description: $t('editor.check_choice_description'),
			answers: [],
			type: QuizQuestionType.CHECK
		},
		{
			name: $t('words.order'),
			description: $t('editor.order_description'),
			answers: [],
			type: QuizQuestionType.ORDER
		},
		{
			name: $t('words.text'),
			description: $t('editor.text_description'),
			answers: [],
			type: QuizQuestionType.TEXT
		},
		{
			name: $t('words.range'),
			description: $t('editor.range_description'),
			answers: {
				max: 10,
				min: 0,
				max_correct: 7,
				min_correct: 3
			},
			type: QuizQuestionType.RANGE
		}
	];

	const add_question = (index: number) => {
		const empty_question: Question = {
			type: question_types[index].type,
			time: '20',
			question: '',
			image: undefined,
			answers: structuredClone(question_types[index].answers),
			score_multiplier: 1.0
		};
		questions = [...questions, { ...empty_question }];
		selected_question = questions.length - 1;
		dialog.close();
	};
</script>

<dialog
	class="cq-card question-types"
	aria-labelledby="question-types-title"
	bind:this={dialog}
	onclose={() => {
		open = false;
	}}
>
	<header class="flex flex-wrap gap-2 items-center justify-between mb-4">
		<h2 id="question-types-title" class="text-xl font-bold">Choose a question type</h2>
		<button class="cq-button cq-secondary" type="button" onclick={() => dialog.close()}
			>{$t('words.close')}</button
		>
	</header>
	<div class="grid gap-2 sm:grid-cols-2">
		{#each question_types as option, index}
			<button class="cq-answer type-option" type="button" onclick={() => add_question(index)}>
				<strong>{option.name}</strong>
				<span class="cq-muted text-sm">{option.description}</span>
			</button>
		{/each}
	</div>
	<p class="mt-4">
		<a class="underline" href="/docs/quiz/question-types" target="_blank" rel="noopener"
			>{$t('editor.visit_docs')}</a
		>
	</p>
</dialog>

<style>
	.question-types {
		width: min(42rem, calc(100vw - 1.5rem));
		max-height: calc(100dvh - 1.5rem);
		margin: auto;
		padding: 1rem;
		color: var(--cq-ink);
	}
	.question-types::backdrop {
		background: rgb(15 23 42 / 58%);
	}
	.type-option {
		display: grid;
		gap: 0.2rem;
		padding: 0.75rem;
	}
</style>
