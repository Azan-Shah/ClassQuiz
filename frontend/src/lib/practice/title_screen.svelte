<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import type { PublicQuiz } from '$lib/quiz_types';

	let { data, selected_language }: { data: PublicQuiz; selected_language?: string } = $props();
	const { t } = getLocalization();
	let translation = $derived(
		selected_language ? data.meta_translations?.[selected_language] : undefined
	);
</script>

<section class="cq-slide grid gap-4 min-w-0 wrap-anywhere">
	<span class="cq-status justify-self-start">{$t('words.practice')}</span>
	<h1 class="cq-slide-title">{@html translation?.title ?? data.title}</h1>
	{#if translation?.description || data.description}
		<div class="cq-muted">{@html translation?.description ?? data.description}</div>
	{/if}
	{#if data.cover_image}
		<img
			src="/api/v1/storage/download/{data.cover_image}"
			alt=""
			class="max-h-[30dvh] max-w-full object-contain"
		/>
	{/if}
</section>
