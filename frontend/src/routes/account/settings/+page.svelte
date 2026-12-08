<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { onMount } from 'svelte';
	import { UAParser } from 'ua-parser-js';
	import Modal from '$lib/components/Modal.svelte';
	import { account_data, account_request, AccountRequestError } from '$lib/account/request';

	interface User { id: string; username: string; email: string }
	interface LoginSession { id: string; created_at: string; last_seen: string; user_agent: string }
	interface ApiKey { key: string }

	let user = $state<User>();
	let keys = $state<ApiKey[]>([]);
	let sessions = $state<LoginSession[]>([]);
	let current_session = $state<string>();
	let loading = $state(true);
	let failures = $state({ profile: false, keys: false, sessions: false });
	let old_password = $state('');
	let new_password = $state('');
	let repeat = $state('');
	let password_pending = $state(false);
	let password_error = $state('');
	let changed = $state(false);
	let adding_key = $state(false);
	let key_feedback = $state('');
	let key_failure = $state('');
	let session_feedback = $state('');
	let action = $state<{ type: 'key' | 'session'; id: string }>();
	let action_open = $state(false);
	let action_pending = $state(false);
	let action_error = $state('');

	async function load() {
		loading = true;
		const [profile, key_list, session_list, current] = await Promise.allSettled([
			account_data<User>('me'),
			account_data<ApiKey[]>('api_keys'),
			account_data<LoginSession[]>('sessions/list'),
			account_data<{ id: string }>('session')
		]);
		failures = { profile: profile.status === 'rejected', keys: key_list.status === 'rejected',
			sessions: session_list.status === 'rejected' };
		if (profile.status === 'fulfilled') user = profile.value;
		if (key_list.status === 'fulfilled') keys = key_list.value;
		if (session_list.status === 'fulfilled') sessions = session_list.value;
		if (current.status === 'fulfilled') current_session = current.value.id;
		loading = false;
	}
	onMount(() => { void load(); });

	async function change_password(event: SubmitEvent) {
		event.preventDefault();
		if (password_pending || changed) return;
		password_error = '';
		if (new_password !== repeat) { password_error = 'The new passwords do not match.'; return; }
		password_pending = true;
		try {
			await account_request('password/update', 'PUT', { old_password, new_password });
			old_password = ''; new_password = ''; repeat = '';
			changed = true;
		} catch (error) {
			password_error = error instanceof AccountRequestError && error.status === 400
				? 'The current password was not accepted. Try again.' : 'Could not change the password. Try again.';
		} finally { password_pending = false; }
	}

	async function add_key() {
		if (adding_key) return;
		adding_key = true;
		key_feedback = '';
		key_failure = '';
		try {
			const entry = await account_data<ApiKey>('api_keys', 'POST');
			keys = [...keys, entry];
			key_feedback = 'API key added.';
		} catch { key_failure = 'Could not add an API key. Try again.'; }
		finally { adding_key = false; }
	}

	async function copy_key(key: string) {
		key_feedback = '';
		key_failure = '';
		try { await navigator.clipboard.writeText(key); key_feedback = 'API key copied.'; }
		catch { key_failure = 'Could not copy the key. Select its text to copy it manually.'; }
	}

	function confirm_action(type: 'key' | 'session', id: string) {
		action = { type, id };
		action_error = '';
		action_open = true;
	}

	async function remove() {
		if (!action || action_pending) return;
		const { type, id } = action;
		action_pending = true;
		action_error = '';
		try {
			const path = type === 'key' ? 'api_keys?' + new URLSearchParams({ api_key: id }) : 'sessions/' + encodeURIComponent(id);
			await account_request(path, 'DELETE');
			if (type === 'key') {
				keys = keys.filter((entry) => entry.key !== id);
				key_feedback = 'API key revoked.';
			} else {
				sessions = sessions.filter((session) => session.id !== id);
				session_feedback = 'Device signed out.';
				if (id === current_session) window.location.assign('/api/v1/users/logout');
			}
			action_open = false;
		} catch { action_error = 'Could not complete this action. Try again.'; }
		finally { action_pending = false; }
	}

	function device(agent: string) {
		const result = new UAParser(agent).getResult();
		return [result.browser.name, result.os.name].filter(Boolean).join(' · ') || 'Unknown device';
	}
</script>

<svelte:head><title>ClassQuiz - Settings</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<h1 class="cq-workspace-title">Account settings</h1>
	{#if loading}<p role="status">Loading account settings…</p>{/if}
	{#if failures.profile || failures.keys || failures.sessions}
		<p class="cq-error" role="alert">Some account settings could not load.</p>
		<button class="cq-button cq-secondary justify-self-start" type="button" disabled={loading} onclick={load}>Retry loading settings</button>
	{/if}
	{#if user}
		<section class="cq-card p-4 grid gap-3">
			<div class="flex flex-wrap gap-3 items-center">
				<img class="size-16 rounded-lg" src="/api/v1/users/avatar" alt="" />
				<div class="cq-wrap"><h2 class="text-xl font-bold">{user.username}</h2><p class="cq-muted">{user.email}</p></div>
			</div>
			<div class="flex flex-wrap gap-2">
				<a class="cq-button cq-secondary" href="/account/settings/avatar">Change avatar</a>
				<a class="cq-button cq-secondary" href="/account/settings/security">Security settings</a>
				<a class="cq-button cq-secondary" href="/account/controllers">Controllers</a>
				<a class="cq-button cq-secondary" href="/user/{user.id}">Public profile</a>
			</div>
		</section>
		<section class="cq-card p-4 grid gap-3">
			<h2 class="text-xl font-bold">Password</h2>
			{#if changed}
				<p class="cq-success" role="status">Password changed. Sign in again to continue.</p>
				<a class="cq-button cq-primary justify-self-start" href="/account/login">Sign in</a>
			{:else}
				<form class="grid gap-3 sm:grid-cols-2" onsubmit={change_password}>
					<label class="grid gap-1 sm:col-span-2">Current password
						<input class="cq-input w-full" type="password" autocomplete="current-password" required disabled={password_pending} bind:value={old_password} />
					</label>
					<label class="grid gap-1">New password
						<input class="cq-input w-full" type="password" autocomplete="new-password" required minlength="8" disabled={password_pending} bind:value={new_password} />
					</label>
					<label class="grid gap-1">Confirm new password
						<input class="cq-input w-full" type="password" autocomplete="new-password" required minlength="8" disabled={password_pending} bind:value={repeat} />
					</label>
					{#if password_error}<p class="cq-error sm:col-span-2" role="alert">{password_error}</p>{/if}
					<button class="cq-button cq-primary justify-self-start" type="submit" disabled={password_pending}>{password_pending ? 'Updating…' : 'Change password'}</button>
				</form>
			{/if}
		</section>
	{/if}
	{#if user && !changed}
		<section class="cq-card p-4 grid gap-3">
			<h2 class="text-xl font-bold">API keys</h2>
			{#if key_feedback}<p class="cq-success" role="status">{key_feedback}</p>{/if}
			{#if key_failure}<p class="cq-error" role="alert">{key_failure}</p>{/if}
			{#each keys as { key } (key)}
				<div class="cq-card cq-wrap p-3 grid gap-2">
					<code class="cq-wrap">{key}</code>
					<div class="flex flex-wrap gap-2">
						<button class="cq-button cq-secondary" type="button" onclick={() => copy_key(key)}>Copy key</button>
						<button class="cq-button cq-secondary" type="button" onclick={() => confirm_action('key', key)}>Revoke key</button>
					</div>
				</div>
			{:else}
				{#if !loading && !failures.keys}<p class="cq-muted">You have no API keys.</p>{/if}
			{/each}
			<button class="cq-button cq-secondary justify-self-start" type="button" disabled={adding_key || loading} onclick={add_key}>{adding_key ? 'Adding…' : 'Add API key'}</button>
		</section>
		<section class="cq-card p-4 grid gap-3">
			<h2 class="text-xl font-bold">Signed-in devices</h2>
			{#if session_feedback}<p class="cq-success" role="status">{session_feedback}</p>{/if}
			{#each sessions as session (session.id)}
				<article class="cq-card cq-wrap p-3 flex flex-wrap justify-between gap-2">
					<div><strong>{device(session.user_agent)}</strong>
						{#if session.id === current_session}<p class="cq-muted">This device</p>{/if}
						<p class="cq-muted">Last seen {new Date(session.last_seen).toLocaleString()}</p>
						<p class="cq-muted">Signed in {new Date(session.created_at).toLocaleString()}</p>
					</div>
					<button class="cq-button cq-secondary self-start" type="button" onclick={() => confirm_action('session', session.id)}>Sign out device</button>
				</article>
			{:else}
				{#if !loading && !failures.sessions}<p class="cq-muted">No devices listed.</p>{/if}
			{/each}
		</section>
	{/if}
</main>
<Modal bind:open={action_open} title={action?.type === 'key' ? 'Revoke this API key?' : 'Sign out this device?'} busy={action_pending}>
	{#if action_error}<p role="alert" class="cq-error mb-3">{action_error}</p>{/if}
	<div class="flex flex-wrap gap-2">
		<button class="cq-button cq-secondary" type="button" disabled={action_pending} onclick={() => (action_open = false)}>Cancel</button>
		<button class="cq-button cq-primary" type="button" disabled={action_pending} onclick={remove}>
			{action_pending ? 'Working…' : action?.type === 'key' ? 'Revoke key' : 'Sign out'}
		</button>
	</div>
</Modal>
