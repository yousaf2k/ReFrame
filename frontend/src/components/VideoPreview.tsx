'use client';

import { useEffect, useRef, useState } from 'react';
import { useVideoStore } from '@/lib/store/video-store';
import { EditableCropPreview } from './EditableCropPreview';
import * as api from '@/lib/api';

export function VideoPreview() {
  const { uploadedVideo, currentJob, runDetection } = useVideoStore();
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [detecting, setDetecting] = useState(false);
  const [detectedData, setDetectedData] = useState<any>(null);
  const detectionTriggered = useRef(false);

  console.log('VideoPreview render:', { uploadedVideo, currentJob });

  const [videoError, setVideoError] = useState(false);

  // Video error handling
  useEffect(() => {
    if (!uploadedVideo || !videoRef.current) {
      return;
    }

    const video = videoRef.current;
    setVideoError(false);

    video.src = uploadedVideo.preview;

    const handleError = (e: Event) => {
      console.error('VideoPreview: Video error', e);
      setVideoError(true);
    };

    video.addEventListener('error', handleError);

    return () => {
      video.removeEventListener('error', handleError);
    };
  }, [uploadedVideo]);

  // Run detection after upload
  useEffect(() => {
    if (!uploadedVideo || !currentJob || detectedData || detectionTriggered.current) return;

    const startDetection = async () => {
      if (currentJob.status !== 'pending') return;
      try {
        detectionTriggered.current = true;
        await runDetection(currentJob.id);
      } catch (error) {
        detectionTriggered.current = false; // Reset on failure so it can retry
      }
    };

    startDetection();
  }, [uploadedVideo, currentJob?.id, currentJob?.status, detectedData, runDetection]);

  // Fetch crop data when status is 'detected'
  useEffect(() => {
    if (!currentJob || currentJob.status !== 'detected' || detectedData) return;

    const fetchCropData = async () => {
      try {
        const cropDataResult = await api.getCropData(currentJob.id);
        setDetectedData(cropDataResult);
      } catch (error) {
        // Silently fail or handle error appropriately in UI
      }
    };

    fetchCropData();
  }, [currentJob?.id, currentJob?.status, detectedData]);

  if (!uploadedVideo || currentJob?.status === 'completed') return null;

  return (
    <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl border border-slate-700 overflow-hidden">
      <div className="p-6">
        <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
          <svg className="w-6 h-6 text-primary-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
          </svg>
          YOLOv8 AI Detection
        </h2>

        {/* Results Loading State */}
        {currentJob?.status === 'detected' && !detectedData && (
          <div className="mt-4 p-4 bg-blue-500/10 border border-blue-500/50 rounded-lg">
            <div className="flex items-center gap-3">
              <svg className="w-5 h-5 text-blue-400 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 1 9 0v4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <p className="text-blue-400">Preparing AI preview and crop paths...</p>
            </div>
          </div>
        )}

        {/* Editable Crop Preview (Shown after detection) */}
        {detectedData && currentJob && (
          <div className="mt-4 p-4 bg-green-500/10 border border-green-500/50 rounded-lg">
            <EditableCropPreview
              jobId={currentJob.id}
              videoUrl={uploadedVideo.preview}
              videoInfo={detectedData.video_info}
            />

            <div className="flex items-center justify-between mt-6 pt-4 border-t border-green-500/20">
              <div className="flex items-center gap-3">
                <svg className="w-6 h-6 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <p className="text-green-400 font-semibold">Detection Complete!</p>
              </div>
              <p className="text-slate-400 text-sm">
                {detectedData.crop_data.length} crop frames generated
              </p>
            </div>
          </div>
        )}

        {/* Info Area */}
        <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-slate-700">
          <p className="text-slate-400 text-sm">
            <span className="font-semibold text-white">Filename:</span> {uploadedVideo.file.name}
          </p>
          <p className="text-slate-400 text-sm mt-1">
            <span className="font-semibold text-white">Size:</span> {(uploadedVideo.file.size / 1024 / 1024).toFixed(2)} MB
          </p>
          {currentJob && (
            <p className="text-slate-400 text-sm mt-2">
              <span className="font-semibold text-white">Status:</span>{' '}
              <span className={`${currentJob.status === 'processing' ? 'text-yellow-400' :
                currentJob.status === 'failed' ? 'text-red-400' :
                  'text-slate-400'
                }`}>
                {currentJob.status.charAt(0).toUpperCase() + currentJob.status.slice(1)}
              </span>
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

