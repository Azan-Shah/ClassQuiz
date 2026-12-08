<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { page } from '$app/state';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	navbarVisible.visible = true;
	const { t } = getLocalization();
</script>

<main class="cq-workspace">
	<section class="cq-slide grid gap-4">
		{#if page.status === 410}
			<h1 class="cq-slide-title">Activity link expired</h1>
			<p class="cq-muted">Ask the activity owner for a new link.</p>
		{:else if page.status === 404 || page.status === 400}
			<h1 class="cq-slide-title">Activity unavailable</h1>
			<p class="cq-muted">Check the link or ask the activity owner to send it again.</p>
		{:else}
			<h1 class="cq-slide-title">Could not open the activity</h1>
			<p class="cq-muted">{$t('error_page.unknown_error_text')}</p>
		{/if}
		<a class="cq-button cq-secondary justify-self-start" href="/">Home</a>
	</section>
</main>
