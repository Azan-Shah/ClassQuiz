// SPDX-FileCopyrightText: 2026 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import type { Player } from '$lib/admin.ts';
import type { AnswerReturnData, PlayGame } from '$lib/quiz_types';

/**
 * Interface that include all the game states for the admin page.
 * Still in development and not used everywhere but should be a good practice
 */
export interface IGameState {
	game_id: string;
	players: Player[];
	player_scores: Record<string, number>;
	selected_question: number;
	timer_res: string | undefined;
	question_results: AnswerReturnData[] | null;
	answer_count: number;
	poll_counts: Record<string, number>;
	shown_question_now: number;
	final_results: Record<string, AnswerReturnData[]> | null;
	game_started: boolean;
	quiz_data: PlayGame;
	control_visible: boolean;

}
