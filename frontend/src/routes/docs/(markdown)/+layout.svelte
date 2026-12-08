<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import '$lib/hljs.css';
	interface Props {
		children?: import('svelte').Snippet;
	}

	let { children }: Props = $props();

	onMount(async () => {
		const { default: hljs } = await import('highlight.js/lib/common');
		hljs.highlightAll();
	});
</script>

<article
	class="prose prose-sm sm:prose lg:prose-lg xl:prose-xl w-full min-w-0 mx-auto mt-10 prose-slate px-4 dark:prose-invert"
>
	{@render children?.()}
</article>
