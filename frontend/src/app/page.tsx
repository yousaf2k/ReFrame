'use client';

import { VideoUploader } from '@/components/VideoUploader';
import { VideoPreview } from '@/components/VideoPreview';
import { ProgressBar } from '@/components/ProgressBar';
import { DownloadButton } from '@/components/DownloadButton';
import { useVideoStore } from '@/lib/store/video-store';

export default function Home() {
  const { currentJob, uploadedVideo, reset } = useVideoStore();

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      {/* Header */}
      <header className="border-b border-slate-700 bg-slate-900/50 backdrop-blur-sm">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-white flex items-center gap-3">
                <svg className="w-8 h-8 text-primary-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                ReFrame
              </h1>
              <p className="text-slate-400 mt-1">Auto-Frame Video Application</p>
            </div>
            <div className="flex items-center gap-4">
              {(uploadedVideo || currentJob) && (
                <button
                  onClick={() => reset()}
                  className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg border border-slate-700 transition-all duration-200 group"
                >
                  <svg className="w-5 h-5 text-slate-400 group-hover:text-primary-400 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  <span className="font-medium">New Video</span>
                </button>
              )}
              <span className="px-3 py-1 bg-primary-500/20 text-primary-400 rounded-full text-sm">
                16:9 → 9:16
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-12">
        <div className="max-w-6xl mx-auto">
          {/* Upload Section */}
          {!currentJob && (
            <div className="mb-8">
              <VideoUploader />
            </div>
          )}

          {/* Progress Bar */}
          {currentJob && (currentJob.status === 'processing' || currentJob.status === 'detecting') && (
            <div className="mb-8">
              <ProgressBar />
            </div>
          )}

          {/* Preview Section */}
          {uploadedVideo && (
            <div className="mb-8">
              <VideoPreview />
            </div>
          )}

          {/* Job Status Card (shown when there's a job but no video preview, e.g., after page refresh) */}
          {currentJob && !uploadedVideo && (
            <div className="mb-8 bg-slate-800/50 backdrop-blur-sm rounded-xl p-6 border border-slate-700">
              <h2 className="text-xl font-semibold text-white mb-4">Job Status</h2>
              <div className="space-y-2">
                <p className="text-slate-400">
                  <span className="font-semibold text-white">Job ID:</span> {currentJob.id}
                </p>
                <p className="text-slate-400">
                  <span className="font-semibold text-white">Filename:</span> {currentJob.original_filename}
                </p>
                <p className="text-slate-400">
                  <span className="font-semibold text-white">Status:</span>{' '}
                  <span className={`${currentJob.status === 'completed' ? 'text-green-400' :
                    (currentJob.status === 'processing' || currentJob.status === 'detecting') ? 'text-yellow-400' :
                      currentJob.status === 'failed' ? 'text-red-400' :
                        'text-slate-400'
                    }`}>
                    {currentJob.status.charAt(0).toUpperCase() + currentJob.status.slice(1)}
                  </span>
                </p>
                {(currentJob.status === 'processing' || currentJob.status === 'detecting') && currentJob.current_stage && (
                  <p className="text-slate-400">
                    <span className="font-semibold text-white">Stage:</span> {currentJob.current_stage}
                  </p>
                )}
                {(currentJob.status === 'processing' || currentJob.status === 'detecting') && currentJob.progress !== undefined && (
                  <p className="text-slate-400">
                    <span className="font-semibold text-white">Progress:</span> {currentJob.progress}%
                  </p>
                )}
                {currentJob.error_message && (
                  <p className="text-red-400">
                    <span className="font-semibold text-white">Error:</span> {currentJob.error_message}
                  </p>
                )}
              </div>
              <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-slate-700">
                <p className="text-slate-400 text-sm">
                  <svg className="w-4 h-4 inline mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Video preview is only available immediately after upload. Refresh to check processing status.
                </p>
              </div>
            </div>
          )}

          {/* Download Button */}
          {currentJob && currentJob.status === 'completed' && (
            <div className="mb-8">
              <DownloadButton />
            </div>
          )}

          {/* Info Cards */}
          <div className="grid md:grid-cols-3 gap-6 mt-12">
            <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl p-6 border border-slate-700">
              <div className="w-12 h-12 bg-primary-500/20 rounded-lg flex items-center justify-center mb-4">
                <svg className="w-6 h-6 text-primary-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">1. Upload</h3>
              <p className="text-slate-400 text-sm">Drag and drop your horizontal video (16:9) in MP4, MOV, or WebM format</p>
            </div>

            <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl p-6 border border-slate-700">
              <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center mb-4">
                <svg className="w-6 h-6 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">2. Preview</h3>
              <p className="text-slate-400 text-sm">See AI detection in real-time with predicted crop path visualization</p>
            </div>

            <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl p-6 border border-slate-700">
              <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center mb-4">
                <svg className="w-6 h-6 text-purple-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">3. Download</h3>
              <p className="text-slate-400 text-sm">Get your vertical 9:16 video ready for TikTok, Reels, and Shorts</p>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-slate-700 bg-slate-900/50 backdrop-blur-sm mt-20">
        <div className="container mx-auto px-4 py-6">
          <p className="text-center text-slate-500 text-sm">
            Powered by YOLOv8 • Built with Next.js 14 and FastAPI
          </p>
        </div>
      </footer>
    </main>
  );
}
