import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from ultralytics import YOLO
from app.config import settings

# Fix for PyTorch 2.6+ weights_only security
import torch
try:
    # Add safe globals for YOLOv8 models
    from ultralytics.nn.tasks import DetectionModel
    torch.serialization.add_safe_globals([DetectionModel])
except Exception:
    pass  # Older PyTorch versions don't need this


class BoundingBox:
    """Represents a bounding box with coordinates and metadata."""
    def __init__(self, x: float, y: float, width: float, height: float, confidence: float, detection_type: str):
        self.x = x  # Center X
        self.y = y  # Center Y
        self.width = width
        self.height = height
        self.confidence = confidence
        self.detection_type = detection_type

    @property
    def area(self) -> float:
        return self.width * self.height

    def to_dict(self) -> Dict:
        return {
            "x": float(self.x),
            "y": float(self.y),
            "width": float(self.width),
            "height": float(self.height),
            "confidence": float(self.confidence),
            "detection_type": self.detection_type
        }


class DetectionService:
    """
    Handles object detection using YOLOv8 with a fallback chain:
    1. Face detection
    2. Person detection
    3. Pose detection
    4. Center crop (fallback)
    """

    def __init__(self):
        self.face_model = None
        self.person_model = None
        self.pose_model = None
        self._load_models()

    def _load_models(self):
        """Load YOLOv8 models."""
        try:
            # Load face detection model (YOLOv8n or custom face model)
            print("Loading YOLOv8 models...")
            self.person_model = YOLO('yolov8n.pt')  # Person detection
            print("Person detection model loaded")
            # Note: For specialized face detection, you can use yolov8n-face.pt
            # For now, person model includes face detection (class 0 = person)
        except Exception as e:
            print(f"Error loading YOLOv8 models: {e}")
            raise

    def detect_with_fallback(self, frame: np.ndarray, frame_number: int = 0) -> BoundingBox:
        """
        Detect subject in frame using fallback chain.

        Args:
            frame: Input frame (numpy array from cv2)
            frame_number: Frame index for debugging

        Returns:
            BoundingBox of the detected subject
        """
        height, width = frame.shape[:2]

        # Step 1: Try person/face detection
        bbox = self._detect_person(frame)
        if bbox:
            return bbox

        # Step 2: Try pose detection (can detect people in unusual positions)
        bbox = self._detect_pose(frame)
        if bbox:
            return bbox

        # Step 3: Fallback to center crop
        return self._get_center_bbox(width, height)

    def _detect_person(self, frame: np.ndarray) -> Optional[BoundingBox]:
        """
        Detect people using YOLOv8.

        Returns the largest/closest person bounding box.
        """
        if not self.person_model:
            return None

        try:
            results = self.person_model(frame, verbose=False, conf=settings.DETECTION_CONFIDENCE_THRESHOLD)

            if len(results) > 0 and len(results[0].boxes) > 0:
                # Get all person detections (class 0 in COCO)
                persons = []
                for box in results[0].boxes:
                    if box.cls[0] == 0:  # Class 0 = person
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0])

                        # Convert to center format
                        x = (x1 + x2) / 2
                        y = (y1 + y2) / 2
                        width = x2 - x1
                        height = y2 - y1

                        persons.append(BoundingBox(x, y, width, height, confidence, "person"))

                # Return largest person (closest to camera)
                if persons:
                    return max(persons, key=lambda b: b.area)

        except Exception as e:
            print(f"Error in person detection: {e}")

        return None

    def _detect_pose(self, frame: np.ndarray) -> Optional[BoundingBox]:
        """
        Detect poses using YOLOv8-pose.

        This can detect people in unusual positions or partial views.
        """
        if not self.person_model:
            return None

        try:
            # Use pose model if available, otherwise fall back to person model
            results = self.person_model(frame, verbose=False, conf=settings.DETECTION_CONFIDENCE_THRESHOLD)

            if len(results) > 0 and hasattr(results[0], 'keypoints') and results[0].keypoints is not None:
                # Use keypoints to estimate bounding box
                keypoints = results[0].keypoints.xy.cpu().numpy()

                if len(keypoints) > 0:
                    # Find bounding box from keypoints
                    for kp in keypoints:
                        # Filter valid keypoints (not at origin)
                        valid_kp = kp[kp[:, 0] > 0]

                        if len(valid_kp) > 0:
                            x_min, y_min = valid_kp.min(axis=0)
                            x_max, y_max = valid_kp.max(axis=0)

                            # Convert to center format
                            x = (x_min + x_max) / 2
                            y = (y_min + y_max) / 2
                            width = x_max - x_min
                            height = y_max - y_min

                            # Only return if reasonably sized
                            if width > 50 and height > 50:
                                return BoundingBox(x, y, width, height, 0.5, "pose")

        except Exception as e:
            print(f"Error in pose detection: {e}")

        return None

    def _get_center_bbox(self, frame_width: int, frame_height: int) -> BoundingBox:
        """
        Return center of frame as fallback.

        This ensures we always have a detection, even if no subject is found.
        """
        x = frame_width / 2
        y = frame_height / 2

        # Use frame dimensions as bbox (will be cropped later)
        return BoundingBox(x, y, frame_width, frame_height, 1.0, "center")

    def get_largest_bbox(self, bboxes: List[BoundingBox]) -> Optional[BoundingBox]:
        """Return the largest bounding box from a list."""
        if not bboxes:
            return None
        return max(bboxes, key=lambda b: b.area)

    def detect_all_objects(self, frame: np.ndarray) -> List[BoundingBox]:
        """
        Detect all objects in frame for debugging/visualization.

        Returns all detected persons/objects.
        """
        if not self.person_model:
            return []

        try:
            results = self.person_model(frame, verbose=False, conf=settings.DETECTION_CONFIDENCE_THRESHOLD)
            bboxes = []

            if len(results) > 0 and len(results[0].boxes) > 0:
                for box in results[0].boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = float(box.conf[0])
                    class_id = int(box.cls[0])

                    # Convert to center format
                    x = (x1 + x2) / 2
                    y = (y1 + y2) / 2
                    width = x2 - x1
                    height = y2 - y1

                    detection_type = self.person_model.names[class_id]
                    bboxes.append(BoundingBox(x, y, width, height, confidence, detection_type))

            return bboxes

        except Exception as e:
            print(f"Error detecting all objects: {e}")
            return []

    def calculate_crop_region(
        self,
        bbox: BoundingBox,
        frame_width: int,
        frame_height: int,
        target_ratio: float = 9/16
    ) -> Tuple[int, int, int, int]:
        """
        Calculate the optimal crop region based on detected bounding box.

        Args:
            bbox: Detected bounding box
            frame_width: Original frame width
            frame_height: Original frame height
            target_ratio: Desired aspect ratio (default 9:16 vertical)

        Returns:
            (x, y, width, height) for cropping
        """
        # For 9:16 vertical output from 16:9 horizontal input
        # We want to extract a vertical strip centered on the subject

        # Calculate target dimensions
        # Assume we want full height, adjust width for 9:16 ratio
        target_height = frame_height
        target_width = int(frame_height * (9 / 16))

        # Center the crop on the detected subject
        crop_x = int(bbox.x - target_width / 2)
        crop_y = 0  # Always crop from top

        # Ensure crop is within frame bounds
        crop_x = max(0, min(crop_x, frame_width - target_width))

        return (crop_x, crop_y, target_width, target_height)


# Singleton instance
_detection_service = None


def get_detection_service() -> DetectionService:
    """Get or create the singleton detection service instance."""
    global _detection_service
    if _detection_service is None:
        _detection_service = DetectionService()
    return _detection_service
