<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { page } from '$app/state';
	import { onSocket, socket } from '$lib/socket';
	import { onMount } from 'svelte';
	import type { Answer, PlayGame } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types.js';
	import Spinner from '$lib/Spinner.svelte';
	import CircularTimer from '$lib/play/circular_progress.svelte';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	const data = {
		game_pin: page.url.searchParams.get('game_pin'),
		game_id: page.url.searchParams.get('game_id')
	};

	navbarVisible.visible = false;

	const { t } = getLocalization();
	let timer_interval: NodeJS.Timeout;
	let timer_res = $state<string>();
	let selected_question = $state(-1);
	let game_started = $state(false);
	let question_results = $state<{ answer: string }[] | null>();
	let finished = $state(false);
	let export_url = $state('');

	let players: Array<{ sid: string; username: string }> = $state([]);

	let game_data = $state<PlayGame>();
	let control_visible = $state(false);

	const has_session_link = Boolean(data.game_id && data.game_pin);
	let registration_timeout: ReturnType<typeof setTimeout>;
	let connection_error = $state(
		has_session_link ? '' : 'Open the remote link for your live session.'
	);
	let current_question = $derived(game_data?.questions[selected_question]);

	function connection_failed(message: string) {
		clearTimeout(registration_timeout);
		clearInterval(timer_interval);
		game_data = undefined;
		connection_error = message;
	}

	function connect() {
		if (!has_session_link) return;
		clearTimeout(registration_timeout);
		connection_error = '';
		registration_timeout = setTimeout(() => {
			connection_failed('Could not connect to the session. Check the link and try again.');
		}, 8000);
		if (socket.connected) socket.emit('register_as_remote', data);
		else socket.connect();
	}

	onMount(() => {
		connect();
		return () => {
			clearTimeout(registration_timeout);
			clearInterval(timer_interval);
		};
	});

	onSocket('connect', connect);
	onSocket('disconnect', () => {
		if (has_session_link) connection_failed('Connection to the session was lost.');
	});
	onSocket('game_not_found', () => connection_failed('This session is no longer available.'));

	const timer = (time: string) => {
		let seconds = Number(time);
		timer_interval = setInterval(() => {
			if (timer_res === '0') {
				clearInterval(timer_interval);
				// socket.emit('show_solutions', {});
				return;
			} else {
				seconds--;
			}

			timer_res = seconds.toString();
		}, 1000);
	};

	const confirmUnload = (e: Event) => {
		if (game_data && !finished && !export_url) {
			e.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			e.returnValue = '';
		}
	};

	const set_question_number = (q_number: number) => {
		socket.emit('set_question_number', q_number.toString());
	};

	const start_game = () => {
		socket.emit('start_game', '');
	};

	const get_question_results = () => {
		socket.emit('get_question_results', {
			question_number: selected_question
		});
	};

	const show_solutions = () => {
		socket.emit('show_solutions', {});
	};
	const get_final_results = () => {
		socket.emit('get_final_results', {});
	};

	const request_answer_export = () => {
		socket.emit('get_export_token');
	};

	const get_already_joined_players = async () => {
		const res = await fetch(
			`/api/v1/live/players?game_pin=${data.game_pin}&game_id=${data.game_id}`
		);
		if (res.ok) {
			players = await res.json();
		}
	};
	let circular_progress = $derived.by(() => {
		try {
			return (
				1 -
				((100 / parseInt(game_data.questions[selected_question].time)) *
					parseInt(timer_res)) /
					100
			);
		} catch {
			return 0;
		}
	});

	onSocket('solutions', () => {
		timer_res = '0';
		clearInterval(timer_interval);
	});

	onSocket('registered_as_admin', (payload) => {
		if (payload.game_id !== data.game_id) return;
		try {
			const game: PlayGame =
				typeof payload.game === 'string' ? JSON.parse(payload.game) : payload.game;
			if (!Array.isArray(game?.questions)) {
				connection_failed('This session is no longer available.');
				return;
			}
			clearTimeout(registration_timeout);
			clearInterval(timer_interval);
			game_data = game;
			connection_error = '';
			game_started = game.started;
			selected_question = game.questions[game.current_question] ? game.current_question : -1;
			question_results =
				payload.question_results ?? (game.question_results_shown ? [] : null);
			finished = Boolean(game.finished);
			export_url = '';
			control_visible = false;
			timer_res = current_question ? String(payload.time_left ?? 0) : undefined;
			if (timer_res && Number(timer_res) > 0) timer(timer_res);
		} catch {
			connection_failed('Could not read the session. Try again.');
		}
	});

	onSocket('start_game', () => {
		game_started = true;
	});

	onSocket('control_visibility', (payload) => {
		control_visible = payload.visible;
	});

	onSocket('question_results', (result, index) => {
		if (!game_data || (typeof index === 'number' && index !== selected_question)) return;
		clearInterval(timer_interval);
		question_results = Array.isArray(result) ? result : [];
		timer_res = '0';
	});

	onSocket('set_question_number', (payload) => {
		const question = game_data?.questions[payload.question_index];
		if (!question) return;
		clearInterval(timer_interval);
		question_results = null;
		selected_question = payload.question_index;
		timer_res = question.time;
		timer(timer_res);
	});

	onSocket('final_results', () => {
		finished = true;
		clearInterval(timer_interval);
	});

	onSocket('everyone_answered', () => {
		timer_res = '0';
		clearInterval(timer_interval);
	});

	onSocket('export_token', (token) => {
		if (!game_data) return;
		export_url = `/api/v1/quiz/export_data/${encodeURIComponent(token)}?game_pin=${encodeURIComponent(game_data.game_pin)}`;
	});

	onSocket('player_joined', (player) => {
		players = [...players, player];
	});
	onSocket('player_left', ({ username }) => {
		players = players.filter((player) => player.username !== username);
	});

	function toggle_controls() {
		control_visible = !control_visible;
		socket.emit('set_control_visibility', { visible: control_visible });
	}
</script>

<svelte:window onbeforeunload={confirmUnload} />
<main class="cq-workspace grid gap-4">
	{#if !game_data}
		<section class="cq-slide grid gap-4">
			<h1 class="cq-slide-title">
				{connection_error ? 'Remote unavailable' : 'Connecting remote…'}
			</h1>
			{#if connection_error}<p class="cq-muted" role="alert">{connection_error}</p>{/if}
			<div class="flex flex-wrap gap-2">
				{#if has_session_link && connection_error}
					<button class="cq-button cq-primary" type="button" onclick={connect}
						>Try again</button
					>
				{/if}
				<a class="cq-button cq-secondary" href="/dashboard">Back to dashboard</a>
			</div>
		</section>
	{:else}
		<header class="flex flex-wrap items-center justify-between gap-2">
			<p class="cq-status">Connected to session {game_data.game_pin}</p>
			<button class="cq-button cq-secondary" type="button" onclick={toggle_controls}>
				{control_visible ? 'Hide presenter controls' : 'Show presenter controls'}
			</button>
		</header>
		{#if finished}
			<section class="cq-slide grid gap-4">
				<h1 class="cq-slide-title">Session complete</h1>
				<div class="flex flex-wrap gap-2">
					{#if export_url}
						<a class="cq-button cq-primary" href={export_url} download
							>{$t('admin_page.download_export_results')}</a
						>
					{:else}
						<button
							class="cq-button cq-primary"
							type="button"
							onclick={request_answer_export}
							>{$t('admin_page.export_results')}</button
						>
					{/if}
					<a class="cq-button cq-secondary" href="/dashboard">Back to dashboard</a>
				</div>
			</section>
		{:else if game_started}
			{#if selected_question + 1 === game_data.questions.length && ((timer_res === '0' && question_results !== null) || game_data?.questions?.[selected_question]?.type === QuizQuestionType.SLIDE)}
				<button onclick={get_final_results} class="cq-button cq-primary"
					>Get final results</button
				>
			{:else if timer_res === '0' || selected_question === -1}
				{#if (selected_question + 1 !== game_data.questions.length && question_results !== null) || selected_question === -1}
					<button
						onclick={() => {
							set_question_number(selected_question + 1);
						}}
						class="cq-button cq-primary"
						>Next Question ({selected_question + 2})
					</button>
				{/if}
				{#if question_results === null && selected_question !== -1}
					{#if game_data.questions[selected_question].type === QuizQuestionType.SLIDE}
						<button
							onclick={() => {
								set_question_number(selected_question + 1);
							}}
							class="cq-button cq-primary"
							>Next Question ({selected_question + 2})
						</button>
					{:else}
						<button onclick={get_question_results} class="cq-button cq-primary"
							>Show results
						</button>
					{/if}
				{/if}
			{:else if selected_question !== -1}
				{#if game_data.questions[selected_question].type === QuizQuestionType.SLIDE}
					<button
						onclick={() => {
							set_question_number(selected_question + 1);
						}}
						class="cq-button cq-primary"
						>Next Question ({selected_question + 2})
					</button>
				{:else}
					<button onclick={show_solutions} class="cq-button cq-primary"
						>Stop time and show solutions
					</button>
				{/if}
			{/if}
			{#if selected_question === -1}
				<h1>{game_data.title}</h1>
				<p>{game_data.description}</p>
			{:else if game_data.questions[selected_question].type === QuizQuestionType.SLIDE}
				{#await import('$lib/play/admin/slide.svelte')}
					<Spinner my_20={false} />
				{:then c}
					<c.default question={game_data.questions[selected_question]} />
				{/await}
			{:else}
				<div class="cq-slide flex flex-col justify-center">
					<h1 class="cq-slide-title text-center">
						{@html game_data.questions[selected_question].question}
					</h1>
					<!--			<span class='text-center py-2 text-lg'>{$t('admin_page.time_left')}: {timer_res}</span>-->
					<div class="mx-auto my-2">
						<CircularTimer
							text={timer_res}
							progress={circular_progress}
							color="#ef4444"
						/>
					</div>
					{#if game_data.questions[selected_question].image}
						<div>
							<img
								src="/api/v1/storage/download/{game_data.questions[
									selected_question
								].image}"
								class="max-h-[20vh] object-cover mx-auto mb-8 w-auto"
								alt="Content for Question"
							/>
						</div>
					{/if}
					{#if game_data.questions[selected_question].type === QuizQuestionType.ABCD || game_data.questions[selected_question].type === QuizQuestionType.VOTING}
						<div class="grid grid-cols-2 gap-2 w-full p-4">
							{#each game_data.questions[selected_question].answers as Answer[] as answer}
								<div
									class="rounded-lg h-fit flex"
									style="background-color: {answer.color ?? '#B45309'}"
									class:opacity-50={!answer.right &&
										game_data.questions[selected_question].type ===
											QuizQuestionType.ABCD}
								>
									<span class="text-center text-2xl px-2 py-4 w-full text-black"
										>{answer.answer}</span
									>
									<span class="pl-4 w-10"></span>
								</div>
							{/each}
						</div>
					{/if}
				</div>
			{/if}

			{#if timer_res === '0' && current_question?.type === QuizQuestionType.VOTING && question_results?.length}
				{#if game_data.questions[selected_question].type === QuizQuestionType.VOTING && question_results}
					{#await import('$lib/play/admin/voting_results.svelte')}
						<Spinner />
					{:then c}
						<c.default
							data={question_results}
							question={game_data.questions[selected_question]}
						/>
					{/await}
				{/if}
			{/if}
		{:else}
			<button onclick={start_game} class="cq-button cq-primary">Start Game!</button>

			<h2>Players:</h2>
			{#await get_already_joined_players()}
				<Spinner my_20={false} />
			{:then _}
				<div>
					<ul>
						{#each players as player}
							<li>{player.username}</li>
						{/each}
					</ul>
				</div>
			{/await}
		{/if}
	{/if}
</main>
