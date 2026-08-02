<script lang="ts">
  import {
    scanGroups, scanStats, currentGroupIndex, totalGroups
  } from '../lib/stores';
  import VideoCard from './VideoCard.svelte';

  let currentGroup = $derived($scanGroups[$currentGroupIndex] || []);
</script>

{#if $scanStats}
  <div class="stats-panel">
    <div class="stat-card">
      <span class="stat-value">{$scanStats.groups_found}</span>
      <span class="stat-label">Groups Found</span>
    </div>
    <div class="stat-card">
      <span class="stat-value">{$scanStats.total_duplicates}</span>
      <span class="stat-label">Total Duplicates</span>
    </div>
    <div class="stat-card">
      <span class="stat-value">{$scanStats.total_size}</span>
      <span class="stat-label">Potential Savings</span>
    </div>
  </div>
{/if}

{#if $totalGroups === 0}
  <div class="no-results">
    <h3>&#128270; No Duplicates Found</h3>
    <p style="color: var(--text-secondary); margin-top: 0.5rem;">
      Try adjusting the detection strategy or tolerance.
    </p>
  </div>
{:else if $currentGroupIndex >= $totalGroups}
  <div class="all-done">
    <div class="done-icon">&#127937;</div>
    <h3>All Groups Reviewed!</h3>
    <p>You've reviewed all duplicate groups.</p>
  </div>
{:else}
  <div class="group-container">
    <div class="group-header">
      <span>
        &#128218; Group {$currentGroupIndex + 1} / {$totalGroups}
        {#if currentGroup[0]}
          <span style="opacity:0.7;margin-left:0.5rem;">({currentGroup[0].duration})</span>
        {/if}
      </span>
      <button
        class="btn btn-secondary btn-small"
        onclick={() => currentGroupIndex.update((n: number) => n + 1)}
      >
        Skip &#10132;
      </button>
    </div>

    <div class="group-nav">
      <button
        class="btn btn-secondary btn-icon btn-small"
        disabled={$currentGroupIndex === 0}
        onclick={() => currentGroupIndex.update((n: number) => Math.max(0, n - 1))}
      >
        &#9664;
      </button>
      <span>Group {$currentGroupIndex + 1} of {$totalGroups}</span>
      <button
        class="btn btn-secondary btn-icon btn-small"
        disabled={$currentGroupIndex >= $totalGroups - 1}
        onclick={() => currentGroupIndex.update((n: number) => Math.min($totalGroups - 1, n + 1))}
      >
        &#9654;
      </button>
    </div>

    <div class="video-grid">
      {#each currentGroup as video, i (video.path)}
        <VideoCard {video} index={i} />
      {/each}
    </div>
  </div>
{/if}
