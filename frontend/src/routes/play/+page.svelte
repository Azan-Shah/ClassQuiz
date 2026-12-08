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
	import GrayButton from '$lib/components/buttons/gray.svelte';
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
		if (preventReload) {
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

	const rejoin_game = () => {
		const cookie_data = Cookies.get('joined_game');
		if (!cookie_data) {
			return;
		}
		const data = JSON.parse(cookie_data);
		if (game_pin && data.game_pin !== game_pin) {
			Cookies.remove('joined_game');
			return;
		}
		if (!data.player_token) {
			Cookies.remove('joined_game');
			return;
		}
		username = data.username;
		socket.emit('rejoin_game', {
			username: data.username,
			game_pin: data.game_pin,
			player_token: data.player_token
		});
	};
	onSocket('connect', rejoin_game);
	onMount(() => { if (socket.connected) rejoin_game(); });

	// Socket-events
	onSocket('joined_game', (data: PlayGamePlayer, player_token: string) => {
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
		if (data.started) {
			gameMeta.started = true;
		}
		const cookie_data = Cookies.get('joined_game');
		if (cookie_data) {
			const cookie = JSON.parse(cookie_data);
			Cookies.set('joined_game', JSON.stringify({ ...cookie, player_token }), {
				expires: new Date(Date.now() + 2 * 60 * 60 * 1000)
			});
		}
	});

	onSocket('rejoin_failed', () => {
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
			window.location.reload();
			return;
		}
	});

	onSocket('set_question_number', (data: SetQuestionNumber) => {
		solution = undefined;
		restart();
		question = data.question;
		question_translation = data.question_translations
		question_index = data.question_index;
		time_left = data.time_left;
		answer_results = undefined;
	});

	onSocket('start_game', () => {
		gameMeta.started = true;
	});

	onSocket('question_results', (data: AnswerReturnData[], question_index?: number) => {
		restart();
		accumulate_scores(data, question_index);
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
		window.alert('You got kicked');
		preventReload = false;
		game_pin = '';
		username = '';
		Cookies.remove('joined_game');
		Cookies.set('kicked', 'value', { expires: 1 });
		window.location.reload();
	});
	onSocket('final_results', (data) => {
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
		socket.emit('leave_game');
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
		<header class="cq-shell flex flex-wrap justify-end gap-3 mb-4"><Appearance /></header>
	{/if}
	<div>
		{#if !gameMeta.started && gameData === undefined}
			<JoinGame bind:game_pin bind:game_mode bind:username message={join_message} />
		{:else if JSON.stringify(final_results) !== JSON.stringify([null])}
			<ShowEndScreen bind:data={scores} show_final_results={true} {username} />
		{:else if gameData !== undefined && question_index === ''}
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
						poll={question?.type === QuizQuestionType.VOTING}
						show_verdict={!question?.hide_results} />
				{/key}
			{/if}
		{/if}
	</div>
	{#if gameData !== undefined && !host_available && JSON.stringify(final_results) === JSON.stringify( [null] )}
		<div class="fixed bottom-0 left-0 right-0 z-50 bg-black/80 text-white p-3">
			<p class="text-center mb-2">{$t('play_page.host_left')}</p>
			{#if !confirming_leave}
				<div class="flex justify-center">
					<GrayButton onclick={() => (confirming_leave = true)}
						>{$t('words.leave_game')}</GrayButton
					>
				</div>
			{:else}
				<div class="flex justify-center items-center gap-3">
					<span>{$t('play_page.leave_confirm')}</span>
					<GrayButton onclick={leave_game}>{$t('words.leave_game')}</GrayButton>
					<GrayButton onclick={() => (confirming_leave = false)}
						>{$t('words.stay')}</GrayButton
					>
				</div>
			{/if}
		</div>
	{/if}
</div>
{#if available_languages && gameData !== undefined && JSON.stringify(final_results) === JSON.stringify( [null] )}
	<div class="cq-shell mt-4 pb-4 text-end">
		<select bind:value={selected_language} aria-label="Question language" class="cq-input">
			<option value={default_language}>{default_language}</option>
			{#each available_languages as lng}
				<option value={lng}>{lng}</option>
			{/each}
		</select>
	</div>
{/if}
