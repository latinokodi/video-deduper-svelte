<script lang="ts">
  import { openFile } from '../lib/api';
  import { deleteModal, loadingMessage, currentGroupIndex, scanGroups } from '../lib/stores';
  import type { VideoFile } from '../lib/types';

  let { video, index }: { video: VideoFile; index: number } = $props();

  function handleOpen() {
    loadingMessage.set('Opening video...');
    openFile(video.path)
      .catch((e) => alert(`Failed to open: ${e.message}`))
      .finally(() => loadingMessage.set(null));
  }

  function handleDelete() {
    deleteModal.set({ path: video.path, filename: video.filename });
  }
</script>

<div class="video-card">
  <div class="video-thumb">
    {#if video.thumbnail}
      <img
        src="data:image/jpeg;base64,{video.thumbnail}"
        alt="Thumbnail for {video.filename}"
        loading="lazy"
      />
    {:else}
      <div class="no-preview">&#127910; No Preview</div>
    {/if}
  </div>

  <div class="video-info">
    <div class="filename" title={video.filename}>{video.filename}</div>
    <div class="filepath" title={video.path}>{video.path}</div>
  </div>

  <div class="video-meta">
    <span>&#128190; {video.size}</span>
    <span>&#10529; {video.resolution}</span>
    <span>&#127910; {video.codec}</span>
  </div>

  <div class="card-actions">
    <button class="btn btn-secondary btn-small" onclick={handleOpen}>
      &#9654; Open
    </button>
    <button class="btn btn-danger btn-small" onclick={handleDelete}>
      &#128465; Delete
    </button>
  </div>
</div>
