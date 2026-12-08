<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { fly } from 'svelte/transition';
	import { getLocalization } from '$lib/i18n';

	interface Props {
		data: Record<string, number>;
		username?: string;
		show_final_results: boolean;
	}

	let { data = $bindable(), username, show_final_results }: Props = $props();
	const { t } = getLocalization();
	let names = $derived(Object.keys(data).sort((a, b) => Number(data[b]) - Number(data[a])));
	let reduced_motion = $state(false);
	onMount(() => {
		reduced_motion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
	});
</script>

{#if show_final_results}
	<section class="cq-slide" aria-labelledby="final-heading">
		<h1 id="final-heading" class="cq-slide-title mb-5">Final leaderboard</h1>
		{#if names.length}
			<ol class="grid gap-2">
				{#each names.slice(0, 5) as player, index (player)}
					<li
						class="cq-answer"
						style:background={index === 0 ? 'var(--cq-tint)' : undefined}
						in:fly={{
							y: reduced_motion ? 0 : 10,
							duration: reduced_motion ? 0 : 200,
							delay: reduced_motion ? 0 : index * 45
						}}
					>
						<span class="cq-answer-key cq-numeric">{index + 1}</span>
						<span class="grow font-semibold">{player}</span>
						<span class="cq-numeric shrink-0 font-bold">{data[player]}</span>
					</li>
				{/each}
			</ol>
		{:else}<p class="cq-muted">No scores were recorded.</p>{/if}
		{#if username && Object.hasOwn(data, username)}
			<div class="flex flex-wrap gap-2 mt-5">
				<span class="cq-status"
					>{$t('play_page.your_score', { score: data[username] })}</span
				>
				<span class="cq-status"
					>{$t('play_page.your_place', { place: names.indexOf(username) + 1 })}</span
				>
			</div>
		{/if}
	</section>
{/if}
