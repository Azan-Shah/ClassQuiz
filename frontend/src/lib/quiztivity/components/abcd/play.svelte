<script lang="ts">
	import type { Abcd } from '$lib/quiztivity/types';
	let { data }: { data: Abcd } = $props();
	let selected = $state<number>();
</script>
<div class="grid gap-3">
	<p class="text-xl font-bold cq-wrap">{data.question}</p>
	{#each data.answers as answer, index}
		<button class="cq-answer" type="button" aria-pressed={selected === index} onclick={() => (selected = index)}>
			<span class="cq-answer-key">{index + 1}</span>
			<span>{answer.answer}</span>
		</button>
	{:else}<p class="cq-muted">No answer choices are available.</p>{/each}
	{#if selected !== undefined && data.answers[selected]}
		<p role="status" class={data.answers[selected].correct ? 'cq-success' : 'cq-error'}>
			{data.answers[selected].correct ? 'Correct.' : 'Incorrect. You can try another answer.'}
		</p>
	{/if}
</div>
