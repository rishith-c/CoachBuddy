"""MediaPipe pose landmark utilities and index mappings."""

from enum import IntEnum
from dataclasses import dataclass
from typing import Optional

from .angles import Point


class PoseLandmark(IntEnum):
    """MediaPipe pose landmark indices."""
    NOSE = 0
    LEFT_EYE_INNER = 1
    LEFT_EYE = 2
    LEFT_EYE_OUTER = 3
    RIGHT_EYE_INNER = 4
    RIGHT_EYE = 5
    RIGHT_EYE_OUTER = 6
    LEFT_EAR = 7
    RIGHT_EAR = 8
    MOUTH_LEFT = 9
    MOUTH_RIGHT = 10
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_PINKY = 17
    RIGHT_PINKY = 18
    LEFT_INDEX = 19
    RIGHT_INDEX = 20
    LEFT_THUMB = 21
    RIGHT_THUMB = 22
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28
    LEFT_HEEL = 29
    RIGHT_HEEL = 30
    LEFT_FOOT_INDEX = 31
    RIGHT_FOOT_INDEX = 32


@dataclass(frozen=True)
class PoseSnapshot:
    """Immutable snapshot of key body points extracted from landmarks."""
    left_shoulder: Point
    right_shoulder: Point
    left_elbow: Point
    right_elbow: Point
    left_wrist: Point
    right_wrist: Point
    left_hip: Point
    right_hip: Point
    left_knee: Point
    right_knee: Point
    left_ankle: Point
    right_ankle: Point
    nose: Point
    timestamp: float = 0.0

    @staticmethod
    def from_landmarks(landmarks, timestamp: float = 0.0) -> Optional["PoseSnapshot"]:
        """Create a PoseSnapshot from MediaPipe landmark list.

        Returns None if landmarks are missing or have low visibility.
        """
        if not landmarks:
            return None

        lm = landmarks.landmark
        min_vis = 0.5

        def pt(idx: PoseLandmark) -> Point:
            return Point.from_landmark(lm[idx])

        key_points = [
            PoseLandmark.LEFT_SHOULDER,
            PoseLandmark.RIGHT_SHOULDER,
            PoseLandmark.LEFT_WRIST,
            PoseLandmark.RIGHT_WRIST,
        ]

        for idx in key_points:
            if lm[idx].visibility < min_vis:
                return None

        return PoseSnapshot(
            left_shoulder=pt(PoseLandmark.LEFT_SHOULDER),
            right_shoulder=pt(PoseLandmark.RIGHT_SHOULDER),
            left_elbow=pt(PoseLandmark.LEFT_ELBOW),
            right_elbow=pt(PoseLandmark.RIGHT_ELBOW),
            left_wrist=pt(PoseLandmark.LEFT_WRIST),
            right_wrist=pt(PoseLandmark.RIGHT_WRIST),
            left_hip=pt(PoseLandmark.LEFT_HIP),
            right_hip=pt(PoseLandmark.RIGHT_HIP),
            left_knee=pt(PoseLandmark.LEFT_KNEE),
            right_knee=pt(PoseLandmark.RIGHT_KNEE),
            left_ankle=pt(PoseLandmark.LEFT_ANKLE),
            right_ankle=pt(PoseLandmark.RIGHT_ANKLE),
            nose=pt(PoseLandmark.NOSE),
            timestamp=timestamp,
        )
