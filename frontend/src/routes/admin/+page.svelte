<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onSocket, socket } from '$lib/socket';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import SomeAdminScreen from '$lib/admin.svelte';
	import GameNotStarted from '$lib/play/admin/game_not_started.svelte';
	import Appearance from '$lib/components/Appearance.svelte';
	import { onMount } from 'svelte';
	import FinalResults from '$lib/play/admin/final_results.svelte';
	import { page } from '$app/state';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { IGameState } from '$lib/play/admin/game_state.ts';
	import { QuizQuestionType, type PlayGame, type AnswerReturnData } from '$lib/quiz_types';
	import type { Player } from '$lib/admin';
	import { tinykeys } from '$lib/tinykeys';

	navbarVisible.visible = false;

	const { t } = getLocalization();

	// let gameData = {
	// 	game_id: 'a7ddb6af-79ab-45e0-b996-6254c1ad9818',
	// 	game_pin: '66190765'

	interface Props {
		// };
		data: { game_pin: string; game_token: string; auto_connect: boolean };
	}

	class GameState implements IGameState {
		public game_id: string;
		public players: Player[];
		public player_scores: Record<string, number>;
		public selected_question: number;
		public timer_res: string | undefined;
		public question_results: AnswerReturnData[] | null;
		public answer_count: number;
		public poll_counts: Record<string, number>;
		public shown_question_now: number;
		public final_results: Record<string, AnswerReturnData[]> | null;
		public game_started: boolean;
		public quiz_data: PlayGame;
		public control_visible: boolean;

		constructor(game_id: string) {
			this.game_id = game_id;
			this.players = $state([]);
			this.player_scores = $state({});
			this.selected_question = $state(-1);
			this.timer_res = $state(undefined);
			this.quiz_data = $state(null);
			this.control_visible = $state(true);
			this.shown_question_now = $state(-1);
			this.final_results = $state(null);
			this.game_started = $state(false);
			this.question_results = $state(null);
			this.answer_count = $state(0);
			this.poll_counts = $state({});
		}

		is_game_ready_to_start(): boolean {
			return !this.game_started && this.players.length > 0;
		}

		is_game_starting(): boolean {
			return this.game_started && this.selected_question === -1;
		}

		is_active_question_last_question(): boolean {
			return this.selected_question + 1 === this.quiz_data.questions.length;
		}

		is_question_results_visible(): boolean {
			return this.timer_res === '0' && this.question_results !== null;
		}

		is_active_question_slide(): boolean {
			return (
				this.quiz_data?.questions?.[this.selected_question]?.type === QuizQuestionType.SLIDE
			);
		}

		is_question_ended(): boolean {
			return (
				this.timer_res === '0' &&
				this.question_results === null &&
				this.selected_question !== -1
			);
		}

		is_question_still_ongoing(): boolean {
			return this.timer_res !== '0' && this.selected_question !== -1;
		}
	}

	let { data }: Props = $props();
	const { auto_connect, game_token } = data;
	const game_pin = data.game_pin;
	let errorMessage = $state(
		auto_connect ? '' : 'Open a session from your dashboard to present a quiz.'
	);
	let registration_timeout: ReturnType<typeof setTimeout>;
	let selected_language: string | undefined = $state();
	let available_languages: undefined | string[] = $state();
	let success = $state(false);
	let warnToLeave = true;
	let fullscreen = $state(false);
	let presenter_stage: HTMLElement;
	let export_token: string | undefined = $state(undefined);
	let export_pending = $state(false);
	let export_error = $state('');
	let save_pending = $state(false);
	let save_error = $state('');
	let wakelock: undefined | WakeLockSentinel = $state();

	const socket_game_controls: SocketGameControls = new SocketGameControls(socket);
	let game_state: GameState = $state(new GameState(game_token));

	function connection_failed(message: string) {
		clearTimeout(registration_timeout);
		success = false;
		errorMessage = message;
	}

	function connect() {
		if (!auto_connect) return;
		clearTimeout(registration_timeout);
		success = false;
		errorMessage = '';
		registration_timeout = setTimeout(() => {
			connection_failed(
				'Could not connect to the session. Try again or return to the dashboard.'
			);
		}, 8000);
		if (socket.connected) socket.emit('register_as_admin', { game_pin, game_id: game_token });
		else socket.connect();
	}

	onMount(() => {
		void navigator.wakeLock
			?.request()
			.then((lock) => {
				wakelock = lock;
			})
			.catch(() => {});
		connect();
		const remove_shortcuts = tinykeys(window, {
			Enter: next_action,
			Space: next_action,
			ArrowRight: next_action,
			KeyF: toggle_fullscreen
		});
		return () => {
			clearTimeout(registration_timeout);
			remove_shortcuts();
			void wakelock?.release();
		};
	});

	onSocket('connect', connect);
	onSocket('disconnect', () => {
		if (auto_connect) connection_failed('Connection to the session was lost.');
	});
	onSocket('game_not_found', () => connection_failed('This session is no longer available.'));
	onSocket('already_registered_as_admin', () => {
		connection_failed($t('admin_page.already_registered_as_admin'));
	});

	function show_leaderboard(results: Record<string, AnswerReturnData[]>) {
		game_state.final_results = results;
		game_state.timer_res = '0';
		const scores = new Map<string, number>();
		for (const answers of Object.values(results)) {
			for (const answer of answers) {
				scores.set(
					answer.username,
					(scores.get(answer.username) ?? 0) + (Number(answer.score) || 0)
				);
			}
		}
		game_state.player_scores = Object.fromEntries(scores);
	}

	onSocket(
		'registered_as_admin',
		(payload: {
			game_id: string;
			game: PlayGame;
			players?: Player[];
			time_left?: number | null;
			player_scores?: Record<string, number>;
			answer_count?: number | null;
			poll_counts?: Record<string, number> | null;
			question_results?: AnswerReturnData[] | null;
			final_results?: Record<string, AnswerReturnData[]> | null;
			results_saved?: boolean;
		}) => {
			if (!auto_connect || payload.game_id !== game_token || !payload.game?.questions) return;
			clearTimeout(registration_timeout);
			errorMessage = '';
			const game = payload.game;
			const question = game.questions[game.current_question];
			game_state.quiz_data = game;
			available_languages = game.meta_translations
				? Object.keys(game.meta_translations)
				: undefined;
			game_state.game_started = game.started;
			game_state.selected_question = question ? game.current_question : -1;
			game_state.shown_question_now = game_state.selected_question;
			game_state.timer_res = question ? String(payload.time_left ?? 0) : undefined;
			game_state.question_results = payload.question_results ?? null;
			game_state.players = payload.players ?? [];
			game_state.player_scores = payload.player_scores ?? {};
			game_state.answer_count = payload.answer_count ?? 0;
			game_state.poll_counts = payload.poll_counts ?? {};
			game_state.final_results = null;
			if (payload.final_results) show_leaderboard(payload.final_results);
			if (payload.results_saved !== undefined) results_saved = payload.results_saved;
			success = true;
			if (game.finished && !payload.final_results) socket_game_controls.get_final_results();
		}
	);
	onSocket('final_results', (results: Record<string, AnswerReturnData[]>) => {
		if (success) show_leaderboard(results);
	});

	onSocket('player_joined', (int_data: Player) => {
		game_state.players = [...game_state.players, int_data];
	});
	onSocket('player_left', (data: { username: string }) => {
		game_state.players = game_state.players.filter((p) => p.username !== data.username);
	});
	onSocket('start_game', (_) => {
		game_state.game_started = true;
	});

	onSocket('control_visibility', (data: { visible: boolean }) => {
		game_state.control_visible = data.visible;
	});

	onSocket('export_token', (int_data: string) => {
		warnToLeave = false;
		export_token = int_data;
		export_error = '';

		setTimeout(() => {
			warnToLeave = true;
		}, 200);
	});

	onSocket('results_saved_successfully', (_) => {
		results_saved = true;
		save_error = '';
	});

	const confirmUnload = (event) => {
		if (warnToLeave && success && !show_final_results) {
			event.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			event.returnValue = '';
		}
	};

	async function request_answer_export() {
		if (!socket.connected || export_pending) return;
		export_pending = true;
		export_error = '';
		try {
			const outcome = await socket.timeout(8000).emitWithAck('get_export_token');
			if (typeof outcome?.token === 'string') export_token = outcome.token;
			if (!export_token) throw new Error();
		} catch { if (!export_token) export_error = 'Could not prepare the spreadsheet. Try again.'; }
		finally { export_pending = false; }
	}

	async function download_export() {
		if (!export_token || export_pending) return;
		export_pending = true;
		export_error = '';
		try {
			const url = '/api/v1/quiz/export_data/' + encodeURIComponent(export_token) + '?' + new URLSearchParams({ game_pin });
			const response = await fetch(url);
			if (response.status === 404 || response.status === 403) export_token = undefined;
			if (!response.ok) throw new Error();
			const file = URL.createObjectURL(await response.blob());
			const link = document.createElement('a');
			link.href = file;
			link.download = 'ClassQuiz-results.xlsx';
			link.click();
			setTimeout(() => URL.revokeObjectURL(file), 1000);
		} catch { export_error = 'Could not download the spreadsheet. Try again.'; }
		finally { export_pending = false; }
	}

	async function save_quiz() {
		if (!socket.connected || save_pending || results_saved) return;
		save_pending = true;
		save_error = '';
		try {
			const outcome = await socket.timeout(8000).emitWithAck('save_quiz');
			if (outcome?.saved) results_saved = true;
			if (!results_saved) throw new Error();
		} catch { if (!results_saved) save_error = 'Could not confirm the save. Try again.'; }
		finally { save_pending = false; }
	}

	let bg_color = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_color : undefined
	);
	let bg_image = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_image : undefined
	);
	let results_saved = $state(false);

	let show_final_results = $derived(game_state.final_results !== null);

	async function toggle_fullscreen(event?: Event) {
		if (
			event instanceof KeyboardEvent &&
			event.target instanceof HTMLElement &&
			event.target.closest('button, a, input, textarea, select, summary, [contenteditable]')
		)
			return;
		if (!presenter_stage || !document.fullscreenEnabled) return;
		try {
			if (document.fullscreenElement) await document.exitFullscreen();
			else await presenter_stage.requestFullscreen();
		} catch (_) {}
	}

	// This function in called in every keyboard event in this page
	const next_action = (event: KeyboardEvent) => {
		if (
			event.defaultPrevented ||
			!success ||
			!game_state.game_started ||
			show_final_results ||
			(event.target instanceof HTMLElement &&
				event.target.closest(
					'button, a, input, textarea, select, summary, [contenteditable]'
				))
		)
			return;
		event.preventDefault();
		if (
			game_state.is_active_question_last_question() &&
			(game_state.is_question_results_visible() || game_state.is_active_question_slide())
		) {
			socket_game_controls.get_final_results();
		} else if (
			game_state.is_game_starting() ||
			game_state.is_question_results_visible() ||
			game_state.is_active_question_slide()
		) {
			socket_game_controls.set_question_number(game_state.selected_question + 1);
		} else if (game_state.is_question_still_ongoing()) {
			socket_game_controls.show_solutions();
			game_state.timer_res = '0';
		} else if (game_state.is_question_ended()) {
			socket_game_controls.get_question_results(game_token, game_state.shown_question_now);
		} else {
			console.warn('No action available for this event');
		}
	};
</script>

<svelte:window onbeforeunload={confirmUnload} />
<svelte:document
	onfullscreenchange={() => {
		fullscreen = document.fullscreenElement === presenter_stage;
	}}
/>
<svelte:head>
	<title>ClassQuiz - Host</title>
</svelte:head>
<main
	class="cq-live-surface presenter"
	bind:this={presenter_stage}
	style:background-image={bg_image ? `url('${bg_image}')` : undefined}
	style:background-color={bg_color}
>
	{#if success && game_state.control_visible}
		<header class="presenter-tools">
			<span class="cq-status">ClassQuiz</span>
			<div class="flex flex-wrap items-center gap-2">
				{#if game_state.game_started && !show_final_results && game_state.selected_question >= 0 && !game_state.is_active_question_slide()}
					<details class="presenter-qr">
						<summary class="cq-button cq-secondary cq-numeric"
							>Join code {game_pin}</summary
						>
						<a href="/play?pin={game_pin}" target="_blank" rel="noopener">
							<img
								src="/api/v1/utils/qr/{game_pin}"
								width="192"
								height="192"
								alt="Scan to join ClassQuiz"
							/>
						</a>
					</details>
				{/if}
				<button type="button" class="cq-button cq-secondary" onclick={toggle_fullscreen}
					>{fullscreen ? 'Exit fullscreen' : 'Fullscreen'}</button
				>
				<Appearance />
			</div>
		</header>
	{/if}
	{#if success && show_final_results}
		<FinalResults bind:data={game_state.player_scores} {show_final_results} />
		{#if game_state.control_visible}
			<section class="cq-slide mt-4 grid gap-3" aria-label="Result actions">
				<div class="flex flex-wrap gap-2 items-center">
					{#if results_saved}
						<p class="cq-success" role="status">Results saved.</p>
						<a class="cq-button cq-secondary" href="/results/{game_token}">View saved results</a>
					{:else}
						<button class="cq-button cq-primary" type="button" onclick={save_quiz} disabled={save_pending}>
							{save_pending ? 'Saving results…' : $t('admin_page.save_results')}
						</button>
					{/if}
					{#if export_token}
						<button class="cq-button cq-secondary" type="button" disabled={export_pending} onclick={download_export}>
							{export_pending ? 'Downloading…' : 'Download spreadsheet'}
						</button>
					{:else}
						<button class="cq-button cq-secondary" type="button" disabled={export_pending} onclick={request_answer_export}>
							{export_pending ? 'Preparing spreadsheet…' : 'Prepare spreadsheet'}
						</button>
					{/if}
					<a class="cq-button cq-secondary" href="/dashboard">Back to dashboard</a>
				</div>
				{#if save_error}<p class="cq-error" role="alert">{save_error}</p>{/if}
				{#if export_error}<p class="cq-error" role="alert">{export_error}</p>{/if}
			</section>
		{/if}
	{/if}
	{#if !success}
		<section class="cq-slide grid gap-4">
			<h1 class="cq-slide-title">
				{errorMessage ? 'Presenter unavailable' : 'Connecting to the session…'}
			</h1>
			{#if errorMessage}<p role="alert" class="cq-muted">{errorMessage}</p>{/if}
			<div class="flex flex-wrap gap-2">
				{#if auto_connect && errorMessage}
					<button class="cq-button cq-primary" type="button" onclick={connect}
						>Try again</button
					>
				{/if}
				<a class="cq-button cq-secondary" href="/dashboard">Back to dashboard</a>
			</div>
		</section>
	{:else if !game_state.game_started}
		<GameNotStarted
			{game_pin}
			bind:game_state
			{socket_game_controls}
			cqc_code={page.url.searchParams.get('cqc_code')}
			bind:selected_language
			{available_languages}
		/>
	{:else if !show_final_results}
		<SomeAdminScreen
			{game_token}
			bind:game_state
			bind:selected_language
			{available_languages}
		/>
	{/if}
</main>

<style>
	.presenter {
		background-size: cover;
		background-position: center;
	}
	.presenter:fullscreen {
		background-color: var(--cq-canvas);
		overflow: auto;
	}
	.presenter-tools {
		display: flex;
		gap: 0.75rem;
		justify-content: space-between;
		align-items: center;
		width: min(100%, 86rem);
		margin: 0 auto 0.85rem;
	}
	.presenter-qr {
		position: relative;
	}
	.presenter-qr summary {
		cursor: pointer;
	}
	.presenter-qr a {
		display: block;
		position: absolute;
		z-index: 30;
		inset-inline-end: 0;
		inset-block-start: calc(100% + 0.4rem);
		border: 1px solid var(--cq-border);
		border-radius: 12px;
		background: white;
		padding: 0.65rem;
		min-width: 12rem;
	}
</style>
