<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { is_id } from '$lib/ids';

	let kahoot_url = $state(page.url.searchParams.get('url') ?? '');
	let files = $state<FileList>();
	let url_pending = $state(false);
	let file_pending = $state(false);
	let url_error = $state('');
	let file_error = $state('');
	let imported = $state('');

	function kahoot_id(value: string) {
		try {
			const url = new URL(value.trim());
			const pieces = url.pathname.split('/').filter(Boolean);
			const id = pieces.at(-1);
			if (url.origin === 'https://create.kahoot.it' && pieces[0] === 'details' && is_id(id)) return id;
		} catch { /* Show the URL hint on submit. */ }
	}

	async function import_url(event: SubmitEvent) {
		event.preventDefault();
		if (url_pending || imported) return;
		const id = kahoot_id(kahoot_url);
		if (!id) { url_error = 'Use a Kahoot details link ending with the quiz ID.'; return; }
		url_error = '';
		url_pending = true;
		try {
			const response = await fetch('/api/v1/quiz/import/' + encodeURIComponent(id), { method: 'POST' });
			if (!response.ok) {
				url_error = response.status === 403 ? 'This Kahoot may be private. Check its sharing settings.'
					: response.status === 400 ? 'This quiz could not be imported. Check the link and quiz format.'
					: 'Could not import this quiz. Try again.';
				return;
			}
			imported = 'Kahoot quiz imported.';
		} catch { url_error = 'Could not reach ClassQuiz. Try again.'; }
		finally { url_pending = false; }
	}

	async function import_file(event: SubmitEvent) {
		event.preventDefault();
		if (file_pending || imported) return;
		const file = files?.[0];
		const extension = file?.name.split('.').at(-1)?.toLowerCase();
		if (!file || (extension !== 'xlsx' && extension !== 'cqa')) {
			file_error = 'Choose a ClassQuiz (.cqa) or Excel (.xlsx) file.';
			return;
		}
		file_error = '';
		file_pending = true;
		try {
			const body = new FormData();
			body.append('file', file);
			const response = await fetch(extension === 'xlsx' ? '/api/v1/quiz/excel-import' : '/api/v1/eximport/', {
				method: 'POST', body
			});
			if (!response.ok) {
				file_error = 'Could not import this file. Check its format or try again.';
				return;
			}
			imported = 'Quiz file imported.';
		} catch { file_error = 'Could not reach ClassQuiz. Try again.'; }
		finally { file_pending = false; }
	}
</script>

<svelte:head><title>ClassQuiz - Import</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<h1 class="cq-workspace-title">Import a quiz</h1>
	{#if imported}
		<div class="cq-card p-4 grid gap-3">
			<p class="cq-success" role="status">{imported} Find it in your dashboard.</p>
			<div class="flex flex-wrap gap-2">
				<button class="cq-button cq-primary" type="button" onclick={() => goto('/dashboard')}>Go to dashboard</button>
				<button class="cq-button cq-secondary" type="button" onclick={() => { imported = ''; kahoot_url = ''; files = undefined; url_error = ''; file_error = ''; }}>Import another quiz</button>
			</div>
		</div>
	{:else}
		<div class="grid gap-4 md:grid-cols-2">
			<form class="cq-card p-4 grid content-start gap-3 min-w-0" onsubmit={import_url}>
				<h2 class="text-xl font-bold">Import from Kahoot</h2>
				<label class="grid gap-1">Kahoot details link
					<input class="cq-input w-full" type="url" required bind:value={kahoot_url}
						disabled={url_pending} aria-describedby="kahoot-hint" oninput={() => (url_error = '')} />
				</label>
				<p class="cq-muted text-sm cq-wrap" id="kahoot-hint">Use the link from create.kahoot.it/details/.</p>
				{#if url_error}<p class="cq-error" role="alert">{url_error}</p>{/if}
				<button class="cq-button cq-primary justify-self-start" type="submit" disabled={url_pending || file_pending}>
					{url_pending ? 'Importing…' : 'Import from Kahoot'}
				</button>
			</form>
			<form class="cq-card p-4 grid content-start gap-3 min-w-0" onsubmit={import_file}>
				<h2 class="text-xl font-bold">Import from a file</h2>
				<label class="grid gap-1">Quiz file
					<input type="file" accept=".cqa,.xlsx" bind:files class="cq-input w-full max-w-full"
						required disabled={file_pending} aria-describedby="format-hint" onchange={() => (file_error = '')} />
				</label>
				<p class="cq-muted text-sm" id="format-hint">ClassQuiz (.cqa) or Excel (.xlsx).</p>
				<a class="underline justify-self-start" href="https://blog.web.garage.realux.mawoka.eu/classquiz/ClassQuizImportTemplate.xlsx" download>Download Excel template</a>
				{#if file_error}<p class="cq-error" role="alert">{file_error}</p>{/if}
				<button class="cq-button cq-primary justify-self-start" type="submit" disabled={file_pending || url_pending}>
					{file_pending ? 'Importing…' : 'Upload quiz file'}
				</button>
			</form>
		</div>
	{/if}
	<a class="underline justify-self-start" href="/docs/import-from-kahoot">Import help</a>
</main>
