// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';

interface ResultSummaryPage {
	items: {
		id: string;
		title: string;
		timestamp: string;
		note: string | null;
		player_count: number;
	}[];
	next_cursor: string | null;
}

export const load: PageLoad = async ({ fetch, url }) => {
	const params = new URLSearchParams();
	const cursor = url.searchParams.get('cursor');
	const quizId = url.searchParams.get('quiz_id');
	if (cursor) params.set('cursor', cursor);
	if (quizId) params.set('quiz_id', quizId);

	const res = await fetch(`/api/v1/results/summary?${params}`);
	if (!res.ok) error(res.status, 'Could not load results');

	function resultsUrl(nextCursor: string | null) {
		const query = new URLSearchParams();
		if (quizId) query.set('quiz_id', quizId);
		if (nextCursor) query.set('cursor', nextCursor);
		return query.size ? `/results?${query}` : '/results';
	}

	const page: ResultSummaryPage = await res.json();
	return {
		results: page.items,
		quizId,
		firstPage: cursor ? resultsUrl(null) : null,
		nextPage: page.next_cursor ? resultsUrl(page.next_cursor) : null
	};
};
