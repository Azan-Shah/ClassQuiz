<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { socket } from '$lib/socket';
	import { onMount, tick } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import Cookies from 'js-cookie';
	import { hcaptcha_site_key, recaptcha_key } from '$lib/config';
	import Appearance from '$lib/components/Appearance.svelte';

	interface Props {
		game_pin: string;
		game_mode: string | undefined;
		username: string;
		message?: string;
	}

	let {
		game_pin = $bindable(),
		game_mode = $bindable(),
		username = $bindable(),
		message = ''
	}: Props = $props();
	const { t } = getLocalization();
	let phase = $state<'code' | 'details'>('code');
	let custom_field = $state<string>();
	let custom_field_value = $state('');
	let captcha_enabled = $state(false);
	let checking = $state(false);
	let joining = $state(false);
	let join_timeout: ReturnType<typeof setTimeout>;
	let error = $state('');
	let widget: string | number | undefined;
	let name_input: HTMLInputElement;
	let pin_input: HTMLInputElement;

	onMount(() => {
		const started_with_pin = /^\d{6}$/.test(game_pin);
		void fetch('/api/v1/users/me')
			.then(async (res) => {
				if (!res.ok) return;
				const user = await res.json();
				if (!username) username = user.username;
			})
			.catch(() => {});
		if (started_with_pin) void check_pin();

		const failed_join = () => {
			clearTimeout(join_timeout);
			joining = false;
		};
		const game_missing = () => {
			change_code();
			error = 'That join code is no longer active.';
		};
		socket.on('game_not_found', game_missing);
		socket.on('username_already_exists', failed_join);
		socket.on('game_already_started', failed_join);
		socket.on('error', failed_join);
		socket.on('disconnect', failed_join);

		return () => {
			clearTimeout(join_timeout);
			socket.off('game_not_found', game_missing);
			socket.off('username_already_exists', failed_join);
			socket.off('game_already_started', failed_join);
			socket.off('error', failed_join);
			socket.off('disconnect', failed_join);
		};
	});

	async function check_pin(event?: SubmitEvent) {
		event?.preventDefault();
		if (checking || !/^\d{6}$/.test(game_pin)) return;
		const entered_pin = game_pin;
		checking = true;
		error = '';
		try {
			const res = await fetch(`/api/v1/quiz/play/check_captcha/${entered_pin}`);
			if (entered_pin !== game_pin) return;
			if (!res.ok) {
				error =
					res.status === 404
						? 'That join code is not active. Check the code and try again.'
						: 'Could not check the code. Try again.';
				return;
			}

			const room = await res.json();
			if (entered_pin !== game_pin) return;
			captcha_enabled = room.enabled;
			game_mode = room.game_mode;
			custom_field = room.custom_field || undefined;
			phase = 'details';
		} catch {
			error = 'Could not reach the session. Check your connection and try again.';
		} finally {
			checking = false;
			await tick();
			if (phase === 'details' && document.activeElement !== name_input) name_input?.focus();
		}
	}

	function change_code() {
		phase = 'code';
		game_pin = '';
		error = '';
		custom_field_value = '';
		custom_field = undefined;
		captcha_enabled = false;
		joining = false;
		if (widget !== undefined) window.hcaptcha?.remove?.(widget);
		widget = undefined;
		void tick().then(() => { if (phase === 'code') pin_input?.focus(); });
	}

	async function captcha_response(): Promise<string | undefined> {
		if (!captcha_enabled) return undefined;
		if (hcaptcha_site_key && window.hcaptcha?.render) {
			widget ??= window.hcaptcha.render('hcaptcha', {
				sitekey: hcaptcha_site_key,
				size: 'invisible',
				theme: document.documentElement.classList.contains('dark') ? 'dark' : 'light'
			});
			const { response } = await window.hcaptcha.execute(widget, { async: true });
			return response;
		}
		if (recaptcha_key && window.grecaptcha) {
			return new Promise((resolve, reject) => {
				window.grecaptcha.ready(() =>
					window.grecaptcha
						.execute(recaptcha_key, { action: 'submit' })
						.then(resolve, reject)
				);
			});
		}
		throw new Error('CAPTCHA is unavailable');
	}

	async function join(event: SubmitEvent) {
		event.preventDefault();
		if (joining) return;
		username = username.trim();
		if (username.length < 4 || username.length > 17) {
			error = 'Enter a display name with 4 to 17 characters.';
			return;
		}
		if (!socket.connected) { error = 'Connection lost. Try joining again when connected.'; return; }
		if (Cookies.get('kicked')) {
			error = 'You cannot rejoin this session right now.';
			return;
		}
		error = '';
		joining = true;
		try {
			const captcha = await captcha_response();
			join_timeout = setTimeout(() => { joining = false; error = 'Could not confirm that you joined. Try again.'; }, 10000);
			socket.emit('join_game', {
				username,
				game_pin,
				captcha,
				custom_field: custom_field ? custom_field_value : undefined
			});
		} catch {
			error = 'Could not complete the CAPTCHA. Try again.';
			joining = false;
		}
	}
</script>

<svelte:head>
	{#if captcha_enabled && hcaptcha_site_key}
		<script src="https://js.hcaptcha.com/1/api.js?render=explicit" async defer></script>
	{:else if captcha_enabled && recaptcha_key}
		<script src="https://www.google.com/recaptcha/api.js?render={recaptcha_key}"></script>
	{/if}
</svelte:head>

<main class="cq-join">
	<div class="fixed top-3 end-3"><Appearance /></div>
	<section class="cq-card cq-join-card" aria-labelledby="join-title">
		<a href="/" class="marck-script text-2xl font-bold">ClassQuiz</a>
		<h1 id="join-title" class="cq-slide-title mt-4 mb-5">Join a session</h1>
		{#if phase === 'code'}
			<form class="cq-stack" onsubmit={check_pin}>
				<div class="grid gap-2">
					<label for="join-code" class="font-semibold">{$t('words.game_pin')}</label>
					<input
						id="join-code"
						class="cq-input cq-numeric text-xl font-semibold tracking-widest"
						bind:this={pin_input}
						bind:value={
							() => game_pin,
							(value) => {
								game_pin = value.replace(/\D/g, '').slice(0, 6);
								error = '';
							}
						}
						inputmode="numeric"
						autocomplete="off"
						placeholder="123456"
						maxlength="6"
						required
					/>
				</div>
				<button
					class="cq-button cq-primary"
					type="submit"
					disabled={game_pin.length !== 6 || checking}
				>
					{checking ? 'Checking code…' : 'Continue'}
				</button>
			</form>
		{:else}
			<div class="mb-4 flex flex-wrap justify-between items-center gap-2">
				<span class="cq-status">{game_pin}</span>
				<button
					type="button"
					class="cq-button cq-secondary text-sm"
					onclick={change_code}
					disabled={joining}>Change code</button
				>
			</div>
			<form class="cq-stack" onsubmit={join}>
				<div class="grid gap-2">
					<label for="join-name" class="font-semibold">Display name</label>
					<input
						id="join-name"
						class="cq-input"
						bind:this={name_input}
						bind:value={username}
						maxlength="17"
						minlength="4"
						autocomplete="nickname"
						aria-describedby="join-name-hint"
						oninput={() => (error = '')}
						required
					/>
				</div>
				<p class="cq-muted text-sm" id="join-name-hint">Use 4 to 17 characters.</p>
				{#if custom_field}
					<div class="grid gap-2">
						<label for="join-custom-field" class="font-semibold">{custom_field} (optional)</label>
						<input
							id="join-custom-field"
							class="cq-input"
							bind:value={custom_field_value}
						/>
					</div>
				{/if}
				<button
					class="cq-button cq-primary"
					type="submit"
					disabled={joining}
				>
					{joining ? 'Joining…' : 'Join session'}
				</button>
			</form>
		{/if}
		{#if error || message}
			<p class="mt-4 text-sm" style:color="var(--cq-danger)" role="alert">
				{error || message}
			</p>
		{/if}
		<div id="hcaptcha"></div>
	</section>
</main>
