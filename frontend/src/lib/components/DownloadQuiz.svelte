<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	let { quiz_id = $bindable(null) }: { quiz_id?: string | null } = $props();
</script>

<Modal title="Download quiz" bind:open={() => Boolean(quiz_id), (value) => { if (!value) quiz_id = null; }}>
	{#if quiz_id}
		<div class="grid gap-3">
			<div><a class="cq-button cq-primary" href="/api/v1/eximport/{quiz_id}">ClassQuiz (.cqa)</a>
				<p class="cq-muted mt-1 text-sm">Use this format to import into ClassQuiz.</p>
			</div>
			<div><a class="cq-button cq-secondary" href="/api/v1/eximport/excel/{quiz_id}">Excel (.xlsx)</a>
				<p class="cq-muted mt-1 text-sm">Open the quiz as a spreadsheet.</p>
			</div>
		</div>
	{/if}
</Modal>
