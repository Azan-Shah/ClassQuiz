<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { Dashboard as SvelteDashboard } from '@uppy/svelte';
	import Uppy from '@uppy/core';
	import XHRUpload from '@uppy/xhr-upload';
	import ImageEditor from '@uppy/image-editor';
	import Compressor from '@uppy/compressor';
	import '@uppy/core/dist/style.css';
	import '@uppy/dashboard/dist/style.css';
	import '@uppy/image-editor/dist/style.css';
	import type { EditorData } from '$lib/quiz_types';
	import Modal from '$lib/components/Modal.svelte';
	import { onMount } from 'svelte';
	import Library from './uploader/Library.svelte';
	import Pixabay from './uploader/Pixabay.svelte';

	let { modalOpen = $bindable(false), data, selected_question, video_upload = false,
		library_enabled = true, onuploaded }: {
		modalOpen: boolean; data: EditorData; selected_question?: number; video_upload?: boolean;
		library_enabled?: boolean; onuploaded?: () => void;
	} = $props();

	let uppy = $state<Uppy>();
	let source = $state<'image' | 'video' | 'library' | 'pixabay'>();
	let pending = $state(false);
	let feedback = $state('');
	let video_key = $state('');

	function assign_media(id: string) {
		if (selected_question === undefined) data.cover_image = id;
		else if (selected_question === -1) data.background_image = id;
		else if (data.questions[selected_question]) data.questions[selected_question].image = id;
		modalOpen = false;
		onuploaded?.();
	}

	onMount(() => {
		const instance = new Uppy({
			restrictions: { maxFileSize: 10_490_000, maxNumberOfFiles: 1, allowedFileTypes: ['image/*'] }
		}).use(ImageEditor, { quality: 0.8 })
			.use(Compressor, { quality: 0.6 })
			.use(XHRUpload, { endpoint: '/api/v1/storage/' });
		instance.on('upload', () => { pending = true; feedback = ''; });
		instance.on('complete', (result) => {
			pending = false;
			const body = result.successful?.[0]?.response?.body as { id?: string } | undefined;
			if (body?.id) {
				assign_media(body.id);
				instance.clear();
			} else feedback = 'Could not upload the image. Retry in the upload panel.';
		});
		instance.on('upload-error', () => {
			pending = false;
			feedback = 'Could not upload the image. Retry in the upload panel.';
		});
		instance.on('cancel-all', () => (pending = false));
		uppy = instance;

		const receive_video = (event: StorageEvent) => {
			if (!video_key || event.key !== video_key || !event.newValue) return;
			localStorage.removeItem(video_key);
			video_key = '';
			if (modalOpen && source === 'video') assign_media(event.newValue);
		};
		window.addEventListener('storage', receive_video);
		return () => {
			instance.destroy();
			window.removeEventListener('storage', receive_video);
		};
	});

	function open_video() {
		const id = crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
		const link = '/edit/videos?transfer=' + encodeURIComponent(id);
		video_key = 'video_upload_id:' + id;
		const popup = window.open(link, '_blank', 'popup,width=700,height=600');
		feedback = popup ? 'Finish the upload in the new window.' : 'The browser blocked the video window. Use Open upload tab.';
	}

	function choose(next?: typeof source) {
		source = next;
		feedback = '';
		video_key = '';
	}
</script>

<button class="cq-button cq-secondary" type="button" onclick={() => { choose(); modalOpen = true; }}>Add media</button>
<Modal bind:open={modalOpen} title="Add media" busy={pending} wide={source !== 'video'}>
	{#if !source}
		<div class="flex flex-wrap gap-2">
			<button class="cq-button cq-primary" type="button" onclick={() => choose('image')}>Upload image</button>
			{#if video_upload}<button class="cq-button cq-secondary" type="button" onclick={() => choose('video')}>Upload video</button>{/if}
			{#if library_enabled}<button class="cq-button cq-secondary" type="button" onclick={() => choose('library')}>Files library</button>{/if}
			<button class="cq-button cq-secondary" type="button" onclick={() => choose('pixabay')}>Pixabay</button>
		</div>
	{:else}
		<button class="cq-button cq-secondary mb-3" type="button" disabled={pending} onclick={() => choose()}>Back to media sources</button>
		{#if source === 'image' && uppy}
			{#if feedback}<p class="cq-error mb-2" role="alert">{feedback}</p>{/if}
			<SvelteDashboard {uppy} width="100%" height={320} props={{ inline: true }} />
		{:else if source === 'video'}
			<div class="grid gap-3">
				<p class="cq-muted">Choose an MP4 file in the upload window.</p>
				<button class="cq-button cq-primary justify-self-start" type="button" onclick={open_video}>Open video uploader</button>
				{#if feedback}<p role="status">{feedback}</p>{/if}
				{#if video_key}<a class="underline" href="/edit/videos?transfer={video_key.slice('video_upload_id:'.length)}" target="_blank" rel="noopener">Open upload tab</a>{/if}
			</div>
		{:else if source === 'library' && modalOpen}
			<Library onselect={assign_media} />
		{:else if source === 'pixabay' && modalOpen}
			<Pixabay onselect={assign_media} />
		{/if}
	{/if}
</Modal>
