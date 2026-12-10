<!-- SPDX-License-Identifier: MPL-2.0 -->

<script lang="ts">
	import { onMount } from 'svelte';
	import { flip } from 'svelte/animate';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';
	import { getLocalization } from '$lib/i18n';
	import type { Standing } from './participant-ranking';

	interface Props {
		previous: Standing[];
		current: Standing[];
		username: string;
	}

	let { previous, current, username }: Props = $props();
	const { t } = getLocalization();
	let reveal = $state(false);
	let leaders = $derived(
		(reveal || prefersReducedMotion.current || !previous.length ? current : previous).slice(
			0,
			5
		)
	);

	onMount(() => {
		if (prefersReducedMotion.current || !previous.length) {
			reveal = true;
			return;
		}
		const timer = window.setTimeout(() => (reveal = true), 180);
		return () => window.clearTimeout(timer);
	});
</script>

<div class="grid min-w-0 content-start gap-2">
	<h2 id="round-leaderboard" class="text-lg font-bold">{$t('play_page.leaderboard')}</h2>
	<ol class="grid gap-2" aria-labelledby="round-leaderboard">
		{#each leaders as player (player.name)}
			<li
				class="cq-answer min-w-0"
				style:border-color={player.name === username ? 'var(--cq-accent)' : undefined}
				style:background={player.name === username ? 'var(--cq-tint)' : undefined}
				aria-current={player.name === username ? 'true' : undefined}
				animate:flip={{ duration: prefersReducedMotion.current ? 0 : 420 }}
				in:fly|global={{
					y: prefersReducedMotion.current ? 0 : 26,
					duration: prefersReducedMotion.current ? 0 : 260
				}}
			>
				<span class="cq-answer-key cq-numeric">{player.place}</span>
				<span class="cq-wrap grow font-semibold">
					{player.name}
					{#if player.name === username}
						<span class="cq-muted text-sm font-normal">({$t('play_page.you')})</span>
					{/if}
				</span>
				<span class="cq-numeric shrink-0 font-bold">{player.score}</span>
			</li>
		{/each}
	</ol>
</div>
