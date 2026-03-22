'use client';

import { useVideoStore } from '@/lib/store/video-store';
import { downloadVideo, getPreviewVideoUrl } from '@/lib/api';
import { ProcessedVideoPreview } from './ProcessedVideoPreview';

export function DownloadButton() {
  const { currentJob, reset } = useVideoStore();

  if (!currentJob || currentJob.status !== 'completed') {
    return null;
  }

  const downloadUrl = downloadVideo(currentJob.id);
  const previewUrl = getPreviewVideoUrl(currentJob.id);

  const handleDownload = () => {
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = `reframe_${currentJob.original_filename}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-6">
      {/* Processed Video Preview */}
      <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl border border-slate-700 overflow-hidden">
        <div className="p-6">
          <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
            <svg className="w-6 h-6 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
            Processed Video Preview
          </h2>

          {/* Video with Actual Crop Data Overlay */}
          <ProcessedVideoPreview jobId={currentJob.id} videoUrl={previewUrl} />

          {/* Video Info */}
          <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-slate-700">
            <p className="text-slate-400 text-sm">
              <span className="font-semibold text-white">Filename:</span> reframe_{currentJob.original_filename}
            </p>
            <p className="text-slate-400 text-sm mt-1">
              <span className="font-semibold text-white">Format:</span> Vertical 9:16 MP4
            </p>
            <p className="text-slate-400 text-sm mt-1">
              <span className="font-semibold text-white">Original:</span> {currentJob.original_filename}
            </p>
          </div>
        </div>
      </div>

      {/* Success Message at Bottom */}
      <div className="bg-green-500/10 border border-green-500/50 rounded-xl p-6 shadow-lg shadow-green-500/5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-green-500/20 rounded-full flex items-center justify-center">
              <svg className="w-6 h-6 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <div>
              <h3 className="text-lg font-semibold text-white">Processing Complete!</h3>
              <p className="text-slate-400 text-sm">Your vertical 9:16 video is ready</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={reset}
              className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white font-medium rounded-lg transition-colors duration-200 flex items-center gap-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
              </svg>
              New Video
            </button>
            <button
              onClick={handleDownload}
              className="px-6 py-2 bg-green-500 hover:bg-green-600 text-white font-semibold rounded-lg transition-colors duration-200 flex items-center gap-2 shadow-lg shadow-green-500/10"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Download
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
