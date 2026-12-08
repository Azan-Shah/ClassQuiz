import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';

interface WorkspaceItem {
	id: string;
	title: string;
	updated_at: string;
}

export interface WorkspaceQuiz extends WorkspaceItem {
	description: string | null;
	cover_image: string | null;
	public: boolean;
	likes: number;
	dislikes: number;
	plays: number;
	views: number;
}

export const load: PageLoad = async ({ fetch }) => {
	const response = await fetch('/api/v1/quiz/workspace');
	if (!response.ok) error(response.status, 'Could not load your workspace.');
	const workspace: { quizzes: WorkspaceQuiz[]; activities: WorkspaceItem[] } = await response.json();
	return workspace;
};
