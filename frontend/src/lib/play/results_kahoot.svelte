<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { AnswerReturnData } from '$lib/quiz_types';

	interface Props {
		scores: Record<string, number>;
		question_results: AnswerReturnData[];
		username: string;
		poll?: boolean;
		show_verdict?: boolean;
	}

	let { scores, question_results, username, poll = false, show_verdict = true }: Props = $props();
	let own_response = $derived(question_results.find((answer) => answer.username === username));
</script>

<section class="cq-slide round-result">
	{#if poll}
		<h1 class="cq-slide-title">{own_response ? 'Response recorded' : 'Voting closed'}</h1>
	{:else}
		{#if show_verdict}
			{#if own_response?.right}
				<p class="cq-status result-verdict correct">Correct answer</p>
			{:else if own_response}
				<p class="cq-status result-verdict incorrect">Incorrect answer</p>
			{:else}
				<p class="cq-status result-verdict">No answer submitted</p>
			{/if}
		{/if}
		<h1 class="cq-slide-title">Your score</h1>
		<p class="cq-numeric text-5xl font-bold">{scores[username] ?? 0}</p>
		<p class="cq-status">+{own_response?.score ?? 0} points this round</p>
	{/if}
	<p class="cq-muted" role="status">Waiting for the next slide</p>
</section>

<style>
	.round-result {
		max-width: 52rem;
		display: grid;
		gap: 1rem;
		justify-items: center;
		text-align: center;
	}
	.correct {
		color: var(--cq-success);
	}
	.incorrect {
		color: var(--cq-danger);
	}
</style>
