<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import Modal from '$lib/components/Modal.svelte';
	import { getLocalization } from '$lib/i18n';

	const { t } = getLocalization();

	const item_count = {
		skin_color: 7,
		top_type: 35,
		hair_color: 10,
		facial_hair_type: 6,
		facial_hair_color: 10,
		mouth_type: 12,
		eyebrow_type: 13,
		accessories_type: 7,
		hat_color: 15,
		clothe_type: 9,
		clothe_color: 15,
		clothe_graphic_type: 11
	};

	const translation_map = {
		skin_color: $t('avatar_settings.skin_color'),
		top_type: $t('avatar_settings.top_type'),
		hair_color: $t('avatar_settings.hair_color'),
		facial_hair_type: $t('avatar_settings.facial_hair_type'),
		facial_hair_color: $t('avatar_settings.facial_hair_color'),
		mouth_type: $t('avatar_settings.mouth_type'),
		eyebrow_type: $t('avatar_settings.eyebrow_type'),
		accessories_type: $t('avatar_settings.accessories_type'),
		hat_color: $t('avatar_settings.hat_color'),
		clothe_type: $t('avatar_settings.clothe_type'),
		clothe_color: $t('avatar_settings.clothe_color'),
		clothe_graphic_type: $t('avatar_settings.clothe_graphic_type')
	};

	let data = $state({
		skin_color: 0,
		top_type: 0,
		hair_color: 0,
		facial_hair_type: 0,
		facial_hair_color: 0,
		mouth_type: 0,
		eyebrow_type: 0,
		accessories_type: 0,
		hat_color: 0,
		clothe_type: 0,
		clothe_color: 0,
		clothe_graphic_type: 0
	});

	const data_keys = Object.keys(data) as (keyof typeof item_count)[];
	let index = $state(0);
	let field = $derived(data_keys[index]);
	let review = $state(false);
	let saving = $state(false);
	let saved = $state(false);
	let failure = $state('');

	function image_url(overrides: Partial<typeof data> = {}) {
		const params = new URLSearchParams(Object.entries({ ...data, ...overrides }).map(([key, value]) => [key, String(value)]));
		return '/api/v1/avatar/custom?' + params;
	}

	async function save() {
		if (saving || saved) return;
		saving = true;
		failure = '';
		try {
			const response = await fetch(image_url().replace('/custom?', '/save?'), { method: 'POST' });
			if (!response.ok) throw new Error();
			saved = true;
		} catch { failure = 'Could not save your avatar. Try again.'; }
		finally { saving = false; }
	}
</script>

<main class="cq-workspace grid gap-4">
	<a class="underline justify-self-start" href="/account/settings">← Account settings</a>
	<h1 class="cq-workspace-title">Edit avatar</h1>
	<div class="grid gap-4 md:grid-cols-[12rem_minmax(0,1fr)]">
		<section class="cq-card p-3 self-start">
			<h2 class="font-semibold">Preview</h2>
			<img src={image_url()} class="w-28 max-w-full m-auto" alt="Your avatar preview" />
		</section>
		<section class="cq-card p-4 grid gap-3">
			<label class="grid gap-1">Appearance category
				<select class="cq-input" bind:value={index}>
					{#each data_keys as option, i}<option value={i}>{translation_map[option]}</option>{/each}
				</select>
			</label>
			<div class="grid grid-cols-3 sm:grid-cols-4 lg:grid-cols-6 gap-2">
				{#each Array.from({ length: item_count[field] }, (_, i) => i) as option}
					<button type="button" class="cq-button cq-secondary flex-col min-w-0 p-1" aria-pressed={data[field] === option}
						aria-label={translation_map[field] + ' option ' + (option + 1)}
						onclick={() => { data[field] = option; saved = false; }}>
						<img src={image_url({ [field]: option })} class="w-full max-w-18" alt="" loading="lazy" />
						<span class="text-xs">{data[field] === option ? 'Selected' : option + 1}</span>
					</button>
				{/each}
			</div>
			<div class="flex flex-wrap gap-2">
				<button class="cq-button cq-secondary" type="button" disabled={index === 0} onclick={() => (index -= 1)}>Previous category</button>
				<button class="cq-button cq-secondary" type="button" disabled={index === data_keys.length - 1} onclick={() => (index += 1)}>Next category</button>
				<button class="cq-button cq-primary" type="button" onclick={() => { failure = ''; review = true; }}>Review avatar</button>
			</div>
		</section>
	</div>
</main>
<Modal title="Review avatar" bind:open={review} busy={saving}>
	<div class="grid gap-3">
		<img src={image_url()} class="w-40 max-w-full m-auto" alt="Avatar to save" />
		{#if failure}<p class="cq-error" role="alert">{failure}</p>{/if}
		{#if saved}<p class="cq-success" role="status">Avatar saved.</p>{/if}
		<div class="flex flex-wrap gap-2">
			<button class="cq-button cq-secondary" type="button" disabled={saving} onclick={() => (review = false)}>Back to editing</button>
			{#if saved}<a class="cq-button cq-secondary" href="/account/settings">Account settings</a>{:else}
				<button class="cq-button cq-primary" type="button" disabled={saving} onclick={save}>{saving ? 'Saving…' : 'Save avatar'}</button>
			{/if}
		</div>
	</div>
</Modal>
