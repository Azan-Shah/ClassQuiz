<script lang="ts">
	import type { Memory } from '$lib/quiztivity/types';
	let { data = $bindable() }: { data?: Memory } = $props();
	data ??= { cards: [] };
	let first = $state('');
	let second = $state('');

	function add() {
		if (!first.trim() || !second.trim() || !data) return;
		const id = crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
		data.cards.push([{ id, text: first.trim() }, { id, text: second.trim() }]);
		first = '';
		second = '';
	}

	function move(index: number, direction: number) {
		if (!data) return;
		const next = index + direction;
		if (next < 0 || next >= data.cards.length) return;
		[data.cards[index], data.cards[next]] = [data.cards[next], data.cards[index]];
	}
</script>
<div class="grid gap-3">
	<div class="grid gap-3 sm:grid-cols-2">
		<label class="grid gap-1">First card <textarea class="cq-input w-full" rows="2" bind:value={first}></textarea></label>
		<label class="grid gap-1">Matching card <textarea class="cq-input w-full" rows="2" bind:value={second}></textarea></label>
	</div>
	<button class="cq-button cq-primary justify-self-start" type="button" disabled={!first.trim() || !second.trim()} onclick={add}>Add pair</button>
	{#each data.cards as pair, index}
		<article class="cq-card cq-wrap p-3 grid gap-2">
			<h3 class="font-semibold">Pair {index + 1}</h3>
			{#each pair as card, position}
				<label class="grid gap-1">Card {position + 1}<input class="cq-input w-full" bind:value={card.text} /></label>
			{/each}
			<div class="flex flex-wrap gap-2">
				<button type="button" class="cq-button cq-secondary" disabled={index === 0} onclick={() => move(index, -1)}>Move earlier</button>
				<button type="button" class="cq-button cq-secondary" disabled={index + 1 === data.cards.length} onclick={() => move(index, 1)}>Move later</button>
				<button type="button" class="cq-button cq-secondary" onclick={() => data?.cards.splice(index, 1)}>Remove pair</button>
			</div>
		</article>
	{/each}
</div>
