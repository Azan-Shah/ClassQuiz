<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { flip } from 'svelte/animate';
	import { getLocalization } from '$lib/i18n';
	import { socket } from '$lib/socket';
	import Spinner from '$lib/Spinner.svelte';
	import {
		QuizQuestionType,
		type ReturnQuestion,
		type ABCDAnswerWithoutSolution,
		type OrderQuizAnswer,
		type RangeQuizAnswerWithoutSolution
	} from '$lib/quiz_types';
	import { get_foreground_color } from '$lib/helpers';
	import { kahoot_icons } from './kahoot_mode_assets/kahoot_icons';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import CheckOptions from './questions/check.svelte';
	import { answer_palette } from './answer-palette';

	interface Props {
		question: ReturnQuestion;
		game_mode: string | undefined;
		question_index: string | number;
		solution: unknown;
		time_left?: number;
		answer_submitted?: boolean;
		ready?: boolean;
		selected_language?: string;
		default_language?: string;
		translations?: Record<string, ReturnQuestion>;
	}

	let {
		question = $bindable(),
		game_mode = $bindable(),
		question_index,
		solution,
		time_left,
		answer_submitted = false,
		ready = true,
		selected_language,
		translations
	}: Props = $props();

	const { t } = getLocalization();
	const mode = question.type ?? QuizQuestionType.ABCD;
	const total_seconds = Number(question.time);
	let timer_res = $state(Number(time_left ?? total_seconds));
	let submitted = $state(answer_submitted);
	let pending = $state(false);
	let closed = $state(false);
	let disabled = $derived(submitted || pending || closed || timer_res === 0 || !ready);
	let active_answer = $state<string>();
	let checked = $state<string>();
	let text_input = $state('');
	let error = $state('');
	let reduce_motion = $state(false);
	const bounds = question.answers as RangeQuizAnswerWithoutSolution;
	let slider_value = $state([
		mode === QuizQuestionType.RANGE ? Math.floor((bounds.max - bounds.min) / 2) + bounds.min : 0
	]);
	let ordered = $state(
		mode === QuizQuestionType.ORDER
			? (question.answers as OrderQuizAnswer[]).map((answer, index) => ({
					...answer,
					id: index
				}))
			: []
	);
	let translated = $derived(selected_language ? translations?.[selected_language] : undefined);
	let options = $derived(question.answers as ABCDAnswerWithoutSolution[]);
	let choice_mode = $derived(mode === QuizQuestionType.ABCD || mode === QuizQuestionType.VOTING);
	let showing_prompt = $derived(
		game_mode !== 'kahoot' || !(choice_mode || mode === QuizQuestionType.CHECK)
	);
	let timer_progress = $derived(
		total_seconds > 0 ? Math.min(100, Math.max(0, (timer_res / total_seconds) * 100)) : 0
	);

	onMount(() => {
		const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
		reduce_motion = motion.matches;
		const update_motion = () => {
			reduce_motion = motion.matches;
		};
		motion.addEventListener('change', update_motion);
		const stop = () => {
			timer_res = 0;
		};
		const inactive = () => {
			closed = true;
			pending = false;
			stop();
		};
		socket.on('everyone_answered', stop);
		socket.on('question_not_active', inactive);
		socket.on('already_replied', confirmed);
		const ends_at = Date.now() + Math.max(timer_res, 0) * 1000;
		const interval = setInterval(() => {
			if (timer_res > 0) timer_res = Math.max(0, Math.ceil((ends_at - Date.now()) / 1000));
		}, 250);
		return () => {
			clearInterval(interval);
			motion.removeEventListener('change', update_motion);
			socket.off('everyone_answered', stop);
			socket.off('question_not_active', inactive);
			socket.off('already_replied', confirmed);
		};
	});

	$effect(() => {
		if (solution !== undefined) timer_res = 0;
	});

	function confirmed() {
		pending = false;
		submitted = true;
		error = '';
	}

	async function submit(answer: string, complex_answer?: string | { answer: string }[]) {
		if (disabled || !socket.connected) return;
		pending = true;
		active_answer = answer;
		error = '';
		try {
			const response: { status?: string } = await socket.timeout(6000).emitWithAck('submit_answer', {
				question_index,
				answer,
				...(complex_answer === undefined ? {} : { complex_answer })
			});
			if (response?.status === 'accepted') confirmed();
			else if (response?.status === 'closed') {
				closed = true;
				timer_res = 0;
			} else if (!submitted) error = 'Could not confirm your answer. Try again while time remains.';
		} catch {
			if (!submitted) error = 'Could not confirm your answer. Try again while time remains.';
		} finally { pending = false; }
	}

	function move_option(from: number, to: number) {
		const items = [...ordered];
		[items[from], items[to]] = [items[to], items[from]];
		ordered = items;
	}
</script>

<section class="cq-slide participant-question" aria-labelledby="question-heading">
	<div class="flex flex-wrap items-center justify-between gap-2 mb-4">
		<span class="cq-status">Question {Number(question_index) + 1}</span>
		<div class="flex flex-wrap items-center gap-2">
			{#if question.score_multiplier && question.score_multiplier !== 1}
				<span class="cq-status">×{question.score_multiplier} points</span>
			{/if}
			<span class="cq-status" aria-label={`${timer_res} seconds remaining`}>{timer_res}s</span
			>
		</div>
	</div>
	<div class="cq-progress mb-6" aria-hidden="true">
		<span style:width={`${timer_progress}%`}></span>
	</div>
	<h1 id="question-heading" class="cq-slide-title">
		{#if showing_prompt}
			{@html translated?.question ?? question.question}
		{:else}
			Choose your answer
		{/if}
	</h1>
	{#if showing_prompt && question.image}
		<MediaComponent
			src={question.image}
			css_classes="max-h-[30dvh] object-contain rounded-lg mt-4"
		/>
	{/if}
	{#if pending}
		<p class="cq-status mt-5" role="status">Sending your {mode === QuizQuestionType.VOTING ? 'vote' : 'answer'}…</p>
	{:else if submitted}
		<p class="cq-status cq-success mt-5" role="status">{mode === QuizQuestionType.VOTING ? 'Vote recorded' : 'Answer recorded'}. Waiting for the next slide.</p>
	{:else if closed || timer_res === 0}
		<p class="cq-status mt-5" role="status">{mode === QuizQuestionType.VOTING ? 'Voting closed' : 'Time is up'}. Waiting for the presenter.</p>
	{/if}
	{#if error}<p class="cq-error mt-3" role="alert">{error}</p>{/if}
	{#if mode === QuizQuestionType.RANGE && !disabled}<p class="cq-muted mt-3">Choose a value and submit it before time runs out.</p>{/if}

	{#if timer_res > 0 || submitted}
		<div class="mt-6 grid gap-3">
			{#if choice_mode}
				<div class="grid gap-3 sm:grid-cols-2">
					{#each options as answer, index}
						{@const color =
							answer.color || answer_palette[index % answer_palette.length]}
						{@const label = String.fromCharCode(65 + index)}
						<button
							class="cq-answer"
							type="button"
							{disabled}
							aria-pressed={submitted && active_answer === answer.answer}
							onclick={() => submit(answer.answer)}
						>
							<span
								class="cq-answer-key"
								style:--option-color={color}
								style:--option-ink={get_foreground_color(color)}
							>
								{#if game_mode === 'kahoot' && kahoot_icons[index]}
									<img class="size-5" alt="" src={kahoot_icons[index]} />
								{:else}{label}{/if}
							</span>
							<span
								>{game_mode === 'kahoot'
									? `Option ${label}`
									: ((
											translated?.answers as
												ABCDAnswerWithoutSolution[] | undefined
										)?.[index]?.answer ?? answer.answer)}</span
							>
						</button>
					{/each}
				</div>
			{:else if mode === QuizQuestionType.CHECK}
				<CheckOptions
					{options}
					{game_mode}
					{selected_language}
					{translations}
					bind:selected_answer={checked}
					{disabled}
				/>
				<button
					class="cq-button cq-primary sm:justify-self-start"
					type="button"
					disabled={!checked || disabled}
					onclick={() => checked && submit(checked)}>{$t('words.submit')}</button
				>
			{:else if mode === QuizQuestionType.TEXT}
				<form
					class="grid gap-3"
					onsubmit={(event) => {
						event.preventDefault();
						if (text_input) submit(text_input, selected_language);
					}}
				>
					<label for="participant-answer" class="font-semibold">Your answer</label>
					<input
						class="cq-input"
						id="participant-answer"
						type="text"
						bind:value={text_input}
						{disabled}
					/>
					<button
						class="cq-button cq-primary sm:justify-self-start"
						disabled={!text_input || disabled}
						>{$t('words.submit')}</button
					>
				</form>
			{:else if mode === QuizQuestionType.RANGE}
				{#await import('svelte-range-slider-pips')}
					<Spinner my_20={false} />
				{:then Slider}
					<p class="cq-muted cq-numeric font-semibold">
						Selected value {slider_value[0]}
					</p>
					<div inert={disabled} class="px-3 py-4">
						<Slider.default
							bind:values={slider_value}
							min={bounds.min}
							max={bounds.max}
							id="pips-slider"
							pips
							float
							all="label"
						/>
					</div>
					<button
						class="cq-button cq-primary sm:justify-self-start"
						type="button"
						{disabled}
						onclick={() => submit(String(slider_value[0]))}>{$t('words.submit')}</button
					>
				{/await}
			{:else if mode === QuizQuestionType.ORDER}
				<div class="grid gap-2">
					{#each ordered as answer, index (answer.id)}
						<div class="cq-answer" animate:flip={{ duration: reduce_motion ? 0 : 160 }}>
							<span class="cq-answer-key">{index + 1}</span>
							<span class="grow"
								>{(translated?.answers as OrderQuizAnswer[] | undefined)?.[
									answer.id
								]?.answer ?? answer.answer}</span
							>
							<div class="flex gap-1">
								<button
									type="button"
									class="cq-button cq-secondary"
									aria-label="Move {answer.answer} up"
									disabled={index === 0 || disabled}
									onclick={() => move_option(index, index - 1)}>↑</button
								>
								<button
									type="button"
									class="cq-button cq-secondary"
									aria-label="Move {answer.answer} down"
									disabled={index === ordered.length - 1 || disabled}
									onclick={() => move_option(index, index + 1)}>↓</button
								>
							</div>
						</div>
					{/each}
				</div>
				<button
					class="cq-button cq-primary sm:justify-self-start"
					type="button"
					{disabled}
					onclick={() =>
						submit(
							'a',
							ordered.map(({ answer }) => ({ answer }))
						)}>{$t('words.submit')}</button
				>
			{/if}
		</div>
	{/if}
</section>

<style>
	.participant-question {
		max-width: 52rem;
	}
</style>
