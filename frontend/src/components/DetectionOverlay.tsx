'use client';

import { useEffect, useRef, useState } from 'react';

interface DetectionBox {
  x: number;
  y: number;
  width: number;
  height: number;
  confidence: number;
}

interface CropRegion {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface DetectionOverlayProps {
  videoElement: HTMLVideoElement | null;
  videoWidth: number;
  videoHeight: number;
  onDetectionChange?: (detections: DetectionBox[]) => void;
  onCropChange?: (crop: CropRegion) => void;
  showControls?: boolean;
}

export function DetectionOverlay({
  videoElement,
  videoWidth,
  videoHeight,
  onDetectionChange,
  onCropChange,
  showControls = true
}: DetectionOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [canvasSize, setCanvasSize] = useState({ width: videoWidth, height: videoHeight });
  const [detections, setDetections] = useState<DetectionBox[]>([]);
  const [cropRegion, setCropRegion] = useState<CropRegion>({
    x: videoWidth * 0.35, // Center crop for 9:16
    y: 0,
    width: videoWidth * 0.3,
    height: videoHeight
  });


  // Update canvas size to match rendered video size
  useEffect(() => {
    if (!videoElement) return;

    const updateSize = () => {
      const rect = videoElement.getBoundingClientRect();
      setCanvasSize({
        width: rect.width,
        height: rect.height
      });
    };

    updateSize();
    window.addEventListener('resize', updateSize);

    // Also update when video metadata loads
    videoElement.addEventListener('loadedmetadata', updateSize);

    return () => {
      window.removeEventListener('resize', updateSize);
      videoElement.removeEventListener('loadedmetadata', updateSize);
    };
  }, [videoElement]);

  // NOTE: This is just a static preview placeholder
  // Real detection data is only available AFTER processing completes
  // The actual crop path will be shown in the ProcessedVideoPreview component
  useEffect(() => {
    // Static placeholder - just show center crop
    const staticDetection: DetectionBox = {
      x: videoWidth * 0.5, // Center
      y: videoHeight * 0.5,
      width: videoWidth * 0.3,
      height: videoHeight * 0.6,
      confidence: 0.95
    };

    setDetections([staticDetection]);

    // Static center crop for 9:16
    const targetWidth = videoHeight * (9 / 16);
    const staticCrop = {
      x: (videoWidth - targetWidth) / 2,
      y: 0,
      width: targetWidth,
      height: videoHeight
    };

    setCropRegion(staticCrop);
    onCropChange?.(staticCrop);

    // Draw once and don't animate
    const timer = setTimeout(() => {
      drawOverlay(staticDetection, staticCrop);
    }, 100);

    return () => clearTimeout(timer);
  }, []); // Only run once on mount

  const drawOverlay = (detection: DetectionBox, crop: CropRegion) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Set canvas size to match display size
    canvas.width = canvasSize.width;
    canvas.height = canvasSize.height;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Scale factors (from video dimensions to canvas display size)
    const scaleX = canvasSize.width / videoWidth;
    const scaleY = canvasSize.height / videoHeight;

    // Draw detection box (green)
    if (detection) {
      ctx.strokeStyle = '#22c55e';
      ctx.lineWidth = 3;
      ctx.strokeRect(
        (detection.x - detection.width / 2) * scaleX,
        (detection.y - detection.height / 2) * scaleY,
        detection.width * scaleX,
        detection.height * scaleY
      );

      // Draw confidence label
      ctx.fillStyle = '#22c55e';
      ctx.fillRect(
        (detection.x - detection.width / 2) * scaleX,
        (detection.y - detection.height / 2) * scaleY - 25,
        100,
        25
      );
      ctx.fillStyle = '#ffffff';
      ctx.font = '14px sans-serif';
      ctx.fillText(
        `Person ${(detection.confidence * 100).toFixed(0)}%`,
        (detection.x - detection.width / 2) * scaleX + 5,
        (detection.y - detection.height / 2) * scaleY - 8
      );
    }

    // Draw crop region (blue, semi-transparent)
    ctx.strokeStyle = '#0ea5e9';
    ctx.lineWidth = 4;
    ctx.setLineDash([10, 5]);
    ctx.strokeRect(
      crop.x * scaleX,
      crop.y * scaleY,
      crop.width * scaleX,
      crop.height * scaleY
    );
    ctx.setLineDash([]);

    // Fill crop region with semi-transparent blue
    ctx.fillStyle = 'rgba(14, 165, 233, 0.1)';
    ctx.fillRect(
      crop.x * scaleX,
      crop.y * scaleY,
      crop.width * scaleX,
      crop.height * scaleY
    );

    // Draw crop label
    ctx.fillStyle = '#0ea5e9';
    ctx.fillRect(crop.x * scaleX, crop.y * scaleY + 10, 120, 25);
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 14px sans-serif';
    ctx.fillText('9:16 Crop', crop.x * scaleX + 5, crop.y * scaleY + 28);

    // Dim areas outside crop region
    ctx.fillStyle = 'rgba(0, 0, 0, 0.5)';
    // Left side
    ctx.fillRect(0, 0, crop.x * scaleX, canvas.height);
    // Right side
    ctx.fillRect((crop.x + crop.width) * scaleX, 0, canvas.width - (crop.x + crop.width) * scaleX, canvas.height);
  };

  return (
    <div className="absolute inset-0 pointer-events-none">
      <canvas
        ref={canvasRef}
        width={canvasSize.width}
        height={canvasSize.height}
        className="w-full h-full"
        style={{ pointerEvents: 'none' }}
      />

      {showControls && (
        <div className="absolute bottom-4 left-4 right-4 bg-black/80 backdrop-blur-sm rounded-lg p-4 border border-slate-700">
          <div className="flex items-center justify-between">
            <div className="text-left text-xs text-slate-400">
              <div>⚠️ Preview only - shows center crop</div>
              <div>Real AI tracking applied during processing</div>
            </div>
          </div>

          {/* Legend */}
          <div className="mt-3 pt-3 border-t border-slate-700 flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 bg-yellow-500 rounded"></div>
              <span className="text-slate-400">Preview (Static)</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 border-2 border-sky-500 border-dashed"></div>
              <span className="text-slate-400">9:16 Crop Area</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 bg-black/50"></div>
              <span className="text-slate-400">Will Be Cropped Out</span>
            </div>
          </div>
        </div>
      )}

      {/* Notice Banner */}
      <div className="mt-4 p-3 bg-yellow-500/10 border border-yellow-500/50 rounded-lg">
        <p className="text-yellow-400 text-xs text-center">
          ⚠️ This is a preview placeholder. Real AI-powered auto-framing will be applied during processing.
          View the processed video to see the actual crop path with YOLOv8 detection.
        </p>
      </div>
    </div>
  );
}
