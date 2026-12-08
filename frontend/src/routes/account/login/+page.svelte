<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { alertModal } from '$lib/stores';
	import { navbarVisible } from '$lib/stores.svelte';
	import { slide } from 'svelte/transition';
	import Footer from '$lib/footer.svelte';
	import VerifiedBadge from './verified_badge.svelte';
	import StartWindow from './start_window.svelte';
	import SelectMethod from './select_method.svelte';
	import PasswordComponent from './password_component.svelte';
	import WebauthnComponent from './webauthn_component.svelte';
	import BackupComponent from './backup_component.svelte';
	import TotpComponent from './totp_component.svelte';
	import { browserSupportsWebAuthn } from '@simplewebauthn/browser';

	navbarVisible.visible = true;

	let { data } = $props();
	let { verified } = data;

	let session_data = $state<{
		step_1?: string[];
		step_2?: string[];
		session_id?: string;
		webauthn_data?: string | null;
	}>({});
	let step = $state(0);
	let selected_method = $state(null);
	let done = $state(false);

	const redirect_back = (done_var: boolean) => {
		if (done_var) {
			setTimeout(() => {
				window.location.reload();
			}, 100);
		}
	};
	let alertModalOpen = false;
	$effect(() => {
		redirect_back(done);
	});

	alertModal.subscribe((data) => {
		if (!alertModalOpen && data.open) {
			alertModalOpen = true;
		}
		if (alertModalOpen && !data.open) {
			window.location.reload();
		}
	});

	$effect(() => {
		const methods = step === 1 ? session_data.step_1 : step === 2 ? session_data.step_2 : [];
		const available = (methods ?? []).filter(
			(method) => method !== 'PASSKEY' || browserSupportsWebAuthn()
		);
		if (available.length === 1) selected_method = available[0];
	});
</script>

<svelte:head>
	<title>ClassQuiz - Login</title>
</svelte:head>
<div class="cq-workspace flex items-center justify-center min-h-[calc(100dvh-5rem)]">
	{#if verified}
		<VerifiedBadge />
	{/if}

	<div class="cq-card w-full max-w-md mx-auto overflow-hidden">
		{#if step === 0}
			<!--			<p>StartWindow</p>-->
			<div transition:slide|global>
				<StartWindow bind:session_data bind:step />
			</div>
		{:else if selected_method === null}
			<!--			<p>SelectWindow</p>-->
			<div transition:slide|global>
				<SelectMethod {session_data} {step} bind:selected_method />
			</div>
		{:else if selected_method === 'PASSWORD'}
			<!--			<p>PasswordWindow</p>-->
			<div transition:slide|global>
				<PasswordComponent {session_data} bind:done bind:step bind:selected_method />
			</div>
		{:else if selected_method === 'PASSKEY'}
			<!--			<p>WebauthnWindow</p>-->
			<div transition:slide|global>
				<WebauthnComponent {session_data} bind:done bind:step bind:selected_method />
			</div>
		{:else if selected_method === 'BACKUP'}
			<!--			<p>BackupWindow</p>-->
			<div transition:slide|global>
				<BackupComponent {session_data} bind:done bind:step bind:selected_method />
			</div>
		{:else if selected_method === 'TOTP'}
			<!--			<p>TotpWindow</p>-->
			<div transition:slide|global>
				<TotpComponent {session_data} bind:done bind:step bind:selected_method />
			</div>
		{/if}
	</div>
</div>
<Footer />
