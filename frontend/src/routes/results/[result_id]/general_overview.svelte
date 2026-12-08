<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import { getLocalization } from '$lib/i18n';

    let { scores, timestamp }: { scores: Record<string, number | string>; timestamp: string } = $props();
    const { t } = getLocalization();
    const values = $derived(Object.values(scores).map(Number).filter(Number.isFinite));
    const average = $derived(values.length ? Math.round(values.reduce((total, score) => total + score, 0) / values.length) : null);
</script>

<dl class="cq-card grid gap-4 p-4 sm:grid-cols-3">
    <div><dt class="cq-muted">Played on</dt><dd class="font-semibold"><time datetime={timestamp}>{new Date(timestamp).toLocaleString()}</time></dd></div>
    <div><dt class="cq-muted">{$t('words.player_plural')}</dt><dd class="font-semibold">{Object.keys(scores).length}</dd></div>
    <div><dt class="cq-muted">Average score</dt><dd class="font-semibold">{average ?? '—'}</dd></div>
</dl>
