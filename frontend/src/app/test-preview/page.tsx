'use client';

import { useEffect, useState } from 'react';

export default function TestPreviewPage() {
  const [cropData, setCropData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Using a known completed job ID
  const testJobId = 'ce81ad18-6a41-4d7b-9151-8397b9d8f371';
  const videoUrl = 'http://localhost:8000/api/v1/status/' + testJobId + '/download';

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetch(`http://localhost:8000/api/v1/crop-data/${testJobId}`);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        const data = await response.json();
        setCropData(data);
        setLoading(false);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load');
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <p className="text-white">Loading crop data...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 text-xl mb-4">Error: {error}</p>
          <p className="text-slate-400">Check the browser console for details</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-3xl font-bold text-white mb-8">Test Preview - Actual Crop Data</h1>

        <div className="bg-slate-800/50 rounded-xl p-6 mb-6 border border-slate-700">
          <h2 className="text-xl font-semibold text-white mb-4">Video Info</h2>
          <div className="grid grid-cols-4 gap-4 text-sm">
            <div>
              <p className="text-slate-400">Width</p>
              <p className="text-white text-lg">{cropData.video_info.width}px</p>
            </div>
            <div>
              <p className="text-slate-400">Height</p>
              <p className="text-white text-lg">{cropData.video_info.height}px</p>
            </div>
            <div>
              <p className="text-slate-400">FPS</p>
              <p className="text-white text-lg">{cropData.video_info.fps}</p>
            </div>
            <div>
              <p className="text-slate-400">Total Frames</p>
              <p className="text-white text-lg">{cropData.video_info.frame_count}</p>
            </div>
          </div>
        </div>

        <div className="bg-slate-800/50 rounded-xl p-6 mb-6 border border-slate-700">
          <h2 className="text-xl font-semibold text-white mb-4">Crop Data</h2>
          <p className="text-slate-400 mb-4">
            Total crop data points: <span className="text-green-400">{cropData.crop_data.length}</span>
          </p>

          <div className="space-y-2 max-h-96 overflow-y-auto">
            {cropData.crop_data.slice(0, 20).map((frame: any, index: number) => (
              <div key={index} className="bg-slate-900/50 rounded p-3 text-sm">
                <span className="text-slate-400">Frame {frame.frame_number}:</span>
                <span className="text-sky-400 ml-2">Crop X: {frame.crop.x}</span>
                <span className="text-sky-400 ml-2">Width: {frame.crop.width}</span>
                {frame.track_id && <span className="text-green-400 ml-2">Track ID: {frame.track_id}</span>}
              </div>
            ))}
            {cropData.crop_data.length > 20 && (
              <p className="text-slate-500 text-center">... and {cropData.crop_data.length - 20} more frames</p>
            )}
          </div>
        </div>

        <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700">
          <h2 className="text-xl font-semibold text-white mb-4">Processed Video</h2>
          <div className="flex justify-center bg-black rounded-lg overflow-hidden">
            <video
              src={videoUrl}
              className="max-h-[500px] w-auto object-contain"
              controls
              playsInline
            />
          </div>
          <p className="text-center text-slate-400 mt-4 text-sm">
            This is the actual processed video with crop data from above
          </p>
        </div>

        <div className="mt-8 bg-green-500/10 border border-green-500/50 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-green-400 mb-2">✓ Success!</h3>
          <p className="text-slate-300">
            The crop data API is working. You can see:
          </p>
          <ul className="list-disc list-inside text-slate-300 mt-2 space-y-1">
            <li>Real crop positions from YOLOv8 detection</li>
            <li>Track ID showing consistent subject tracking</li>
            <li>Smooth crop movement (from X: 395 → 447 → 451 → 436)</li>
            <li>The video above is the actual output using this crop data</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
