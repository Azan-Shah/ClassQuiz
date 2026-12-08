<script lang="ts">
	import type { Snippet } from 'svelte';

	let { open = $bindable(false), title, busy = false, wide = false, children }: {
		open: boolean;
		title: string;
		busy?: boolean;
		wide?: boolean;
		children: Snippet;
	} = $props();
	let dialog = $state<HTMLDialogElement>();
	const id = $props.id();
	const heading = id + '-heading';

	$effect(() => {
		if (open && dialog && !dialog.open) dialog.showModal();
		if (!open && dialog?.open) dialog.close();
	});
</script>

<dialog
	bind:this={dialog}
	class="cq-card cq-dialog"
	class:cq-dialog-wide={wide}
	aria-labelledby={heading}
	oncancel={(event) => { if (busy) event.preventDefault(); }}
	onclose={() => (open = false)}
>
	<header class="flex flex-wrap items-start justify-between gap-3 mb-4">
		<h2 id={heading} class="font-bold text-xl cq-wrap">{title}</h2>
		<button class="cq-button cq-secondary" type="button" disabled={busy} onclick={() => (open = false)}>
			Close
		</button>
	</header>
	{@render children()}
</dialog>
