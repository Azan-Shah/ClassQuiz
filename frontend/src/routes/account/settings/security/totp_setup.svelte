<script lang="ts">
	import QRCode from 'qrcode';
	import Modal from '$lib/components/Modal.svelte';
	let { totp_data = $bindable() }: { totp_data?: { url: string; secret: string } } = $props();
</script>
<Modal title="Set up your authenticator" bind:open={() => Boolean(totp_data), (value) => { if (!value) totp_data = undefined; }}>
	{#if totp_data}
		<div class="grid gap-3">
			<p>Scan this code in your authenticator app or enter the key below.</p>
			{#await QRCode.toDataURL(totp_data.url)}
				<p role="status">Generating QR code…</p>
			{:then image}<img src={image} alt="Authenticator setup QR code" class="max-w-full w-40" />
			{:catch}<p class="cq-muted">The QR code is unavailable. Enter the key manually.</p>{/await}
			<code class="cq-wrap select-all">{totp_data.secret}</code>
			<button class="cq-button cq-primary justify-self-start" type="button" onclick={() => (totp_data = undefined)}>Done</button>
		</div>
	{/if}
</Modal>
