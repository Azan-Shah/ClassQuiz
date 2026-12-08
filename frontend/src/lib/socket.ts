// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

import { browser } from '$app/environment';
import { onDestroy } from 'svelte';
import { io } from 'socket.io-client';

export const socket = io();

// Attach listeners only for the lifetime of the current Svelte screen.
export function onSocket(
	event: string,
	handler: (...args: Parameters<Parameters<typeof socket.on>[1]>) => void
) {
	if (!browser) return;
	socket.on(event, handler);
	onDestroy(() => {
		socket.off(event, handler);
	});
}
