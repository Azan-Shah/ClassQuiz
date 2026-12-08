<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->
<script lang="ts">
	import { browserSupportsWebAuthn } from '@simplewebauthn/browser';

	let { session_data, step, selected_method = $bindable() } = $props();
	const methods = [
		{ value: 'PASSKEY', label: 'Security key', description: 'Use a passkey or security key.' },
		{ value: 'PASSWORD', label: 'Password', description: 'Enter your account password.' },
		{
			value: 'TOTP',
			label: 'Authenticator code',
			description: 'Enter the code from your authenticator app.'
		}
	];

	let available = $derived(step === 1 ? session_data.step_1 : session_data.step_2);
	let choices = $derived(
		methods.filter(
			(method) =>
				available?.includes(method.value) &&
				(method.value !== 'PASSKEY' || browserSupportsWebAuthn())
		)
	);
</script>

<div class="grid gap-4 px-6 py-4">
	<h2 class="text-xl font-semibold">Choose how to sign in</h2>
	{#if choices.length}
		<ul class="grid gap-2">
			{#each choices as method (method.value)}
				<li>
					<button
						type="button"
						class="cq-button cq-secondary grid gap-1 w-full text-start"
						onclick={() => (selected_method = method.value)}
					>
						<strong>{method.label}</strong>
						<span class="cq-muted text-sm">{method.description}</span>
					</button>
				</li>
			{/each}
		</ul>
	{:else}
		<p class="cq-muted">This browser cannot use the sign-in method for this step.</p>
	{/if}
	<button
		class="cq-button cq-secondary justify-self-start"
		type="button"
		onclick={() => (selected_method = 'BACKUP')}
	>
		Use a backup code
	</button>
</div>
