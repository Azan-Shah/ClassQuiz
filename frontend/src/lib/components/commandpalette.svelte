<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { tinykeys } from '$lib/tinykeys';
	import MiniSearch from 'minisearch';

	let dialog: HTMLDialogElement;
	let search_input: HTMLInputElement;
	let input = $state('');
	let bg_text = $state('');
	let title_ms: MiniSearch;
	let command_ms: MiniSearch;
	let selected = $state(0);

	// eslint-disable-next-line no-unused-vars
	type ActionFunction = (args: string[]) => void;
	const actions: {
		id: number;
		title: string;
		description?: string;
		command?: string;
		args?: string[];
		action: ActionFunction;
	}[] = [
		{
			id: 0,
			title: 'Close CommandPalette',
			description: 'Closes CommandPalette',
			command: 'close',
			action: () => dialog.close()
		},
		{
			id: 1,
			title: 'Create Quiz',
			description: 'Opens editor to create a new quiz',
			command: 'newquiz',
			args: ['title'],
			action: (args) => window.location.assign(`/create?title=${args.join(' ')}`)
		},
		{
			id: 2,
			title: 'Import a Quiz',
			description: 'Opens the import page',
			command: 'import',
			args: ['url'],
			action: (args) => window.location.assign(`/import?url=${args?.[0] ?? ''}`)
		},
		{
			id: 3,
			title: 'Create Quiztivity',
			description: 'Opens the editor for quiztivities',
			command: 'newquiztivity',
			args: ['title'],
			action: (args) => window.location.assign(`/quiztivity/create?title=${args.join(' ')}`)
		},
		{
			id: 4,
			title: 'View Results',
			description: 'Opens the Results viewer',
			command: 'results',
			action: () => window.location.assign('/results')
		},
		{
			id: 5,
			title: 'Explore Quizzes',
			description: 'Opens the Explore-page',
			command: 'explore',
			action: () => window.location.assign('/explore')
		},
		{
			id: 6,
			title: 'Dashboard',
			description: 'Go to Dashboard',
			command: 'dash',
			action: () => window.location.assign('/dashboard')
		},
		{
			id: 7,
			title: 'Docs',
			description: 'Go to documentation',
			command: 'docs',
			action: () => window.location.assign('/docs')
		},
		{
			id: 8,
			title: 'Settings',
			description: 'Opens the Settings page',
			command: 'settings',
			action: () => window.location.assign('/account/settings')
		}
	];
	let visible_items = $state(actions);

	function toggle_open(event: KeyboardEvent) {
		event.preventDefault();
		if (dialog.open) {
			dialog.close();
		} else if (!document.querySelector('dialog:modal')) {
			dialog.showModal();
			search_input.focus();
		}
	}

	function execute_action(action: (typeof actions)[number]) {
		const args = input.startsWith('/') ? input.split(' ').slice(1) : [];
		action.action(args);
	}

	const search = (term: string) => {
		if (!command_ms || !title_ms) {
			return;
		}
		if (term === '' || term === '/') {
			selected = 0;
			visible_items = actions;
			bg_text = '';
			return;
		}
		let suggestions;
		let res;
		if (term.startsWith('/')) {
			term = term.substring(1);
			suggestions = command_ms.autoSuggest(term, { boost: { command: 2 }, prefix: true });
			res = command_ms.search(term, { boost: { command: 2 }, prefix: true });
			bg_text = suggestions[0]?.suggestion;
			bg_text ??= '';
			bg_text = `/${bg_text}`;
		} else {
			suggestions = title_ms.autoSuggest(term, { boost: { command: 2 }, prefix: true });
			res = title_ms.search(term, { boost: { command: 2 }, prefix: true });
			bg_text = suggestions[0]?.suggestion;
			bg_text ??= '';
		}

		visible_items = res.map((item) => actions[item.id]);
		selected = 0;
	};

	function handle_search_key(event: KeyboardEvent) {
		if (event.isComposing) return;
		if (event.key === 'Enter' && visible_items[selected]) {
			event.preventDefault();
			execute_action(visible_items[selected]);
		} else if (event.key === 'Tab' && !event.shiftKey && bg_text && bg_text !== input) {
			event.preventDefault();
			input = bg_text;
			search(input);
		} else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
			event.preventDefault();
			const direction = event.key === 'ArrowDown' ? 1 : -1;
			selected = Math.max(0, Math.min(selected + direction, visible_items.length - 1));
			dialog
				.querySelectorAll('.command-option')
				[selected]?.scrollIntoView({ block: 'nearest' });
		}
	}

	onMount(() => {
		title_ms = new MiniSearch<(typeof actions)[number]>({
			fields: ['title'],
			storeFields: ['id']
		});
		title_ms.addAll(actions);
		command_ms = new MiniSearch<(typeof actions)[number]>({
			fields: ['command'],
			storeFields: ['id']
		});
		command_ms.addAll(actions);
		return tinykeys(window, { '$mod+k': toggle_open });
	});
</script>

<dialog
	class="cq-card command-palette"
	aria-labelledby="command-palette-heading"
	bind:this={dialog}
	onclose={() => {
		input = '';
		search(input);
	}}
>
	<header class="flex items-center justify-between gap-3">
		<h2 id="command-palette-heading" class="font-semibold">Command palette</h2>
		<button class="cq-button cq-secondary" type="button" onclick={() => dialog.close()}>
			Close
		</button>
	</header>
	<input
		type="search"
		class="cq-input w-full"
		aria-label="Search commands"
		placeholder="Search commands"
		bind:this={search_input}
		bind:value={input}
		oninput={() => search(input)}
		onkeydown={handle_search_key}
	/>
	{#if bg_text && bg_text !== input}
		<p class="cq-muted text-sm">Press Tab to complete <strong>{bg_text}</strong></p>
	{/if}
	<div class="grid gap-2 overflow-auto">
		{#each visible_items as action, i (action.id)}
			<button
				type="button"
				class="cq-button cq-secondary command-option text-start"
				class:highlighted={selected === i}
				onclick={() => execute_action(action)}
			>
				<span class="flex flex-wrap justify-between gap-2">
					<strong>{action.title}</strong>
					<code
						>/{action.command}{#each action.args ?? [] as arg}
							&lbrace;{arg}&rbrace;{/each}</code
					>
				</span>
				<span class="cq-muted text-sm">{action.description}</span>
			</button>
		{:else}
			<p class="cq-muted">No matching commands.</p>
		{/each}
	</div>
</dialog>

<style>
	.command-palette {
		width: min(36rem, calc(100% - 2rem));
		max-height: calc(100dvh - 2rem);
		padding: 1rem;
		margin: auto;
	}

	.command-palette[open] {
		display: grid;
		gap: 0.75rem;
	}

	.command-palette::backdrop {
		background: rgb(0 0 0 / 60%);
	}

	.command-option {
		display: grid;
		gap: 0.25rem;
	}

	.command-option.highlighted {
		background: var(--cq-tint);
		border-color: var(--cq-accent);
	}
</style>
