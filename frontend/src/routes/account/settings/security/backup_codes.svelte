<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	let { backup_code = $bindable() }: { backup_code?: string } = $props();
</script>
<Modal title="Your backup code" bind:open={() => Boolean(backup_code), (value) => { if (!value) backup_code = undefined; }}>
	{#if backup_code}
		<div class="grid gap-3">
			<code class="cq-wrap select-all">{backup_code}</code>
			<p class="cq-muted">Keep this code somewhere safe.</p>
			<a class="cq-button cq-primary justify-self-start" download="ClassQuiz-Backup-Code.txt" href={'data:text/plain;charset=utf-8,' + encodeURIComponent(backup_code)}>Download code</a>
		</div>
	{/if}
</Modal>
