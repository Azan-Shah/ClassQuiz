<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { ABCDAnswerWithoutSolution, ReturnQuestion } from '$lib/quiz_types';
	import { get_foreground_color } from '$lib/helpers';
	import { kahoot_icons } from '$lib/play/kahoot_mode_assets/kahoot_icons';
	import { answer_palette } from '$lib/play/answer-palette';

	interface Props {
		options: ABCDAnswerWithoutSolution[];
		selected_answer?: string;
		game_mode?: string;
		disabled?: boolean;
		selected_language?: string;
		translations?: Record<string, ReturnQuestion>;
	}

	let {
		options,
		selected_answer = $bindable(),
		game_mode,
		disabled,
		selected_language,
		translations
	}: Props = $props();
	let selections = $state<number[]>([]);
	let localized = $derived(
		(selected_language ? translations?.[selected_language]?.answers : undefined) as
			ABCDAnswerWithoutSolution[] | undefined
	);

	function toggle(index: number) {
		selections = selections.includes(index)
			? selections.filter((item) => item !== index)
			: [...selections, index];
		selected_answer = [...selections].sort((a, b) => a - b).join('');
	}
</script>

<div class="grid gap-3 sm:grid-cols-2">
	{#each options as answer, index}
		{@const color = answer.color || answer_palette[index % answer_palette.length]}
		{@const label = String.fromCharCode(65 + index)}
		<button
			type="button"
			class="cq-answer"
			{disabled}
			aria-pressed={selections.includes(index)}
			onclick={() => toggle(index)}
		>
			<span
				class="cq-answer-key"
				style:--option-color={color}
				style:--option-ink={get_foreground_color(color)}
			>
				{#if game_mode === 'kahoot' && kahoot_icons[index]}
					<img class="size-5" alt="" src={kahoot_icons[index]} />
				{:else}{label}{/if}
			</span>
			<span class="grow"
				>{game_mode === 'kahoot'
					? `Option ${label}`
					: (localized?.[index]?.answer ?? answer.answer)}</span
			>
			{#if selections.includes(index)}<span aria-hidden="true">✓</span>{/if}
		</button>
	{/each}
</div>
