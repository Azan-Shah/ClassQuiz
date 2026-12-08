<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { dataSchema } from '$lib/yupSchemas';
	import type { EditorData } from './quiz_types';
	import Sidebar from '$lib/editor/sidebar.svelte';
	import SlidePreview from '$lib/editor/SlidePreview.svelte';
	import { QuizQuestionType } from '$lib/quiz_types';
	import SettingsCard from '$lib/editor/settings-card.svelte';
	import QuizCard from '$lib/editor/card.svelte';
	import Spinner from './Spinner.svelte';
	import { getLocalization } from '$lib/i18n';
	import { sync_translations } from '$lib/editor/translations';
	import Appearance from '$lib/components/Appearance.svelte';
	import { beforeNavigate } from '$app/navigation';
	import { onMount } from 'svelte';

	const { t } = getLocalization();

	let schemaInvalid = $state(false);
	let yupErrorMessage = $state('');

	interface Props {
		data: EditorData;
		quiz_id: string | null;
	}

	let { data = $bindable(), quiz_id }: Props = $props();
	let selected_question = $state(-1);
	let audience = $state(false);
	let preview_modal = $state<HTMLDialogElement>();
	let preview_open = $state(false);
	let preview_index = $state(-1);

	function open_preview() {
		preview_index = selected_question;
		preview_open = true;
		preview_modal?.showModal();
	}
	let editing_language: string = $state(data.default_language ?? '');

	let editing_data: EditorData = $state(data);
	let active_question = $derived(editing_data.questions[selected_question]);
	let canvas_slide = $derived(active_question?.type === QuizQuestionType.SLIDE);
	$effect.pre(() => {
		sync_translations(data);
	});
	$effect.pre(() => {
		const variant_active =
			editing_language !== '' &&
			editing_language !== data.default_language &&
			data.translations != null &&
			data.translations[editing_language] !== undefined;
		if (variant_active) {
			editing_data = { ...data, questions: data.translations![editing_language] };
		} else {
			editing_data = data;
		}
		if (data.translations != null && !(editing_language in data.translations)) {
			editing_language = data.default_language ?? '';
		}
	});

	const validateInput = async (data: EditorData) => {
		try {
			await dataSchema.validate(data, { abortEarly: false });
			schemaInvalid = false;
			yupErrorMessage = '';
		} catch (err) {
			schemaInvalid = true;
			yupErrorMessage = err.errors ? err.errors[0] : '';
		}
	};
	$effect(() => {
		validateInput(data);
	});
	let edit_id: string = $state();
	let session_quiz_id = $state<string>();
	let saving = $state(false);
	let save_error = $state('');
	let leaving = false;
	let original = '';
	let starting = $state(true);

	async function init_editor() {
		starting = true;
		save_error = '';
		try {
			const query = new URLSearchParams({ edit: String(quiz_id !== null) });
			if (quiz_id) query.set('quiz_id', quiz_id);
			const response = await fetch('/api/v1/editor/start?' + query, { method: 'POST' });
			if (!response.ok) throw new Error();
			const payload = await response.json();
			edit_id = payload.token;
			session_quiz_id = payload.quiz_id ?? quiz_id ?? undefined;
		} catch { save_error = 'Could not start the editor. Try again.'; }
		finally { starting = false; }
	}

	onMount(() => {
		sync_translations(data);
		original = JSON.stringify(data);
		void init_editor();
	});

	beforeNavigate((navigation) => {
		if (leaving || !original || original === JSON.stringify(data)) return;
		if (navigation.willUnload || !confirm('Leave the editor and discard your unsaved changes?')) {
			navigation.cancel();
		}
	});
	const saveQuiz = async (event: SubmitEvent) => {
		event.preventDefault();
		if (schemaInvalid || saving || !edit_id) return;
		const present = event.submitter?.getAttribute('value') === 'present';
		if (present && !session_quiz_id) {
			save_error = 'Could not identify this quiz. Open the editor again and retry.';
			return;
		}
		saving = true;
		save_error = '';
		try {
			sync_translations(data);
			const res = await fetch(`/api/v1/editor/finish?edit_id=${edit_id}`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(data)
			});
			if (!res.ok) {
				save_error = 'Could not save the quiz. Your edits are still open.';
				return;
			}
			leaving = true;
			window.location.href = present
				? `/dashboard?present=${encodeURIComponent(session_quiz_id ?? '')}`
				: '/dashboard';
		} catch {
			save_error = 'Could not reach ClassQuiz. Your edits are still open.';
		} finally {
			saving = false;
		}
	};
</script>

{#if starting}
	<Spinner />
{:else if !edit_id}
	<main class="cq-workspace grid gap-3">
		<h1 class="cq-workspace-title">Quiz editor</h1>
		<p class="cq-error" role="alert">{save_error}</p>
		<button class="cq-button cq-primary justify-self-start" type="button" onclick={init_editor}>Try again</button>
		<a class="underline justify-self-start" href="/dashboard">Back to dashboard</a>
	</main>
{:else}
	<form class="editor" onsubmit={saveQuiz}>
		<header class="editor-header">
			<div class="min-w-0">
				<a href="/dashboard" class="cq-muted text-sm font-semibold"
					>← {$t('words.dashboard')}</a
				>
				<h1 class="font-bold text-xl cq-wrap">{@html data.title || 'Untitled quiz'}</h1>
			</div>
			<div class="flex flex-wrap gap-2">
				<Appearance />
				<button class="cq-button cq-secondary" type="button" onclick={open_preview}
					>Preview</button
				>
				<button
					class="cq-button cq-primary"
					type="submit"
					value="save"
					disabled={schemaInvalid || saving || !edit_id}
				>
					{saving ? 'Saving…' : $t('words.save')}
				</button>
				<button
					class="cq-button cq-secondary"
					type="submit"
					value="present"
					disabled={schemaInvalid || saving || !edit_id}
				>
					Save and present
				</button>
			</div>
		</header>
		{#if schemaInvalid || save_error}
			<p class="editor-alert" role="status">{save_error || yupErrorMessage}</p>
		{/if}
		<div class="editor-body" class:canvas-slide={canvas_slide}>
			<aside class="cq-card editor-navigation" aria-label="Slide navigation">
				<Sidebar bind:data bind:selected_question />
			</aside>

			<section
				class="cq-card editor-content"
				aria-label={selected_question === -1 ? 'Quiz settings' : 'Slide settings'}
			>
				<h2 class="settings-heading">
					{selected_question === -1
						? 'Quiz settings'
						: canvas_slide
							? 'Content slide editor'
							: 'Slide settings'}
				</h2>
				{#if selected_question === -1}
					<SettingsCard bind:data bind:edit_id />
				{:else}
					<QuizCard
						bind:data={editing_data}
						bind:selected_question
						bind:editing_language
						base_questions={data.questions}
					/>
				{/if}
			</section>
			<section class="cq-card editor-preview" aria-label="Slide preview">
				<div class="preview-header">
					<h2>Preview</h2>
					<div class="flex flex-wrap gap-1" role="group" aria-label="Preview mode">
						<button
							class="cq-button cq-secondary text-sm"
							type="button"
							aria-pressed={!audience}
							onclick={() => {
								audience = false;
							}}>Presenter</button
						>
						<button
							class="cq-button cq-secondary text-sm"
							type="button"
							aria-pressed={audience}
							onclick={() => {
								audience = true;
							}}>Participant</button
						>
					</div>
				</div>
				<SlidePreview
					{data}
					question={active_question}
					index={selected_question}
					{audience}
				/>
			</section>
		</div>
	</form>
	<dialog
		class="cq-card preview-modal"
		aria-labelledby="preview-modal-title"
		bind:this={preview_modal}
		onclose={() => {
			preview_open = false;
		}}
	>
		<div class="preview-header">
			<h2 id="preview-modal-title">Presentation preview</h2>
			<div class="flex flex-wrap gap-1">
				<button
					class="cq-button cq-secondary text-sm"
					type="button"
					aria-pressed={!audience}
					onclick={() => {
						audience = false;
					}}>Presenter</button
				>
				<button
					class="cq-button cq-secondary text-sm"
					type="button"
					aria-pressed={audience}
					onclick={() => {
						audience = true;
					}}>Participant</button
				>
				<button
					class="cq-button cq-secondary text-sm"
					type="button"
					onclick={() => preview_modal?.close()}>Close</button
				>
			</div>
		</div>
		{#if preview_open}
			<SlidePreview {data} question={editing_data.questions[preview_index]} index={preview_index} {audience} />
		{/if}
		<div class="flex justify-between flex-wrap gap-2 mt-3">
			<button
				class="cq-button cq-secondary"
				type="button"
				disabled={preview_index < 0}
				onclick={() => {
					preview_index -= 1;
				}}>Previous</button
			>
			<button
				class="cq-button cq-primary"
				type="button"
				disabled={preview_index + 1 >= data.questions.length}
				onclick={() => {
					preview_index += 1;
				}}>Next</button
			>
		</div>
	</dialog>
{/if}

<style>
	.editor {
		min-height: 100dvh;
	}
	.editor-header {
		position: sticky;
		top: 0;
		z-index: 25;
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.8rem;
		background: var(--cq-surface);
		border-bottom: 1px solid var(--cq-border);
		padding: 0.7rem clamp(0.75rem, 2.5vw, 2.5rem);
	}
	.editor-body {
		display: grid;
		grid-template-columns: minmax(10rem, 14%) minmax(0, 1fr) minmax(18rem, 27%);
		align-items: start;
		gap: 1rem;
		padding: 1rem clamp(0.75rem, 2.5vw, 2.5rem);
	}
	.editor-navigation {
		min-width: 0;
		align-self: start;
		position: sticky;
		top: 5.25rem;
	}

	.preview-modal {
		width: min(66rem, calc(100vw - 1.5rem));
		max-height: calc(100dvh - 1.5rem);
		padding: 1rem;
		margin: auto;
		overflow: auto;
		background: var(--cq-secondary);
		color: var(--cq-ink);
	}
	.preview-modal::backdrop {
		background: rgb(15 23 42 / 58%);
	}
	.editor-preview {
		grid-column: 2;
		grid-row: 1;
		min-width: 0;
		background: var(--cq-secondary);
		padding: 0.85rem;
	}
	.preview-header {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.5rem;
		margin-bottom: 0.7rem;
		font-weight: 720;
	}
	.preview-header button[aria-pressed='true'] {
		border-color: var(--cq-accent);
		color: var(--cq-link);
	}
	.settings-heading {
		padding: 0.85rem;
		margin: 0;
		font-size: 1rem;
		font-weight: 730;
		border-bottom: 1px solid var(--cq-border);
	}
	.canvas-slide .editor-content {
		grid-column: 2 / 4;
	}
	.canvas-slide .editor-preview {
		grid-column: 2 / 4;
		grid-row: 2;
	}
	.canvas-slide .editor-navigation {
		grid-row: span 2;
	}
	.editor-content {
		grid-column: 3;
		grid-row: 1;
		min-width: 0;
		overflow-wrap: anywhere;
	}
	.editor-alert {
		color: var(--cq-danger);
		padding: 0.4rem clamp(0.75rem, 2.5vw, 2.5rem);
	}
	@media (max-width: 68rem) {
		.editor-body {
			grid-template-columns: minmax(10rem, 20%) minmax(0, 1fr);
		}
		.editor-content, .canvas-slide .editor-content { grid-column: 2; }
		.editor-preview { display: none; }
	}
	@media (max-width: 52rem) {
		.editor-header { position: static; }
		.editor-navigation, .canvas-slide .editor-navigation { grid-row: auto; position: static; }
		.editor-content, .canvas-slide .editor-content { grid-column: 1; grid-row: auto; }
		.editor-body { grid-template-columns: minmax(0, 1fr); }
	}

</style>
