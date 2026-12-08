<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	interface Props {
		title: string;
		description: string;
		cover_image: string | undefined;
	}

	let { title, description, cover_image }: Props = $props();
</script>

<section class="cq-slide text-center grid justify-items-center gap-5">
	<h1 class="cq-slide-title">{@html title}</h1>
	<p class="cq-muted text-lg">{@html description}</p>
	{#if cover_image}
		<div class="flex justify-center align-middle items-center">
			<div class="h-[30vh] m-auto w-auto mt-12">
				<img
					class="max-h-full max-w-full block"
					src="/api/v1/storage/download/{cover_image}"
					alt="Not provided"
				/>
			</div>
		</div>
	{/if}
	<p class="cq-status" role="status">Waiting for the presenter</p>
</section>
