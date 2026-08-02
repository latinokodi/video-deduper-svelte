<script lang="ts">
  import Sidebar from './components/Sidebar.svelte';
  import Header from './components/Header.svelte';
  import WelcomeScreen from './components/WelcomeScreen.svelte';
  import ResultsPanel from './components/ResultsPanel.svelte';
  import DeleteModal from './components/DeleteModal.svelte';
  import LoadingOverlay from './components/LoadingOverlay.svelte';

  import {
    currentView, isScanning, currentGroupIndex, totalGroups,
    deleteModal
  } from './lib/stores';
  import { stopScan } from './lib/api';
  import { onMount } from 'svelte';

  function handleKeydown(e: KeyboardEvent) {
    // Modals open — only allow Escape
    if ($deleteModal) {
      if (e.key === 'Escape') deleteModal.set(null);
      return;
    }

    if ($currentView === 'results' && $totalGroups > 0) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        e.preventDefault();
        currentGroupIndex.update((n: number) => Math.min($totalGroups - 1, n + 1));
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        e.preventDefault();
        currentGroupIndex.update((n: number) => Math.max(0, n - 1));
      }
    }

    if (e.key === 'Escape' && $isScanning) {
      stopScan();
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="bg-grid" aria-hidden="true"></div>
<div class="bg-blobs" aria-hidden="true">
  <div class="blob b1"></div>
  <div class="blob b2"></div>
  <div class="blob b3"></div>
</div>

<div class="app">
  <Sidebar />

  <div class="main-area">
    <Header />

    <main class="content">
      {#if $currentView === 'welcome'}
        <WelcomeScreen />
      {:else if $currentView === 'scanning'}
        <div class="scanning-state">
          <div class="scan-spinner"></div>
          <p>Scanning for duplicate videos...</p>
        </div>
      {:else}
        <ResultsPanel />
      {/if}
    </main>

    <footer>
      &#9733; Video Deduper &bull; Dark Neon Edition
    </footer>
  </div>

  <span class="version-badge">Svelte 5.56</span>
</div>

<style>
  .version-badge {
    position: fixed;
    bottom: 8px;
    right: 12px;
    font-size: 10px;
    color: #404050;
    font-family: monospace;
    pointer-events: none;
    z-index: 999;
    opacity: 0.5;
  }
</style>

<DeleteModal />
<LoadingOverlay />
