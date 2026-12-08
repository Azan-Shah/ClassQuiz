<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import VotingResults from './voting_results.svelte';
	import { flip } from 'svelte/animate';
		import { onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import type { Question } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';

	const { t } = getLocalization();

	interface Props {
		data: any;
		question: Question;
		new_data: Array<{
			username: string;
			answer: string;
			right: boolean;
			time_taken: number;
			score: number;
		}>;
		selected_language?: string;
		translations?: { [lng: string]: Question };

	}

	let { data = $bindable(), question, new_data, selected_language, translations }: Props = $props();

	// let data_by_username = {};

	const group_username_by_score = (new_d: any[]): object => {
		let ret_data = {};
		for (const i of new_data) {
			ret_data[i.username] = i.score;
		}
		return ret_data;
	};
	let score_by_username = $derived(group_username_by_score(new_data));

	let player_names = $derived(Object.keys(data).sort((a, b) => {
		const scoreA = parseFloat(data[a]) || 0;
		const scoreB = parseFloat(data[b]) || 0;
		return scoreB - scoreA;
	}));

	if (JSON.stringify(data) === '{}') {
		for (const i of new_data) {
			data[i.username] = 0;
		}
	}

	let show_new_score_clicked = $state(false);
	let reduction = $state(false);

	const show_new_score = () => {
		for (const i of player_names) {
			if (isNaN(data[i])) {
				data[i] = 0;
			}
			
			data[i] = (score_by_username[i] ?? 0) + data[i];
		}
		for (const i of new_data) {
			if (!data[i.username]) {
				data[i.username] = score_by_username[i.username];
			}
		}
		show_new_score_clicked = true;
	};

	onMount(() => {
		reduction = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		const delay = setTimeout(show_new_score, reduction ? 0 : 450);
		return () => clearTimeout(delay);
	});

	// https://svelte.dev/repl/96a58afdea2248a5b7e489160ffba887?version=3.44.2
</script>

<div class="grid gap-6">
	<div class="cq-card overflow-auto">
		<div>
			<table class="cq-numeric w-full text-base lg:text-lg text-start">
				<thead>
					<tr>
						<th class="p-2 text-start border-b border-[var(--cq-border)]"
							>{$t('words.name')}</th
						>
						<th class="p-2 text-start border-b border-[var(--cq-border)]"
							>{$t('words.point', { count: 2 })}</th
						>
						{#if show_new_score_clicked}
							<th class="p-2 text-start border-b border-[var(--cq-border)]"
								>{$t('play_page.points_added')}
							</th>
						{/if}
					</tr>
				</thead>
				<tbody>
					{#each player_names as player, i (player)}
						<tr animate:flip={{ duration: reduction ? 0 : 200 }}>
							<td class:hidden={i > 3} class="p-2 border-b border-[var(--cq-border)]"
								>{player}</td
							>
							<td class:hidden={i > 3} class="p-2">{data[player]}</td>
							{#if show_new_score_clicked}
								<td
									class:hidden={i > 3}
									class="p-2"
									class:text-red-600={score_by_username[player] === 0 ||
										score_by_username[player] === undefined}
								>
									+{score_by_username[player] ?? '0'}
								</td>
							{/if}
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</div>
	{#if [QuizQuestionType.ABCD, QuizQuestionType.VOTING, QuizQuestionType.TEXT].includes(question.type)}
		<div class="mt-2">
			<VotingResults data={new_data} {question} {selected_language} {translations} />
		</div>
	{/if}
</div>
