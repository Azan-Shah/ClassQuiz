<script lang="ts">
	import { page } from '$app/state';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	navbarVisible.visible = true;
</script>

<svelte:head><title>Saved result unavailable - ClassQuiz</title></svelte:head>

<main class="cq-workspace">
	<section class="cq-slide grid gap-4">
		<h1 class="cq-slide-title">
			{page.status === 404 ? 'Saved result not found' : 'Saved result unavailable'}
		</h1>
		<p class="cq-muted">
			{page.status === 404
				? 'Check the link or choose a session from Results.'
				: 'Try opening this result again from Results.'}
		</p>
		<a class="cq-button cq-primary justify-self-start" href="/results">Back to results</a>
	</section>
</main>
