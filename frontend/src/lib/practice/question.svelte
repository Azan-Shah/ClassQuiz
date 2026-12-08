<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import type { Answer, Question, RangeQuizAnswer } from '$lib/quiz_types';
    import { QuizQuestionType } from '$lib/quiz_types';
    import { onMount, untrack } from 'svelte';
    import Spinner from '$lib/Spinner.svelte';
    import MediaComponent from '$lib/editor/MediaComponent.svelte';
    type PracticeAnswer = Answer & { case_sensitive?: boolean };

    let { question, selected_language, translations }: {
        question: Question;
        selected_language?: string;
        translations?: Record<string, Question>;
    } = $props();

    const type = untrack(() => question.type ?? QuizQuestionType.ABCD);
    const range = $derived(type === QuizQuestionType.RANGE ? question.answers as RangeQuizAnswer : undefined);
    const localized = $derived(selected_language ? translations?.[selected_language] : undefined);
    const answers = $derived(Array.isArray(question.answers) ? question.answers as PracticeAnswer[] : []);
    const display = $derived(localized && Array.isArray(localized.answers) ? localized.answers as PracticeAnswer[] : answers);
    const correct = $derived(answers.flatMap((answer, index) => answer.right ? [index] : []));
    let selection = $state<number[]>([]);
    let order = $state<number[]>([]);
    let text = $state('');
    let value = $state(0);
    let remaining = $state(untrack(() => Math.max(0, Number(question.time) || 0)));
    let submitted = $state(false);
    const closed = $derived(submitted || !remaining);

    onMount(() => {
        if (range) value = Math.round((range.min + range.max) / 2);
        if (type === QuizQuestionType.ORDER) {
            const indices = answers.map((_, index) => index);
            for (let index = indices.length - 1; index > 0; index--) {
                const other = Math.floor(Math.random() * (index + 1));
                [indices[index], indices[other]] = [indices[other], indices[index]];
            }
            order = indices;
        }
        if (type === QuizQuestionType.SLIDE) return;
        const end = Date.now() + remaining * 1000;
        const timer = setInterval(() => {
            if (closed) clearInterval(timer);
            else remaining = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        }, 250);
        return () => clearInterval(timer);
    });

    function choose(index: number) {
        if (type === QuizQuestionType.CHECK) {
            selection = selection.includes(index) ? selection.filter((choice) => choice !== index) : [...selection, index];
        } else {
            selection = [index];
            submitted = true;
        }
    }

    function move(index: number, target: number) {
        const next = [...order];
        [next[index], next[target]] = [next[target], next[index]];
        order = next;
    }

    const passed = $derived.by(() => {
        if (type === QuizQuestionType.ABCD || type === QuizQuestionType.CHECK)
            return selection.length === correct.length && correct.every((index) => selection.includes(index));
        if (type === QuizQuestionType.RANGE && range)
            return value >= range.min_correct && value <= range.max_correct;
        if (type === QuizQuestionType.ORDER)
            return order.every((answer, index) => index === answer);
        if (type === QuizQuestionType.TEXT)
            return display.some((answer) => answer.case_sensitive ? answer.answer === text : answer.answer.toLowerCase() === text.toLowerCase());
        return false;
    });
</script>

<div class="cq-slide cq-wrap grid gap-3">
    <h1 class="cq-slide-title">{@html localized?.question ?? question.question}</h1>
    {#if question.image}
        <MediaComponent src={question.image} css_classes="max-h-[40vh] max-w-full object-contain mx-auto" />
    {/if}
    {#if type !== QuizQuestionType.SLIDE && !closed}
        <p class="cq-muted cq-numeric">Time left {remaining}s</p>
    {/if}
    {#if type === QuizQuestionType.ABCD || type === QuizQuestionType.CHECK || type === QuizQuestionType.VOTING}
        {#if !closed}
            <div class="grid gap-2">
                {#each display as answer, index}
                    <button class="cq-answer cq-wrap text-start" type="button"
                        aria-pressed={type === QuizQuestionType.CHECK ? selection.includes(index) : undefined}
                        onclick={() => choose(index)}>
                        <span>{answer.answer}</span>
                        {#if type === QuizQuestionType.CHECK && selection.includes(index)}<strong>Selected</strong>{/if}
                    </button>
                {/each}
            </div>
            {#if type === QuizQuestionType.CHECK}
                <button class="cq-button cq-primary justify-self-start" type="button" disabled={!selection.length} onclick={() => submitted = true}>Submit choices</button>
            {/if}
        {/if}
    {:else if range && !closed}
        <label class="grid gap-2">Your answer ({value})
            <input type="range" min={range.min} max={range.max} step="1" bind:value />
        </label>
        <div class="flex justify-between cq-muted"><span>{range.min}</span><span>{range.max}</span></div>
        <button class="cq-button cq-primary justify-self-start" type="button" onclick={() => submitted = true}>Submit answer</button>
    {:else if type === QuizQuestionType.TEXT && !closed}
        <form class="grid gap-2" onsubmit={(event) => { event.preventDefault(); if (text.trim()) submitted = true; }}>
            <label class="grid gap-1">Your answer <input type="text" class="cq-input w-full" bind:value={text} /></label>
            <button class="cq-button cq-primary justify-self-start" type="submit" disabled={!text.trim()}>Submit answer</button>
        </form>
    {:else if type === QuizQuestionType.ORDER && !closed}
        <ol class="grid gap-2">
            {#each order as answer, index (answer)}
                <li class="cq-card cq-wrap p-3 flex flex-wrap justify-between items-center gap-2">
                    <span>{index + 1}. {display[answer]?.answer}</span>
                    <div class="flex flex-wrap gap-2">
                        <button type="button" class="cq-button cq-secondary" aria-label="Move item {index + 1} earlier"
                            disabled={index === 0} onclick={() => move(index, index - 1)}>↑</button>
                        <button type="button" class="cq-button cq-secondary" aria-label="Move item {index + 1} later"
                            disabled={index === order.length - 1} onclick={() => move(index, index + 1)}>↓</button>
                    </div>
                </li>
            {/each}
        </ol>
        <button class="cq-button cq-primary justify-self-start" type="button" disabled={!order.length} onclick={() => submitted = true}>Submit order</button>
    {:else if type === QuizQuestionType.SLIDE}
        {#await import('$lib/play/admin/slide.svelte')}
            <Spinner my_20={false} />
        {:then component}
            <component.default {question} />
        {/await}
    {/if}
    {#if closed && type !== QuizQuestionType.SLIDE}
        <div class="cq-card cq-wrap grid gap-2 p-3">
            <p role="status" class="font-bold">{!submitted ? 'Time is up. No answer submitted.' : type === QuizQuestionType.VOTING ? 'Vote recorded.' : passed ? 'Correct' : 'Incorrect'}</p>
            {#if submitted}
                <div><strong>Your answer</strong>
                    {#if type === QuizQuestionType.RANGE}<p>{value}</p>
                    {:else if type === QuizQuestionType.TEXT}<p>{text}</p>
                    {:else if type === QuizQuestionType.ORDER}<ol class="list-decimal pl-6">{#each order as index}<li>{display[index]?.answer}</li>{/each}</ol>
                    {:else}<ul>{#each selection as index}<li>{display[index]?.answer}</li>{/each}</ul>
                    {/if}
                </div>
            {/if}
            {#if type === QuizQuestionType.VOTING}<p>Polls have no correct answer.</p>
            {:else if range}<p><strong>Correct range</strong> {range.min_correct}–{range.max_correct}</p>
            {:else if type === QuizQuestionType.ORDER}
                <div><strong>Correct order</strong><ol class="list-decimal pl-6">{#each display as answer}<li>{answer.answer}</li>{/each}</ol></div>
            {:else}
                <div><strong>{type === QuizQuestionType.TEXT ? 'Accepted answers' : 'Correct answers'}</strong>
                    <ul>{#each (type === QuizQuestionType.TEXT ? display : correct.map((index) => display[index]).filter(Boolean)) as answer}<li>{answer.answer}</li>{/each}</ul>
                </div>
            {/if}
        </div>
    {/if}
</div>
