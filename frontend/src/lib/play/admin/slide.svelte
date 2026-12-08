<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { Question } from '$lib/quiz_types';
	import { onMount } from 'svelte';
	import Pikaso from 'pikaso';

	interface Props {
		question: Question;
	}

	let { question }: Props = $props();

	let canvas_el: HTMLDivElement;
	let img_src = $state('');
	let invalid = $state(false);

	onMount(() => {
		if (typeof question.answers !== 'string' || !question.answers) return;
		let canvas: Pikaso | undefined;
		try {
			const data = JSON.parse(question.answers);
			const width = Math.min(3840, Number(data?.stage?.attrs?.width) || 1280);
			const height = Math.min(2160, Number(data?.stage?.attrs?.height) || 720);
			canvas = new Pikaso({
				container: canvas_el,
				width: Math.max(1, width),
				height: Math.max(1, height),
				snapToGrid: {},
				selection: { interactive: false }
			});
			canvas.import.json(data);
			img_src = canvas.export.toImage();
		} catch {
			invalid = true;
		}
		return () => canvas?.board.stage.destroy();
	});
</script>

<div aria-hidden="true" class="render-source" bind:this={canvas_el}></div>
{#if img_src}
	<img
		src={img_src}
		alt={question.question.replace(/<[^>]*>/g, ' ') || 'Slide image'}
		class="max-w-full max-h-[60dvh] object-contain mx-auto"
	/>
{:else if invalid}
	<p class="cq-muted" role="status">Slide preview is unavailable.</p>
{/if}

<style>
	.render-source {
		position: absolute;
		width: 1px;
		height: 1px;
		overflow: hidden;
		visibility: hidden;
		pointer-events: none;
	}
</style>
