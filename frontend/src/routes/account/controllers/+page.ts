// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import type { PageLoad } from './$types';

interface Controller {
    id: string;
    name: string;
    player_name: string;
    first_seen?: string;
    last_seen?: string;
    os_version?: string;
}

export const load = (async ({ fetch }) => {
    try {
        const response = await fetch('/api/v1/box-controller/web/list');
        if (!response.ok) throw new Error();
        return { controllers: (await response.json()) as Controller[], failed: false };
    } catch {
        return { controllers: [], failed: true };
    }
}) satisfies PageLoad;
