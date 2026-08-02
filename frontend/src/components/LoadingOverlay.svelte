<script lang="ts">
  import { loadingMessage } from '../lib/stores';
</script>

{#if $loadingMessage}
  <div class="loading-overlay">
    <div class="loading-spinner">
      <div class="loading-circle"></div>
      <p>{$loadingMessage}</p>
    </div>
  </div>
{/if}
