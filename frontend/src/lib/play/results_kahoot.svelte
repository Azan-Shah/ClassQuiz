<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import type { AnswerReturnData } from '$lib/quiz_types';
	import ParticipantLeaderboard from './participant_leaderboard.svelte';
	import type { Standing } from './participant-ranking';

	interface Props {
		previous: Standing[];
		current: Standing[];
		question_results: AnswerReturnData[];
		username: string;
		poll: boolean;
		hidden: boolean;
	}

	let { previous, current, question_results, username, poll, hidden }: Props = $props();
	const { t } = getLocalization();
	let own_response = $derived(question_results.find((answer) => answer.username === username));
	let standing = $derived(current.find((player) => player.name === username));
	let previous_standing = $derived(previous.find((player) => player.name === username));
	let places_gained = $derived(
		standing && previous_standing ? previous_standing.place - standing.place : 0
	);
</script>

<section class="cq-slide grid max-w-[52rem] gap-5" aria-labelledby="round-result-heading">
	{#if poll || hidden}
		<h1 id="round-result-heading" class="cq-slide-title">
			{$t(
				own_response
					? 'play_page.response_recorded'
					: poll
						? 'play_page.voting_closed'
						: 'play_page.round_closed'
			)}
		</h1>
	{:else}
		<div
			class="grid gap-4 {current.length ? 'md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]' : ''}"
		>
			<div
				class="cq-card grid content-center justify-items-start gap-2 p-4 sm:p-5"
				style:background="var(--cq-tint)"
			>
				<p
					class="cq-status"
					class:cq-success={own_response?.right}
					class:cq-error={own_response && !own_response.right}
				>
					{$t(
						own_response?.right
							? 'play_page.correct_answer'
							: own_response
								? 'play_page.incorrect_answer'
								: 'play_page.no_answer'
					)}
				</p>
				<h1 id="round-result-heading" class="text-lg font-bold">
					{$t('play_page.score_heading')}
				</h1>
				<p class="cq-numeric text-5xl font-bold">{standing?.score ?? 0}</p>
				<p class="cq-muted cq-numeric">
					{$t('play_page.round_points', { score: own_response?.score ?? 0 })}
				</p>
				{#if standing}
					<div class="mt-2 flex flex-wrap items-center gap-2">
						<span class="cq-status"
							>{$t('play_page.placement', { place: standing.place })}</span
						>
						{#if places_gained > 0}
							<span class="cq-success text-sm font-semibold">
								{$t('play_page.rank_up', { count: places_gained })}
							</span>
						{:else if places_gained < 0}
							<span class="cq-muted text-sm">
								{$t('play_page.rank_down', { count: -places_gained })}
							</span>
						{/if}
					</div>
				{/if}
			</div>
			{#if current.length}
				<ParticipantLeaderboard {previous} {current} {username} />
			{:else}
				<p class="cq-muted">{$t('play_page.no_points_earned')}</p>
			{/if}
		</div>
	{/if}
	<p class="cq-muted" role="status">{$t('play_page.waiting_for_next_slide')}</p>
</section>
