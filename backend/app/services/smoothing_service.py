import cv2
import numpy as np
from typing import List, Tuple, Optional
from collections import deque


class SmoothingService:
    """
    Provides Kalman filtering for smooth camera movements.

    Prevents jittery crop movements while still following subject motion.
    """

    def __init__(self, process_noise: float = 0.1, measurement_noise: float = 0.1):
        """
        Initialize Kalman filter for 2D position tracking.

        State vector: [x, y, vx, vy] (position and velocity)
        Measurement vector: [x, y] (measured position)

        Args:
            process_noise: Uncertainty in the model (higher = more smoothing)
            measurement_noise: Uncertainty in measurements (higher = trust model more)
        """
        # State: [x, y, vx, vy]
        self.kalman = cv2.KalmanFilter(4, 2)

        # Measurement matrix (we only measure position, not velocity)
        self.kalman.measurementMatrix = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ], np.float32)

        # Transition matrix (physics model: position += velocity)
        self.kalman.transitionMatrix = np.array([
            [1, 0, 1, 0],
            [0, 1, 0, 1],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ], np.float32)

        # Process noise covariance
        self.kalman.processNoiseCov = process_noise * np.eye(4, dtype=np.float32)

        # Measurement noise covariance
        self.kalman.measurementNoiseCov = measurement_noise * np.eye(2, dtype=np.float32)

        # Error covariance matrix (initial uncertainty)
        self.kalman.errorCovPost = np.eye(4, dtype=np.float32)

        # State (initialize to origin)
        self.kalman.statePost = np.zeros((4, 1), np.float32)

        # For interpolation
        self.history = deque(maxlen=30)  # Keep last 30 frames

    def smooth(self, x: float, y: float, dt: float = 1.0) -> Tuple[float, float]:
        """
        Apply Kalman filter to smooth position measurements.

        Args:
            x: Measured X position
            y: Measured Y position
            dt: Time delta (default 1.0 = one frame)

        Returns:
            Smoothed (x, y) position
        """
        # Predict next state
        prediction = self.kalman.predict()

        # Correct with measurement
        measurement = np.array([[x], [y]], np.float32)
        estimated = self.kalman.correct(measurement)

        # Extract smoothed position
        smoothed_x = float(estimated[0][0])
        smoothed_y = float(estimated[1][0])

        # Store in history
        self.history.append((smoothed_x, smoothed_y))

        return smoothed_x, smoothed_y

    def smooth_bbox(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        dt: float = 1.0
    ) -> Tuple[float, float]:
        """
        Smooth bounding box center position.

        Only smooths the center position, not the dimensions.
        """
        return self.smooth(x, y, dt)

    def reset(self, x: Optional[float] = None, y: Optional[float] = None):
        """
        Reset the Kalman filter.

        Useful when tracking is lost and re-acquired.
        """
        self.kalman.statePost = np.zeros((4, 1), np.float32)
        self.history.clear()

        if x is not None and y is not None:
            self.kalman.statePost[0][0] = x
            self.kalman.statePost[1][0] = y

    def interpolate(self, x: float, y: float, window_size: int = 5) -> Tuple[float, float]:
        """
        Simple moving average interpolation as fallback.

        Useful if Kalman filter fails or for additional smoothing.
        """
        if len(self.history) == 0:
            return x, y

        # Add current point to history temporarily
        points = list(self.history) + [(x, y)]

        # Use last N points
        recent_points = points[-window_size:] if len(points) >= window_size else points

        # Calculate average
        avg_x = sum(p[0] for p in recent_points) / len(recent_points)
        avg_y = sum(p[1] for p in recent_points) / len(recent_points)

        return avg_x, avg_y

    def get_velocity(self) -> Tuple[float, float]:
        """
        Get current estimated velocity.

        Returns:
            (vx, vy) velocity in pixels per frame
        """
        state = self.kalman.statePost
        vx = float(state[2][0])
        vy = float(state[3][0])
        return vx, vy


class AdaptiveSmoothingService(SmoothingService):
    """
    Adaptive smoothing that adjusts based on motion speed.

    Increases smoothing when subject is stationary, decreases when moving fast.
    """

    def __init__(
        self,
        base_process_noise: float = 0.1,
        base_measurement_noise: float = 0.1,
        speed_threshold: float = 5.0
    ):
        super().__init__(base_process_noise, base_measurement_noise)
        self.base_process_noise = base_process_noise
        self.base_measurement_noise = base_measurement_noise
        self.speed_threshold = speed_threshold

    def smooth(self, x: float, y: float, dt: float = 1.0) -> Tuple[float, float]:
        """
        Apply adaptive smoothing based on current velocity.
        """
        # Get current velocity
        vx, vy = self.get_velocity()
        speed = np.sqrt(vx**2 + vy**2)

        # Adjust noise parameters based on speed
        if speed > self.speed_threshold:
            # Moving fast: less smoothing to be more responsive
            process_noise = self.base_process_noise * 0.5
            measurement_noise = self.base_measurement_noise * 0.5
        else:
            # Moving slow: more smoothing to reduce jitter
            process_noise = self.base_process_noise * 1.5
            measurement_noise = self.base_measurement_noise * 1.5

        # Update noise matrices
        self.kalman.processNoiseCov = process_noise * np.eye(4, dtype=np.float32)
        self.kalman.measurementNoiseCov = measurement_noise * np.eye(2, dtype=np.float32)

        # Apply standard smoothing
        return super().smooth(x, y, dt)


def smooth_trajectory(
    detections: List[Tuple[float, float]],
    method: str = "kalman",
    window_size: int = 5
) -> List[Tuple[float, float]]:
    """
    Smooth an entire trajectory of detections.

    Args:
        detections: List of (x, y) positions
        method: "kalman" or "moving_average"
        window_size: Window size for moving average

    Returns:
        List of smoothed (x, y) positions
    """
    if not detections:
        return []

    if method == "moving_average":
        smoothed = []
        for i, (x, y) in enumerate(detections):
            # Get window
            start = max(0, i - window_size // 2)
            end = min(len(detections), i + window_size // 2 + 1)
            window = detections[start:end]

            # Calculate average
            avg_x = sum(p[0] for p in window) / len(window)
            avg_y = sum(p[1] for p in window) / len(window)
            smoothed.append((avg_x, avg_y))

        return smoothed

    elif method == "kalman":
        smoother = SmoothingService()
        smoothed = []

        for x, y in detections:
            sx, sy = smoother.smooth(x, y)
            smoothed.append((sx, sy))

        return smoothed

    else:
        raise ValueError(f"Unknown smoothing method: {method}")


# Singleton instance
_smoothing_service = None


def get_smoothing_service() -> SmoothingService:
    """Get or create the singleton smoothing service instance."""
    global _smoothing_service
    if _smoothing_service is None:
        _smoothing_service = AdaptiveSmoothingService()
    return _smoothing_service
