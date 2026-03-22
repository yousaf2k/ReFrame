'use client';

import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useVideoStore } from '@/lib/store/video-store';

export function VideoUploader() {
  const {
    uploadProgress,
    uploadedVideo,
    currentJob,
    error,
    isProcessing,
    uploadVideo: handleUpload,
    startProcessing,
    pollStatus,
    reset,
  } = useVideoStore();

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (acceptedFiles.length === 0) return;

      const file = acceptedFiles[0];

      // Validate file size (500MB max)
      const maxSize = 500 * 1024 * 1024;
      if (file.size > maxSize) {
        alert('File size must be less than 500MB');
        return;
      }

      // Validate file type
      const validTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/webm', 'video/x-matroska'];
      if (!validTypes.includes(file.type)) {
        alert('Invalid file type. Please upload MP4, MOV, AVI, WebM, or MKV');
        return;
      }

      try {
        // Upload video
        await handleUpload(file);
      } catch (err) {
        console.error('Upload error:', err);
      }
    },
    [handleUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.mov', '.avi', '.webm', '.mkv'],
    },
    maxFiles: 1,
    disabled: (isProcessing || uploadProgress > 0) && uploadedVideo !== null,
  });

  const handleProcess = async () => {
    if (!currentJob) return;

    try {
      await startProcessing(currentJob.id);
      // Note: pollStatus is called automatically by ProgressBar component
    } catch (err) {
      console.error('Processing error:', err);
    }
  };

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-xl p-12 text-center cursor-pointer
          transition-all duration-200 ease-in-out
          ${
            isDragActive
              ? 'border-primary-500 bg-primary-500/10 scale-105'
              : 'border-slate-600 bg-slate-800/30 hover:border-slate-500 hover:bg-slate-800/50'
          }
          ${(isProcessing || uploadProgress > 0) ? 'opacity-50 cursor-not-allowed' : ''}
        `}
      >
        <input {...getInputProps()} />

        {!uploadedVideo ? (
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-primary-500/20 rounded-full flex items-center justify-center">
              {isDragActive ? (
                <svg className="w-8 h-8 text-primary-500 animate-bounce" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              ) : (
                <svg className="w-8 h-8 text-primary-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              )}
            </div>

            <div>
              <p className="text-lg font-semibold text-white mb-2">
                {isDragActive ? 'Drop your video here' : 'Drag and drop your video'}
              </p>
              <p className="text-slate-400 text-sm">
                or click to browse • MP4, MOV, AVI, WebM, MKV • Max 500MB
              </p>
            </div>

            <div className="flex items-center justify-center gap-4 text-xs text-slate-500">
              <span className="flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Auto-detection
              </span>
              <span className="flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Fast processing
              </span>
              <span className="flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                </svg>
                Secure
              </span>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-green-500/20 rounded-full flex items-center justify-center">
              <svg className="w-8 h-8 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>

            <div>
              <p className="text-lg font-semibold text-white mb-1">
                {uploadedVideo.file.name}
              </p>
              <p className="text-slate-400 text-sm">
                {(uploadedVideo.file.size / 1024 / 1024).toFixed(2)} MB
                {uploadedVideo.duration && ` • ${Math.floor(uploadedVideo.duration / 60)}:${Math.floor(uploadedVideo.duration % 60).toString().padStart(2, '0')}`}
              </p>
            </div>

            {uploadProgress > 0 && uploadProgress < 100 && (
              <div className="w-full bg-slate-700 rounded-full h-2 overflow-hidden">
                <div
                  className="bg-primary-500 h-full transition-all duration-300 ease-out"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}

            <p className="text-slate-500 text-xs">
              Upload another file
            </p>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-4 bg-red-500/10 border border-red-500/50 rounded-lg">
          <p className="text-red-400 text-sm flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {error}
          </p>
        </div>
      )}

      {uploadedVideo && currentJob && currentJob.status === 'pending' && (
        <div className="mt-4">
          <button
            onClick={handleProcess}
            disabled={isProcessing}
            className="w-full py-3 px-6 bg-primary-500 hover:bg-primary-600 disabled:bg-slate-600 disabled:cursor-not-allowed text-white font-semibold rounded-lg transition-colors duration-200 flex items-center justify-center gap-2"
          >
            {isProcessing ? (
              <>
                <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Processing...
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Start Processing
              </>
            )}
          </button>
        </div>
      )}

      {/* Show reset button when there's a job but no video (after page refresh) */}
      {currentJob && !uploadedVideo && (
        <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-slate-700">
          <p className="text-slate-400 text-sm mb-3">
            You have an existing job from a previous session.
          </p>
          {currentJob.status === 'completed' && (
            <p className="text-green-400 text-sm mb-3">
              ✓ Your video has been processed successfully!
            </p>
          )}
          {currentJob.status === 'processing' && (
            <p className="text-yellow-400 text-sm mb-3">
              ⟳ Your video is currently being processed...
            </p>
          )}
          {currentJob.status === 'failed' && (
            <p className="text-red-400 text-sm mb-3">
              ✗ Processing failed: {currentJob.error_message || 'Unknown error'}
            </p>
          )}
          <button
            onClick={reset}
            className="w-full py-2 px-4 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors text-sm font-medium flex items-center justify-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Reset & Upload New Video
          </button>
        </div>
      )}
    </div>
  );
}
