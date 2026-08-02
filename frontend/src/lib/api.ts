import type { ScanResponse, ProgressData, ScanStrategy } from './types';

const BASE = '/api';

export async function scanFolder(
  folder: string,
  strategy: string,
  tolerance: number
): Promise<ScanResponse> {
  const res = await fetch(`${BASE}/scan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ folder, strategy, tolerance }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Scan failed');
  }
  return res.json();
}

export async function stopScan(): Promise<void> {
  await fetch(`${BASE}/stop-scan`, { method: 'POST' });
}

export async function deleteFile(path: string): Promise<void> {
  const res = await fetch(`${BASE}/delete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Delete failed');
  }
}

export async function openFile(path: string): Promise<void> {
  const res = await fetch(`${BASE}/open-file`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Failed to open file');
  }
}

export async function fetchThumbnail(
  path: string,
  position = 0.2,
  width = 400,
  height = 300
): Promise<string> {
  const res = await fetch(`${BASE}/thumbnail`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, position, width, height }),
  });
  if (!res.ok) return '';
  const data = await res.json();
  return data.thumbnail || '';
}

export async function getStrategies(): Promise<ScanStrategy[]> {
  const res = await fetch(`${BASE}/strategies`);
  return res.json();
}

export async function browseFolders(
  path: string | null = null
): Promise<{ folders: string[]; parent: string | null }> {
  const params = path ? `?path=${encodeURIComponent(path)}` : '';
  const res = await fetch(`${BASE}/browse${params}`);
  return res.json();
}

export function createProgressStream(
  onProgress: (data: ProgressData) => void
): EventSource {
  const es = new EventSource(`${BASE}/progress`);
  es.onmessage = (e) => {
    if (e.data) {
      try {
        const data = JSON.parse(e.data);
        if (Object.keys(data).length > 0) {
          onProgress(data);
        }
      } catch {
        // ignore parse errors (pings)
      }
    }
  };
  return es;
}
