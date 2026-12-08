// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import type { PageServerLoad } from './$types';

export const load = (({ setHeaders }) => {
	// The bundled single-threaded encoder does not require cross-origin isolation.
	setHeaders({
		'Cross-Origin-Opener-Policy': 'same-origin'
	});
}) satisfies PageServerLoad;
