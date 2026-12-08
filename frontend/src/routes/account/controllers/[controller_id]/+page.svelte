<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { onMount, untrack } from 'svelte';
    import Cookies from 'js-cookie';
    import { getLocalization } from '$lib/i18n';
    import type { PageData } from './$types';

    let { data }: { data: PageData } = $props();
    const { t } = getLocalization();
    let name = $state(untrack(() => data.controller.name));
    let player_name = $state(untrack(() => data.controller.player_name));
    let wanted = $state(untrack(() => data.controller.wanted_os_version));
    let latest = $state('');
    let saving = $state(false);
    let checking = $state(false);
    let updating = $state(false);
    let name_error = $state('');
    let name_status = $state('');
    let version_error = $state('');
    let update_error = $state('');
    let update_status = $state('');
    const abort = new AbortController();

    async function save_names(event: SubmitEvent) {
        event.preventDefault();
        if (saving || !name.trim() || !player_name.trim()) return;
        saving = true;
        name_error = '';
        name_status = '';
        try {
            const response = await fetch('/api/v1/box-controller/web/modify', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: data.controller.id, name: name.trim(), player_name: player_name.trim() })
            });
            if (!response.ok) throw new Error();
            name_status = 'Controller details saved.';
        } catch {
            name_error = 'Could not save the controller details. Try again.';
        } finally {
            saving = false;
        }
    }

    async function check_version() {
        if (checking) return;
        checking = true;
        version_error = '';
        try {
            const cached = Cookies.get('latest_cqc_version');
            if (cached) {
                latest = cached;
                return;
            }
            const response = await fetch('https://api.github.com/repos/mawoka-myblock/ClassQuizController/releases', { signal: abort.signal });
            if (!response.ok) throw new Error();
            latest = (await response.json())[0].tag_name.replace(/^v/, '');
            Cookies.set('latest_cqc_version', latest, { expires: 1 / 24 });
        } catch {
            if (!abort.signal.aborted) version_error = 'Could not check for firmware updates.';
        } finally {
            checking = false;
        }
    }

    async function schedule_update() {
        const current = data.controller.os_version;
        if (updating || !current || !latest || current === latest) return;
        const cancelling = wanted === latest;
        const version = cancelling ? current : latest;
        updating = true;
        update_error = '';
        update_status = '';
        try {
            const response = await fetch('/api/v1/box-controller/web/set_update', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: data.controller.id, version })
            });
            if (!response.ok) throw new Error();
            wanted = version;
            update_status = cancelling ? 'Firmware update cancelled.' : 'Firmware update requested.';
        } catch {
            update_error = 'Could not change the firmware update. Try again.';
        } finally {
            updating = false;
        }
    }

    onMount(() => {
        void check_version();
        return () => abort.abort();
    });
</script>

<section class="cq-wrap grid max-w-2xl gap-4 p-3 sm:p-5">
    <a class="cq-button cq-secondary justify-self-start" href="/account/controllers">Back to controllers</a>
    <h1 class="cq-workspace-title">{data.controller.name}</h1>
    <form class="cq-card grid gap-3 p-4" onsubmit={save_names}>
        <h2 class="text-xl font-semibold">Controller details</h2>
        <label class="grid gap-1">{$t('controllers.controller_name')}<input class="cq-input" required bind:value={name} disabled={saving} /></label>
        <label class="grid gap-1">{$t('controllers.player_name')}<input class="cq-input" required bind:value={player_name} disabled={saving} /></label>
        {#if name_error}<p class="cq-error" role="alert">{name_error}</p>{/if}
        {#if name_status}<p class="cq-success" role="status">{name_status}</p>{/if}
        <button class="cq-button cq-primary justify-self-start" disabled={saving || !name.trim() || !player_name.trim()}>{saving ? 'Saving…' : 'Save details'}</button>
    </form>
    <section class="cq-card grid gap-3 p-4">
        <h2 class="text-xl font-semibold">Firmware</h2>
        <p>Installed version {data.controller.os_version ?? $t('words.unknown')}</p>
        {#if checking}<p role="status">Checking for updates…</p>{/if}
        {#if version_error}
            <p class="cq-error" role="alert">{version_error}</p>
            <button class="cq-button cq-secondary justify-self-start" onclick={check_version}>Check again</button>
        {/if}
        {#if latest}<p>Latest version {latest}</p>{/if}
        {#if latest && !data.controller.os_version}
            <p>Pair your controller to check whether it needs an update.</p>
        {:else if latest === data.controller.os_version}
            <p>{$t('controllers.already_latest_version')}</p>
        {:else if latest && data.controller.os_version}
            <button class="cq-button cq-secondary justify-self-start" disabled={updating} onclick={schedule_update}>{updating ? 'Saving…' : wanted === latest ? $t('controllers.cancel_update') : 'Request firmware update'}</button>
        {/if}
        {#if update_error}<p class="cq-error" role="alert">{update_error}</p>{/if}
        {#if update_status}<p class="cq-success" role="status">{update_status}</p>{/if}
    </section>
</section>
