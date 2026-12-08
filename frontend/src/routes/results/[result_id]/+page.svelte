<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import type { PageData } from './$types';
    import PlayerOverview from './player_overview.svelte';
    import QuestionOverview from './question_overview.svelte';
    import GeneralOverview from './general_overview.svelte';
    import { getLocalization } from '$lib/i18n';

    let { data }: { data: PageData } = $props();
    const { t } = getLocalization();
    const sections = ['overview', 'players', 'questions'] as const;
    let section: (typeof sections)[number] = $state('overview');
    const labels = $derived({
        overview: $t('words.overview'),
        players: $t('words.player_plural'),
        questions: $t('words.question_plural')
    });
</script>

<main class="cq-workspace cq-wrap grid gap-4">
    <a href="/results" class="cq-button cq-secondary justify-self-start">Back to results</a>
    <h1 class="cq-workspace-title">{data.results.title}</h1>
    <div class="flex flex-wrap gap-2" role="group" aria-label="Result sections">
        {#each sections as item}
            <button class="cq-button" class:cq-primary={section === item} class:cq-secondary={section !== item} aria-pressed={section === item} onclick={() => section = item}>{labels[item]}</button>
        {/each}
    </div>
    {#if section === 'overview'}
        <GeneralOverview scores={data.results.player_scores} timestamp={data.results.timestamp} />
    {:else if section === 'questions'}
        <QuestionOverview questions={data.results.questions} answers={data.results.answers} />
    {:else}
        <PlayerOverview custom_field={data.results.custom_field_data ?? {}} scores={data.results.player_scores} answers={data.results.answers} />
    {/if}
</main>
