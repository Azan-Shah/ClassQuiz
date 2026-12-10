<!-- SPDX-License-Identifier: MPL-2.0 -->

<script lang="ts">
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';
	import { getLocalization } from '$lib/i18n';
	import type { Standing } from './participant-ranking';

	interface Props {
		standings: Standing[];
		username: string;
	}

	let { standings, username }: Props = $props();
	const { t } = getLocalization();
	const podium_heights = ['min-h-44', 'min-h-36', 'min-h-28'];
	const podium_cells = [
		'row-start-1 col-start-2',
		'row-start-1 col-start-1',
		'row-start-1 col-start-3'
	];
	let podium = $derived(standings.slice(0, 3));
	let remaining_leaders = $derived(standings.slice(3, 5));
	let own_place = $derived(standings.find((player) => player.name === username));
</script>

<section class="cq-slide grid max-w-[52rem] gap-5" aria-labelledby="participant-final">
	<h1 id="participant-final" class="cq-slide-title text-center">
		{$t('play_page.final_leaderboard')}
	</h1>
	{#if podium.length}
		<ol
			class="grid grid-flow-col auto-cols-fr items-end gap-2 sm:gap-4"
			aria-label={$t('play_page.podium')}
		>
			{#each podium as player (player.name)}
				<li
					class={[
						'cq-card grid min-w-0 content-start justify-items-center gap-2 p-2 text-center sm:p-4',
						podium_heights[player.place - 1],
						podium.length === 3 && podium_cells[player.place - 1]
					]}
					style:background={player.place === 1 ? 'var(--cq-tint)' : 'var(--cq-secondary)'}
					style:border-color={player.place === 1 ? 'var(--cq-accent)' : undefined}
					aria-current={player.name === username ? 'true' : undefined}
					in:fly|global={{
						y: prefersReducedMotion.current ? 0 : 48,
						duration: prefersReducedMotion.current ? 0 : 400,
						delay: prefersReducedMotion.current
							? 0
							: (podium.length - player.place) * 130
					}}
				>
					<span
						class="cq-answer-key cq-numeric"
						style:--option-color={player.place === 1 ? 'var(--cq-accent)' : undefined}
						style:--option-ink={player.place === 1 ? 'var(--cq-on-accent)' : undefined}
						>{player.place}</span
					>
					<span class="cq-wrap max-w-full font-bold">{player.name}</span>
					<span class="cq-numeric text-sm font-semibold">
						{$t('play_page.points_total', { score: player.score })}
					</span>
				</li>
			{/each}
		</ol>
		{#if remaining_leaders.length}
			<ol start="4" class="grid gap-2" aria-label={$t('play_page.remaining_leaders')}>
				{#each remaining_leaders as player (player.name)}
					<li
						class="cq-answer"
						aria-current={player.name === username ? 'true' : undefined}
					>
						<span class="cq-answer-key cq-numeric">{player.place}</span>
						<span class="cq-wrap grow font-semibold">{player.name}</span>
						<span class="cq-numeric shrink-0 font-bold">{player.score}</span>
					</li>
				{/each}
			</ol>
		{/if}
	{:else}
		<p class="cq-muted text-center">{$t('play_page.no_final_points')}</p>
	{/if}

	<div class="cq-card flex flex-wrap items-center justify-between gap-2 p-3">
		<span class="cq-numeric font-bold">
			{$t('play_page.your_score', { score: own_place?.score ?? 0 })}
		</span>
		{#if own_place}
			<span class="cq-status">{$t('play_page.placement', { place: own_place.place })}</span>
		{/if}
	</div>
</section>
