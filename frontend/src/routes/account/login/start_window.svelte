<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import OAuthBlock from './oauth_block.svelte';
	import { registration_disabled } from '$lib/config';

	let { session_data = $bindable({}), step = $bindable() } = $props();

	const { t } = getLocalization();
	let email = $state('');
	let emailEmpty = $derived(email.trim() === '');
	let isSubmitting = $state(false);
	let startError = $state('');

	const start_login = async (e: Event): Promise<void> => {
		e.preventDefault();
		if (emailEmpty || isSubmitting) return;
		isSubmitting = true;
		startError = '';
		try {
			const res = await fetch('/api/v1/login/start', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ email: email.trim() })
			});
			if (!res.ok) {
				startError = 'Could not start sign-in. Try again.';
				return;
			}
			const session = await res.json();
			if (
				typeof session?.session_id !== 'string' ||
				!Array.isArray(session.step_1) ||
				session.step_1.length === 0 ||
				!Array.isArray(session.step_2)
			) {
				startError = 'Could not start sign-in. Try again.';
				return;
			}
			session_data = session;
			step = 1;
		} catch {
			startError = 'Could not reach ClassQuiz. Check your connection and try again.';
		} finally {
			isSubmitting = false;
		}
	};
</script>

<div class="px-6 py-4">
	<h2 class="text-3xl font-bold text-center text-gray-700 dark:text-white">ClassQuiz</h2>

	<h3 class="mt-1 text-xl font-medium text-center text-gray-600 dark:text-gray-200">
		{$t('login_page.welcome_back')}
	</h3>

	<p class="mt-1 text-center text-gray-500 dark:text-gray-400">
		{$t('login_page.login_or_create_account')}
	</p>

	<form onsubmit={start_login}>
		<div class="w-full mt-4">
			<div class="dark:bg-gray-800 bg-white p-4 rounded-lg">
				<div class="relative bg-inherit w-full">
					<input
						id="email"
						bind:value={email}
						name="email"
						type="text"
						class="w-full peer bg-transparent h-10 rounded-lg text-gray-700 dark:text-white placeholder-transparent ring-2 px-2 ring-gray-500 focus:ring-sky-600 focus:outline-hidden focus:border-rose-600"
						placeholder={$t('login_page.email_or_username')}
						autocomplete="username"
						aria-describedby={startError ? 'login-start-error' : undefined}
						oninput={() => (startError = '')}
					/>
					<label
						for="email"
						class="absolute cursor-text left-0 -top-3 text-sm text-gray-700 dark:text-white bg-inherit mx-1 px-1 peer-placeholder-shown:text-base peer-placeholder-shown:text-gray-500 peer-placeholder-shown:top-2 peer-focus:-top-3 peer-focus:text-sky-600 peer-focus:text-sm transition-all"
					>
						{$t('login_page.email_or_username')}
					</label>
				</div>
			</div>
			{#if startError}
				<p
					id="login-start-error"
					role="alert"
					style:color="var(--cq-danger)"
					class="mt-2 text-sm"
				>
					{startError}
				</p>
			{/if}
			<div class="flex flex-wrap items-center justify-between gap-2 mt-4">
				<a
					href="/account/reset-password"
					class="text-sm text-gray-600 dark:text-gray-200 hover:text-gray-500"
					>{$t('register_page.forgot_password?')}</a
				>

				<button
					class="cq-button cq-primary"
					disabled={emailEmpty || isSubmitting}
					type="submit"
				>
					{isSubmitting ? 'Connecting…' : $t('words.continue')}
				</button>
			</div>
			<OAuthBlock />
		</div>
	</form>
</div>

{#if !registration_disabled}
	<div class="flex items-center justify-center py-4 text-center bg-gray-50 dark:bg-gray-700">
		<span class="text-sm text-gray-600 dark:text-gray-200"
			>{$t('login_page.already_have_account')}
		</span>

		<a
			href="/account/register"
			class="mx-2 text-sm font-bold text-blue-500 dark:text-blue-400 hover:underline"
			>{$t('words.register')}</a
		>
	</div>
{/if}
