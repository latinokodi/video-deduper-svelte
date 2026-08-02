<script lang="ts">
  import {
    isScanning, scanProgress, scanFolderPath
  } from '../lib/stores';
</script>

<header class="header">
  <div class="header-left">
    <h2>Duplicate Video Scanner</h2>
    <p>Scan folders to find and manage duplicate video files</p>
  </div>

  <div class="status-bar">
    <span class="status-text">
      {#if $isScanning}
        <span class="status-dot scanning"></span>
        Scanned {$scanProgress.count.toLocaleString()} files...
      {:else}
        <span class="status-dot ready"></span>
        Ready to scan
      {/if}
    </span>

    {#if $isScanning}
      <div class="progress-bar">
        <div class="progress-fill" style="width: 100%; animation: pulse 1.5s ease-in-out infinite;"></div>
      </div>
    {/if}
  </div>
</header>
