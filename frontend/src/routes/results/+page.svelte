<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { PageData } from './$types';
	import { getLocalization } from '$lib/i18n';

	const { t } = getLocalization();

	interface Props {
		data: PageData;
	}

	let { data }: Props = $props();
</script>

<div class="cq-workspace">
	<h1 class="cq-workspace-title mb-5">{$t('words.results')}</h1>
	<div class="flex justify-center w-full">
		<div class="cq-card w-full overflow-auto p-4">
			{#if data.results.length === 0}
				<p class="text-center text-3xl mt-8">{$t('results_page.no_results_so_far')}</p>
			{:else}
				<table class="cq-numeric w-full min-w-[32rem]">
					<thead>
						<tr class="border-b-2 border-(--cq-border) text-left">
							<th class="border-r border-(--cq-border) p-1 mx-auto"
								>{$t('results_page.quiz_title')}
							</th>
							<th class="border-r border-(--cq-border) p-1 mx-auto"
								>{$t('results_page.date_played')}
							</th>
							<th class="border-r border-(--cq-border) p-1 mx-auto"
								>{$t('results_page.player_count')}
							</th>
							<th class="mx-auto p-1">{$t('words.note')}</th>
						</tr>
					</thead>
					<tbody>
						{#each data.results as result (result.id)}
							<tr class="text-left">
								<td class="border-r border-(--cq-border) p-1"
									><a href="/results/{result.id}" class="underline text-lg"
										>{@html result.title}</a
									></td
								>
								<td class="border-r border-(--cq-border) p-1"
									>{new Date(result.timestamp).toLocaleString()}</td
								>
								<td class="border-r border-(--cq-border) p-1"
									>{result.player_count}</td
								>
								<td class:p-1={result.note}>
									{#if result.note}
										{result.note}
									{/if}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			{/if}
		</div>
	</div>
	{#if data.firstPage || data.nextPage}
		<nav aria-label="Result pages" class="mt-4 flex flex-wrap gap-2">
			{#if data.firstPage}
				<a class="cq-button cq-secondary" href={data.firstPage}>First page</a>
			{/if}
			{#if data.nextPage}
				<a class="cq-button cq-secondary" href={data.nextPage}>Next page</a>
			{/if}
		</nav>
	{/if}
</div>
