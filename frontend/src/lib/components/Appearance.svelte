<!-- SPDX-License-Identifier: MPL-2.0 -->
<script lang="ts">
	import { onMount } from 'svelte';

	let dark = $state(false);
	onMount(() => {
		dark = document.documentElement.classList.contains('dark');
	});

	function toggle() {
		dark = !dark;
		document.documentElement.classList.toggle('dark', dark);
		localStorage.setItem('theme', dark ? 'dark' : 'light');
	}
</script>

<button type="button" class="cq-button cq-secondary text-sm" aria-pressed={dark} onclick={toggle}>
	{dark ? 'Light mode' : 'Dark mode'}
</button>
