<script lang="ts">
	import { onMount } from 'svelte';
	import Modal from '$lib/components/Modal.svelte';
	let { open = $bindable(false), id }: { open: boolean; id: string } = $props();
	interface Share { id: string; name?: string; expire_in?: number; expires_at?: string }
	let shares = $state<Share[]>([]);
	let loading = $state(true);
	let busy = $state(false);
	let failure = $state('');
	let notice = $state('');
	let form = $state(false);
	let never = $state(true);
	let date = $state('');
	let name = $state('');
	let selected = $state<string>();

	function share_url(share: Share) { return window.location.origin + '/quiztivity/share/' + share.id; }

	async function load() {
		loading = true;
		failure = '';
		try {
			const response = await fetch('/api/v1/quiztivity/' + encodeURIComponent(id) + '/shares');
			if (!response.ok) throw new Error();
			shares = await response.json();
		} catch { failure = 'Could not load share links. Try again.'; }
		finally { loading = false; }
	}
	onMount(() => { void load(); });

	async function create(event: SubmitEvent) {
		event.preventDefault();
		if (busy) return;
		const minutes = Math.ceil((new Date(date).getTime() - Date.now()) / 60000);
		failure = '';
		notice = '';
		if (!never && !(minutes > 0)) { failure = 'Choose an expiry date and time in the future.'; return; }
		busy = true;
		try {
			const response = await fetch('/api/v1/quiztivity/shares/', {
				method: 'POST', headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ quiztivity: id, name: name.trim() || null, expire_in: never ? null : minutes })
			});
			if (!response.ok) throw new Error();
			const share: Share = await response.json();
			shares = [...shares, share];
			form = false;
			name = '';
			date = '';
			notice = 'Share link created.';
		} catch { failure = 'Could not create the link. Your options are still here. Try again.'; }
		finally { busy = false; }
	}

	async function remove() {
		if (!selected || busy) return;
		failure = '';
		notice = '';
		busy = true;
		try {
			const response = await fetch('/api/v1/quiztivity/shares/' + encodeURIComponent(selected), { method: 'DELETE' });
			if (!response.ok && response.status !== 404) throw new Error();
			shares = shares.filter((share) => share.id !== selected);
			selected = undefined;
			notice = 'Share link removed.';
		} catch { failure = 'Could not remove the link. Try again.'; }
		finally { busy = false; }
	}

	async function copy(share: Share) {
		notice = '';
		failure = '';
		try { await navigator.clipboard.writeText(share_url(share)); notice = 'Link copied.'; }
		catch { failure = 'Could not copy the link. Select the address and copy it manually.'; }
	}
</script>

<Modal title="Share saved activity" bind:open {busy} wide>
	<div class="grid gap-3">
		<p class="cq-muted">Anyone with an active link can play this activity.</p>
		{#if failure}<p class="cq-error" role="alert">{failure}</p>{/if}
		{#if notice}<p class="cq-success" role="status">{notice}</p>{/if}
		{#if loading}<p role="status">Loading links…</p>{/if}
		<div class="flex flex-wrap gap-2">
			{#if !form}<button type="button" class="cq-button cq-primary" disabled={busy || loading} onclick={() => (form = true)}>Add share link</button>{/if}
			{#if failure && !form && !selected}<button type="button" class="cq-button cq-secondary" disabled={loading} onclick={load}>Reload links</button>{/if}
		</div>
		{#if form}
			<form class="cq-card p-3 grid gap-2" onsubmit={create}>
				<label class="grid gap-1">Link name (optional)<input class="cq-input w-full" bind:value={name} disabled={busy} /></label>
				<label class="flex items-center gap-2"><input type="checkbox" bind:checked={never} disabled={busy} /> Never expires</label>
				{#if !never}<label class="grid gap-1">Expires on<input type="datetime-local" class="cq-input w-full" required bind:value={date} disabled={busy} /></label>{/if}
				<div class="flex flex-wrap gap-2">
					<button type="button" class="cq-button cq-secondary" disabled={busy} onclick={() => (form = false)}>Cancel</button>
					<button type="submit" class="cq-button cq-primary" disabled={busy}>{busy ? 'Creating…' : 'Create link'}</button>
				</div>
			</form>
		{/if}
		{#each shares as share (share.id)}
			<article class="cq-card cq-wrap p-3 grid gap-2">
				<h3 class="font-semibold">{share.name || 'Activity link'}</h3>
				<p class="cq-muted text-sm">{share.expires_at ? 'Expires ' + new Date(share.expires_at).toLocaleString() : share.expire_in != null ? 'Expires in ' + Math.max(0, share.expire_in) + ' min' : 'Never expires'}</p>
				<a class="underline cq-wrap" href={share_url(share)} target="_blank" rel="noopener">{share_url(share)}</a>
				{#if selected === share.id}
					<p>Remove this link? Anyone using it will lose access.</p>
					<div class="flex flex-wrap gap-2">
						<button class="cq-button cq-secondary" type="button" disabled={busy} onclick={() => (selected = undefined)}>Cancel</button>
						<button class="cq-button cq-primary" type="button" disabled={busy} onclick={remove}>{busy ? 'Removing…' : 'Remove link'}</button>
					</div>
				{:else}
					<div class="flex flex-wrap gap-2">
						<button class="cq-button cq-secondary" type="button" disabled={busy} onclick={() => copy(share)}>Copy link</button>
						<button class="cq-button cq-secondary" type="button" disabled={busy} onclick={() => { failure = ''; selected = share.id; }}>Remove</button>
					</div>
				{/if}
			</article>
		{:else}{#if !loading && !failure}<p class="cq-muted">No share links yet.</p>{/if}{/each}
	</div>
</Modal>
