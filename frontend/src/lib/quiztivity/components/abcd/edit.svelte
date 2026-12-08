<script lang="ts">
	import type { Abcd } from '$lib/quiztivity/types';
	let { data = $bindable() }: { data?: Abcd } = $props();
	data ??= { question: '', answers: [] };
</script>

<div class="grid gap-3">
	<label class="grid gap-1">Question <input class="cq-input w-full" bind:value={data.question} /></label>
	{#each data.answers as answer, index}
		<div class="cq-card p-3 grid gap-2">
			<label class="grid gap-1">Answer {index + 1} <input class="cq-input w-full" bind:value={answer.answer} /></label>
			<div class="flex flex-wrap items-center gap-2 justify-between">
				<label class="inline-flex items-center gap-2"><input type="checkbox" bind:checked={answer.correct} /> Correct answer</label>
				<button class="cq-button cq-secondary" type="button" aria-label="Remove answer {index + 1}" onclick={() => data?.answers.splice(index, 1)}>Remove</button>
			</div>
		</div>
	{/each}
	{#if data.answers.length < 4}
		<button class="cq-button cq-secondary justify-self-start" type="button" onclick={() => data?.answers.push({ answer: '', correct: false })}>Add answer</button>
	{/if}
</div>
