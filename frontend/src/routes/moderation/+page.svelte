<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { PageData } from './$types';
	import BrownButton from '$lib/components/buttons/brown.svelte';

	interface Props {
		data: PageData;
	}

	let { data }: Props = $props();

	function page_url(number: number) {
		const params = new URLSearchParams({ page: String(number) });
		if (data.all) params.set('all', 'true');
		return `/moderation?${params}`;
	}
</script>

<div class="flex flex-col p-2">
	{#each data.quizzes as quiz}
		<div class="cq-card w-full p-3 flex flex-col gap-2">
			<div class="grid grid-cols-3 h-full">
				<div class="hidden lg:flex w-auto h-full items-center relative">
					{#if quiz.cover_image}
						<img
							src="/api/v1/storage/download/{quiz.cover_image}"
							alt="user provided"
							loading="lazy"
							class="shrink-0 max-w-full max-h-full absolute rounded-sm"
						/>
					{/if}
				</div>
				<div class="my-auto mx-auto max-h-full overflow-hidden">
					<p class="text-xl text-center">{@html quiz.title}</p>
					<p class="text-sm text-center text-clip overflow-hidden">
						{@html quiz.description ?? ''}
					</p>
				</div>
				<div class="flex justify-center">
					<p class="m-auto">Questions: {quiz.questions.length}</p>
				</div>
			</div>
			<div class="flex w-full">
				<BrownButton href="/view/{quiz.id}?mod=true&autoExpand=true&autoReturn=true"
					>View</BrownButton
				>
			</div>
		</div>
	{:else}
		<p class="cq-muted p-3">No quizzes on this page.</p>
	{/each}
</div>
<div class="flex">
	<div class="grid grid-cols-3 mx-auto">
		<BrownButton disabled={data.page <= 1} href={page_url(data.page - 1)}
			>Previous Page</BrownButton
		>
		<p class="m-auto">Page {data.page}</p>
		<BrownButton
			disabled={data.quizzes.length !== 20}
			href={page_url(data.page + 1)}>Next Page</BrownButton
		>
	</div>
</div>
