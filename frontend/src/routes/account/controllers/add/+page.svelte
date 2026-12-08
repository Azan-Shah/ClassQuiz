<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { goto } from '$app/navigation';
    import { untrack } from 'svelte';
    import type { PageData } from './$types';

    let { data }: { data: PageData } = $props();
    let player_name = $state(untrack(() => data.username) ?? '');
    let name = $state('');
    let submitting = $state(false);
    let error = $state('');

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting || !name.trim() || !player_name.trim()) return;
        submitting = true;
        error = '';
        try {
            const response = await fetch('/api/v1/box-controller/web/setup', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: name.trim(), player_name: player_name.trim() })
            });
            if (!response.ok) throw new Error();
            const { id, code } = await response.json();
            await goto('/account/controllers/add/wait?' + new URLSearchParams({ id, code }));
        } catch {
            error = 'Could not start pairing. Try again.';
        } finally {
            submitting = false;
        }
    }
</script>

<section class="grid max-w-xl gap-4 p-3 sm:p-5">
    <a href="/account/controllers" class="cq-button cq-secondary justify-self-start">Back to controllers</a>
    <form onsubmit={submit} class="cq-card cq-wrap grid gap-4 p-4">
        <h1 class="cq-workspace-title">Add a controller</h1>
        <label class="grid gap-1">Controller name<input class="cq-input" required bind:value={name} /></label>
        <label class="grid gap-1">Player name<input class="cq-input" required bind:value={player_name} /></label>
        <p class="cq-muted">The player name appears in games played with this controller.</p>
        {#if error}<p class="cq-error" role="alert">{error}</p>{/if}
        <div class="flex flex-wrap items-center gap-3">
            <button class="cq-button cq-primary" disabled={submitting || !name.trim() || !player_name.trim()}>{submitting ? 'Creating pairing code…' : 'Get pairing code'}</button>
            <a href="/docs/classquizcontroller" class="cq-button cq-secondary">Setup guide</a>
        </div>
    </form>
</section>
