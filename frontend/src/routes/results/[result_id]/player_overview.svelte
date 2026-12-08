<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { getLocalization } from '$lib/i18n';

    let { scores, custom_field, answers }: {
        scores: Record<string, string | number>;
        custom_field: Record<string, string>;
        answers: { username: string; right: boolean }[][];
    } = $props();
    const { t } = getLocalization();
    const usernames = $derived(Object.keys(scores).sort((a, b) => Number(scores[b]) - Number(scores[a])));
    const correct = $derived.by(() => {
        const totals = new Map<string, number>();
        for (const answer of answers.flat()) {
            if (answer.right) totals.set(answer.username, (totals.get(answer.username) ?? 0) + 1);
        }
        return totals;
    });
    const show_custom_field = $derived(Object.keys(custom_field).length > 0);
</script>

{#if usernames.length}
    <div class="cq-card cq-table-wrap cq-wrap" role="region" tabindex="0" aria-label="Player scores">
        <table class="w-full text-left">
            <thead><tr class="border-b">
                <th scope="col" class="p-2">{$t('result_page.player_name')}</th>
                <th scope="col" class="p-2">{$t('result_page.player_correct_questions')}</th>
                <th scope="col" class="p-2">{$t('result_page.player_score')}</th>
                {#if show_custom_field}<th scope="col" class="p-2">{$t('result_page.custom_field')}</th>{/if}
            </tr></thead>
            <tbody>
                {#each usernames as username (username)}
                    <tr class="border-b last:border-0">
                        <th scope="row" class="p-2">{username}</th>
                        <td class="p-2">{correct.get(username) ?? 0}</td>
                        <td class="p-2">{scores[username]}</td>
                        {#if show_custom_field}<td class="p-2">{custom_field[username] || '—'}</td>{/if}
                    </tr>
                {/each}
            </tbody>
        </table>
    </div>
{:else}
    <p class="cq-card p-4">There were no players in this session.</p>
{/if}
