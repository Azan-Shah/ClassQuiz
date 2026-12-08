<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	import { QuizTivityTypes, page_labels, type QuizTivityPage } from './types';

	let { open = $bindable(), onadd }: { open: boolean; onadd: (page: QuizTivityPage) => void } = $props();
	const choices: { page: QuizTivityPage; description: string }[] = [
		{ page: { type: QuizTivityTypes.MARKDOWN, data: { markdown: '' } }, description: 'Show instructions or introduce a topic.' },
		{ page: { type: QuizTivityTypes.MEMORY, data: { cards: [] } }, description: 'Ask players to match related cards.' },
		{ page: { type: QuizTivityTypes.ABCD, data: { question: '', answers: [{ answer: '', correct: false }, { answer: '', correct: false }] } }, description: 'Ask a question with answer choices.' }
	];
</script>
<Modal title="Add a page" bind:open>
	<div class="grid gap-2">
		{#each choices as choice}
			<button class="cq-button cq-secondary grid justify-start text-start p-3" type="button"
				onclick={() => { onadd(structuredClone(choice.page)); open = false; }}>
				<strong>{page_labels[choice.page.type]}</strong>
				<span class="cq-muted text-sm">{choice.description}</span>
			</button>
		{/each}
		<button class="cq-button cq-secondary justify-self-start" type="button" onclick={() => (open = false)}>Cancel</button>
	</div>
</Modal>
