<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { beforeNavigate, goto } from '$app/navigation';
	import { page } from '$app/state';
	import Modal from '$lib/components/Modal.svelte';
	import AddPage from './add_new_slide.svelte';
	import ActivityPage from './ActivityPage.svelte';
	import SharesPopover from './shares_popover.svelte';
	import { QuizTivityTypes, page_labels, type Data, type QuizTivityPage } from './types';
	import MarkdownEdit from './components/markdown/edit.svelte';
	import MemoryEdit from './components/memory/edit.svelte';
	import ChoiceEdit from './components/abcd/edit.svelte';

	let { data = $bindable() }: { data: Data } = $props();
	let selected = $state(0);
	let active = $derived(data.pages[selected]);
	let add_open = $state(false);
	let preview_open = $state(false);
	let preview_page = $state(0);
	let share_open = $state(false);
	let delete_open = $state(false);
	let reorder = $state(false);
	let saving = $state(false);
	let error = $state('');
	let notice = $state(page.url.searchParams.has('saved') ? 'Activity saved.' : '');
	let saved_snapshot = $state(JSON.stringify(data));
	let dirty = $derived(saved_snapshot !== JSON.stringify(data));
	let ready = $derived(Boolean(data.title.trim() && data.pages.length));
	let preview_data = $state<QuizTivityPage[]>([]);

	beforeNavigate((navigation) => {
		if (dirty && (navigation.willUnload || !confirm('Leave and discard the unsaved activity changes?'))) navigation.cancel();
	});

	function add(new_page: QuizTivityPage) {
		data.pages = [...data.pages, new_page];
		selected = data.pages.length - 1;
	}

	function move(index: number, direction: number) {
		const next = index + direction;
		if (next < 0 || next >= data.pages.length) return;
		const pages = [...data.pages];
		[pages[index], pages[next]] = [pages[next], pages[index]];
		data.pages = pages;
		if (selected === index) selected = next;
		else if (selected === next) selected = index;
	}

	function remove() {
		data.pages = data.pages.filter((_page, index) => index !== selected);
		selected = Math.max(0, Math.min(selected, data.pages.length - 1));
		delete_open = false;
	}

	function preview() {
		preview_data = JSON.parse(JSON.stringify(data.pages));
		preview_page = selected;
		preview_open = true;
	}

	async function save() {
		if (saving || !ready) return;
		saving = true;
		error = '';
		notice = '';
		const snapshot = JSON.stringify(data);
		try {
			const endpoint = data.id ? '/api/v1/quiztivity/' + encodeURIComponent(data.id) : '/api/v1/quiztivity/create';
			const response = await fetch(endpoint, {
				method: data.id ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: snapshot
			});
			if (!response.ok) throw new Error();
			if (!data.id) {
				const result: Data = await response.json();
				if (!result.id) throw new Error();
				saved_snapshot = snapshot;
				await goto('/quiztivity/edit?' + new URLSearchParams({ id: result.id, saved: '1' }));
			} else {
				saved_snapshot = snapshot;
				notice = 'Activity saved.';
			}
		} catch { error = 'Could not save this activity. Your changes are still here. Try again.'; }
		finally { saving = false; }
	}
</script>

<main class="cq-workspace grid gap-4">
	<header class="grid gap-3">
		<a class="underline justify-self-start" href="/dashboard">← Dashboard</a>
		<h1 class="cq-workspace-title">Activity editor</h1>
		<div class="flex flex-wrap gap-2">
			<button class="cq-button cq-primary" type="button" onclick={save} disabled={!ready || saving}>{saving ? 'Saving…' : 'Save activity'}</button>
			<button class="cq-button cq-secondary" type="button" onclick={preview} disabled={!active}>Preview</button>
			{#if data.id}
				<button class="cq-button cq-secondary" type="button" onclick={() => (share_open = true)}>Share saved activity</button>
				<a class="cq-button cq-secondary" href="/quiztivity/play?id={data.id}">Play saved activity</a>
			{/if}
		</div>
		{#if !ready}<p class="cq-muted text-sm">Enter a title and add a page before saving.</p>{/if}
		{#if error}<p class="cq-error" role="alert">{error}</p>{/if}
		{#if notice}<p class="cq-success" role="status">{notice}</p>{/if}
	</header>
	<label class="grid gap-1 max-w-xl">Activity title <input class="cq-input w-full" bind:value={data.title} disabled={saving} /></label>
	<div class="grid gap-4 md:grid-cols-[minmax(13rem,22%)_minmax(0,1fr)]">
		<aside class="cq-card p-3 grid gap-3 content-start" aria-label="Activity pages">
			<div class="flex flex-wrap gap-2">
				<button class="cq-button cq-primary" type="button" disabled={saving} onclick={() => (add_open = true)}>Add page</button>
				{#if data.pages.length > 1}
					<button class="cq-button cq-secondary" type="button" aria-pressed={reorder} onclick={() => (reorder = !reorder)}>{reorder ? 'Done reordering' : 'Reorder pages'}</button>
				{/if}
			</div>
			<ol class="grid gap-2">
				{#each data.pages as entry, index}
					<li class="cq-wrap grid gap-1">
						<button class="cq-button cq-secondary w-full grid justify-start text-start cq-wrap" type="button" aria-current={selected === index ? 'step' : undefined} onclick={() => (selected = index)}>
							<strong>{index + 1}. {entry.title || page_labels[entry.type] || 'Untitled page'}</strong>
							{#if entry.title}<span class="cq-muted text-sm">{page_labels[entry.type] ?? 'Unsupported page'}</span>{/if}
							{#if selected === index}<span class="text-sm">Current page</span>{/if}
						</button>
						{#if reorder}
							<div class="flex flex-wrap gap-1">
								<button class="cq-button cq-secondary" type="button" disabled={index === 0 || saving} aria-label="Move page {index + 1} earlier" onclick={() => move(index, -1)}>↑</button>
								<button class="cq-button cq-secondary" type="button" disabled={index + 1 === data.pages.length || saving} aria-label="Move page {index + 1} later" onclick={() => move(index, 1)}>↓</button>
							</div>
						{/if}
					</li>
				{:else}<li class="cq-muted">No pages yet.</li>{/each}
			</ol>
		</aside>
		<section class="cq-card min-w-0 p-4">
			{#if active}
				{#key active}
					<div class="grid gap-4">
						<h2 class="font-bold text-xl">{page_labels[active.type] ?? 'Page'}</h2>
						<label class="grid gap-1">Page title <input class="cq-input w-full" bind:value={active.title} disabled={saving} /></label>
						<div inert={saving}>
							{#if active.type === QuizTivityTypes.MARKDOWN}<MarkdownEdit bind:data={active.data} />
							{:else if active.type === QuizTivityTypes.MEMORY}<MemoryEdit bind:data={active.data} />
							{:else if active.type === QuizTivityTypes.ABCD}<ChoiceEdit bind:data={active.data} />
							{:else}<p class="cq-muted">This page type is read-only.</p>{/if}
						</div>
						<button class="cq-button cq-secondary cq-error justify-self-start" type="button" disabled={saving} onclick={() => (delete_open = true)}>Delete page</button>
					</div>
				{/key}
			{:else}<p class="cq-muted">Choose a page type to start editing.</p>{/if}
		</section>
	</div>
</main>

<AddPage bind:open={add_open} onadd={add} />
<Modal bind:open={delete_open} title="Delete this page?">
	<p class="cq-wrap mb-3">{active?.title || 'Page ' + (selected + 1)}</p>
	<div class="flex flex-wrap gap-2">
		<button class="cq-button cq-secondary" type="button" onclick={() => (delete_open = false)}>Cancel</button>
		<button class="cq-button cq-primary" type="button" onclick={remove}>Delete page</button>
	</div>
</Modal>
<Modal bind:open={preview_open} title="Activity preview" wide>
	{#if preview_open && preview_data[preview_page]}
		{#key preview_page}<ActivityPage page={preview_data[preview_page]} />{/key}
		<nav class="flex flex-wrap gap-2 items-center mt-3" aria-label="Preview pages">
			<button class="cq-button cq-secondary" type="button" disabled={preview_page === 0} onclick={() => (preview_page -= 1)}>Previous</button>
			<span>Page {preview_page + 1} of {preview_data.length}</span>
			<button class="cq-button cq-secondary" type="button" disabled={preview_page + 1 >= preview_data.length} onclick={() => (preview_page += 1)}>Next</button>
		</nav>
	{/if}
</Modal>
{#if data.id && share_open}<SharesPopover id={data.id} bind:open={share_open} />{/if}
