<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import ControllerCodeDisplay from '$lib/components/controller/code.svelte';
	import { getLocalization } from '$lib/i18n';
	import type { SocketGameControls } from '$lib/play/admin/socket_game_controls';
	import type { IGameState } from '$lib/play/admin/game_state';

	interface Props {
		game_pin: string;
		game_state: IGameState;
		socket_game_controls: SocketGameControls;
		cqc_code: string | null;
		selected_language?: string;
		available_languages?: string[];
	}

	let {
		game_pin,
		game_state = $bindable(),
		socket_game_controls,
		cqc_code,
		selected_language = $bindable(),
		available_languages
	}: Props = $props();
	const { t } = getLocalization();
	let qr_dialog: HTMLDialogElement;
</script>

<section class="cq-slide">
	<div class="lobby-grid">
		<div class="grid gap-4 content-center">
			<h1 class="cq-slide-title">{@html game_state.quiz_data.title}</h1>
			<p class="cq-muted">
				Join at <a
					class="underline"
					href="/play?pin={game_pin}"
					target="_blank"
					rel="noopener"
					>{typeof window !== 'undefined' ? window.location.host : ''}/play</a
				> or scan the QR code.
			</p>
			<p class="cq-numeric pin">{game_pin}</p>
			<div class="flex flex-wrap items-center gap-3">
				<span class="cq-status" aria-live="polite"
					>{game_state.players.length}
					{game_state.players.length === 1 ? 'participant' : 'participants'}</span
				>
				{#if game_state.quiz_data.default_language}
					<select
						class="cq-input"
						bind:value={selected_language}
						aria-label="Presentation language"
					>
						<option value={game_state.quiz_data.default_language}
							>{game_state.quiz_data.default_language}</option
						>
						{#each available_languages ?? [] as lng}<option value={lng}>{lng}</option
							>{/each}
					</select>
				{/if}
			</div>
			{#if cqc_code && cqc_code !== 'null'}
				<div>
					<p class="cq-muted">{$t('play_page.join_by_entering_code')}</p>
					<ControllerCodeDisplay code={cqc_code} />
				</div>
			{/if}
			<button
				class="cq-button cq-primary justify-self-start"
				type="button"
				disabled={!game_state.players.length}
				onclick={() => socket_game_controls.start_game()}
				>{$t('admin_page.start_game')}</button
			>
		</div>
		<button
			type="button"
			class="qr-card"
			aria-label="Enlarge join QR code"
			onclick={() => qr_dialog.showModal()}
		>
			<img
				src="/api/v1/utils/qr/{game_pin}"
				alt="QR code to join the game"
				width="260"
				height="260"
			/>
		</button>
	</div>
	{#if game_state.players.length}
		<ul class="flex flex-wrap gap-2 mt-6">
			{#each game_state.players as player (player.username)}
				<li>
					<button
						type="button"
						class="cq-button cq-secondary"
						aria-label={`Remove ${player.username}`}
						onclick={() => {
							if (confirm(`Remove ${player.username} from this session?`))
								socket_game_controls.kick_player(
									player.username,
									game_state.players
								);
						}}>{player.username}</button
					>
				</li>
			{/each}
		</ul>
	{/if}
</section>

<dialog class="cq-card qr-dialog" bind:this={qr_dialog}>
	<form method="dialog" class="grid gap-4">
		<img
			src="/api/v1/utils/qr/{game_pin}"
			alt="QR code to join the game"
			width="440"
			height="440"
		/>
		<button class="cq-button cq-secondary">Close</button>
	</form>
</dialog>

<style>
	.lobby-grid {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 22rem);
		gap: clamp(1rem, 5vw, 4rem);
		align-items: center;
	}
	.pin {
		font-size: clamp(2.25rem, 9vw, 5rem);
		font-weight: 760;
		line-height: 1;
		letter-spacing: 0.09em;
	}
	.qr-card {
		border: 1px solid var(--cq-border);
		border-radius: var(--cq-radius);
		background: #fff;
		padding: 1rem;
		justify-self: start;
	}
	.qr-card img {
		width: min(100%, 16rem);
		height: auto;
	}
	.qr-dialog {
		color: var(--cq-ink);
		width: min(90vw, 32rem);
		margin: auto;
		padding: 1rem;
	}
	.qr-dialog img {
		background: #fff;
		padding: 0.5rem;
		border-radius: 0.5rem;
		width: 100%;
		height: auto;
	}
	dialog::backdrop {
		background: rgb(3 10 21 / 65%);
	}
	@media (max-width: 44rem) {
		.lobby-grid {
			grid-template-columns: 1fr;
		}
		.qr-card img {
			width: min(100%, 10rem);
		}
	}
</style>
