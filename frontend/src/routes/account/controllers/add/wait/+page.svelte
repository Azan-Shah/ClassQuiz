<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { onMount } from 'svelte';
    import CodeDisplay from '$lib/components/controller/code.svelte';
    import type { PageData } from './$types';

    let { data }: { data: PageData } = $props();
    let connected = $state(false);
    let failed = $state(false);
    let checking = $state(false);
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();

    async function check() {
        if (checking || connected || controller.signal.aborted) return;
        clearTimeout(timer);
        checking = true;
        failed = false;
        try {
            const response = await fetch('/api/v1/box-controller/web/controller?' + new URLSearchParams({ id: data.id }), { signal: controller.signal });
            if (!response.ok) throw new Error();
            connected = Boolean((await response.json()).first_seen);
        } catch {
            if (!controller.signal.aborted) failed = true;
        } finally {
            checking = false;
            if (!connected && !failed && !controller.signal.aborted) timer = setTimeout(check, 5000);
        }
    }

    onMount(() => {
        void check();
        return () => {
            clearTimeout(timer);
            controller.abort();
        };
    });
</script>

<section class="cq-wrap grid max-w-xl gap-4 p-3 sm:p-5">
    <a class="cq-button cq-secondary justify-self-start" href="/account/controllers">Back to controllers</a>
    <div class="cq-card grid gap-4 p-4">
        <h1 class="cq-workspace-title">Pair your controller</h1>
        {#if connected}
            <p class="cq-success" role="status">Controller connected.</p>
            <a class="cq-button cq-primary justify-self-start" href="/account/controllers/{data.id}">Manage controller</a>
        {:else}
            <p>Enter the sequence on your controller. Uppercase means hold, lowercase means press briefly.</p>
            <CodeDisplay code={data.code} />
            {#if failed}
                <p class="cq-error" role="alert">Could not check the connection.</p>
                <button class="cq-button cq-secondary justify-self-start" onclick={check}>Check again</button>
            {:else}
                <p aria-busy={checking} role="status">Waiting for your controller to connect…</p>
            {/if}
        {/if}
    </div>
</section>
