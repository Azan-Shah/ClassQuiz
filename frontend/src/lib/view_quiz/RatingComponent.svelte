<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
    import type { PublicQuiz } from '$lib/quiz_types';
    let { quiz = $bindable(), logged_in }: { quiz: PublicQuiz; logged_in: boolean } = $props();
    let pending = $state(false);
    let rated = $state(false);
    let message = $state('');
    let error = $state('');

    async function rate(positive: boolean) {
        if (pending || rated) return;
        pending = true;
        error = '';
        try {
            const response = await fetch(`/api/v1/community/rate/${quiz.id}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ type: positive ? 'LIKE' : 'DISLIKE' })
            });
            if (response.status === 409) {
                rated = true;
                message = 'You’ve already rated this quiz.';
                return;
            }
            if (!response.ok) throw new Error();
            if (positive) quiz.likes += 1;
            else quiz.dislikes += 1;
            rated = true;
            message = 'Rating submitted.';
        } catch {
            error = 'Could not submit your rating. Try again.';
        } finally {
            pending = false;
        }
    }
</script>

<section class="cq-card grid gap-2 p-3 text-center" aria-label="Quiz ratings">
    {#if logged_in}
        <div class="flex flex-wrap justify-center gap-2">
            <button class="cq-button cq-secondary" disabled={pending || rated} onclick={() => rate(true)}>Like ({quiz.likes})</button>
            <button class="cq-button cq-secondary" disabled={pending || rated} onclick={() => rate(false)}>Dislike ({quiz.dislikes})</button>
        </div>
    {:else}
        <p>{quiz.likes} likes · {quiz.dislikes} dislikes</p>
    {/if}
    {#if pending}<p role="status">Submitting rating…</p>{/if}
    {#if message}<p class="cq-success" role="status">{message}</p>{/if}
    {#if error}<p class="cq-error" role="alert">{error}</p>{/if}
    <p class="cq-muted text-sm">{quiz.plays} plays · {quiz.views} views</p>
</section>
