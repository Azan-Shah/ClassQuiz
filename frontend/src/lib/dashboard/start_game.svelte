<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { captcha_enabled } from '$lib/config';
	import { getLocalization } from '$lib/i18n';

	let { quiz_id = $bindable() }: { quiz_id: string | null } = $props();
	const { t } = getLocalization();
	let dialog: HTMLDialogElement;
	let captcha_selected = $state(false);
	let selected_game_mode = $state('normal');
	let loading = $state(false);
	let custom_field = $state('');
	let cqcs_enabled = $state(false);
	let randomized_answers = $state(false);
	let error = $state('');
	const captcha_available = String(captcha_enabled).toLowerCase() === 'true';

	onMount(() => {
		custom_field = localStorage.getItem('custom_field') ?? '';
		dialog.showModal();
	});

	async function start_game(event: SubmitEvent) {
		event.preventDefault();
		if (!quiz_id || loading) return;
		loading = true;
		error = '';
		try {
			localStorage.setItem('custom_field', custom_field);
			const params = new URLSearchParams({
				captcha_enabled: String(captcha_available && captcha_selected),
				game_mode: selected_game_mode,
				custom_field,
				cqcs_enabled: String(cqcs_enabled),
				randomize_answers: String(randomized_answers)
			});
			const res = await fetch(`/api/v1/quiz/start/${encodeURIComponent(quiz_id)}?${params}`, {
				method: 'POST'
			});
			if (!res.ok) {
				if (res.status === 401 || res.status === 403) {
					window.location.assign('/account/login?returnTo=/dashboard');
					return;
				}
				error = 'Could not start the session. Try again.';
				return;
			}
			const data = await res.json();
			window.plausible?.('Started Game', { props: { quiz_id, game_id: data.game_id } });
			const route = new URLSearchParams({
				token: data.game_id,
				pin: data.game_pin,
				connect: '1'
			});
			if (data.cqc_code) route.set('cqc_code', data.cqc_code);
			window.location.assign(`/admin?${route}`);
		} catch {
			error = 'Could not reach ClassQuiz. Try again.';
		} finally {
			loading = false;
		}
	}
</script>

<dialog
	class="cq-card launch"
	aria-labelledby="launch-heading"
	bind:this={dialog}
	oncancel={(event) => {
		if (loading) event.preventDefault();
	}}
	onclose={() => {
		quiz_id = null;
	}}
>
	<form class="cq-stack" onsubmit={start_game}>
		<div class="flex items-start justify-between gap-3">
			<h2 id="launch-heading" class="text-2xl font-bold">Present quiz</h2>
			<button
				type="button"
				class="cq-button cq-secondary"
				disabled={loading}
				onclick={() => dialog.close()}>{$t('words.close')}</button
			>
		</div>

		<fieldset class="grid gap-2" disabled={loading}>
			<legend class="font-semibold mb-2">Participant display</legend>
			<label class="cq-answer">
				<input type="radio" value="normal" bind:group={selected_game_mode} />
				<span
					><strong>Question and answers</strong><br /><span class="cq-muted text-sm"
						>Show the question and answer text on participant devices.</span
					></span
				>
			</label>
			<label class="cq-answer">
				<input type="radio" value="kahoot" bind:group={selected_game_mode} />
				<span
					><strong>Answer buttons only</strong><br /><span class="cq-muted text-sm"
						>Participants read the question on the presenter screen.</span
					></span
				>
			</label>
		</fieldset>

		<div class="grid gap-2">
			<label for="launch-custom-field" class="font-semibold"
				>{$t('result_page.custom_field')}</label
			>
			<input
				id="launch-custom-field"
				class="cq-input"
				bind:value={custom_field}
				placeholder="Optional participant field"
			/>
		</div>
		<div class="grid gap-2">
			{#if captcha_available}
				<label class="flex items-center gap-2"
					><input id="large-toggle" type="checkbox" bind:checked={captcha_selected} /> Enable
					CAPTCHA</label
				>
			{/if}
			<label class="flex items-center gap-2"
				><input id="cqc-toggle" type="checkbox" bind:checked={cqcs_enabled} /> Enable ClassQuizControllers</label
			>
			<label class="flex items-center gap-2"
				><input
					id="randomized-answers-toggle"
					type="checkbox"
					bind:checked={randomized_answers}
				/> Randomize answers</label
			>
		</div>
		{#if error}<p role="alert" style:color="var(--cq-danger)">{error}</p>{/if}
		<button type="submit" class="cq-button cq-primary" disabled={loading}>
			{loading ? 'Opening lobby…' : $t('start_game.start_game')}
		</button>
	</form>
</dialog>

<style>
	.launch {
		color: var(--cq-ink);
		width: min(100% - 2rem, 34rem);
		max-height: calc(100dvh - 2rem);
		overflow: auto;
		margin: auto;
		padding: clamp(1rem, 4vw, 2rem);
	}
	.launch::backdrop {
		background: rgb(3 10 21 / 58%);
	}
</style>
