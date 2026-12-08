<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { invalidateAll } from '$app/navigation';
    import { getLocalization } from '$lib/i18n';
    import type { PageData } from './$types';

    let { data }: { data: PageData } = $props();
    const { t } = getLocalization();
    let retrying = $state(false);
    async function retry() {
        retrying = true;
        try { await invalidateAll(); }
        finally { retrying = false; }
    }
</script>

<section class="cq-wrap grid min-w-0 gap-4 p-3 sm:p-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
        <h1 class="cq-workspace-title">Controllers</h1>
        <a class="cq-button cq-primary" href="/account/controllers/add">{$t('controllers.add_new_controller')}</a>
    </div>
    {#if data.failed}
        <p class="cq-error" role="alert">Could not load your controllers.</p>
        <button class="cq-button cq-secondary justify-self-start" disabled={retrying} onclick={retry}>{retrying ? 'Loading…' : 'Try again'}</button>
    {:else if data.controllers.length === 0}
        <p class="cq-card p-4">You haven’t added any controllers yet.</p>
    {:else}
        <ul class="grid min-w-0 gap-3 md:grid-cols-2">
            {#each data.controllers as device (device.id)}
                <li class="cq-card grid min-w-0 gap-3 p-4">
                    <h2 class="text-lg font-semibold">{device.name}</h2>
                    <dl class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2 text-sm">
                        <dt>{$t('controllers.player_name')}</dt><dd>{device.player_name}</dd>
                        <dt>{$t('controllers.first_seen')}</dt><dd>{device.first_seen ? new Date(device.first_seen).toLocaleString() : $t('words.never')}</dd>
                        <dt>{$t('controllers.last_seen')}</dt><dd>{device.last_seen ? new Date(device.last_seen).toLocaleString() : $t('words.never')}</dd>
                        <dt>{$t('words.version')}</dt><dd>{device.os_version ?? $t('words.unknown')}</dd>
                    </dl>
                    <a class="cq-button cq-secondary justify-self-start" aria-label="Manage {device.name}" href="/account/controllers/{device.id}">Manage controller</a>
                </li>
            {/each}
        </ul>
    {/if}
</section>
