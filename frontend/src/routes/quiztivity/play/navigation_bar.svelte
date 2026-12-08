<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';

	let {
		index,
		count,
		onNavigate,
		onFinish
	}: {
		index: number;
		count: number;
		onNavigate: (index: number) => void;
		onFinish: () => void;
	} = $props();

	const { t } = getLocalization();
</script>

<nav
	class="cq-card flex flex-wrap items-center justify-between gap-3 p-3 mt-4"
	aria-label="Activity pages"
>
	<button
		class="cq-button cq-secondary"
		type="button"
		disabled={index === 0}
		onclick={() => onNavigate(index - 1)}>{$t('words.back')}</button
	>
	<span class="cq-muted cq-numeric">Page {index + 1} of {count}</span>
	{#if index === count - 1}
		<button class="cq-button cq-primary" type="button" onclick={onFinish}
			>{$t('words.finish')}</button
		>
	{:else}
		<button class="cq-button cq-primary" type="button" onclick={() => onNavigate(index + 1)}
			>{$t('words.next')}</button
		>
	{/if}
</nav>
