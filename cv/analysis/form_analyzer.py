"""Basketball shooting form analysis and scoring.

Analyzes a shot's start and release poses to score the shooter's form
across multiple criteria: elbow angle, release angle, follow-through,
knee bend, and balance.
"""

from dataclasses import dataclass

from cv.utils.angles import calculate_angle, calculate_vertical_angle, midpoint
from cv.utils.pose import PoseSnapshot
from cv.analysis.shot_detector import ShotEvent


@dataclass(frozen=True)
class FormScore:
    """Immutable form analysis result for a single shot."""
    elbow_angle: float
    elbow_score: float
    release_angle: float
    release_score: float
    follow_through_angle: float
    follow_through_score: float
    knee_bend_angle: float
    knee_bend_score: float
    balance_offset: float
    balance_score: float
    overall_score: float
    feedback: tuple[str, ...]


# Ideal angle ranges for basketball shooting form
IDEAL_ELBOW = (85.0, 95.0)        # At set point
IDEAL_RELEASE = (45.0, 55.0)      # Wrist at release
IDEAL_FOLLOW_THROUGH = (160.0, 180.0)  # Full arm extension
IDEAL_KNEE_BEND = (100.0, 120.0)  # Lower body engagement
MAX_BALANCE_OFFSET = 0.05         # Shoulder-hip horizontal offset


def _score_angle(angle: float, ideal_min: float, ideal_max: float) -> float:
    """Score an angle from 0-100 based on proximity to ideal range."""
    if ideal_min <= angle <= ideal_max:
        return 100.0

    if angle < ideal_min:
        deviation = ideal_min - angle
    else:
        deviation = angle - ideal_max

    range_size = ideal_max - ideal_min
    penalty = (deviation / max(range_size, 1.0)) * 100.0
    return max(0.0, 100.0 - penalty)


def _generate_feedback(
    elbow: float,
    release: float,
    follow_through: float,
    knee: float,
    balance: float,
) -> tuple[str, ...]:
    """Generate coaching feedback strings based on scores."""
    tips: list[str] = []

    if elbow < 70:
        tips.append("Keep your elbow at 90 degrees at set point — it's too open")
    elif elbow < 85:
        tips.append("Elbow angle is slightly wide — tighten to 90 degrees")

    if release < 70:
        tips.append("Release at a higher angle — aim for 45-55 degrees")

    if follow_through < 70:
        tips.append("Extend your arm fully on follow-through — reach for the rim")

    if knee < 70:
        tips.append("Bend your knees more — power comes from your legs")

    if balance < 70:
        tips.append("Keep your shoulders aligned over your hips for better balance")

    if not tips:
        tips.append("Great form! Keep it consistent")

    return tuple(tips)


def analyze_shot(shot: ShotEvent) -> FormScore:
    """Analyze a shot event and return a FormScore.

    Uses the start_pose for set point analysis and release_pose
    for release/follow-through analysis.
    """
    start = shot.start_pose
    release = shot.release_pose

    is_right = shot.shooting_hand == "right"

    # --- Elbow angle at set point ---
    if is_right:
        elbow_angle = calculate_angle(
            start.right_shoulder, start.right_elbow, start.right_wrist
        )
    else:
        elbow_angle = calculate_angle(
            start.left_shoulder, start.left_elbow, start.left_wrist
        )
    elbow_score = _score_angle(elbow_angle, *IDEAL_ELBOW)

    # --- Release angle (wrist relative to vertical at release) ---
    if is_right:
        release_angle = calculate_vertical_angle(
            release.right_elbow, release.right_wrist
        )
    else:
        release_angle = calculate_vertical_angle(
            release.left_elbow, release.left_wrist
        )
    release_score = _score_angle(release_angle, *IDEAL_RELEASE)

    # --- Follow-through (full arm extension after release) ---
    if is_right:
        follow_through_angle = calculate_angle(
            release.right_shoulder, release.right_elbow, release.right_wrist
        )
    else:
        follow_through_angle = calculate_angle(
            release.left_shoulder, release.left_elbow, release.left_wrist
        )
    follow_through_score = _score_angle(follow_through_angle, *IDEAL_FOLLOW_THROUGH)

    # --- Knee bend (at shot start) ---
    if is_right:
        knee_angle = calculate_angle(
            start.right_hip, start.right_knee, start.right_ankle
        )
    else:
        knee_angle = calculate_angle(
            start.left_hip, start.left_knee, start.left_ankle
        )
    knee_score = _score_angle(knee_angle, *IDEAL_KNEE_BEND)

    # --- Balance (shoulder-hip horizontal alignment at release) ---
    shoulder_mid = midpoint(release.left_shoulder, release.right_shoulder)
    hip_mid = midpoint(release.left_hip, release.right_hip)
    balance_offset = abs(shoulder_mid.x - hip_mid.x)
    balance_score = max(0.0, 100.0 - (balance_offset / MAX_BALANCE_OFFSET) * 100.0)

    # --- Overall score (weighted average) ---
    overall = (
        elbow_score * 0.25
        + release_score * 0.25
        + follow_through_score * 0.20
        + knee_score * 0.15
        + balance_score * 0.15
    )

    feedback = _generate_feedback(
        elbow_score, release_score, follow_through_score,
        knee_score, balance_score,
    )

    return FormScore(
        elbow_angle=elbow_angle,
        elbow_score=elbow_score,
        release_angle=release_angle,
        release_score=release_score,
        follow_through_angle=follow_through_angle,
        follow_through_score=follow_through_score,
        knee_bend_angle=knee_angle,
        knee_bend_score=knee_score,
        balance_offset=balance_offset,
        balance_score=balance_score,
        overall_score=overall,
        feedback=feedback,
    )
