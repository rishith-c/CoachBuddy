"""Tests for the shot detection state machine."""

import time
from cv.utils.angles import Point
from cv.utils.pose import PoseSnapshot
from cv.analysis.shot_detector import ShotDetector


def _make_pose(wrist_y: float, shoulder_y: float = 0.4, hip_y: float = 0.6, t: float = 0.0) -> PoseSnapshot:
    """Helper to create a minimal PoseSnapshot for testing."""
    return PoseSnapshot(
        left_shoulder=Point(x=0.4, y=shoulder_y),
        right_shoulder=Point(x=0.6, y=shoulder_y),
        left_elbow=Point(x=0.35, y=0.5),
        right_elbow=Point(x=0.65, y=0.5),
        left_wrist=Point(x=0.3, y=wrist_y),
        right_wrist=Point(x=0.7, y=wrist_y),
        left_hip=Point(x=0.45, y=hip_y),
        right_hip=Point(x=0.55, y=hip_y),
        left_knee=Point(x=0.45, y=0.75),
        right_knee=Point(x=0.55, y=0.75),
        left_ankle=Point(x=0.45, y=0.9),
        right_ankle=Point(x=0.55, y=0.9),
        nose=Point(x=0.5, y=0.25),
        timestamp=t,
    )


def test_initial_state_is_idle():
    detector = ShotDetector()
    assert detector.state == ShotDetector.IDLE
    assert detector.shot_count == 0


def test_no_shot_when_wrist_below_hip():
    """Wrist staying below hip should never trigger a shot."""
    detector = ShotDetector()
    for i in range(20):
        pose = _make_pose(wrist_y=0.7, t=i * 0.033)
        result = detector.update(pose)
        assert result is None
    assert detector.state == ShotDetector.IDLE


def test_loading_detected_when_wrist_above_hip():
    """Wrist rising above hip should transition to LOADING."""
    detector = ShotDetector()
    # Start with wrist below hip
    detector.update(_make_pose(wrist_y=0.7, t=0.0))
    # Wrist moves above hip
    detector.update(_make_pose(wrist_y=0.5, t=0.033))
    assert detector.state == ShotDetector.LOADING


def test_shot_count_starts_at_zero():
    detector = ShotDetector()
    assert detector.shot_count == 0
    assert detector.shots == []
