<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import type { Question } from '$lib/quiz_types';
    import { QuizQuestionType } from '$lib/quiz_types';
    import QuestionTab from './question_tab_dropdown.svelte';
    import { getLocalization } from '$lib/i18n';

    let { questions, answers }: {
        questions: Question[];
        answers: { username: string; answer: string; right: boolean; time_taken: number; score: number }[][];
    } = $props();
    const { t } = getLocalization();
</script>

<div class="grid min-w-0 gap-3">
    {#each questions as question, index}
        {@const responses = answers[index] ?? []}
        <details class="cq-card min-w-0 p-4">
            <summary class="cursor-pointer py-1">
                <span class="font-semibold">{index + 1}. {question.question.replace(/<[^>]*>/g, '')}</span>
            </summary>
            <div class="grid gap-3 pt-2">
                <div class="cq-muted flex flex-wrap gap-x-4 gap-y-1 text-sm">
                    <span>{responses.length} responses</span>
                    {#if question.type !== QuizQuestionType.VOTING && responses.length}
                        <span>{$t('result_page.average_score', { average_score: Math.round(responses.reduce((sum, answer) => sum + (Number(answer.score) || 0), 0) / responses.length) })}</span>
                        <span>{$t('result_page.correct_answer', { count: responses.filter((answer) => answer.right).length })}</span>
                    {/if}
                    {#if question.score_multiplier && question.score_multiplier !== 1}<span>×{question.score_multiplier} points</span>{/if}
                </div>
                <QuestionTab {question} answers={responses} />
            </div>
        </details>
    {:else}
        <p class="cq-card p-4">There are no questions in this result.</p>
    {/each}
</div>
