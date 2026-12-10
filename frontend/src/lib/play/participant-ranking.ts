// SPDX-License-Identifier: MPL-2.0

export interface Standing {
	name: string;
	score: number;
	place: number;
}

export function rank_players(
	scores: Readonly<Record<string, number>>,
	exclude_round?: ReadonlyMap<string, number>
): Standing[] {
	return Object.entries(scores)
		.map(([name, score]) => ({ name, score: score - (exclude_round?.get(name) ?? 0) }))
		.filter(({ score }) => score > 0)
		.sort((a, b) => b.score - a.score)
		.map((player, index) => ({ ...player, place: index + 1 }));
}
