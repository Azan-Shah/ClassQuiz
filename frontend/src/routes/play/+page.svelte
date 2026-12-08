<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<!--suppress ALL -->
<script lang="ts">
	import { onSocket, socket } from '$lib/socket';
	import JoinGame from '$lib/play/join.svelte';
	import type {
		Answer,
		AnswerReturnData,
		PlayGamePlayer,
		Question as QuestionType,
		ReturnQuestion,
		SetQuestionNumber
	} from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';
	import ShowTitle from '$lib/play/title.svelte';
	import Question from '$lib/play/question.svelte';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import ShowEndScreen from '$lib/play/admin/final_results.svelte';
	import KahootResults from '$lib/play/results_kahoot.svelte';
	import Modal from '$lib/components/Modal.svelte';
	import { getLocalization } from '$lib/i18n';
	import Cookies from 'js-cookie';
	import { onMount } from 'svelte';
	import Appearance from '$lib/components/Appearance.svelte';

	const { t } = getLocalization();

	interface Props {
		// Exports
		data: any;
	}

	let { data }: Props = $props();
	let game_pin = $state<string>(data.game_pin);

	// Types
	interface GameMeta {
		started: boolean;
	}

	let game_mode = $state<string>();
	let final_results: Array<null> | Array<Array<PlayerAnswer>> = $state([null]);
	let available_languages: undefined | string[] = $state();
	let selected_language: undefined | string = $state();
	let default_language: undefined | string = $state();

	interface PlayerAnswer {
		username: string;
		answer: string;
		right: string;
	}

	// Variables init
	let question_index = $state<string | number>('');
	let unique = $state({});
	navbarVisible.visible = false;
	let answer_results: Array<AnswerReturnData> | undefined = $state();
	let gameData: undefined | PlayGamePlayer = $state();
	let solution: QuestionType | undefined = $state();
	let username = $state('');
	let join_message = $state('');
	let scores = $state({});
	let gameMeta: GameMeta = $state({
		started: false
	});

	let question: ReturnQuestion | undefined = $state();

	let question_translation: {[lng: string]: ReturnQuestion} | undefined = $state()

	let wakelock: undefined | WakeLockSentinel = $state();

	let preventReload = true;
	let connected = $state(socket.connected);
	let rejoining = $state(false);
	let reconnect_failed = $state(false);
	let reconnect_timer: ReturnType<typeof setTimeout>;
	let ignore_rejoin = false;
	let answer_submitted = $state(false);
	let round_result: { poll: boolean; hidden: boolean } | undefined = $state();
	let finished = $derived(JSON.stringify(final_results) !== JSON.stringify([null]));

	// Functions
	function restart() {
		unique = {};
	}

	onMount(async () => {
		try {
			wakelock = await navigator.wakeLock.request();
		} catch (_) {}
	});

	const confirmUnload = (event: Event) => {
		if (preventReload && gameData && !finished) {
			event.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			event.returnValue = '';
		}
	};

	onSocket('time_sync', (data) => {
		socket.emit('echo_time_sync', data);
	});

	// Re-set the game-relevant state, so the player can join again with the form below
	const resetToJoinForm = () => {
		gameData = undefined;
		gameMeta.started = false;
		question_index = '';
		question = undefined;
		answer_results = undefined;
		round_result = undefined;
		answer_submitted = false;
		solution = undefined;
		final_results = [null];
		scores = {};
		available_languages = undefined;
		selected_language = undefined;
		host_available = true;
		confirming_leave = false;
		scored_through = -1;
	};

	let scored_through = $state(-1);
	const accumulate_scores = (data: AnswerReturnData[], question_index?: number) => {
		if (typeof question_index !== 'number' || question_index <= scored_through) {
			return;
		}
		for (const result of data) {
			scores[result.username] = (scores[result.username] ?? 0) + (result.score ?? 0);
		}
		scored_through = question_index;
	};

	function rejoin_game() {
		connected = true;
		const cookie_data = Cookies.get('joined_game');
		if (ignore_rejoin || !cookie_data) return;
		try {
			const session = JSON.parse(cookie_data);
			if ((game_pin && session.game_pin !== game_pin) || !session.player_token) {
				Cookies.remove('joined_game');
				return;
			}
			username = session.username;
			game_pin = session.game_pin;
			rejoining = true;
			reconnect_failed = false;
			clearTimeout(reconnect_timer);
			reconnect_timer = setTimeout(() => { reconnect_failed = true; }, 8000);
			socket.emit('rejoin_game', {
				username: session.username, game_pin: session.game_pin, player_token: session.player_token
			});
		} catch { Cookies.remove('joined_game'); rejoining = false; }
	}

	onSocket('connect', rejoin_game);
	onSocket('disconnect', () => {
		connected = false;
		reconnect_failed = false;
		clearTimeout(reconnect_timer);
	});
	onMount(() => {
		if (socket.connected) rejoin_game();
		return () => clearTimeout(reconnect_timer);
	});

	function retry_connection() {
		if (socket.connected) rejoin_game();
		else socket.connect();
	}

	// Socket-events
	onSocket('joined_game', (data: PlayGamePlayer, player_token: string) => {
		ignore_rejoin = false;
		connected = socket.connected;
		rejoining = false;
		gameMeta.started = data.started;
		join_message = '';
		gameData = data;
		if (data.game_mode) {
			game_mode = data.game_mode;
		}
		if (data.meta_translations) {
			available_languages = Object.keys(data.meta_translations);
			default_language = data.default_language;
			selected_language = data.default_language;
		}
		// eslint-disable-next-line no-undef
		window.plausible?.('Joined Game', { props: { game_id: gameData?.game_id } });
		Cookies.set('joined_game', JSON.stringify({ username, game_pin, player_token }), {
			expires: new Date(Date.now() + 2 * 60 * 60 * 1000)
		});
	});
	onSocket('rejoined_game', (data: PlayGamePlayer, player_token: string) => {
		if (ignore_rejoin) return;
		clearTimeout(reconnect_timer);
		rejoining = false;
		reconnect_failed = false;
		host_available = true;
		join_message = '';
		gameData = data;
		if (data.game_mode) {
			game_mode = data.game_mode;
		}
		if (data.meta_translations) {
			available_languages = Object.keys(data.meta_translations);
			default_language = data.default_language;
			if (!selected_language || !available_languages.includes(selected_language)) selected_language = data.default_language;
		}
		gameMeta.started = data.started;
		const cookie_data = Cookies.get('joined_game');
		if (cookie_data) {
			const cookie = JSON.parse(cookie_data);
			Cookies.set('joined_game', JSON.stringify({ ...cookie, player_token }), {
				expires: new Date(Date.now() + 2 * 60 * 60 * 1000)
			});
		}
	});

	onSocket('rejoin_failed', () => {
		clearTimeout(reconnect_timer);
		rejoining = false;
		join_message = 'Could not rejoin this session. Enter an active join code to continue.';
		Cookies.remove('joined_game');
		resetToJoinForm();
	});

	onSocket('game_already_started', () => {
		join_message = 'This game has already started.';
	});

	onSocket('game_not_found', () => {
		const cookie_data = Cookies.get('joined_game');
		if (cookie_data) {
			Cookies.remove('joined_game');
			clearTimeout(reconnect_timer);
			rejoining = false;
			resetToJoinForm();
			join_message = 'This session is no longer available.';
			return;
		}
	});

	onSocket('set_question_number', (data: SetQuestionNumber) => {
		if (!gameData) return;
		answer_submitted = data.answer_submitted ?? false;
		solution = undefined;
		restart();
		question = data.question;
		question_translation = data.question_translations
		question_index = data.question_index;
		time_left = data.time_left;
		answer_results = undefined;
		round_result = undefined;
	});

	onSocket('start_game', () => {
		gameMeta.started = true;
	});

	onSocket('question_results', (data: AnswerReturnData[], round?: number, meta?: { poll: boolean; hidden: boolean }) => {
		if (!gameData || !Array.isArray(data)) return;
		if (typeof round === 'number' && question_index !== '' && round < Number(question_index)) return;
		restart();
		accumulate_scores(data, round);
		round_result = meta;
		answer_results = data;
	});

	onSocket('score_sync', (data: AnswerReturnData[], question_index?: number) => {
		if (!Array.isArray(data)) {
			return;
		}
		accumulate_scores(data, question_index);
	});

	onSocket('username_already_exists', () => {
		join_message = 'That name is taken. Enter a different name.';
	});

	onSocket('kick', () => {
        ignore_rejoin = true;
        clearTimeout(reconnect_timer);
        rejoining = false;
        reconnect_failed = false;
        Cookies.remove('joined_game');
        resetToJoinForm();
        join_message = 'The presenter removed you from this session.';
    });
	onSocket('final_results', (data) => {
		if (!gameData) return;
		final_results = data;
		// rebuild data from server state
		const rebuilt: Record<string, number> = {};
		for (const answers of Object.values(data)) {
			for (const answer of answers as AnswerReturnData[]) {
				rebuilt[answer.username] = (rebuilt[answer.username] ?? 0) + (answer.score ?? 0);
			}
		}
		scores = rebuilt;
		Cookies.remove('joined_game');
		wakelock?.release();
	});

	onSocket('solutions', (data: QuestionType) => {
		solution = data;
	});

	onSocket('error', (e) => {
		console.error('classquiz socket error', e);
	});

	let host_available = $state(true);
	let confirming_leave = $state(false);

	onSocket('admin_disconnected', () => {
		host_available = false;
	});
	onSocket('admin_reconnected', () => {
		host_available = true;
		confirming_leave = false;
	});

	let time_left = $state<number | undefined>();

	// Leave the game voluntarily and get back to the join form
	const leave_game = () => {
		if (gameData && !finished && socket.connected) socket.emit('leave_game');
		ignore_rejoin = true;
		clearTimeout(reconnect_timer);
		rejoining = false;
		reconnect_failed = false;
		game_pin = '';
		join_message = '';
		Cookies.remove('joined_game');
		resetToJoinForm();
	};

	let bg_color = $derived(gameData ? gameData.background_color : undefined);

	// The rest
</script>

<svelte:window onbeforeunload={confirmUnload} />
<svelte:head>
	<title>ClassQuiz - Play</title>
</svelte:head>
<div
	class:cq-live-surface={gameData !== undefined}
	style:background-color={bg_color}
>
	{#if gameData !== undefined}
		<header class="cq-shell flex flex-wrap justify-end gap-2 mb-4">
			{#if available_languages && !finished}
				<label class="flex flex-wrap items-center gap-2">Question language
					<select bind:value={selected_language} class="cq-input">
						<option value={default_language}>{default_language}</option>
						{#each available_languages as lng}{#if lng !== default_language}<option value={lng}>{lng}</option>{/if}{/each}
					</select>
				</label>
			{/if}
			<Appearance />
			{#if !finished}<button class="cq-button cq-secondary" type="button" onclick={() => (confirming_leave = true)}>Leave session</button>{/if}
		</header>
	{/if}
	{#if rejoining || (gameData && !connected && !finished)}
		<div class="cq-shell cq-card p-3 mb-4 flex flex-wrap items-center gap-2" role="status">
			<p>{reconnect_failed ? 'Could not rejoin the session.' : 'Connection lost. Reconnecting…'}</p>
			{#if !connected || reconnect_failed}<button class="cq-button cq-secondary" type="button" onclick={retry_connection}>Try reconnecting</button>{/if}
			{#if !gameData}<button class="cq-button cq-secondary" type="button" onclick={leave_game}>Back to join</button>{/if}
		</div>
	{/if}
	{#if gameData && !host_available && !finished}
		<p class="cq-shell cq-card p-3 mb-4" role="status">The presenter disconnected. The session can resume when they return.</p>
	{/if}
	<div>
		{#if gameData === undefined && !rejoining}
			<JoinGame bind:game_pin bind:game_mode bind:username message={join_message} />
		{:else if finished}
			<ShowEndScreen bind:data={scores} show_final_results={true} {username} />
			<div class="flex flex-wrap gap-2 justify-center mt-4">
				<button type="button" class="cq-button cq-primary" onclick={leave_game}>Join another session</button>
				<a href="/" class="cq-button cq-secondary">Home</a>
			</div>
		{:else if gameData !== undefined && question_index === '' && answer_results === undefined}
			<ShowTitle
				title={selected_language
					? (gameData.meta_translations?.[selected_language]?.title ?? gameData.title)
					: gameData.title}
				description={selected_language
					? (gameData.meta_translations?.[selected_language]?.description ??
						gameData.description)
					: gameData.description}
				cover_image={gameData.cover_image}
			/>
		{:else if gameMeta.started && gameData !== undefined && question && question_index !== '' && answer_results === undefined}
			{#key unique}
				<div>
					<Question
						bind:game_mode
						bind:question
						{question_index}
						{time_left}
						{answer_submitted}
						ready={connected && !rejoining && host_available}
						{solution}
						{selected_language}
						{default_language}
						translations={question_translation}
					/>
				</div>
			{/key}
		{:else if gameMeta.started && answer_results !== undefined}
			{#if answer_results === null}
				<div class="w-full flex justify-center">
					<h1 class="text-3xl">{$t('admin_page.no_answers')}</h1>
				</div>
			{:else}
				{#key unique}
					<KahootResults {username} question_results={answer_results} {scores}
						poll={round_result?.poll ?? question?.type === QuizQuestionType.VOTING}
						show_verdict={!(round_result?.hidden ?? question?.hide_results)} />
				{/key}
			{/if}
		{/if}
	</div>
</div>
<Modal title="Leave this session?" bind:open={confirming_leave}>
	<p class="cq-muted">You will return to the join screen.</p>
	<div class="flex flex-wrap gap-2 mt-3">
		<button class="cq-button cq-secondary" type="button" onclick={() => (confirming_leave = false)}>Stay</button>
		<button class="cq-button cq-primary" type="button" onclick={leave_game}>Leave session</button>
	</div>
</Modal>
