<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	import type { WorkspaceQuiz } from './+page';
	let { quiz = $bindable() }: { quiz?: WorkspaceQuiz } = $props();
	let open = $state(false);
	$effect(() => { open = Boolean(quiz); });
	function closed(value: boolean) { if (!value) quiz = undefined; }
</script>

<Modal title="Quiz analytics" bind:open={() => open, closed}>
	{#if quiz}
		<p class="cq-wrap font-semibold">{@html quiz.title}</p>
		<dl class="grid grid-cols-2 gap-3 mt-3">
			<div class="cq-card p-3"><dt>Views</dt><dd class="text-xl font-bold">{quiz.views}</dd></div>
			<div class="cq-card p-3"><dt>Plays</dt><dd class="text-xl font-bold">{quiz.plays}</dd></div>
			<div class="cq-card p-3"><dt>Likes</dt><dd class="text-xl font-bold">{quiz.likes}</dd></div>
			<div class="cq-card p-3"><dt>Dislikes</dt><dd class="text-xl font-bold">{quiz.dislikes}</dd></div>
		</dl>
	{/if}
</Modal>
