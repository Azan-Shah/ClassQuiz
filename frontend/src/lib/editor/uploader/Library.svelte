<script lang="ts">
	import { onMount } from 'svelte';
	import type { PrivateImageData } from '$lib/quiz_types';
	let { onselect }: { onselect: (id: string) => void } = $props();
	let images = $state<PrivateImageData[]>([]);
	let loading = $state(true);
	let failed = $state(false);
	let query = $state('');
	let visible = $state(24);
	let filtered = $derived(images.filter((item) =>
		(item.filename ?? '').toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())));
	async function load() {
		loading = true;
		failed = false;
		try {
			const response = await fetch('/api/v1/storage/list');
			if (!response.ok && response.status !== 404) throw new Error();
			images = response.status === 404 ? [] : await response.json();
		} catch { failed = true; }
		finally { loading = false; }
	}
	onMount(() => { void load(); });
</script>

{#if loading}<p role="status">Loading files…</p>
{:else if failed}
	<p role="alert" class="cq-error">Could not load your files.</p>
	<button class="cq-button cq-secondary" type="button" onclick={load}>Try again</button>
{:else}
	<label class="grid gap-1 mb-3">Find a file <input type="search" class="cq-input" bind:value={query} oninput={() => (visible = 24)} /></label>
	<div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
		{#each filtered.slice(0, visible) as image (image.id)}
			<button class="cq-card cq-wrap p-3 grid gap-1" type="button" onclick={() => onselect(image.id)}>
				{#if image.mime_type.startsWith('image/')}
					<img src="/api/v1/storage/download/{image.id}" class="w-full h-24 object-contain" alt={image.alt_text ?? ''} loading="lazy" />
				{:else}<span class="cq-muted">Video</span>{/if}
				<span>{image.filename || 'Untitled file'}</span>
			</button>
		{:else}<p class="cq-muted">No files found.</p>{/each}
	</div>
	{#if filtered.length > visible}<button class="cq-button cq-secondary mt-3" type="button" onclick={() => (visible += 24)}>Show more files</button>{/if}
{/if}
