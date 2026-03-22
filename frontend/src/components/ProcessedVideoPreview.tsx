'use client';

import { useRef } from 'react';

interface ProcessedVideoPreviewProps {
  jobId: string;
  videoUrl: string;
}

export function ProcessedVideoPreview({ jobId, videoUrl }: ProcessedVideoPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);

  return (
    <div className="relative">
      <div className="flex justify-center bg-black rounded-lg overflow-hidden py-4" style={{ minHeight: '400px' }}>
        <div className="relative inline-block max-w-full">
          <video
            ref={videoRef}
            src={videoUrl}
            className="max-h-[500px] max-w-full w-auto block object-contain"
            playsInline
            controls
          />
        </div>
      </div>
    </div>
  );
}
