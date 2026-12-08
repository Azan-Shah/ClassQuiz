<script lang="ts">
	import { page } from '$app/state';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	navbarVisible.visible = true;
</script>

<svelte:head><title>Profile unavailable - ClassQuiz</title></svelte:head>

<main class="cq-workspace">
	<section class="cq-slide grid gap-4">
		<h1 class="cq-slide-title">
			{page.status === 404 ? 'Profile not found' : 'Profile unavailable'}
		</h1>
		<p class="cq-muted">
			{page.status === 404
				? 'Check the link or look for other quizzes in Explore.'
				: 'Try opening this profile again later.'}
		</p>
		<a class="cq-button cq-primary justify-self-start" href="/explore">Explore quizzes</a>
	</section>
</main>
