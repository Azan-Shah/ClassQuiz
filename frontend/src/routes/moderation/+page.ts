// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0
import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';

export const load = (async ({ fetch, url }) => {
	const requested_page = Number(url.searchParams.get('page') ?? '1');
	const page = Number.isSafeInteger(requested_page) && requested_page > 0 ? requested_page : 1;
	const all_filter = url.searchParams.get('all');
	const all = all_filter !== null && all_filter !== 'false';
	const resp = await fetch(
		`/api/v1/moderation/quizzes?page=${page}&all=${all ? 'true' : 'false'}`
	);
	if (!resp.ok) error(resp.status, 'Could not load quizzes for moderation.');
	const quizzes = await resp.json();
	return {
		page,
		all,
		quizzes
	};
}) satisfies PageLoad;
