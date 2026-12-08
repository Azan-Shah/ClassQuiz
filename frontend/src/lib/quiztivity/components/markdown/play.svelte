<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { Markdown } from '$lib/quiztivity/types';
	import DOMPurify from 'dompurify';
	import { marked } from 'marked';
	import { onMount } from 'svelte';

	interface Props {
		data: Markdown | undefined;
	}

	let { data }: Props = $props();

	let mounted = $state(false);
    onMount(() => { mounted = true; });
    let rendered_html = $derived(
        mounted ? DOMPurify.sanitize(marked.parse(data?.markdown ?? '', { async: false })) : ''
    );
</script>

<div class="prose dark:prose-invert">
	{@html rendered_html}
</div>
