<script lang="ts">
	import { onDestroy } from 'svelte';
	import type { Memory } from '$lib/quiztivity/types';
	let { data }: { data: Memory } = $props();

	function shuffled(input: Memory) {
		const entries = input.cards.flatMap((pair, group) => pair.map((card, position) => ({ ...card, group, key: `${group}:${position}` })));
		for (let index = entries.length - 1; index > 0; index -= 1) {
			const swap = Math.floor(Math.random() * (index + 1));
			[entries[index], entries[swap]] = [entries[swap], entries[index]];
		}
		return entries;
	}

	const cards = shuffled(data);
	let found = $state<string[]>([]);
	let revealed = $state<number[]>([]);
	let attempts = $state(0);
	let message = $state('');
	let reset: ReturnType<typeof setTimeout>;
	onDestroy(() => clearTimeout(reset));

	function flip(index: number) {
		if (revealed.includes(index) || revealed.length === 2 || found.includes(cards[index].key)) return;
		revealed = [...revealed, index];
		if (revealed.length !== 2) return;
		attempts += 1;
		const pair = revealed.map((position) => cards[position]);
		if (pair[0].group === pair[1].group) {
			found = [...found, ...pair.map((card) => card.key)];
			message = found.length === cards.length ? 'All pairs matched.' : 'Pair matched.';
			revealed = [];
		} else {
			message = 'Try another pair.';
			reset = setTimeout(() => (revealed = []), 700);
		}
	}
</script>
<div class="grid gap-3">
	<p class="cq-muted" role="status">Attempts {attempts}. {message}</p>
	<div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
		{#each cards as card, index (card.key)}
			{@const matched = found.includes(card.key)}
			{@const open = matched || revealed.includes(index)}
			<button class="cq-answer cq-wrap min-h-24" type="button" aria-pressed={open}
				aria-label={open ? undefined : 'Reveal card ' + (index + 1)}
				disabled={open || revealed.length === 2} onclick={() => flip(index)}>
				{#if open}
					<span>{card.text ?? (card.image ? 'Image card' : 'Empty card')}{matched ? ' · Matched' : ''}</span>
				{:else}<span>Card {index + 1}</span>{/if}
			</button>
		{:else}<p class="cq-muted">There are no pairs to match.</p>{/each}
	</div>
</div>
