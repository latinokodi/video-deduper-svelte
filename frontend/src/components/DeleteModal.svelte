<script lang="ts">
  import { deleteFile } from '../lib/api';
  import {
    deleteModal, loadingMessage, scanGroups, currentGroupIndex, totalGroups
  } from '../lib/stores';

  function close() {
    deleteModal.set(null);
  }

  async function confirm() {
    const modal = $deleteModal;
    if (!modal) return;
    const path = modal.path;

    close();
    loadingMessage.set('Deleting...');

    try {
      await deleteFile(path);

      // Remove from data model
      scanGroups.update((groups: any[]) => {
        const currentIdx = $currentGroupIndex;
        if (currentIdx < groups.length) {
          const group = groups[currentIdx];
          const idx = group.findIndex((v: any) => v.path === path);
          if (idx > -1) {
            group.splice(idx, 1);
            if (group.length < 2) {
              // Group resolved - remove it
              groups.splice(currentIdx, 1);
              if (currentIdx >= groups.length && groups.length > 0) {
                currentGroupIndex.set(groups.length - 1);
              }
            }
          }
        }
        return [...groups];
      });

      // Update stats
      if ($totalGroups === 0) {
        // Refresh stats
        scanGroups.update((g: any[]) => g);
      }
    } catch (e: any) {
      alert(`Delete failed: ${e.message}`);
    } finally {
      loadingMessage.set(null);
    }
  }

  // Keyboard: Escape to close
  function handleKeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') close();
    if (e.key === 'Enter') confirm();
  }
</script>

{#if $deleteModal}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div class="modal-overlay" onclick={close} onkeydown={handleKeydown}>
    <!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
    <div class="modal-box" onclick={(e: Event) => e.stopPropagation()} onkeydown={() => {}}>
      <h3>&#9888; Confirm Deletion</h3>
      <div class="modal-body">
        <p>Are you sure you want to delete this video?</p>
        <div class="modal-path">{$deleteModal.filename}</div>
        <p class="modal-warning">
          &#9432; This action will move the file to trash
        </p>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" onclick={close}>&#10005; Cancel</button>
        <button class="btn btn-danger" onclick={confirm}>&#128465; Delete</button>
      </div>
    </div>
  </div>
{/if}
