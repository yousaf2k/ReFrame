'use client';

import { useEffect, useRef, useState } from 'react';
import * as api from '@/lib/api';
import { useVideoStore } from '@/lib/store/video-store';

interface CropData {
  frame_number: number;
  bbox: {
    x: number;
    y: number;
    width: number;
    height: number;
    confidence: number;
    type: string;
  };
  crop: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  track_id?: number;
}

interface VideoInfo {
  width: number;
  height: number;
  fps: number;
  frame_count: number;
}

interface EditableCropPreviewProps {
  jobId: string;
  videoUrl: string;
  videoInfo: VideoInfo;
  onProcessed?: () => void;
}

export function EditableCropPreview({
  jobId,
  videoUrl,
  videoInfo,
  onProcessed
}: EditableCropPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [cropData, setCropData] = useState<CropData[]>([]);
  const [currentFrameIndex, setCurrentFrameIndex] = useState(0);
  const [showOverlay, setShowOverlay] = useState(true);
  const [isPlaying, setIsPlaying] = useState(false);
  const [editedCrop, setEditedCrop] = useState<CropData | null>(null);
  const [saving, setSaving] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [windowSize, setWindowSize] = useState({ width: 0, height: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStartX, setDragStartX] = useState(0);
  const [dragStartCropX, setDragStartCropX] = useState(0);

  const { setCurrentJob, pollStatus } = useVideoStore();

  // Track window resize
  useEffect(() => {
    const handleResize = () => setWindowSize({ width: window.innerWidth, height: window.innerHeight });
    window.addEventListener('resize', handleResize);
    handleResize();
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Load crop data
  const loadCropData = async () => {
    try {
      const data = await api.getCropData(jobId);
      setCropData(data.crop_data);
    } catch (error) {
      console.error('Failed to load crop data:', error);
    }
  };

  useEffect(() => {
    loadCropData();
  }, [jobId]);

  // Dragging logic
  const handleMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current || !videoRef.current) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    const currentData = editedCrop || cropData[currentFrameIndex];
    if (!currentData) return;

    const scaleX = rect.width / videoInfo.width;
    const scaleY = rect.height / videoInfo.height;
    const { crop } = currentData;

    if (mouseX >= crop.x * scaleX && mouseX <= (crop.x + crop.width) * scaleX &&
      mouseY >= crop.y * scaleY && mouseY <= (crop.y + crop.height) * scaleY) {
      setIsDragging(true);
      setDragStartX(mouseX);
      setDragStartCropX(crop.x);
    }
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!isDragging || !canvasRef.current) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const deltaX = (mouseX - dragStartX) * (videoInfo.width / rect.width);
    const current = editedCrop || cropData[currentFrameIndex];
    if (!current) return;

    const newX = Math.max(0, Math.min(videoInfo.width - current.crop.width, dragStartCropX + deltaX));
    setEditedCrop({ ...current, crop: { ...current.crop, x: newX } });
  };

  const handleMouseUp = async () => {
    if (!isDragging) return;
    setIsDragging(false);
    if (editedCrop) await saveSpecificEdit(editedCrop);
  };

  const saveSpecificEdit = async (updatedFrame: CropData) => {
    setSaving(true);
    try {
      const updatedCropData = [...cropData];
      updatedCropData[currentFrameIndex] = updatedFrame;
      await api.updateCropData(jobId, {
        job_id: jobId,
        crop_data: updatedCropData,
        detections: updatedCropData.map(d => d.bbox),
        video_info: videoInfo
      });
      setCropData(updatedCropData);
    } catch (error) {
      console.error('Failed to auto-save crop data:', error);
    } finally {
      setSaving(false);
    }
  };

  const handleResetDefaults = async () => {
    if (!window.confirm('Reset all frames to AI defaults?')) return;
    try {
      await api.resetCropData(jobId);
      await loadCropData();
      setEditedCrop(null);
    } catch (error) {
      console.error('Failed to reset crop data:', error);
    }
  };

  // Drawing effect
  useEffect(() => {
    if (!videoRef.current || !canvasRef.current || !showOverlay || !cropData.length) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const rect = videoRef.current.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const currentData = editedCrop || cropData[currentFrameIndex];
    if (!currentData) return;

    const scaleX = canvas.width / videoInfo.width;
    const scaleY = canvas.height / videoInfo.height;
    const { crop, bbox } = currentData;

    ctx.strokeStyle = isDragging ? '#f59e0b' : '#0ea5e9';
    ctx.lineWidth = isDragging ? 4 : 2;
    ctx.strokeRect(crop.x * scaleX, crop.y * scaleY, crop.width * scaleX, crop.height * scaleY);
    ctx.fillStyle = isDragging ? 'rgba(245, 158, 11, 0.2)' : 'rgba(14, 165, 233, 0.15)';
    ctx.fillRect(crop.x * scaleX, crop.y * scaleY, crop.width * scaleX, crop.height * scaleY);

    ctx.fillStyle = 'rgba(0, 0, 0, 0.6)';
    ctx.fillRect(0, 0, crop.x * scaleX, canvas.height);
    ctx.fillRect((crop.x + crop.width) * scaleX, 0, canvas.width - (crop.x + crop.width) * scaleX, canvas.height);

    if (bbox) {
      ctx.strokeStyle = '#22c55e';
      ctx.setLineDash([5, 5]);
      ctx.strokeRect((bbox.x - bbox.width / 2) * scaleX, (bbox.y - bbox.height / 2) * scaleY, bbox.width * scaleX, bbox.height * scaleY);
      ctx.setLineDash([]);
    }
  }, [showOverlay, cropData, currentFrameIndex, editedCrop, isDragging, videoInfo, windowSize]);

  // Time navigation
  useEffect(() => {
    const video = videoRef.current;
    if (!video || !cropData.length) return;
    const handleTimeUpdate = () => {
      const fps = videoInfo.fps || 30;
      const frameNumber = Math.floor(video.currentTime * fps);
      const index = cropData.findIndex((d, i, arr) => {
        const next = arr[i + 1];
        return d.frame_number <= frameNumber && (!next || next.frame_number > frameNumber);
      });
      if (index !== -1 && index !== currentFrameIndex) setCurrentFrameIndex(index);
    };
    video.addEventListener('timeupdate', handleTimeUpdate);
    return () => video.removeEventListener('timeupdate', handleTimeUpdate);
  }, [cropData, videoInfo, currentFrameIndex]);

  const handleProcessVideo = async () => {
    if (processing) return;
    setProcessing(true);
    try {
      const result = await api.startProcessing(jobId);
      setCurrentJob(result);
      pollStatus(jobId).catch(() => { });
      if (onProcessed) onProcessed();
    } catch (error) {
      console.error('Failed to start processing:', error);
      alert('Failed to start video processing.');
    } finally {
      setProcessing(false);
    }
  };

  const totalFrames = cropData.length;
  if (!totalFrames) return <div className="p-8 text-center text-slate-500">Loading detection data...</div>;

  return (
    <div className="space-y-6">
      <div className="relative group bg-slate-950 rounded-3xl border border-slate-800 p-2 shadow-2xl overflow-hidden">
        <video
          ref={videoRef} src={videoUrl} className="w-full max-h-[600px] rounded-2xl" playsInline
          onPlay={() => setIsPlaying(true)} onPause={() => setIsPlaying(false)}
        />
        <canvas
          ref={canvasRef}
          onMouseDown={handleMouseDown} onMouseMove={handleMouseMove} onMouseUp={handleMouseUp} onMouseLeave={handleMouseUp}
          className="absolute top-2 left-2 right-2 bottom-2 w-[calc(100%-16px)] h-[calc(100%-16px)] rounded-2xl"
          style={{ cursor: isDragging ? 'grabbing' : 'grab' }}
        />
      </div>

      <div className="bg-slate-800/50 rounded-2xl p-4 border border-slate-700 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div className="flex items-center gap-4">
            <button
              onClick={() => {
                if (videoRef.current) {
                  if (isPlaying) videoRef.current.pause();
                  else videoRef.current.play();
                }
              }}
              className="w-12 h-12 flex items-center justify-center bg-slate-700 hover:bg-slate-600 text-white rounded-full transition-all"
            >
              {isPlaying ? <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zM7 8a1 1 0 012 0v4a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v4a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" /></svg> : <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" /></svg>}
            </button>
            <div className="space-y-1">
              <div className="text-white font-bold flex items-center gap-2">
                Frame <span className="text-primary-400 font-mono">{editedCrop?.frame_number || cropData[currentFrameIndex]?.frame_number}</span>
              </div>
              <div className="text-slate-500 text-xs uppercase tracking-tighter">Playback Control</div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button onClick={handleResetDefaults} className="px-4 py-2 text-slate-400 hover:text-white hover:bg-slate-700 rounded-xl transition-all text-sm font-medium">Reset Defaults</button>
            <button
              onClick={handleProcessVideo}
              disabled={processing}
              className="px-8 py-3 bg-gradient-to-r from-primary-600 to-primary-500 hover:from-primary-500 hover:to-primary-400 text-white font-bold rounded-xl transition-all shadow-lg shadow-primary-500/25 disabled:opacity-50 flex items-center gap-3"
            >
              {processing ? <div className="w-5 h-5 border-2 border-white/30 border-t-white animate-spin rounded-full" /> : <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" /></svg>}
              Start Final Processing
            </button>
          </div>
        </div>

        <input
          type="range" min={0} max={totalFrames - 1} value={currentFrameIndex}
          onChange={(e) => {
            const idx = parseInt(e.target.value);
            setCurrentFrameIndex(idx);
            setEditedCrop(null);
            if (videoRef.current) videoRef.current.currentTime = cropData[idx].frame_number / (videoInfo.fps || 30);
          }}
          className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 p-4 bg-slate-900/40 rounded-2xl border border-slate-800">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 bg-primary-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(14,165,233,0.8)]"></div>
            <span className="text-slate-400 text-xs font-medium uppercase tracking-wider">Drag blue box to center</span>
          </div>
          <div className="flex items-center gap-2 grayscale brightness-50">
            <div className="w-2 h-2 border border-green-500 rounded-sm"></div>
            <span className="text-slate-500 text-xs font-medium uppercase tracking-wider">AI Tracker</span>
          </div>
        </div>
        <button onClick={() => setShowOverlay(!showOverlay)} className="text-xs font-bold text-slate-500 hover:text-primary-400 transition-colors">
          {showOverlay ? 'HIDE OVERLAYS' : 'SHOW OVERLAYS'}
        </button>
      </div>
    </div>
  );
}

