<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import type { PageData } from './$types';
	import { signedIn } from '$lib/stores';
	import StartGame from '$lib/dashboard/start_game.svelte';
	import DownloadQuiz from '$lib/components/DownloadQuiz.svelte';

	let { data }: { data: PageData } = $props();
	let present = $state<string | null>(null);
	let download = $state<string | null>(null);
</script>

<svelte:head><title>ClassQuiz - {data.user.username}</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<header class="cq-card p-4 flex flex-wrap items-center gap-4">
		<img class="size-16 rounded-lg" src="/api/v1/users/avatar/{data.user.id}" alt="" />
		<div class="cq-wrap">
			<h1 class="cq-workspace-title">{data.user.username}</h1>
			<p class="cq-muted">Public quizzes</p>
		</div>
	</header>
	{#if !$signedIn && data.quizzes.length}
		<p class="cq-muted"><a class="underline" href={'/account/login?returnTo=' + encodeURIComponent('/user/' + data.user.id)}>Sign in</a> to host or download quizzes.</p>
	{/if}
	<div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
		{#each data.quizzes as quiz (quiz.id)}
			<article class="cq-card cq-wrap p-4 flex flex-col gap-3">
				{#if quiz.cover_image}<img class="w-full h-32 object-contain rounded-lg" src="/api/v1/storage/download/{quiz.cover_image}" alt="" loading="lazy" />{/if}
				<h2 class="text-xl font-bold">{@html quiz.title}</h2>
				{#if quiz.description}<div class="cq-muted line-clamp-3">{@html quiz.description}</div>{/if}
				<div class="flex flex-wrap gap-2 mt-auto">
					<a class="cq-button cq-primary" href="/view/{quiz.id}">View quiz</a>
					{#if $signedIn}
						<button class="cq-button cq-secondary" type="button" onclick={() => (present = quiz.id)}>Present</button>
						<button class="cq-button cq-secondary" type="button" onclick={() => (download = quiz.id)}>Download</button>
					{/if}
				</div>
			</article>
		{:else}<p class="cq-muted">This profile has no public quizzes.</p>{/each}
	</div>
</main>
{#if present}<StartGame bind:quiz_id={present} />{/if}
<DownloadQuiz bind:quiz_id={download} />
