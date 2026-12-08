<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { QuizQuestionType, type Answer, type Question } from '$lib/quiz_types';
	import { answer_palette } from '$lib/play/answer-palette';

	interface Props {
		question: Question;
		data?: { answer: string }[];
		counts?: Record<string, number>;
		localized?: Question;
		selected_language?: string;
		translations?: Record<string, Question>;
	}

	let { question, data, counts, localized, selected_language, translations }: Props = $props();
	let labels = $derived(
		(localized ?? (selected_language ? translations?.[selected_language] : undefined))
			?.answers as Answer[] | undefined
	);
	let tallies = $derived(
		counts ??
			Object.fromEntries(
				(data ?? []).reduce((result, { answer }) => {
					result.set(answer, (result.get(answer) ?? 0) + 1);
					return result;
				}, new Map<string, number>())
			)
	);
	let total = $derived(Object.values(tallies).reduce((sum, count) => sum + count, 0));
	let answers = $derived(Array.isArray(question.answers) ? (question.answers as Answer[]) : []);
</script>

<div class="grid gap-4" aria-label="Response distribution">
	{#each answers as answer, index}
		{@const count = Object.hasOwn(tallies, answer.answer) ? tallies[answer.answer] : 0}
		{@const percent = total ? Math.round((count / total) * 100) : 0}
		<div class="grid gap-1.5">
			<div class="flex justify-between items-baseline gap-4">
				<span class="min-w-0 font-semibold break-words"
					>{labels?.[index]?.answer ?? answer.answer}
					{#if data && question.type === QuizQuestionType.ABCD && answer.right}<span
							style:color="var(--cq-success)"
						>
							· Correct</span
						>{/if}
				</span>
				<span class="cq-numeric cq-muted text-sm shrink-0">{count} · {percent}%</span>
			</div>
			<div class="bar-track" aria-hidden="true">
				<span
					style:width={`${percent}%`}
					style:background-color={answer.color ||
						answer_palette[index % answer_palette.length]}
				></span>
			</div>
		</div>
	{/each}
</div>

<style>
	.bar-track {
		min-height: 0.95rem;
		overflow: hidden;
		background: var(--cq-secondary);
		border-radius: 6px;
	}
	.bar-track span {
		display: block;
		min-height: inherit;
		border-radius: inherit;
		transition: width 0.35s ease;
	}
</style>
