<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    let { code }: { code: string } = $props();
    const colors: Record<string, string> = { r: 'red', g: 'green', y: 'yellow', b: 'blue' };
</script>

<ol class="flex flex-wrap items-start gap-3" aria-label="Controller pairing sequence">
    {#each code as letter}
        {@const color = colors[letter.toLowerCase()]}
        {@const hold = letter !== letter.toLowerCase()}
        <li class="min-w-10 text-center">
            <span class="block border rounded py-1 font-mono font-bold" style:border-bottom-color={color} style:border-bottom-width="4px">{letter}</span>
            <span class="text-sm">{hold ? 'Hold' : 'Press'}</span>
        </li>
    {/each}
</ol>
