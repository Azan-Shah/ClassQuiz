<!-- SPDX-License-Identifier: MPL-2.0 -->
<script lang="ts">
	import { browser } from '$app/environment';
	import DOMPurify from 'dompurify';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import VotingResults from '$lib/play/admin/voting_results.svelte';
	import { answer_palette } from '$lib/play/answer-palette';
	import { get_foreground_color } from '$lib/helpers';
	import { QuizQuestionType, type EditorData, type Question } from '$lib/quiz_types';

	interface Props {
		data: EditorData;
		question?: Question;
		index: number;
		audience?: boolean;
	}
	let { data, question, index, audience = false }: Props = $props();
	let type = $derived(question?.type ?? QuizQuestionType.ABCD);
	let choices = $derived(Array.isArray(question?.answers) ? question.answers : []);
	let bounds = $derived(
		question && typeof question.answers === 'object' && !Array.isArray(question.answers)
			? question.answers
			: undefined
	);
	let raw_heading = $derived(
		question ? question.question || 'Untitled question' : data.title || 'Untitled quiz'
	);
	let heading = $derived(browser ? DOMPurify.sanitize(raw_heading) : '');
	let description = $derived(
		browser && !question ? DOMPurify.sanitize(data.description ?? '') : ''
	);
	let media = $derived(question ? question.image : data.cover_image);
</script>

<div
	class="preview-stage"
	class:audience
	aria-label={audience ? 'Participant preview' : 'Presenter preview'}
>
	<div class="preview-meta">
		{#if question}
			<span class="cq-status">Slide {index + 1}</span>
			{#if question.time && type !== QuizQuestionType.SLIDE}<span class="cq-status"
					>{question.time}s</span
				>{/if}
		{:else}
			<span class="cq-status">Lobby preview</span>
		{/if}
	</div>
	{#if type === QuizQuestionType.SLIDE && question}
		{#if typeof question.answers === 'string' && question.answers}
			{#key question.answers}
				{#await import('$lib/play/admin/slide.svelte')}
					<p class="cq-muted">Loading slide…</p>
				{:then Slide}
					<Slide.default {question} />
				{/await}
			{/key}
		{:else}
			<h3 class="preview-title">{@html heading}</h3>
			<p class="cq-muted">Add content to this slide in the editor.</p>
		{/if}
	{:else}
		<h3 class="preview-title">{@html heading}</h3>
		{#if description}<div class="cq-muted">{@html description}</div>{/if}
		{#if media && !media.startsWith('blob:')}
			<MediaComponent
				src={media}
				css_classes="preview-media object-contain rounded-lg max-h-44"
			/>
		{/if}
		{#if type === QuizQuestionType.VOTING && question && !audience && !question.hide_results}
			<VotingResults {question} />
		{:else if type === QuizQuestionType.TEXT}
			<div class="cq-answer cq-muted">Your answer</div>
		{:else if type === QuizQuestionType.RANGE && bounds}
			<div class="grid gap-2">
				<div class="cq-progress"><span style:width="50%"></span></div>
				<div class="flex justify-between cq-numeric cq-muted text-sm">
					<span>{bounds.min ?? 0}</span><span>{bounds.max ?? 0}</span>
				</div>
			</div>
		{:else if choices.length}
			<ul class="preview-choices">
				{#each choices as choice, option}
					{@const color =
						'color' in choice && choice.color
							? choice.color
							: answer_palette[option % answer_palette.length]}
					<li class="cq-answer">
						<span
							class="cq-answer-key"
							style:--option-color={color}
							style:--option-ink={get_foreground_color(color)}
							>{String.fromCharCode(65 + option)}</span
						>
						<span>{choice.answer || 'Empty option'}</span>
					</li>
				{/each}
			</ul>
		{/if}
	{/if}
</div>

<style>
	.preview-stage {
		display: grid;
		align-content: start;
		gap: 0.85rem;
		margin-inline: auto;
		background: var(--cq-surface);
		color: var(--cq-ink);
		border: 1px solid var(--cq-border);
		border-radius: var(--cq-radius);
		min-height: 18rem;
		padding: clamp(1rem, 2.4vw, 2rem);
	}
	.preview-stage.audience {
		width: min(100%, 25rem);
		min-height: 25rem;
	}
	.preview-meta {
		display: flex;
		flex-wrap: wrap;
		justify-content: space-between;
		gap: 0.35rem;
	}
	.preview-title {
		font-size: clamp(1.4rem, 2.7vw, 2.55rem);
		line-height: 1.13;
		letter-spacing: -0.03em;
		font-weight: 750;
		overflow-wrap: anywhere;
	}
	.preview-choices {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 9rem), 1fr));
		gap: 0.45rem;
	}
	.audience .preview-choices {
		grid-template-columns: 1fr;
	}
	.preview-choices .cq-answer {
		min-height: 2.5rem;
		padding: 0.35rem 0.5rem;
		font-size: 0.85rem;
	}
	.preview-choices .cq-answer-key {
		width: 1.65rem;
		height: 1.65rem;
		font-size: 0.75rem;
	}
</style>
