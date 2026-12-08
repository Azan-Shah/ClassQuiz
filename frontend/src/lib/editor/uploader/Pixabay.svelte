<script lang="ts">
	let { onselect }: { onselect: (id: string) => void } = $props();
	interface Image { id: number; tags: string; webformatURL: string }
	let input = $state('');
	let query = $state('');
	let page = $state(1);
	let images = $state<Image[]>([]);
	let loading = $state(false);
	let selecting = $state<number>();
	let search_error = $state('');
	let save_error = $state('');
	let more = $state(false);

	async function search(term: string, number: number) {
		query = term;
		page = number;
		images = [];
		more = false;
		loading = true;
		search_error = '';
		save_error = '';
		try {
			const response = await fetch('/api/v1/pixabay/images?' + new URLSearchParams({ query, page: String(page) }));
			if (!response.ok) throw new Error();
			const result = await response.json();
			images = result.hits;
			more = images.length > 0 && page * 20 < result.totalHits;
		} catch { search_error = 'Could not search Pixabay. Try again.'; }
		finally { loading = false; }
	}

	async function select(id: number) {
		if (selecting !== undefined) return;
		selecting = id;
		save_error = '';
		try {
			const response = await fetch('/api/v1/pixabay/save?id=' + id, { method: 'POST' });
			if (!response.ok) throw new Error();
			const payload = await response.json();
			if (typeof payload.id !== 'string') throw new Error();
			onselect(payload.id);
		} catch { save_error = 'Could not add that image. Try selecting it again.'; }
		finally { selecting = undefined; }
	}
</script>

<form class="flex flex-wrap items-end gap-2 mb-3" onsubmit={(event) => { event.preventDefault(); void search(input.trim(), 1); }}>
	<label class="grid gap-1 grow min-w-0">Search Pixabay in English<input class="cq-input w-full" type="search" required bind:value={input} /></label>
	<button class="cq-button cq-primary" type="submit" disabled={loading || selecting !== undefined || !input.trim()}>Search</button>
</form>
{#if loading}<p role="status">Searching…</p>
{:else if search_error}
	<p class="cq-error" role="alert">{search_error}</p>
	<button class="cq-button cq-secondary" type="button" onclick={() => search(query, page)}>Try again</button>
{:else if query}
	{#if save_error}<p class="cq-error mb-3" role="alert">{save_error}</p>{/if}
	<div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
		{#each images as image (image.id)}
			<button class="cq-card cq-wrap p-3 grid gap-1" type="button" disabled={selecting !== undefined} onclick={() => select(image.id)}>
				<img src={image.webformatURL} alt={image.tags} class="w-full h-24 object-contain" loading="lazy" />
				<span>{selecting === image.id ? 'Adding…' : 'Select image'}</span>
			</button>
		{:else}<p class="cq-muted">No images found.</p>{/each}
	</div>
	{#if page > 1 || more}
		<nav aria-label="Pixabay pages" class="flex flex-wrap gap-2 mt-3">
			<button class="cq-button cq-secondary" type="button" disabled={page <= 1 || selecting !== undefined} onclick={() => search(query, page - 1)}>Previous page</button>
			<button class="cq-button cq-secondary" type="button" disabled={!more || selecting !== undefined} onclick={() => search(query, page + 1)}>Next page</button>
		</nav>
	{/if}
{/if}
