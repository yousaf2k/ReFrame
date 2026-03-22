'use client';

import { useVideoStore } from '@/lib/store/video-store';
import { useEffect } from 'react';

export function ProgressBar() {
  const { currentJob, pollStatus } = useVideoStore();

  useEffect(() => {
    if (currentJob && (currentJob.status === 'processing' || currentJob.status === 'detecting')) {
      pollStatus(currentJob.id).catch(console.error);
    }
  }, [currentJob?.id, currentJob?.status]);

  if (!currentJob || !['processing', 'detecting'].includes(currentJob.status)) {
    return null;
  }

  const stages = [
    { key: 'queued', label: 'Queued', icon: '⏳' },
    { key: 'detecting', label: 'Detecting Subjects', icon: '🔍' },
    { key: 'tracking', label: 'Tracking', icon: '🎯' },
    { key: 'encoding', label: 'Encoding', icon: '🎬' },
    { key: 'completed', label: 'Completed', icon: '✅' },
  ];

  const currentStageIndex = stages.findIndex(
    (stage) => (currentJob.current_stage ?? '').toLowerCase().includes(stage.key)
  );

  return (
    <div className="bg-slate-800/50 backdrop-blur-sm rounded-xl border border-slate-700 p-6">
      <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
        <svg className="w-5 h-5 text-primary-500 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        {currentJob.status === 'detecting' ? 'Analyzing & Detecting Subjects...' : 'Processing Video...'}
      </h3>

      {/* Progress Bar */}
      <div className="mb-6">
        <div className="flex justify-between text-sm text-slate-400 mb-2">
          <span>{currentJob.current_stage || 'Processing...'}</span>
          <span>{currentJob.progress}%</span>
        </div>
        <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
          <div
            className="bg-gradient-to-r from-primary-500 to-primary-400 h-full transition-all duration-500 ease-out"
            style={{ width: `${currentJob.progress}%` }}
          />
        </div>
      </div>

      {/* Stages */}
      <div className="grid grid-cols-5 gap-2">
        {stages.map((stage, index) => {
          const isCompleted = index < currentStageIndex;
          const isCurrent = index === currentStageIndex;
          const isPending = index > currentStageIndex;

          return (
            <div
              key={stage.key}
              className={`
                flex flex-col items-center p-3 rounded-lg transition-all duration-300
                ${isCompleted ? 'bg-green-500/20 border border-green-500/50' : ''}
                ${isCurrent ? 'bg-primary-500/20 border border-primary-500/50 scale-105' : ''}
                ${isPending ? 'bg-slate-700/50 border border-slate-600/50 opacity-50' : ''}
              `}
            >
              <div className="text-2xl mb-1">{stage.icon}</div>
              <div className="text-xs text-center text-white font-medium">{stage.label}</div>
            </div>
          );
        })}
      </div>

      {/* Info Text */}
      <div className="mt-4 p-3 bg-slate-900/50 rounded-lg border border-slate-700">
        <p className="text-slate-400 text-sm text-center">
          {currentJob.progress < 20 && '🔍 Analyzing video frames...'}
          {currentJob.progress >= 20 && currentJob.progress < 50 && '👤 Detecting subjects with AI...'}
          {currentJob.progress >= 50 && currentJob.progress < 70 && '🎯 Tracking subject movement...'}
          {currentJob.progress >= 70 && currentJob.progress < 90 && '🎬 Encoding vertical video...'}
          {currentJob.progress >= 90 && currentJob.progress < 100 && '⏳ Finalizing...'}
          {currentJob.progress === 100 && '✅ Complete!'}
        </p>
      </div>
    </div>
  );
}
