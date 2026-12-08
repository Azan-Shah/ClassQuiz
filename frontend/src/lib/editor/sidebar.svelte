<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import AddNewQuestionPopup from '$lib/editor/AddNewQuestionPopup.svelte';
	import { QuizQuestionType, type EditorData, type Question } from '$lib/quiz_types';
	import { question_needs_translation } from '$lib/editor/translations';

	interface Props {
		data: EditorData;
		selected_question?: number;
	}

	let { data = $bindable(), selected_question = $bindable(-1) }: Props = $props();
	const { t } = getLocalization();
	let add_question = $state(false);
	let reorder_mode = $state(false);

	const type_labels = {
		ABCD: 'words.multiple_choice',
		CHECK: 'words.check_choice',
		VOTING: 'words.voting',
		RANGE: 'words.range',
		TEXT: 'words.text',
		ORDER: 'words.order',
		SLIDE: 'words.slide'
	};

	function swap(questions: Question[], first: number, second: number) {
		const moved = [...questions];
		[moved[first], moved[second]] = [moved[second], moved[first]];
		return moved;
	}

	function move(from: number, to: number) {
		if (to < 0 || to >= data.questions.length) return;
		for (const language of Object.keys(data.translations ?? {})) {
			const questions = data.translations?.[language];
			if (questions?.length === data.questions.length) {
				data.translations![language] = swap(questions, from, to);
			}
		}
		data.questions = swap(data.questions, from, to);
		if (selected_question === from) selected_question = to;
		else if (selected_question === to) selected_question = from;
	}

	function remove(index: number) {
		if (!confirm('Delete this slide?')) return;
		for (const language of Object.keys(data.translations ?? {})) {
			const questions = data.translations?.[language];
			if (questions?.length === data.questions.length) questions.splice(index, 1);
		}
		data.questions.splice(index, 1);
		if (selected_question === index) {
			selected_question = Math.min(index, data.questions.length - 1);
		} else if (selected_question > index) {
			selected_question -= 1;
		}
	}

	function new_slide() {
		data.questions = [
			...data.questions,
			{ type: QuizQuestionType.SLIDE, time: '120', question: 'Slide', answers: '' }
		];
		selected_question = data.questions.length - 1;
	}
</script>

<div class="rail">
	<div class="rail-heading">
		<button
			type="button"
			class="cq-button cq-secondary settings-btn"
			aria-current={selected_question === -1 ? 'true' : undefined}
			onclick={() => {
				selected_question = -1;
			}}>Quiz settings</button
		>
		<h2>Slides <span class="cq-numeric cq-muted">{data.questions.length}</span></h2>
		<div class="rail-actions">
			<button
				class="cq-button cq-primary"
				type="button"
				onclick={() => {
					add_question = true;
				}}>Add question</button
			>
			<button class="cq-button cq-secondary" type="button" onclick={new_slide}
				>Add content slide</button
			>
		</div>
		{#if data.questions.length > 1}
			<button
				type="button"
				class="reorder-toggle"
				aria-pressed={reorder_mode}
				onclick={() => {
					reorder_mode = !reorder_mode;
				}}
			>
				{reorder_mode ? 'Done reordering' : 'Reorder slides'}
			</button>
		{/if}
	</div>
	<ol class="filmstrip" aria-label="Slide order">
		{#each data.questions as question, index}
			{@const title = question.question.replace(/<[^>]*>/g, ' ').trim()}
			{@const selected = selected_question === index}
			{@const requires_translation = question_needs_translation(
				data.questions,
				data.translations,
				data.default_language,
				index
			)}
			<li class="slide-item" class:selected>
				<button
					type="button"
					class="select-slide"
					aria-current={selected ? 'step' : undefined}
					onclick={() => {
						selected_question = index;
					}}
				>
					<span class="slide-index cq-numeric">{index + 1}</span>
					<span class="slide-summary">
						<span class="cq-muted text-xs"
							>{$t(type_labels[question.type ?? QuizQuestionType.ABCD])}</span
						>
						<span class="slide-name">{title || $t('editor.no_title')}</span>
					</span>
				</button>
				<div class="slide-actions">
					{#if requires_translation}
						<span class="cq-muted text-xs">{$t('editor.not_translated')}</span>
					{/if}
					{#if reorder_mode}
						<button
							type="button"
							aria-label={`Move slide ${index + 1} earlier`}
							disabled={index === 0}
							onclick={() => move(index, index - 1)}>↑</button
						>
						<button
							type="button"
							aria-label={`Move slide ${index + 1} later`}
							disabled={index + 1 === data.questions.length}
							onclick={() => move(index, index + 1)}>↓</button
						>
					{:else if selected}
						<button type="button" class="delete-slide" onclick={() => remove(index)}
							>Delete</button
						>
					{/if}
				</div>
			</li>
		{/each}
	</ol>
</div>

{#if add_question}
	<AddNewQuestionPopup
		bind:questions={data.questions}
		bind:open={add_question}
		bind:selected_question
	/>
{/if}

<style>
	.rail-heading {
		display: grid;
		gap: 0.7rem;
		padding: 0.85rem;
		border-bottom: 1px solid var(--cq-border);
	}
	.rail-heading h2 {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		font-weight: 730;
	}
	.rail-actions {
		display: grid;
		gap: 0.35rem;
	}
	.settings-btn[aria-current='true'] {
		color: var(--cq-link);
		background: var(--cq-tint);
	}
	.reorder-toggle {
		justify-self: start;
		padding: 0.25rem 0.3rem;
		color: var(--cq-link);
		font-size: 0.85rem;
		text-align: start;
	}
	.filmstrip {
		display: grid;
		gap: 0.5rem;
		overflow: auto;
		max-height: calc(100dvh - 18rem);
		padding: 0.65rem;
	}
	.slide-item {
		min-width: 0;
		border: 1px solid var(--cq-border);
		background: var(--cq-surface);
		border-radius: 10px;
	}
	.slide-item.selected {
		border-color: var(--cq-accent);
		background: var(--cq-tint);
	}
	.select-slide {
		display: flex;
		gap: 0.5rem;
		align-items: start;
		width: 100%;
		min-height: 3.25rem;
		padding: 0.55rem;
		text-align: start;
	}
	.slide-index {
		background: var(--cq-secondary);
		padding: 0.18rem 0.38rem;
		border-radius: 0.35rem;
		font-weight: 650;
		font-size: 0.75rem;
	}
	.slide-summary {
		display: grid;
		min-width: 0;
	}
	.slide-name {
		font-weight: 650;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.slide-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem;
		justify-content: end;
		padding-inline: 0.4rem;
	}
	.slide-actions button {
		min-height: 1.75rem;
		padding: 0.1rem 0.4rem;
		border-radius: 0.35rem;
	}
	.slide-actions button:disabled {
		opacity: 0.45;
	}
	.delete-slide {
		color: var(--cq-danger);
		font-size: 0.8rem;
	}
	@media (max-width: 52rem) {
		.rail-actions {
			display: flex;
			flex-wrap: wrap;
		}
		.filmstrip {
			display: flex;
			max-height: none;
		}
		.slide-item {
			flex: 0 0 min(12rem, 70vw);
		}
	}
</style>
