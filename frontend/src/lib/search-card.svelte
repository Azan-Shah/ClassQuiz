<!--
SPDX-FileCopyrightText: 2026 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts" module>
	export interface SearchHit {
		id: string;
		title: string;
		description: string;
		user: string;
		imported_from_kahoot?: boolean;
		languages?: string[];
		_formatted?: SearchHit;
	}
</script>

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	let { quiz }: { quiz: SearchHit } = $props();
	const { t } = getLocalization();
</script>

<article class="cq-card cq-wrap p-4">
	<h2 class="text-xl font-bold">
		<a class="underline" href="/view/{quiz.id}">{@html quiz.title}</a>
	</h2>
	{#if quiz.description}
		<div class="cq-muted mt-2 line-clamp-3">{@html quiz.description}</div>
	{/if}
	<p class="mt-3 text-sm">
		{quiz.imported_from_kahoot ? $t('explore_page.imported_by') : $t('explore_page.made_by')}
		{quiz.user}
	</p>
	{#if quiz.languages?.length}
		<p class="cq-muted text-sm">Languages {quiz.languages.join(', ')}</p>
	{/if}
</article>
