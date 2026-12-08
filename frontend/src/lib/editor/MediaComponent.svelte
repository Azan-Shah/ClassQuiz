<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	import { onMount } from 'svelte';

	let { src, css_classes = 'max-h-64 h-auto w-auto', added_thumbhash_classes = '',
		muted = true, allow_fullscreen = true }: {
		src: string; css_classes?: string; added_thumbhash_classes?: string;
		muted?: boolean; allow_fullscreen?: boolean;
	} = $props();

	let type = $state('');
	let alt = $state('');
	let failure = $state(false);
	let fullscreen = $state(false);
	let retry = $state(0);
    let reduced_motion = $state(true);

    onMount(() => {
        const preference = matchMedia('(prefers-reduced-motion: reduce)');
        const update = () => reduced_motion = preference.matches;
        update();
        preference.addEventListener('change', update);
        return () => preference.removeEventListener('change', update);
    });
	let url = $derived('/api/v1/storage/download/' + encodeURIComponent(src));

	$effect(() => {
		const path = '/api/v1/storage/info/' + encodeURIComponent(src);
		if (retry < 0) return;
		const controller = new AbortController();
		type = '';
		alt = '';
		failure = false;
		fullscreen = false;
		fetch(path, { signal: controller.signal }).then((response) => {
			if (!response.ok) throw new Error();
			if (controller.signal.aborted) return;
			type = response.headers.get('Content-Type') ?? '';
			const encoded = response.headers.get('X-Alt-Text');
			if (encoded) {
				try { alt = new TextDecoder().decode(Uint8Array.from(atob(encoded), (letter) => letter.charCodeAt(0))); }
				catch { alt = ''; }
			}
		}).catch(() => { if (!controller.signal.aborted) failure = true; });
		return () => controller.abort();
	});
</script>
{#if failure}
	<div class="grid gap-1">
		<p class="cq-error text-sm" role="alert">Could not load media.</p>
		<button class="cq-button cq-secondary justify-self-start" type="button" onclick={() => (retry += 1)}>Retry loading media</button>
	</div>
{:else if type.startsWith('video/')}
	<!-- svelte-ignore a11y_media_has_caption -->
	<video class={css_classes} src={url} controls {muted} autoplay={muted && !reduced_motion} loop={!reduced_motion} playsinline preload="metadata" onerror={() => (failure = true)}></video>
{:else if type}
	{#if allow_fullscreen}
		<button class="rounded-md max-w-full" type="button" aria-label={alt ? 'Enlarge image: ' + alt : 'Enlarge image'} onclick={() => (fullscreen = true)}>
			<img src={url} {alt} class={css_classes} onerror={() => (failure = true)} />
		</button>
	{:else}
		<img src={url} {alt} class={css_classes} onerror={() => (failure = true)} />
	{/if}
{:else}
	<p class={'cq-muted text-sm ' + added_thumbhash_classes} role="status">Loading media…</p>
{/if}
<Modal title={alt || 'Image preview'} bind:open={fullscreen} wide>
	{#if fullscreen}<img src={url} {alt} class="max-w-full max-h-[70dvh] m-auto object-contain" />{/if}
</Modal>
