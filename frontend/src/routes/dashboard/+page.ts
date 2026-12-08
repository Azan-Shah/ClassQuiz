// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';

export const load = (async ({ fetch }) => {
	const [quizResponse, quiztivityResponse] = await Promise.all([
		fetch('/api/v1/quiz/list?page_size=100'),
		fetch('/api/v1/quiztivity/')
	]);
	if (!quizResponse.ok) error(quizResponse.status, 'Could not load quizzes');
	if (!quiztivityResponse.ok) error(quiztivityResponse.status, 'Could not load quiztivities');
	const [quizzes, quiztivities] = await Promise.all([quizResponse.json(), quiztivityResponse.json()]);
	return {
		quizzes,
		quiztivities
	};
}) satisfies PageLoad;
