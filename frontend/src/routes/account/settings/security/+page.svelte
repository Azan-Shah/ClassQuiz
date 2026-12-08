<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { startRegistration } from '@simplewebauthn/browser';
	import Modal from '$lib/components/Modal.svelte';
	import { account_data, account_request, AccountRequestError } from '$lib/account/request';
	import TotpSetup from './totp_setup.svelte';
	import BackupCodes from './backup_codes.svelte';

	let keys = $state<{ id: number }[]>([]);
	let password_required = $state(false);
	let totp_enabled = $state(false);
	let loading = $state(true);
	let unavailable = $state(false);
	let pending = $state(false);
	let open = $state(false);
	let password = $state('');
	let failure = $state('');
	let notice = $state('');
	let totp_data = $state<{ url: string; secret: string }>();
	let backup_code = $state<string>();
	let action = $state<{ title: string; info?: string; run: (password: string) => Promise<void> }>();

	async function load() {
		loading = true;
		unavailable = false;
		try {
			const [account, existing, totp] = await Promise.all([
				account_data<{ require_password: boolean }>('me'),
				account_data<{ id: number }[]>('webauthn/list'),
				account_data<{ activated: boolean }>('2fa/totp')
			]);
			password_required = account.require_password;
			keys = existing;
			totp_enabled = totp.activated;
		} catch { unavailable = true; }
		finally { loading = false; }
	}
	onMount(() => { void load(); });

	function confirm(title: string, run: (password: string) => Promise<void>, info?: string) {
		action = { title, run, info };
		password = '';
		failure = '';
		notice = '';
		open = true;
	}

	async function execute(event: SubmitEvent) {
		event.preventDefault();
		if (!action || pending || !password) return;
		pending = true;
		failure = '';
		try {
			await action.run(password);
			password = '';
			open = false;
			notice = 'Security settings updated.';
		} catch (error) {
			failure = error instanceof AccountRequestError && error.status === 401
				? 'Your password was not accepted or your sign-in expired. Check your password and try again.'
				: 'Could not complete this action. If you cancelled the security key prompt, you can try again.';
		} finally { pending = false; }
	}

	function toggle_requirement() {
		const next = !password_required;
		confirm(next ? 'Require a password at sign-in' : 'Allow sign-in without a password', async (password) => {
			await account_request('2fa/require_password', 'POST', { password, require_password: next });
			password_required = next;
		});
	}

	function toggle_totp() {
		const next = !totp_enabled;
		confirm(next ? 'Set up an authenticator' : 'Turn off authenticator codes', async (password) => {
			if (next) {
				const setup = await account_data<{ url: string; secret: string }>('2fa/totp', 'POST', { password });
				totp_enabled = true;
				await tick();
				totp_data = setup;
			} else {
				await account_request('2fa/totp', 'DELETE', { password });
				totp_enabled = false;
			}
		}, next ? 'Have your authenticator app ready before continuing.' : undefined);
	}

	function replace_backup_code() {
		confirm('Generate a backup code', async (password) => {
			const result = await account_data<{ code: string }>('2fa/backup_code', 'POST', { password });
			backup_code = result.code;
		}, 'This replaces the previous backup code.');
	}

	function add_security_key() {
		confirm('Add a security key', async (password) => {
			type Options = Parameters<typeof startRegistration>[0]['optionsJSON'];
			const options = await account_data<Options>('webauthn/add_key_init', 'POST', { password });
			options.authenticatorSelection = { ...options.authenticatorSelection, authenticatorAttachment: 'cross-platform' };
			const credential = await startRegistration({ optionsJSON: options });
			await account_request('webauthn/add_key', 'POST', credential);
			void load();
		});
	}

	function remove_key(id: number) {
		confirm('Remove this security key?', async (password) => {
			await account_request('webauthn/key/' + id, 'DELETE', { password });
			keys = keys.filter((key) => key.id !== id);
		});
	}
</script>

<svelte:head><title>ClassQuiz - Security settings</title></svelte:head>
<main class="cq-workspace grid gap-4">
	<a class="underline justify-self-start" href="/account/settings">← Account settings</a>
	<h1 class="cq-workspace-title">Security settings</h1>
	{#if notice}<p class="cq-success" role="status">{notice}</p>{/if}
	{#if loading}<p role="status">Loading security settings…</p>
	{:else if unavailable}
		<p class="cq-error" role="alert">Could not load security settings.</p>
		<button type="button" class="cq-button cq-secondary justify-self-start" onclick={load}>Try again</button>
	{:else}
		<div class="grid gap-4 sm:grid-cols-2">
			<section class="cq-card p-4 grid gap-2 content-start">
				<h2 class="text-xl font-bold">Authenticator app</h2>
				<p class="cq-muted">{totp_enabled ? 'Authenticator codes enabled.' : 'Authenticator codes are off.'}</p>
				<button type="button" class="cq-button cq-secondary justify-self-start" onclick={toggle_totp}>{totp_enabled ? 'Turn off authenticator' : 'Set up authenticator'}</button>
			</section>
			<section class="cq-card p-4 grid gap-2 content-start">
				<h2 class="text-xl font-bold">Password requirement</h2>
				<p class="cq-muted">{password_required ? 'Password required at sign-in.' : 'Password requirement is off.'}</p>
				{#if !totp_enabled}<p class="cq-muted text-sm">Set up an authenticator to change this setting.</p>{/if}
				<button type="button" class="cq-button cq-secondary justify-self-start" disabled={!totp_enabled} onclick={toggle_requirement}>{password_required ? 'Turn off requirement' : 'Require password'}</button>
			</section>
			<section class="cq-card p-4 grid gap-2 content-start">
				<h2 class="text-xl font-bold">Security keys</h2>
				{#each keys as key, i (key.id)}
					<div class="flex flex-wrap justify-between items-center gap-2">
						<span>Security key {i + 1}</span>
						<button type="button" class="cq-button cq-secondary" aria-label="Remove security key {i + 1}" onclick={() => remove_key(key.id)}>Remove</button>
					</div>
				{:else}<p class="cq-muted">No security keys registered.</p>{/each}
				<button type="button" class="cq-button cq-secondary justify-self-start" onclick={add_security_key}>Add security key</button>
			</section>
			<section class="cq-card p-4 grid gap-2 content-start">
				<h2 class="text-xl font-bold">Backup code</h2>
				<p class="cq-muted">Keep a code where you can access it if you lose your usual sign-in method.</p>
				<button type="button" class="cq-button cq-secondary justify-self-start" onclick={replace_backup_code}>Generate backup code</button>
			</section>
		</div>
	{/if}
</main>
<Modal title={action?.title ?? 'Confirm password'} bind:open={open} busy={pending}>
	<form class="grid gap-3" onsubmit={execute}>
		{#if action?.info}<p>{action.info}</p>{/if}
		<label class="grid gap-1">Current password
			<input class="cq-input w-full" type="password" autocomplete="current-password" bind:value={password} required disabled={pending} />
		</label>
		{#if failure}<p class="cq-error" role="alert">{failure}</p>{/if}
		<div class="flex flex-wrap gap-2">
			<button class="cq-button cq-secondary" type="button" disabled={pending} onclick={() => { password = ''; open = false; }}>Cancel</button>
			<button class="cq-button cq-primary" type="submit" disabled={pending}>{pending ? 'Working…' : 'Confirm'}</button>
		</div>
	</form>
</Modal>
{#if !open && totp_data}<TotpSetup bind:totp_data />{/if}
{#if !open && backup_code}<BackupCodes bind:backup_code />{/if}
