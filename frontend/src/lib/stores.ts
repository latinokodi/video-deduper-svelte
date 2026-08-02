import { writable, derived } from 'svelte/store';
import type { VideoFile, ScanStats, AppView } from './types';

export const currentView = writable<AppView>('welcome');

export const isScanning = writable(false);
export const scanProgress = writable({ count: 0, filename: '' });
export const scanFolderPath = writable('');

export const scanGroups = writable<VideoFile[][]>([]);
export const scanStats = writable<ScanStats | null>(null);

export const currentGroupIndex = writable(0);

export const currentGroup = derived(
  [scanGroups, currentGroupIndex],
  ([$scanGroups, $currentGroupIndex]) => $scanGroups[$currentGroupIndex] || []
);

export const totalGroups = derived(scanGroups, ($groups) => $groups.length);

export const selectedStrategy = writable('duration');
export const selectedTolerance = writable(1.0);

export const deleteModal = writable<{ path: string; filename: string } | null>(null);
export const loadingMessage = writable<string | null>(null);

export function resetState() {
  scanGroups.set([]);
  scanStats.set(null);
  currentGroupIndex.set(0);
  scanProgress.set({ count: 0, filename: '' });
}
