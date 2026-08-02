<script lang="ts">
  import { scanFolder, stopScan, createProgressStream, getStrategies, browseFolders } from '../lib/api';
  import {
    currentView, isScanning, scanProgress, scanFolderPath,
    scanGroups, scanStats, selectedStrategy, selectedTolerance,
    resetState
  } from '../lib/stores';
  import type { ScanStrategy } from '../lib/types';
  import { onMount } from 'svelte';

  let strategies: ScanStrategy[] = $state([]);
  let showBrowser = $state(false);
  let browserPath = $state('');
  let browserFolders: string[] = $state([]);
  let browserParent: string | null = $state(null);
  let manualPath = $state('');

  onMount(async () => {
    try {
      strategies = await getStrategies();
    } catch (e) {
      console.warn('Failed to load strategies:', e);
    }
  });

  async function startScan() {
    showBrowser = true;
    await navigateBrowser('');
  }

  async function navigateBrowser(path: string) {
    try {
      const result = await browseFolders(path || null);
      browserFolders = result.folders;
      browserParent = result.parent;
      browserPath = path;
    } catch (e) {
      console.error('Browse failed:', e);
    }
  }

  function selectFolder(folder: string) {
    manualPath = folder;
  }

  function confirmFolder() {
    const path = manualPath.trim();
    if (path) {
      showBrowser = false;
      doScan(path);
    }
  }

  async function doScan(folder: string) {
    resetState();
    isScanning.set(true);
    scanFolderPath.set(folder);
    currentView.set('scanning');

    let progressSource: EventSource | null = null;

    try {
      progressSource = createProgressStream((data) => {
        scanProgress.set({ count: data.count, filename: data.filename });
      });

      const result = await scanFolder(folder, $selectedStrategy, $selectedTolerance);

      scanGroups.set(result.groups);
      scanStats.set(result.stats);
      currentView.set('results');
    } catch (e: any) {
      console.error('Scan error:', e);
      alert(`Scan failed: ${e.message}`);
      currentView.set('welcome');
    } finally {
      isScanning.set(false);
      progressSource?.close();
    }
  }

  function handleStop() {
    stopScan();
    isScanning.set(false);
    currentView.set('welcome');
  }
</script>

<aside class="sidebar">
  <div class="sidebar-logo">
    <h1>&#127909; Video Deduper</h1>
    <div class="subtitle">Find &amp; Remove Duplicates</div>
  </div>

  <div class="ctrl-section">
    <h3>Detection Settings</h3>
    <div class="ctrl-group">
      <label for="strategy">Strategy</label>
      <select id="strategy" class="glass-select" bind:value={$selectedStrategy}>
        {#if strategies.length > 0}
          {#each strategies as s}
            <option value={s.id}>{s.name}</option>
          {/each}
        {:else}
          <option value="duration">Duration</option>
          <option value="resolution">Resolution</option>
          <option value="combined">Combined</option>
        {/if}
      </select>
    </div>
    <div class="ctrl-group">
      <label for="tolerance">Tolerance (sec)</label>
      <input
        id="tolerance"
        type="number"
        class="glass-input"
        bind:value={$selectedTolerance}
        min="0.1" max="10" step="0.1"
      />
    </div>
  </div>

  <div class="ctrl-section">
    <h3>Actions</h3>

    {#if $isScanning}
      <button class="btn btn-danger" onclick={handleStop}>
        &#9632; Stop Scan
      </button>
    {:else}
      <button class="btn btn-primary" onclick={startScan}>
        &#128269; Select Folder &amp; Scan
      </button>
    {/if}
  </div>
</aside>

<!-- Folder Browser Modal -->
{#if showBrowser}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div class="folder-browser" onclick={() => showBrowser = false} onkeydown={(e: KeyboardEvent) => e.key === 'Escape' && (showBrowser = false)}>
    <!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
    <div class="fb-box" onclick={(e: Event) => e.stopPropagation()} onkeydown={() => {}}>
      <div class="fb-header">
        <h3>Select Folder to Scan</h3>
        <button class="btn btn-small btn-secondary" onclick={() => showBrowser = false}>&#10005;</button>
      </div>

      <p class="fb-current">
        {browserPath || 'This PC'}
      </p>

      <div class="fb-list">
        {#if browserParent !== null && browserParent !== undefined}
          <div class="fb-item" onclick={() => navigateBrowser(browserParent!)}>
            &#128193; ..
          </div>
        {/if}
        {#each browserFolders as folder}
          <div
            class="fb-item"
            class:selected={manualPath === folder}
            onclick={() => { manualPath = folder; navigateBrowser(folder); }}
          >
            &#128193; {folder.split('\\').pop() || folder.split('/').pop() || folder}
          </div>
        {/each}
      </div>

      <div class="fb-input-row">
        <input
          type="text"
          class="glass-input"
          placeholder="Selected path"
          bind:value={manualPath}
        />
      </div>

      <div class="fb-footer">
        <button class="btn btn-secondary btn-small" onclick={() => showBrowser = false}>Cancel</button>
        <button class="btn btn-primary btn-small" onclick={confirmFolder} disabled={!manualPath.trim()}>
          Scan This Folder
        </button>
      </div>
    </div>
  </div>
{/if}
