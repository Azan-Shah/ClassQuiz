<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import LanguageToggle from './language-toggle.svelte';
	import { getLocalization } from '$lib/i18n';

	const { t } = getLocalization();
</script>

<footer class="footer">
	<div class="cq-shell flex flex-wrap gap-4 items-center justify-between">
		<div class="flex flex-wrap gap-4 text-sm">
			<span class="font-bold">ClassQuiz</span>
			<a href="/docs/attribution">Attribution</a>
			<a href="https://github.com/mawoka-myblock/ClassQuiz" target="_blank" rel="noopener"
				>Source</a
			>
			<a href="https://mawoka.eu/donate" target="_blank" rel="noopener"
				>{$t('navbar.donate')}</a
			>
		</div>
		<LanguageToggle />
	</div>
</footer>

<style>
	.footer {
		padding-block: 1.2rem;
		color: var(--cq-muted);
		background: var(--cq-surface);
		border-top: 1px solid var(--cq-border);
	}
	.footer a:hover {
		color: var(--cq-link);
		text-decoration: underline;
	}
</style>
