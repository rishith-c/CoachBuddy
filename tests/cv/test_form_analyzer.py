"""Tests for the form analyzer scoring functions."""

from cv.utils.angles import Point
from cv.utils.pose import PoseSnapshot
from cv.analysis.shot_detector import ShotEvent
from cv.analysis.form_analyzer import analyze_shot, _score_angle


def test_perfect_angle_scores_100():
    """An angle within ideal range should score 100."""
    assert _score_angle(90.0, 85.0, 95.0) == 100.0


def test_out_of_range_angle_penalized():
    """An angle outside ideal range should score less than 100."""
    score = _score_angle(70.0, 85.0, 95.0)
    assert score < 100.0
    assert score >= 0.0


def test_far_out_of_range_scores_low():
    """A very wrong angle should score near zero."""
    score = _score_angle(10.0, 85.0, 95.0)
    assert score < 30.0


def _make_ideal_pose() -> PoseSnapshot:
    """Create a pose with roughly ideal shooting form angles."""
    return PoseSnapshot(
        left_shoulder=Point(x=0.4, y=0.35),
        right_shoulder=Point(x=0.6, y=0.35),
        left_elbow=Point(x=0.35, y=0.45),
        right_elbow=Point(x=0.65, y=0.35),
        left_wrist=Point(x=0.3, y=0.55),
        right_wrist=Point(x=0.65, y=0.25),
        left_hip=Point(x=0.45, y=0.6),
        right_hip=Point(x=0.55, y=0.6),
        left_knee=Point(x=0.45, y=0.75),
        right_knee=Point(x=0.55, y=0.75),
        left_ankle=Point(x=0.45, y=0.9),
        right_ankle=Point(x=0.55, y=0.9),
        nose=Point(x=0.5, y=0.25),
        timestamp=0.0,
    )


def test_analyze_shot_returns_form_score():
    """analyze_shot should return a FormScore with all fields populated."""
    pose = _make_ideal_pose()
    shot = ShotEvent(
        timestamp=1.0,
        start_pose=pose,
        release_pose=pose,
        duration_ms=500,
        shooting_hand="right",
    )
    result = analyze_shot(shot)

    assert 0 <= result.overall_score <= 100
    assert 0 <= result.elbow_score <= 100
    assert len(result.feedback) > 0
