<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { FFmpeg } from '@ffmpeg/ffmpeg';
	import { fetchFile } from '@ffmpeg/util';
	import coreURL from '@ffmpeg/core?url';
	import wasmURL from '@ffmpeg/core/wasm?url';
	import { page } from '$app/state';
	import { onDestroy } from 'svelte';

	let files = $state<FileList>();
	let payload = $state<Blob>();
	let status = $state<'idle' | 'compressing' | 'uploading' | 'done'>('idle');
	let failure = $state('');
	let progress = $state(0);
	let ffmpeg: FFmpeg | undefined;
	let request: XMLHttpRequest | undefined;
	let busy = $derived(status === 'compressing' || status === 'uploading');
	let transfer = $derived(page.url.searchParams.get('transfer'));

	onDestroy(() => { ffmpeg?.terminate(); request?.abort(); });

	async function compress() {
		const file = files?.[0];
		if (busy || !file) return;
		failure = '';
		if (!file.name.toLowerCase().endsWith('.mp4')) {
			failure = 'Choose an MP4 video.';
			return;
		}
		const encoder = new FFmpeg();
		ffmpeg = encoder;
		status = 'compressing';
		progress = 0;
		payload = undefined;
		const deadline = new AbortController();
		const timeout = setTimeout(() => deadline.abort(), 30_000);
		try {
			encoder.on('progress', (info) => (progress = Math.max(0, Math.min(1, info.progress))));
			await encoder.load({
				coreURL: new URL(coreURL, window.location.href).href,
				wasmURL: new URL(wasmURL, window.location.href).href
			}, { signal: deadline.signal });
			clearTimeout(timeout);
			await encoder.writeFile('source.mp4', await fetchFile(file));
			const exit = await encoder.exec(['-i', 'source.mp4', '-vcodec', 'libx264', '-crf', '20', '-vf', 'scale=1080:-2', 'out.mp4'], 180_000);
			if (exit !== 0) throw new Error();
			const data = await encoder.readFile('out.mp4');
			if (typeof data === 'string' || !data.length) throw new Error();
			payload = new Blob([new Uint8Array(data)], { type: 'video/mp4' });
		} catch { if (ffmpeg === encoder) failure = 'Could not compress this video. Try again or choose another MP4.'; }
		finally {
			clearTimeout(timeout);
			encoder.terminate();
			if (ffmpeg === encoder) { ffmpeg = undefined; status = 'idle'; }
		}
	}

	function upload() {
		if (busy || !payload) return;
		failure = '';
		progress = 0;
		status = 'uploading';
		const xhr = new XMLHttpRequest();
		request = xhr;
		xhr.upload.onprogress = (event) => { if (event.lengthComputable) progress = event.loaded / event.total; };
		xhr.onloadend = () => {
			if (request !== xhr) return;
			request = undefined;
			try {
				if (xhr.status < 200 || xhr.status >= 300) throw new Error();
				const { id } = JSON.parse(xhr.responseText);
				if (typeof id !== 'string') throw new Error();
				if (transfer) localStorage.setItem('video_upload_id:' + transfer, id);
				status = 'done';
			} catch { status = 'idle'; failure = 'Could not upload the video. The compressed file is ready to retry.'; }
		};
		xhr.open('POST', '/api/v1/storage/raw');
		xhr.timeout = 120_000;
		xhr.setRequestHeader('Content-Type', 'video/mp4');
		xhr.send(payload);
	}

	function cancel() {
		const xhr = request;
		const encoder = ffmpeg;
		request = undefined;
		ffmpeg = undefined;
		xhr?.abort();
		encoder?.terminate();
		status = 'idle';
	}
</script>

<main class="cq-workspace grid gap-4 max-w-xl">
	<h1 class="cq-workspace-title">Upload video</h1>
	{#if status === 'done'}
		<p role="status" class="cq-success">{transfer ? 'Video uploaded. Return to the original editor tab.' : 'Video uploaded to the Files library.'}</p>
		{#if !transfer}<a class="cq-button cq-secondary justify-self-start" href="/edit/files">Files library</a>{/if}
	{:else}
		<label class="grid gap-1">MP4 video
			<input class="cq-input w-full" type="file" accept="video/mp4,.mp4" bind:files disabled={busy}
				onchange={() => { payload = undefined; failure = ''; }} />
		</label>
		{#if failure}<p class="cq-error" role="alert">{failure}</p>{/if}
		{#if busy}
			<div role="status">{status === 'compressing' ? 'Compressing video…' : 'Uploading video…'}</div>
			<progress class="w-full" max="1" value={progress} aria-label="Video progress"></progress>
			<button class="cq-button cq-secondary justify-self-start" type="button" onclick={cancel}>Cancel</button>
		{:else if payload}
			<p class="cq-muted">Ready to upload · {(payload.size / 1048576).toFixed(2)} MiB</p>
			<button class="cq-button cq-primary justify-self-start" type="button" onclick={upload}>Upload video</button>
		{:else}
			<button class="cq-button cq-primary justify-self-start" type="button" disabled={!files?.length} onclick={compress}>Compress video</button>
		{/if}
	{/if}
</main>
