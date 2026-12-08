<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { navbarVisible } from '$lib/stores.svelte';
	import { getLocalization } from '$lib/i18n';
	import Footer from '$lib/footer.svelte';

	const { t } = getLocalization();
	navbarVisible.visible = true;
</script>

<svelte:head>
	<title>ClassQuiz · Synturn</title>
	<meta name="description" content="ClassQuiz for Synturn training, quizzes and live polls." />
</svelte:head>

<main class="cq-shell landing">
	<section class="cq-card welcome">
		<div>
			<p class="text-sm font-semibold cq-muted">Synturn</p>
			<h1>ClassQuiz</h1>
			<p class="cq-muted text-lg">
				Join a live quiz or poll, or open your workspace to present one.
			</p>
			<div class="mt-7 flex flex-wrap gap-3">
				<a class="cq-button cq-primary" href="/play">Join a session</a>
				<a class="cq-button cq-secondary" href="/account/login?returnTo=/dashboard"
					>{$t('words.login')}</a
				>
			</div>
		</div>
		<div class="preview" aria-hidden="true">
			<p>Which topic should we cover next?</p>
			<div><span style:--share="82%">Quality</span></div>
			<div><span style:--share="62%">Safety</span></div>
			<div><span style:--share="42%">Productivity</span></div>
		</div>
	</section>
</main>
<Footer />

<style>
	.landing {
		min-height: calc(100dvh - 9rem);
		display: grid;
		align-items: center;
		padding-block: clamp(2rem, 8vw, 6rem);
	}
	.welcome {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: clamp(1.5rem, 5vw, 5rem);
		align-items: center;
		padding: clamp(1.5rem, 6vw, 5.5rem);
		box-shadow: var(--cq-shadow);
	}
	h1 {
		font-size: clamp(3rem, 8vw, 7rem);
		letter-spacing: -0.065em;
		line-height: 1;
		font-weight: 780;
		margin: 0.4rem 0 1rem;
	}
	.preview {
		padding: clamp(1rem, 3vw, 2rem);
		border: 1px solid var(--cq-border);
		background: var(--cq-canvas);
		border-radius: var(--cq-radius);
		display: grid;
		gap: 0.65rem;
	}
	.preview p {
		font-size: clamp(1.125rem, 2.5vw, 1.65rem);
		line-height: 1.2;
		font-weight: 700;
		margin-bottom: 0.55rem;
	}
	.preview div {
		border-radius: 0.45rem;
		background: var(--cq-secondary);
	}
	.preview span {
		display: block;
		background: var(--cq-tint);
		border-inline-start: 0.25rem solid var(--cq-accent);
		color: var(--cq-ink);
		padding: 0.35rem 0.6rem;
		min-width: max-content;
		width: var(--share);
		border-radius: 0.45rem;
		font-size: 0.875rem;
	}
	@media (max-width: 46rem) {
		.welcome {
			grid-template-columns: minmax(0, 1fr);
		}
	}
</style>
