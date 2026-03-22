import cv2
import ffmpeg
import numpy as np
import os
from typing import Callable, Optional, Dict, List, Tuple
from uuid import UUID
import json

from app.services.detection_service import get_detection_service, BoundingBox
from app.services.tracking_service import get_tracking_service
from app.services.smoothing_service import get_smoothing_service
from app.config import settings


class VideoProcessor:
    """
    Main orchestration service for video processing.

    Pipeline:
    1. Extract frames from video
    2. Detect subjects in each frame
    3. Track subjects across frames
    4. Apply smoothing to crop path
    5. Generate FFmpeg crop command
    6. Process video with dynamic cropping
    """

    def __init__(
        self,
        job_id: UUID,
        video_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        crop_data: Optional[List[Dict]] = None
    ):
        """
        Initialize video processor.

        Args:
            job_id: Job identifier
            video_path: Path to input video
            output_path: Path for output video
            progress_callback: Optional callback for progress updates (progress%, stage)
            crop_data: Optional pre-computed crop data (e.g., from user edits)
        """
        self.job_id = job_id
        self.video_path = video_path
        self.output_path = output_path
        self.progress_callback = progress_callback

        # Initialize services
        self.detection_service = get_detection_service()
        self.tracking_service = get_tracking_service()
        self.smoothing_service = get_smoothing_service()

        # Video properties
        self.cap = None
        self.fps = None
        self.frame_count = None
        self.width = None
        self.height = None

        # Detection results
        self.detections = []
        self.crop_data = crop_data if crop_data is not None else []
        self.precomputed_crop_data = crop_data is not None

    def _update_progress(self, progress: int, stage: str):
        """Update progress if callback is provided."""
        if self.progress_callback:
            self.progress_callback(progress, stage)

    def open_video(self) -> bool:
        """
        Open video file and extract properties.

        Returns:
            True if successful, False otherwise
        """
        self.cap = cv2.VideoCapture(self.video_path)

        if not self.cap.isOpened():
            return False

        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        return True

    def close_video(self):
        """Close video file."""
        if self.cap:
            self.cap.release()
            self.cap = None

    def detect_frames(self, sample_rate: int = 5) -> List[Dict]:
        """
        Detect subjects in video frames.

        Args:
            sample_rate: Process every Nth frame (5 = every 5th frame)

        Returns:
            List of detection results with frame numbers and bounding boxes
        """
        self._update_progress(0, "detecting")

        if not self.cap:
            if not self.open_video():
                raise Exception("Failed to open video")

        detections = []
        frame_number = 0
        processed_frames = 0

        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        while True:
            ret, frame = self.cap.read()
            if not ret:
                break

            # Only process every Nth frame
            if frame_number % sample_rate == 0:
                # Detect subject
                bbox = self.detection_service.detect_with_fallback(frame, frame_number)

                # Calculate crop region
                crop_x, crop_y, crop_w, crop_h = self.detection_service.calculate_crop_region(
                    bbox, self.width, self.height
                )

                detection = {
                    'frame_number': int(frame_number),
                    'bbox': {
                        'x': float(bbox.x),
                        'y': float(bbox.y),
                        'width': float(bbox.width),
                        'height': float(bbox.height),
                        'confidence': float(bbox.confidence),
                        'type': bbox.detection_type
                    },
                    'crop': {
                        'x': int(crop_x),
                        'y': int(crop_y),
                        'width': int(crop_w),
                        'height': int(crop_h)
                    }
                }

                detections.append(detection)
                processed_frames += 1

                # Update progress
                progress = int((frame_number / self.frame_count) * 50)  # Detection is 50% of progress
                self._update_progress(progress, "detecting")

            frame_number += 1

        self.detections = detections
        return detections

    def track_and_smooth(self) -> List[Dict]:
        """
        Apply tracking and smoothing to detection results.

        Returns:
            List of detections with smoothed crop coordinates
        """
        self._update_progress(50, "tracking")

        # Reset tracking service
        self.tracking_service.reset()

        # Initialize smoothing service with the first detection's position to prevent frame 0 snapping
        if self.detections:
            first_crop = self.detections[0]['crop']
            crop_center_x = first_crop['x'] + first_crop['width'] / 2
            self.smoothing_service.reset(x=crop_center_x, y=0)
        else:
            self.smoothing_service.reset()

        smoothed_detections = []

        for i, detection in enumerate(self.detections):
            bbox_dict = detection['bbox']

            # Create detection dict for tracker
            track_data = {
                'bbox': (
                    bbox_dict['x'],
                    bbox_dict['y'],
                    bbox_dict['width'],
                    bbox_dict['height']
                ),
                'confidence': bbox_dict['confidence'],
                'detection_type': bbox_dict['type']
            }

            # Update tracker
            tracked = self.tracking_service.update([track_data])

            if tracked:
                track_id = tracked[0]['track_id']

                # Apply smoothing to crop center
                crop = detection['crop']
                crop_center_x = crop['x'] + crop['width'] / 2

                # Smooth X position (Y is always 0 for top crop)
                smoothed_x, _ = self.smoothing_service.smooth(crop_center_x, 0)

                # Recalculate crop X from smoothed center
                smoothed_crop_x = int(smoothed_x - crop['width'] / 2)

                # Ensure crop stays within bounds
                smoothed_crop_x = max(0, min(smoothed_crop_x, self.width - crop['width']))

                smoothed_detection = detection.copy()
                smoothed_detection['crop']['x'] = smoothed_crop_x
                smoothed_detection['track_id'] = track_id

                smoothed_detections.append(smoothed_detection)

            # Update progress
            progress = 50 + int((i / len(self.detections)) * 20)  # Tracking is 20% of progress
            self._update_progress(progress, "tracking")

        self.crop_data = smoothed_detections
        return smoothed_detections

    def interpolate_crop_data(self) -> List[Dict]:
        """
        Interpolate crop data for all frames.

        Since we only detect every Nth frame, interpolate values for intermediate frames.
        """
        if not self.crop_data:
            return []

        all_frames = []

        for i in range(len(self.crop_data) - 1):
            current = self.crop_data[i]
            next_frame = self.crop_data[i + 1]

            # Add current frame
            all_frames.append(current)

            # Interpolate intermediate frames
            frame_diff = next_frame['frame_number'] - current['frame_number']

            if frame_diff > 1:
                for j in range(1, frame_diff):
                    ratio = j / frame_diff

                    interpolated = {
                        'frame_number': current['frame_number'] + j,
                        'bbox': current['bbox'],
                        'crop': {
                            'x': int(current['crop']['x'] + (next_frame['crop']['x'] - current['crop']['x']) * ratio),
                            'y': 0,
                            'width': current['crop']['width'],
                            'height': current['crop']['height']
                        },
                        'track_id': current.get('track_id')
                    }

                    all_frames.append(interpolated)

        # Add last frame
        if self.crop_data:
            all_frames.append(self.crop_data[-1])

        return all_frames

    def generate_crop_filter(self, crop_data: List[Dict]) -> str:
        """
        Generate FFmpeg crop filter complex for dynamic cropping.

        Uses the 'crop' filter with frame-based selection.
        """
        if not crop_data:
            # Default crop to center
            crop_width = int(self.height * 9 / 16)
            crop_x = (self.width - crop_width) // 2
            return f"crop={crop_width}:{self.height}:{crop_x}:0"

        # For complex dynamic cropping, we'll use a different approach
        # Generate a simple crop that changes at keyframes

        # Simplified: Use first detection's crop (can be enhanced with zoompan filter)
        first_crop = crop_data[0]['crop']
        return f"crop={first_crop['width']}:{first_crop['height']}:{first_crop['x']}:{first_crop['y']}"

    def process_video_dynamic(self) -> bool:
        """
        Process video frame by frame with OpenCV for dynamic cropping,
        then mux the original audio back with FFmpeg.

        Returns:
            True if successful, False otherwise
        """
        self._update_progress(70, "encoding")

        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

            if not self.crop_data:
                # Fallback to center crop if no data
                crop_w = int(self.height * 9 / 16)
                crop_h = self.height
                crop_x = (self.width - crop_w) // 2
                crop_y = 0
                return self._fallback_static_crop(crop_w, crop_h, crop_x, crop_y)

            # Interpolate to ensure we have a crop for every frame
            full_crop_data = self.interpolate_crop_data()
            crop_dict = {d['frame_number']: d['crop'] for d in full_crop_data}
            
            # Base dimensions from first frame
            base_crop = full_crop_data[0]['crop']
            out_w = int(base_crop['width'])
            out_h = int(base_crop['height'])

            temp_output = self.output_path.replace('.mp4', '_temp.mp4')
            
            # Open video for reading
            cap = cv2.VideoCapture(self.video_path)
            fps = self.fps or cap.get(cv2.CAP_PROP_FPS)
            
            # Setup VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(temp_output, fourcc, fps, (out_w, out_h))
            
            frame_idx = 0
            total_frames = self.frame_count or int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                crop = crop_dict.get(frame_idx)
                if not crop and full_crop_data:
                    # Fallback to closest frame if missing
                    # Since we interpolated, this should rarely happen
                    closest = min(full_crop_data, key=lambda x: abs(x['frame_number'] - frame_idx))
                    crop = closest['crop']
                
                if crop:
                    x, y, w, h = int(crop['x']), int(crop['y']), int(crop['width']), int(crop['height'])
                    # Ensure within bounds
                    x = max(0, min(x, frame.shape[1] - w))
                    y = max(0, min(y, frame.shape[0] - h))
                    
                    cropped = frame[y:y+h, x:x+w]
                    # Resize just in case to avoid writer errors
                    if cropped.shape[1] != out_w or cropped.shape[0] != out_h:
                        cropped = cv2.resize(cropped, (out_w, out_h))
                    out.write(cropped)
                
                frame_idx += 1
                
                if frame_idx % 30 == 0:
                    prog = 70 + int((frame_idx / total_frames) * 25)
                    self._update_progress(min(95, prog), "encoding")

            cap.release()
            out.release()

            # Mux original audio with the new cropped video
            self._update_progress(96, "muxing_audio")
            try:
                video_input = ffmpeg.input(temp_output)
                audio_input = ffmpeg.input(self.video_path).audio
                
                (
                    ffmpeg
                    .output(
                        video_input.video,
                        audio_input,
                        self.output_path,
                        vcodec='libx264',
                        pix_fmt='yuv420p',
                        preset='medium',
                        crf=23,
                        acodec='aac',
                        audio_bitrate='128k',
                        movflags='faststart',
                        shortest=None
                    )
                    .overwrite_output()
                    .run(quiet=True)
                )
            except ffmpeg.Error as e:
                # If audio muxing fails (e.g. video has no audio), just transcode the video stream without audio
                print(f"Audio muxing failed (video might have no audio). Transcoding video only: {e}")
                (
                    ffmpeg
                    .output(
                        video_input.video,
                        self.output_path,
                        vcodec='libx264',
                        pix_fmt='yuv420p',
                        preset='medium',
                        crf=23,
                        movflags='faststart'
                    )
                    .overwrite_output()
                    .run(quiet=True)
                )
            
            # Cleanup temp file
            if os.path.exists(temp_output):
                os.remove(temp_output)

            self._update_progress(100, "completed")
            return True

        except Exception as e:
            print(f"Dynamic processing error: {e}")
            return False

    def _fallback_static_crop(self, w: int, h: int, x: int, y: int) -> bool:
        """Fallback to static FFmpeg crop if no crop data is available."""
        try:
            (
                ffmpeg
                .input(self.video_path)
                .output(
                    self.output_path,
                    vf=f"crop={w}:{h}:{x}:{y}",
                    vcodec='libx264',
                    pix_fmt='yuv420p',
                    preset='medium',
                    crf=23,
                    acodec='aac',
                    audio_bitrate='128k',
                    movflags='faststart'
                )
                .overwrite_output()
                .run(quiet=True, capture_stdout=True)
            )
            self._update_progress(100, "completed")
            return True
        except Exception as e:
            print(f"FFmpeg fallback error: {e}")
            return False

    def save_crop_data(self, output_file: str):
        """Save crop data to JSON file for debugging/visualization."""
        data = {
            'job_id': str(self.job_id),
            'video_path': self.video_path,
            'fps': self.fps,
            'frame_count': self.frame_count,
            'width': self.width,
            'height': self.height,
            'detections': self.detections,
            'crop_data': self.crop_data
        }

        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)

    def load_crop_data_from_file(self, crop_data_path: str) -> bool:
        """
        Load pre-computed crop data from JSON file.

        Args:
            crop_data_path: Path to crop data JSON file

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(crop_data_path, 'r') as f:
                data = json.load(f)

            self.crop_data = data.get('crop_data', [])
            self.detections = data.get('detections', [])

            if self.crop_data:
                self.precomputed_crop_data = True
                return True

            return False
        except Exception as e:
            print(f"Error loading crop data: {e}")
            return False

    def process(self) -> Tuple[bool, str]:
        """
        Run full processing pipeline.

        Returns:
            (success: bool, output_path: str)
        """
        try:
            # Open video
            if not self.open_video():
                return False, "Failed to open video file"

            # If we have pre-computed crop data, use it directly
            # Otherwise run the full detection pipeline
            if not self.precomputed_crop_data:
                # Detect subjects
                self.detect_frames(sample_rate=5)

                # Track and smooth
                self.track_and_smooth()

                # Close video
                self.close_video()

            # Process dynamically
            success = self.process_video_dynamic()

            if success:
                # Save crop data for debugging
                crop_data_path = self.output_path.replace('.mp4', '_crop_data.json')
                self.save_crop_data(crop_data_path)

                return True, self.output_path
            else:
                return False, "FFmpeg processing failed"

        except Exception as e:
            self.close_video()
            return False, str(e)


def process_video(
    job_id: UUID,
    video_path: str,
    output_path: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
    crop_data: Optional[List[Dict]] = None
) -> Tuple[bool, str]:
    """
    Convenience function to process a video.

    Args:
        job_id: Job identifier
        video_path: Path to input video
        output_path: Path for output video
        progress_callback: Optional callback for progress updates
        crop_data: Optional pre-computed crop data (e.g., from user edits)

    Returns:
        (success: bool, output_path_or_error: str)
    """
    processor = VideoProcessor(job_id, video_path, output_path, progress_callback, crop_data)
    return processor.process()
