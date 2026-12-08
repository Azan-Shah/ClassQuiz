// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';
import { is_id } from '$lib/ids';

export const load: PageLoad = async ({ params, fetch }) => {
	if (!is_id(params.user_id)) error(404, 'Profile not found.');
	const user_response = await fetch(`/api/v1/community/user/${params.user_id}`).catch(() => {
		error(503, 'Could not reach the profile service. Try again.');
	});
	if (user_response.status === 404) error(404, 'Profile not found.');
	if (!user_response.ok) error(user_response.status, 'Could not load the profile.');
	const user = await user_response.json();
	if (!user?.username) error(404, 'Profile not found.');

	const quiz_response = await fetch(
		`/api/v1/community/quizzes/${params.user_id}?imported=false`
	).catch(() => {
		error(503, 'Could not load the quizzes for this profile.');
	});
	if (quiz_response.status === 404) return { user, quizzes: [] };
	if (!quiz_response.ok)
		error(quiz_response.status, 'Could not load the quizzes for this profile.');
	return { user, quizzes: await quiz_response.json() };
};
