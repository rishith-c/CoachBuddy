"""Shot type classification from pose features.

Classifies detected shots into categories: jump shot, layup, free throw,
three-pointer, or hook shot based on body pose features at release.
"""

from dataclasses import dataclass
from enum import Enum

from cv.utils.angles import calculate_angle, calculate_distance
from cv.utils.pose import PoseSnapshot


class ShotType(Enum):
    JUMP_SHOT = "jump_shot"
    FREE_THROW = "free_throw"
    LAYUP = "layup"
    HOOK_SHOT = "hook_shot"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Classification:
    """Immutable shot classification result."""
    shot_type: ShotType
    confidence: float
    features: dict[str, float]


def _extract_features(pose: PoseSnapshot) -> dict[str, float]:
    """Extract classification features from a pose snapshot."""
    # Knee bend indicates jump vs standing
    right_knee_angle = calculate_angle(
        pose.right_hip, pose.right_knee, pose.right_ankle
    )
    left_knee_angle = calculate_angle(
        pose.left_hip, pose.left_knee, pose.left_ankle
    )
    avg_knee = (right_knee_angle + left_knee_angle) / 2.0

    # Arm extension
    right_arm_angle = calculate_angle(
        pose.right_shoulder, pose.right_elbow, pose.right_wrist
    )

    # Body lean (shoulder-hip vertical offset)
    shoulder_hip_offset = abs(pose.right_shoulder.x - pose.right_hip.x)

    # Wrist height relative to head
    wrist_above_nose = pose.nose.y - pose.right_wrist.y

    # Feet distance (wide = planted, narrow = jumping)
    feet_distance = calculate_distance(pose.left_ankle, pose.right_ankle)

    return {
        "avg_knee_angle": avg_knee,
        "arm_extension": right_arm_angle,
        "body_lean": shoulder_hip_offset,
        "wrist_above_head": wrist_above_nose,
        "feet_distance": feet_distance,
    }


def classify_shot(release_pose: PoseSnapshot) -> Classification:
    """Classify the shot type from the release pose.

    Uses a simple rule-based classifier. A future version could use
    a trained ML model (e.g., a small neural net or decision tree).
    """
    features = _extract_features(release_pose)

    knee = features["avg_knee_angle"]
    arm = features["arm_extension"]
    lean = features["body_lean"]
    wrist_height = features["wrist_above_head"]
    feet = features["feet_distance"]

    # Rule-based classification
    if lean > 0.08 and arm > 140:
        return Classification(
            shot_type=ShotType.HOOK_SHOT,
            confidence=0.6,
            features=features,
        )

    if wrist_height < 0 and feet > 0.15:
        return Classification(
            shot_type=ShotType.LAYUP,
            confidence=0.65,
            features=features,
        )

    if knee > 150 and feet < 0.08:
        # Legs extended, feet close = jumping
        return Classification(
            shot_type=ShotType.JUMP_SHOT,
            confidence=0.7,
            features=features,
        )

    if knee < 130 and feet > 0.1:
        # Knees bent, feet planted = free throw
        return Classification(
            shot_type=ShotType.FREE_THROW,
            confidence=0.7,
            features=features,
        )

    return Classification(
        shot_type=ShotType.UNKNOWN,
        confidence=0.3,
        features=features,
    )
