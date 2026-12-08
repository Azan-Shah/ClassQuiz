<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { run } from 'svelte/legacy';

	import type { EditorData, Question } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';
	import RangeEditor from '$lib/editor/RangeSelectorEditorPart.svelte';
	import { reach } from 'yup';
	import { dataSchema } from '$lib/yupSchemas';
	import Spinner from '../Spinner.svelte';
	import { createTippy } from 'svelte-tippy';
	import { getLocalization } from '$lib/i18n';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import { question_needs_translation } from '$lib/editor/translations';
	import { get_quiz_language } from '$lib/editor/quiz-languages';

	const { t } = getLocalization();

	const tippy = createTippy({
		arrow: true,
		animation: 'perspective-subtle',
		placement: 'top'
	});

	interface Props {
		data: EditorData;
		selected_question: number;
		edit_id: string;
		editing_language: string;
		base_questions: Question[];
	}

	let {
		data = $bindable(),
		selected_question = $bindable(),
		edit_id = $bindable(),
		editing_language = $bindable(),
		base_questions
	}: Props = $props();

	let uppyOpen = $state(false);
	let unique = $state({});

	const editing_variant = $derived(
		// returns translated or non translated question
		editing_language !== '' &&
			editing_language !== data.default_language &&
			data.translations != null
			? data.translations[editing_language]
			: undefined
	);
	const untranslated_current = $derived.by(() => {
		return question_needs_translation(
			base_questions,
			data.translations,
			data.default_language,
			selected_question
		);
	});

	/*eslint no-unused-vars: ["error", { "argsIgnorePattern": "^_" }]*/
	const correctTimeInput = (_) => {
		const question = base_questions[selected_question];
		if (question === undefined) {
			return;
		}
		let time = question.time;
		if (time === null || time === undefined) {
			question.time = '';
			time = '';
		}
		// Older Kahoot imports stored times like "20.0"; truncating those below would give "20."
		if (typeof time === 'string' && time.includes('.') && Number.isFinite(Number(time))) {
			question.time = String(Math.round(Number(time)));
		}
		if (question.time > 3) {
			question.time = question.time.toString().slice(0, 3);
		}
	};
	const set_unique = () => {
		unique = {};
	};
	run(() => {
		correctTimeInput(base_questions[selected_question]?.time);
	});
	run(() => {
		selected_question;
		set_unique();
	});
	let image_url = $state('');

	const update_image_url = () => {
		image_url = base_questions[selected_question]?.image;
	};
	run(() => {
		update_image_url();
		selected_question;
		base_questions;
	});

	let base_data: EditorData = $state(data);
	$effect.pre(() => {
		base_data = { ...data, questions: base_questions };
	});

	const type_to_name = {
		RANGE: $t('words.range'),
		ABCD: $t('words.multiple_choice'),
		VOTING: $t('words.voting'),
		TEXT: $t('words.text'),
		ORDER: $t('words.order'),
		CHECK: $t('words.check_choice')
	};
</script>

<div class="p-3 min-w-0">
	<div class="grid gap-3">
		{#if data.translations != null && Object.keys(data.translations).length > 0}
			<label class="grid gap-1 text-sm font-semibold">
				{$t('editor.edit_language')}
				<select bind:value={editing_language} class="cq-input w-full">
					<option value={data.default_language}>
						{get_quiz_language(data.default_language)?.name ?? data.default_language}
						({$t('editor.default_language_short')})
					</option>
					{#each Object.keys(data.translations) as language_code}
						<option value={language_code}
							>{get_quiz_language(language_code)?.name ?? language_code}</option
						>
					{/each}
				</select>
			</label>
			{#if untranslated_current}<p class="cq-muted text-sm">
					{$t('editor.not_translated')}
				</p>{/if}
		{/if}
		{#if data.questions[selected_question] === undefined}
			<!-- Most of the time it's not even seen -->
			<Spinner my_20={false} />
		{:else if data.questions[selected_question].type === QuizQuestionType.SLIDE}
			{#key selected_question}
				{#await import('./slide.svelte')}
					<Spinner my_20={false} />
				{:then c}
					<div class="canvas-editor cq-card">
						<c.default bind:data={base_questions[selected_question]} />
					</div>
				{/await}
			{/key}
		{:else}
			{@const type = data.questions[selected_question].type}
			<div class="grid gap-4 min-w-0">
				<div class="cq-card p-3 min-w-0">
					{#key unique}
						{#await import('$lib/inline-editor.svelte')}
							<Spinner my_20={false} />
						{:then c}
							<div
								class="rounded-lg placeholder:italic placeholder:font-normal dark:bg-gray-500"
								class:bg-yellow-500={!reach(
									dataSchema,
									'questions[].question'
								).isValidSync(data.questions[selected_question].question)}
							>
								<c.default bind:text={data.questions[selected_question].question} />
							</div>
						{/await}
					{/key}
				</div>
				{#if base_questions[selected_question].image}
					<div class="flex justify-center w-full">
						<div class="relative max-w-full">
							<button
								title="Open media uploader"
								class="rounded-full absolute -top-2 -right-2 opacity-70 hover:opacity-100 transition"
								type="button"
								onclick={() => {
									base_questions[selected_question].image = null;
								}}
							>
								<svg
									class="w-6 h-6 bg-red-500 rounded-full"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
									xmlns="http://www.w3.org/2000/svg"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
									/>
								</svg>
							</button>
							<MediaComponent
								bind:src={image_url}
								css_classes="max-h-44 max-w-full rounded-lg object-contain"
							/>
						</div>
					</div>
				{:else}
					{#await import('$lib/editor/uploader.svelte')}
						<Spinner my_20={false} />
					{:then c}
						<c.default
							bind:modalOpen={uppyOpen}
							bind:edit_id
							bind:data={base_data}
							bind:selected_question
							video_upload={true}
						/>
					{/await}
				{/if}
				<div class="grid gap-2 grid-cols-2">
					<label class="grid gap-1 text-sm font-semibold">
						Time limit (seconds)
						<input
							type="number"
							max="999"
							min="1"
							class="cq-input w-full"
							bind:value={base_questions[selected_question].time}
						/>
					</label>
					{#if [QuizQuestionType.ABCD, QuizQuestionType.RANGE, QuizQuestionType.TEXT, QuizQuestionType.ORDER, QuizQuestionType.CHECK].includes(type ?? QuizQuestionType.ABCD)}
						<label class="grid gap-1 text-sm font-semibold">
							Score multiplier
							<input
								type="number"
								max="5"
								min="0.1"
								step="0.1"
								class="cq-input w-full"
								bind:value={base_questions[selected_question].score_multiplier}
							/>
						</label>
					{/if}
				</div>
				<label class="flex items-center gap-2 text-sm">
					<input
						type="checkbox"
						bind:checked={base_questions[selected_question].hide_results}
					/>
					{$t('editor.hide_question_results')}
				</label>
				<h3 class="font-semibold">{type_to_name[type ?? QuizQuestionType.ABCD]}</h3>
				<div class="slide-options min-w-0">
					{#if !type || type === QuizQuestionType.ABCD || type === QuizQuestionType.CHECK}
						{#await import('$lib/editor/ABCDEditorPart.svelte')}
							<Spinner my_20={false} />
						{:then c}
							<c.default
								bind:data
								bind:selected_question
								check_choice={type === QuizQuestionType.CHECK}
								structure_locked={editing_variant !== undefined}
							/>
						{/await}
					{:else if type === QuizQuestionType.RANGE}
						<RangeEditor bind:selected_question bind:data />
					{:else if type === QuizQuestionType.VOTING}
						{#await import('$lib/editor/VotingEditorPart.svelte')}
							<Spinner my_20={false} />
						{:then c}
							<c.default
								bind:data
								bind:selected_question
								structure_locked={editing_variant !== undefined}
							/>
						{/await}
					{:else if type === QuizQuestionType.TEXT}
						{#await import('$lib/editor/TextEditorPart.svelte')}
							<Spinner my_20={false} />
						{:then c}
							<c.default
								bind:data
								bind:selected_question
								structure_locked={editing_variant !== undefined}
							/>
						{/await}
					{:else if type === QuizQuestionType.ORDER}
						{#await import('$lib/editor/OrderEditorPart.svelte')}
							<Spinner my_20={false} />
						{:then c}
							<c.default
								bind:data
								bind:selected_question
								structure_locked={editing_variant !== undefined}
							/>
						{/await}
					{/if}
				</div>
			</div>
		{/if}
	</div>
</div>

<style>
	.canvas-editor {
		min-height: 22rem;
		height: min(62dvh, 44rem);
	}
	.slide-options :global(> .grid),
	.slide-options :global(> .flex) {
		width: 100%;
		padding-inline: 0;
	}
	.slide-options :global(> .grid) {
		grid-template-columns: minmax(0, 1fr);
		grid-template-rows: none;
		grid-auto-flow: row;
		gap: 0.5rem;
	}
</style>
