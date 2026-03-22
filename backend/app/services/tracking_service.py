import numpy as np
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
from dataclasses import dataclass


@dataclass
class Track:
    """Represents a tracked object across frames."""
    track_id: int
    bbox: Tuple[float, float, float, float]  # x, y, w, h
    confidence: float
    age: int = 1  # Number of frames tracked
    lost: int = 0  # Frames since last detection
    history: List[Tuple[float, float]] = None  # Position history

    def __post_init__(self):
        if self.history is None:
            self.history = []

    def update(self, bbox: Tuple[float, float, float, float], confidence: float):
        """Update track with new detection."""
        self.bbox = bbox
        self.confidence = confidence
        self.age += 1
        self.lost = 0

        # Update position history
        x, y = bbox[0], bbox[1]
        self.history.append((x, y))

        # Keep only recent history
        if len(self.history) > 30:
            self.history.pop(0)

    def predict(self):
        """
        Predict next position based on velocity.

        Simple linear prediction based on recent movement.
        """
        if len(self.history) < 2:
            return self.bbox

        # Calculate velocity from last 2 positions
        x1, y1 = self.history[-2]
        x2, y2 = self.history[-1]
        vx = x2 - x1
        vy = y2 - y1

        # Predict next position
        pred_x = x2 + vx
        pred_y = y2 + vy
        w, h = self.bbox[2], self.bbox[3]

        return (pred_x, pred_y, w, h)

    def get_center(self) -> Tuple[float, float]:
        """Get center of bounding box."""
        x, y, w, h = self.bbox
        return (x + w/2, y + h/2)


class TrackingService:
    """
    Simple object tracking using IoU matching.

    Maintains consistent track IDs across frames.
    For production, consider integrating ByteTrack or similar.
    """

    def __init__(self, iou_threshold: float = 0.5, max_lost_frames: int = 10):
        """
        Initialize tracking service.

        Args:
            iou_threshold: Minimum IoU to match detections to tracks
            max_lost_frames: Max frames to keep a lost track before deletion
        """
        self.iou_threshold = iou_threshold
        self.max_lost_frames = max_lost_frames
        self.tracks: Dict[int, Track] = {}
        self.next_track_id = 1

    def calculate_iou(
        self,
        bbox1: Tuple[float, float, float, float],
        bbox2: Tuple[float, float, float, float]
    ) -> float:
        """
        Calculate Intersection over Union (IoU) between two bounding boxes.

        BBoxes are in (x_center, y_center, width, height) format.
        """
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2

        # Convert to (x1, y1, x2, y2) format
        bbox1_x1 = x1 - w1 / 2
        bbox1_y1 = y1 - h1 / 2
        bbox1_x2 = x1 + w1 / 2
        bbox1_y2 = y1 + h1 / 2

        bbox2_x1 = x2 - w2 / 2
        bbox2_y1 = y2 - h2 / 2
        bbox2_x2 = x2 + w2 / 2
        bbox2_y2 = y2 + h2 / 2

        # Calculate intersection
        inter_x1 = max(bbox1_x1, bbox2_x1)
        inter_y1 = max(bbox1_y1, bbox2_y1)
        inter_x2 = min(bbox1_x2, bbox2_x2)
        inter_y2 = min(bbox1_y2, bbox2_y2)

        if inter_x2 < inter_x1 or inter_y2 < inter_y1:
            return 0.0

        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)

        # Calculate union
        bbox1_area = w1 * h1
        bbox2_area = w2 * h2
        union_area = bbox1_area + bbox2_area - inter_area

        if union_area == 0:
            return 0.0

        return inter_area / union_area

    def update(self, detections: List[Dict]) -> List[Dict]:
        """
        Update tracks with new detections.

        Args:
            detections: List of detection dicts with keys:
                - bbox: (x, y, w, h)
                - confidence: float
                - detection_type: str

        Returns:
            List of detection dicts with added 'track_id' key
        """
        if not self.tracks:
            # Initialize tracks with first detections
            for det in detections:
                track_id = self.next_track_id
                self.next_track_id += 1

                bbox = det['bbox']
                track = Track(
                    track_id=track_id,
                    bbox=bbox,
                    confidence=det['confidence']
                )
                self.tracks[track_id] = track
                det['track_id'] = track_id

            return detections

        # Predict next positions for existing tracks
        predictions = {}
        for track_id, track in self.tracks.items():
            predictions[track_id] = track.predict()

        # Match detections to tracks using IoU
        matched_detections = set()
        matched_tracks = set()

        matches = []

        for i, det in enumerate(detections):
            best_iou = 0
            best_track_id = None

            for track_id, track in self.tracks.items():
                if track_id in matched_tracks:
                    continue

                iou = self.calculate_iou(det['bbox'], predictions[track_id])

                if iou > best_iou and iou >= self.iou_threshold:
                    best_iou = iou
                    best_track_id = track_id

            if best_track_id is not None:
                matches.append((best_track_id, i))
                matched_detections.add(i)
                matched_tracks.add(best_track_id)

        # Update matched tracks
        for track_id, det_idx in matches:
            det = detections[det_idx]
            self.tracks[track_id].update(det['bbox'], det['confidence'])
            det['track_id'] = track_id

        # Create new tracks for unmatched detections
        for i, det in enumerate(detections):
            if i not in matched_detections:
                track_id = self.next_track_id
                self.next_track_id += 1

                track = Track(
                    track_id=track_id,
                    bbox=det['bbox'],
                    confidence=det['confidence']
                )
                self.tracks[track_id] = track
                det['track_id'] = track_id

        # Increment lost counter for unmatched tracks
        tracks_to_delete = []
        for track_id, track in self.tracks.items():
            if track_id not in matched_tracks:
                track.lost += 1

                if track.lost > self.max_lost_frames:
                    tracks_to_delete.append(track_id)

        # Delete old lost tracks
        for track_id in tracks_to_delete:
            del self.tracks[track_id]

        return detections

    def get_primary_track(self) -> Optional[Track]:
        """
        Get the primary track to follow.

        Returns the track with the largest bounding box (closest to camera).
        """
        if not self.tracks:
            return None

        # Sort by area (largest first)
        sorted_tracks = sorted(
            self.tracks.values(),
            key=lambda t: t.bbox[2] * t.bbox[3],
            reverse=True
        )

        return sorted_tracks[0]

    def get_track_history(self, track_id: int) -> List[Tuple[float, float]]:
        """Get position history for a track."""
        if track_id not in self.tracks:
            return []
        return self.tracks[track_id].history

    def reset(self):
        """Reset all tracks."""
        self.tracks.clear()
        self.next_track_id = 1


class ByteTrackIntegration:
    """
    Placeholder for ByteTrack integration.

    For production, replace with actual ByteTrack implementation:
    https://github.com/ifzhang/ByteTrack
    """

    def __init__(self):
        self.tracking_service = TrackingService()

    def update(self, detections: List[Dict]) -> List[Dict]:
        """Update with detections (placeholder for ByteTrack)."""
        return self.tracking_service.update(detections)

    def get_primary_track(self) -> Optional[Track]:
        """Get primary track."""
        return self.tracking_service.get_primary_track()

    def reset(self):
        """Reset tracker."""
        self.tracking_service.reset()


# Singleton instance
_tracking_service = None


def get_tracking_service() -> TrackingService:
    """Get or create the singleton tracking service instance."""
    global _tracking_service
    if _tracking_service is None:
        _tracking_service = TrackingService()
    return _tracking_service
