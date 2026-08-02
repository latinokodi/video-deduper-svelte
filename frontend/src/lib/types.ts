export interface VideoFile {
  path: string;
  filename: string;
  size: string;
  duration: string;
  duration_seconds: number;
  width: number;
  height: number;
  resolution: string;
  codec: string;
  thumbnail: string;
}

export interface ScanStats {
  groups_found: number;
  total_duplicates: number;
  total_size: string;
  strategy: string;
  tolerance: number;
}

export interface ScanResponse {
  status: string;
  groups: VideoFile[][];
  stats: ScanStats;
}

export interface ProgressData {
  count: number;
  filename: string;
  status: string;
}

export interface ScanStrategy {
  id: string;
  name: string;
  description: string;
}

export type AppView = 'welcome' | 'scanning' | 'results' | 'done';
