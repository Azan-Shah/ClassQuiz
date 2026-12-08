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
	import GrayButton from '$lib/components/buttons/gray.svelte';
	import { page } from '$app/state';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { IGameState } from '$lib/play/admin/game_state.ts';
	import { QuizQuestionType, type PlayGame, type QuizData } from '$lib/quiz_types';
	import type { Player, PlayerAnswer } from '$lib/admin';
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
		public timer_res: string;
		public question_results: any;
		public answer_count: number;
		public poll_counts: Record<string, number>;
		public shown_question_now: number;
		public final_results: Array<null> | Array<Array<PlayerAnswer>>;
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
			this.final_results = $state([null]);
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
	let { auto_connect, game_token } = $state(data);
	const game_pin = data.game_pin;
	let errorMessage = $state('');
	let selected_language: string | undefined = $state();
	let available_languages: undefined | string[] = $state()
	let success = $state(false);
	let dataexport_download_a = $state();
	let warnToLeave = true;
	let fullscreen = $state(false);
	let presenter_stage: HTMLElement;
	let export_token: string | undefined = $state(undefined);
	let wakelock: undefined | WakeLockSentinel = $state();

	const socket_game_controls: SocketGameControls = new SocketGameControls(socket);
	let game_state: GameState = $state(new GameState(game_token));

	function connect() {
		socket.emit('register_as_admin', { game_pin, game_id: game_token });
		// Keep the room check alongside the existing host registration.
		void fetch(`/api/v1/quiz/play/check_captcha/${game_pin}`).catch(() => {});
	}

	onMount(() => {
		void navigator.wakeLock?.request().then((lock) => { wakelock = lock; }).catch(() => {});
		if (auto_connect) {
			socket.on('connect', connect);
			if (socket.connected) connect();
		}
		const remove_shortcuts = tinykeys(window, { Enter: next_action, Space: next_action, ArrowRight: next_action, KeyF: toggle_fullscreen });
		return () => {
			socket.off('connect', connect);
			remove_shortcuts();
			void wakelock?.release();
		};
	});
	onSocket('session_id', (d) => {
		const session_id = d.session_id;
	});

	onSocket(
		'registered_as_admin',
		(data: {
			game_id: string;
			game: PlayGame;
			players?: Player[];
			time_left?: number | null;
			player_scores?: Record<string, number>;
			answer_count?: number | null;
			poll_counts?: Record<string, number> | null;
		}) => {
			game_state.quiz_data = data['game'];
			available_languages = data.game.meta_translations
				? Object.keys(data.game.meta_translations)
				: undefined;
			if (data.game.started) {
				game_state.game_started = true;
				game_state.selected_question = data.game.current_question;
				game_state.shown_question_now = data.game.current_question;
				game_state.timer_res =
					data.time_left !== null && data.time_left !== undefined
						? String(data.time_left)
						: '0';
			}
			if (data.players) {
				game_state.players = data.players;
			}
			if (data.player_scores) {
				game_state.player_scores = data.player_scores;
			}
			if (typeof data.answer_count === 'number') {
				game_state.answer_count = data.answer_count;
			}
			game_state.poll_counts = data.poll_counts ?? {};
			success = true;
		}
	);
	onSocket('player_joined', (int_data: Player) => {
		game_state.players = [...game_state.players, int_data];
	});
	onSocket('player_left', (data: { username: string }) => {
		game_state.players = game_state.players.filter((p) => p.username !== data.username);
	});
	onSocket('already_registered_as_admin', () => {
		// eslint-disable-next-line @typescript-eslint/ban-ts-comment
		// @ts-ignore
		errorMessage = $t('admin_page.already_registered_as_admin');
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

		setTimeout(() => {
			warnToLeave = true;
		}, 200);
	});

	onSocket('results_saved_successfully', (_) => {
		results_saved = true;
	});

	const confirmUnload = (event) => {
		if (warnToLeave) {
			event.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			event.returnValue = '';
		}
	};

	const request_answer_export = (e: Event) => {
		e.preventDefault();
		socket.emit('get_export_token');
	};
	const save_quiz = () => {
		socket.emit('save_quiz');
	};

	let bg_color = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_color : undefined
	);
	let bg_image = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_image : undefined
	);
	let results_saved = $state(false);

	let show_final_results = $derived(
		JSON.stringify(game_state.final_results) !== JSON.stringify([null])
	);

	async function toggle_fullscreen(event?: Event) {
		if (event instanceof KeyboardEvent && event.target instanceof HTMLElement &&
			event.target.closest('button, a, input, textarea, select, summary, [contenteditable]')) return;
		if (!presenter_stage || !document.fullscreenEnabled) return;
		try {
			if (document.fullscreenElement) await document.exitFullscreen();
			else await presenter_stage.requestFullscreen();
		} catch (_) {}
	}

	// This function in called in every keyboard event in this page
	const next_action = (event: KeyboardEvent) => {
		if (!game_state.game_started || show_final_results || (event.target instanceof HTMLElement && event.target.closest('button, a, input, textarea, select, summary, [contenteditable]'))) return;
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
<svelte:document onfullscreenchange={() => { fullscreen = document.fullscreenElement === presenter_stage; }} />
<svelte:head>
	<title>ClassQuiz - Host</title>
</svelte:head>
<main class="cq-live-surface presenter" bind:this={presenter_stage}
	style:background-image={bg_image ? `url('${bg_image}')` : undefined}
	style:background-color={bg_color}>
	{#if game_state.control_visible}
		<header class="presenter-tools">
			<span class="cq-status">ClassQuiz</span>
			<div class="flex flex-wrap items-center gap-2">
				{#if game_state.game_started && !show_final_results && game_state.selected_question >= 0 && !game_state.is_active_question_slide()}
					<details class="presenter-qr">
						<summary class="cq-button cq-secondary cq-numeric">Join code {game_pin}</summary>
						<a href="/play?pin={game_pin}" target="_blank" rel="noopener">
							<img src="/api/v1/utils/qr/{game_pin}" width="192" height="192" alt="Scan to join ClassQuiz" />
						</a>
					</details>
				{/if}
				<button type="button" class="cq-button cq-secondary" onclick={toggle_fullscreen}>{fullscreen ? 'Exit fullscreen' : 'Fullscreen'}</button>
				<Appearance />
			</div>
		</header>
	{/if}
	{#if show_final_results}
		{#if game_state.control_visible}
			<div class="flex justify-center mt-4">
				<div class="w-fit">
					{#if export_token === undefined}
						<GrayButton onclick={request_answer_export}
							>{$t('admin_page.request_export_results')}</GrayButton
						>
					{:else}
						<GrayButton
							target="_blank"
							href="/api/v1/quiz/export_data/{export_token}?ts={new Date().getTime()}&game_pin={game_pin}"
							>{$t('admin_page.download_export_results')}</GrayButton
						>
					{/if}
				</div>
			</div>
			<div class="flex justify-center my-3">
				<div class="w-fit">
					<GrayButton onclick={save_quiz} flex={true} disabled={results_saved}>
						{#if results_saved}
							<svg
								class="w-4 h-4"
								aria-hidden="true"
								fill="none"
								stroke="currentColor"
								stroke-width="2"
								viewBox="0 0 24 24"
								xmlns="http://www.w3.org/2000/svg"
							>
								<path
									d="M5 13l4 4L19 7"
									stroke-linecap="round"
									stroke-linejoin="round"
								/>
							</svg>
						{:else}{$t('admin_page.save_results')}{/if}
					</GrayButton>
				</div>
			</div>
		{/if}
		<FinalResults bind:data={game_state.player_scores} {show_final_results} />
	{/if}
	{#if !success}
		{#if errorMessage !== ''}
			<p class="text-red-700">{errorMessage}</p>
		{/if}
	{:else if !game_state.game_started}
		<GameNotStarted
			{game_pin}
			bind:game_state
			{socket_game_controls}
			cqc_code={page.url.searchParams.get('cqc_code')}
			bind:selected_language {available_languages}
		/>
	{:else if !show_final_results}
		<SomeAdminScreen {game_token} bind:game_state bind:selected_language {available_languages} {show_final_results} />
	{/if}
</main>
<a
	onclick={request_answer_export}
	href="#"
	target="_blank"
	bind:this={dataexport_download_a}
	download=""
	class="absolute size-px overflow-hidden whitespace-nowrap opacity-0">Download</a
>


<style>
	.presenter { background-size: cover; background-position: center; }
	.presenter:fullscreen { background-color: var(--cq-canvas); overflow: auto; }
	.presenter-tools { display: flex; gap: .75rem; justify-content: space-between; align-items: center; width: min(100%, 86rem); margin: 0 auto .85rem; }
	.presenter-qr { position: relative; }
	.presenter-qr summary { cursor: pointer; }
	.presenter-qr a { display: block; position: absolute; z-index: 30; inset-inline-end: 0; inset-block-start: calc(100% + .4rem); border: 1px solid var(--cq-border); border-radius: 12px; background: white; padding: .65rem; min-width: 12rem; }
</style>
