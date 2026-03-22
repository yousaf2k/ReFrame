export interface Job {
  id: string;
  original_filename: string;
  status: 'pending' | 'detecting' | 'detected' | 'processing' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  current_stage?: string;
  result_path?: string;
  error_message?: string;
  created_at: string;
  completed_at?: string;
}

export interface Detection {
  id: string;
  frame_number: number;
  bbox_x: number;
  bbox_y: number;
  bbox_width: number;
  bbox_height: number;
  confidence: number;
  detection_type: 'face' | 'person' | 'pose' | 'center';
  track_id?: number;
  smoothed_x?: number;
  smoothed_y?: number;
}

export interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
}

export interface VideoFile {
  file: File;
  preview: string;
  duration?: number;
}
