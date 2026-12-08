// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

/// <reference types="@sveltejs/kit" />

// See https://kit.svelte.dev/docs/types#app
// for information about these interfaces
// and what to do when importing types
declare namespace App {
	interface Locals {
		email: string | null;
	}

	// interface Platform {}

	// interface Stuff {}
}

interface Window {
	plausible?: (event: string, data?: { props: Record<string, unknown> }) => void;
	hcaptcha?: {
		render: (container: string, options: { sitekey: string; size: 'invisible'; theme: 'light' | 'dark' }) => string | number;
		execute: (widget: string | number, options: { async: true }) => Promise<{ response: string }>;
		remove?: (widget: string | number) => void;
	};
	grecaptcha?: {
		ready: (callback: () => void) => void;
		execute: (key: string, options: { action: string }) => Promise<string>;
	};
}
