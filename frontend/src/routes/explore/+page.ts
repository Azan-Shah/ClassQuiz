import type { PageLoad } from './$types';
import type { SearchHit } from '$lib/search-card.svelte';

export const load: PageLoad = async ({ fetch, url }) => {
	const page = Math.min(1000, Math.max(1, Number.parseInt(url.searchParams.get('page') ?? '1', 10) || 1));
	const limit = 24;
	try {
		const response = await fetch('/api/v1/search/', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ q: '*', sort: ['created_at:desc'], offset: (page - 1) * limit, limit })
		});
		if (!response.ok) throw new Error();
		const { hits }: { hits: (SearchHit | null)[] } = await response.json();
		return { quizzes: hits.filter((hit): hit is SearchHit => hit !== null), page, hasMore: hits.length === limit, failed: false };
	} catch {
		return { quizzes: [], page, hasMore: false, failed: true };
	}
};
