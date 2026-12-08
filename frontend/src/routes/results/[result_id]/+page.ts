// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0
import { error, redirect } from '@sveltejs/kit';
import type { PageLoad } from './$types';
import { is_id } from '$lib/ids';

export const load: PageLoad = async ({ params, fetch, url }) => {
	if (!is_id(params.result_id)) error(404, 'Saved result not found.');
	const response = await fetch(`/api/v1/results/${params.result_id}?include_quiz=true`).catch(
		() => {
			error(503, 'Could not reach the results service. Try again.');
		}
	);
	if (response.status === 401)
		redirect(303, `/account/login?returnTo=${encodeURIComponent(url.pathname)}`);
	if (response.status === 403 || response.status === 404) error(404, 'Saved result not found.');
	if (!response.ok) error(response.status, 'Could not load this result. Try again.');
	return { results: await response.json() };
};
