<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';

	type Question = {
		id: string;
		prompt: string;
		options: string[];
		type: 'single' | 'multiple' | 'truefalse';
	};

	type Room = {
		title: string;
		phase: 'lobby' | 'question' | 'closed' | 'finished' | 'cancelled';
		index: number;
		question_count: number;
		deadline: number;
		server_time: number;
		question: Question | null;
		nickname?: string;
		selected?: number[];
		return_url?: string;
		delivery?: 'pending' | 'delivered' | 'ignored' | 'review';
		names?: string[];
		joined?: number;
		answered?: number;
		counts?: number[];
		pending?: number;
		delivered?: number;
		rejected?: number;
		delivery_error?: number;
	};

	let room = $state<Room>();
	let error = $state('');
	let actionError = $state('');
	let busy = $state(false);
	let selected = $state<number[]>([]);
	let clockOffset = $state(0);
	let localTime = $state(Date.now());
	let endpoint = $derived(`/api/v1/hse-classroom/rooms/${page.params.room}/${page.params.role}`);
	let isHost = $derived(page.params.role === 'host');
	let seconds = $derived(
		Math.max(0, Math.ceil((1000 * (room?.deadline ?? 0) - (localTime + clockOffset)) / 1000))
	);
	let currentQuestionId: string | undefined;
	let refreshing = false;
	let stopped = false;
	let terminal = false;

	async function message(response: Response) {
		const result = await response.json().catch(() => null);
		return typeof result?.detail === 'string'
			? result.detail
			: 'ClassQuiz could not connect. Try again in a moment.';
	}

	async function refresh() {
		if (refreshing || stopped || terminal) return;
		refreshing = true;
		try {
			const response = await fetch(endpoint, {
				cache: 'no-store',
				signal: AbortSignal.timeout(8000)
			});
			if (!response.ok) {
				terminal = [401, 403, 404].includes(response.status);
				throw new Error(await message(response));
			}
			const next: Room = await response.json();
			if (next.question?.id !== currentQuestionId) {
				currentQuestionId = next.question?.id;
				selected = [];
				actionError = '';
			}
			room = next;
			clockOffset = next.server_time * 1000 - Date.now();
			error = '';
		} catch (problem) {
			error = problem instanceof Error ? problem.message : 'ClassQuiz could not connect.';
		} finally {
			refreshing = false;
		}
	}

	async function send(path: string, payload: object) {
		if (busy) return;
		busy = true;
		actionError = '';
		try {
			const response = await fetch(`${endpoint}/${path}`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(payload),
				signal: AbortSignal.timeout(8000)
			});
			if (!response.ok) throw new Error(await message(response));
		} catch (problem) {
			actionError =
				problem instanceof Error ? problem.message : 'Could not send the classroom action.';
		} finally {
			busy = false;
			await refresh();
		}
	}

	function choose(index: number) {
		if (room?.question?.type !== 'multiple') {
			selected = [index];
		} else if (selected.includes(index)) {
			selected = selected.filter((choice) => choice !== index);
		} else {
			selected = [...selected, index];
		}
	}

	onMount(() => {
		void refresh();
		const polling = window.setInterval(() => {
			if (!document.hidden) void refresh();
		}, 1800);
		const timer = window.setInterval(() => (localTime = Date.now()), 250);

		function visible() {
			if (!document.hidden) void refresh();
		}

		document.addEventListener('visibilitychange', visible);
		return () => {
			stopped = true;
			window.clearInterval(polling);
			window.clearInterval(timer);
			document.removeEventListener('visibilitychange', visible);
		};
	});
</script>

<svelte:head>
	<title>{room?.title ?? 'Classroom assessment'} · ClassQuiz</title>
	<meta name="robots" content="noindex,nofollow" />
	<meta name="referrer" content="no-referrer" />
</svelte:head>

<main class="cq-workspace grid content-start gap-4">
	{#if error}
		<p role="alert" class="cq-card p-4">{error}</p>
	{/if}

	{#if room}
		<header class="cq-card flex flex-wrap items-start justify-between gap-3 p-4">
			<div>
				<h1 class="cq-slide-title">{room.title}</h1>
				{#if room.nickname}<p class="cq-muted">{room.nickname}</p>{/if}
			</div>
			{#if room.index >= 0 && room.phase !== 'finished'}
				<p class="cq-muted cq-numeric">
					Question {room.index + 1} of {room.question_count}
				</p>
			{/if}
		</header>

		{#if room.phase === 'lobby'}
			<section class="cq-slide grid gap-4">
				<h2 class="cq-slide-title">
					{isHost ? 'Classroom lobby' : 'You’re in the classroom lobby'}
				</h2>
				{#if isHost}
					<p class="cq-muted cq-numeric">{room.joined ?? 0} joined</p>
					{#if room.names?.length}
						<ul class="flex flex-wrap gap-2">
							{#each room.names as name}
								<li class="cq-card px-3 py-1">{name}</li>
							{/each}
						</ul>
					{/if}
					<button
						class="cq-button cq-primary justify-self-start"
						disabled={busy || !room.joined || !!error}
						onclick={() => send('control', { action: 'start', index: -1 })}
						>Start live round</button
					>
				{:else}
					<p class="cq-muted">Wait for your trainer to start.</p>
					<a class="cq-button cq-secondary justify-self-start" href={room.return_url}
						>Return to HSE Hub</a
					>
				{/if}
			</section>
		{:else if room.phase === 'cancelled'}
			<section class="cq-slide grid gap-4">
				<h2 class="cq-slide-title">Live assessment closed</h2>
				<p class="cq-muted">
					Check the classroom training record in HSE Hub for the next step.
				</p>
				{#if room.return_url}
					<a class="cq-button cq-primary justify-self-start" href={room.return_url}
						>Return to HSE Hub</a
					>
				{/if}
			</section>
		{:else if room.phase === 'finished'}
			<section class="cq-slide grid gap-4">
				<h2 class="cq-slide-title">Live round finished</h2>
				{#if isHost}
					<p class="cq-muted">
						{room.delivered ?? 0} recorded in HSE Hub · {room.pending ?? 0} pending
					</p>
					{#if room.rejected}
						<p class="cq-muted">
							{room.rejected} result(s) skipped because the training record was no longer
							eligible.
						</p>
					{/if}
					{#if room.delivery_error}
						<p role="alert">{room.delivery_error} result(s) need review in HSE Hub.</p>
					{/if}
				{:else}
					<p role="status">
						{#if room.delivery === 'delivered'}
							Your result is recorded. Open your HSE Hub training record to see your
							score and any next step.
						{:else if room.delivery === 'ignored'}
							Your live result could not be applied. Open HSE Hub to check your
							training record.
						{:else if room.delivery === 'review'}
							Your result needs review. Check with your trainer.
						{:else}
							Result pending. ClassQuiz will keep trying to send it to HSE Hub.
						{/if}
					</p>
					<a class="cq-button cq-primary justify-self-start" href={room.return_url}
						>Return to HSE Hub</a
					>
				{/if}
			</section>
		{:else if room.question}
			{@const question = room.question}
			<section class="cq-slide grid gap-4" aria-label="Live question">
				<div class="flex flex-wrap items-start justify-between gap-3">
					<h2 class="cq-slide-title break-words">{question.prompt}</h2>
					{#if room.phase === 'question'}
						<span
							class="cq-card cq-numeric shrink-0 px-3 py-1"
							aria-label="Seconds remaining">{seconds}s</span
						>
					{:else}
						<span class="cq-muted">Answers closed</span>
					{/if}
				</div>

				{#if !isHost && question.type === 'multiple' && room.phase === 'question' && !room.selected?.length}
					<p class="cq-muted">Choose all answers that apply.</p>
				{/if}

				<div class="grid gap-3 sm:grid-cols-2">
					{#each question.options as option, index}
						{@const chosen = (
							room.selected?.length ? room.selected : selected
						).includes(index)}
						{#if isHost}
							<div class="cq-card flex items-center justify-between gap-3 p-4">
								<span class="break-words">{option}</span>
								{#if room.counts}<span class="cq-numeric">{room.counts[index]}</span
									>{/if}
							</div>
						{:else}
							<button
								class:chosen
								class="cq-card flex min-h-16 items-center justify-between gap-3 p-4 text-left font-semibold"
								aria-pressed={chosen}
								disabled={busy ||
									!!error ||
									room.phase !== 'question' ||
									seconds === 0 ||
									!!room.selected?.length}
								onclick={() => choose(index)}
							>
								<span class="break-words">{option}</span>
								{#if chosen}<span aria-hidden="true">✓</span>{/if}
							</button>
						{/if}
					{/each}
				</div>
				{#if isHost}
					<p class="cq-muted cq-numeric">
						{room.answered ?? 0} of {room.joined ?? 0} answered
					</p>
					{#if room.phase === 'question'}
						<button
							class="cq-button cq-primary justify-self-start"
							disabled={busy || !!error}
							onclick={() => send('control', { action: 'close', index: room?.index })}
							>Close answers</button
						>
					{:else if room.index + 1 === room.question_count}
						<button
							class="cq-button cq-primary justify-self-start"
							disabled={busy || !!error}
							onclick={() =>
								send('control', { action: 'finish', index: room?.index })}
							>Finish and send answers</button
						>
					{:else}
						<button
							class="cq-button cq-primary justify-self-start"
							disabled={busy || !!error}
							onclick={() => send('control', { action: 'next', index: room?.index })}
							>Next question</button
						>
					{/if}
				{:else if room.selected?.length}
					<p role="status">Answer recorded. Wait for your trainer.</p>
				{:else if room.phase === 'question'}
					<button
						class="cq-button cq-primary justify-self-start"
						disabled={busy || !!error || !selected.length || seconds === 0}
						onclick={() => send('answer', { question: question.id, selected })}
						>Submit answer</button
					>
				{:else}
					<p class="cq-muted">Wait for your trainer to continue.</p>
				{/if}
			</section>
		{/if}
		{#if actionError}<p role="alert" class="cq-card p-4">{actionError}</p>{/if}
	{:else if !error}
		<p role="status" class="cq-card p-4">Opening your classroom round…</p>
	{/if}
</main>

<style>
	.chosen {
		outline: 2px solid var(--cq-accent);
		outline-offset: -2px;
		background: var(--cq-tint);
	}

	button:disabled {
		cursor: default;
	}
</style>
