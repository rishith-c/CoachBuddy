"""Shot attempt detection from pose timeline data.

Detects basketball shot attempts by tracking wrist position relative to
the shoulder over time. A shot is detected when the shooting wrist rises
above shoulder level and then accelerates upward past a velocity threshold.
"""

import time
from dataclasses import dataclass, field
from typing import Optional
from collections import deque

from cv.utils.angles import Point, calculate_distance
from cv.utils.pose import PoseSnapshot


@dataclass(frozen=True)
class ShotEvent:
    """Immutable record of a detected shot attempt."""
    timestamp: float
    start_pose: PoseSnapshot
    release_pose: PoseSnapshot
    duration_ms: float
    shooting_hand: str  # "left" or "right"


class ShotDetector:
    """Detects basketball shot attempts from a stream of pose snapshots.

    Uses a simple state machine:
        IDLE -> LOADING (wrist rises above hip) ->
        SHOOTING (wrist rises above shoulder with velocity) ->
        RELEASED (wrist velocity peaks and decelerates) -> IDLE
    """

    IDLE = "idle"
    LOADING = "loading"
    SHOOTING = "shooting"
    RELEASED = "released"

    MIN_SHOT_DURATION_MS = 200
    MAX_SHOT_DURATION_MS = 2000
    WRIST_VELOCITY_THRESHOLD = 0.015  # normalized coords per frame
    COOLDOWN_MS = 500

    def __init__(self, shooting_hand: str = "right") -> None:
        self._shooting_hand = shooting_hand
        self._state = self.IDLE
        self._history: deque[PoseSnapshot] = deque(maxlen=30)
        self._shot_start_time: float = 0.0
        self._shot_start_pose: Optional[PoseSnapshot] = None
        self._last_shot_time: float = 0.0
        self._shots: list[ShotEvent] = []

    @property
    def state(self) -> str:
        return self._state

    @property
    def shots(self) -> list[ShotEvent]:
        return list(self._shots)

    @property
    def shot_count(self) -> int:
        return len(self._shots)

    def _get_wrist(self, pose: PoseSnapshot) -> Point:
        if self._shooting_hand == "right":
            return pose.right_wrist
        return pose.left_wrist

    def _get_shoulder(self, pose: PoseSnapshot) -> Point:
        if self._shooting_hand == "right":
            return pose.right_shoulder
        return pose.left_shoulder

    def _get_hip(self, pose: PoseSnapshot) -> Point:
        if self._shooting_hand == "right":
            return pose.right_hip
        return pose.left_hip

    def _wrist_velocity(self) -> float:
        """Vertical velocity of the shooting wrist (negative = upward)."""
        if len(self._history) < 2:
            return 0.0
        prev = self._get_wrist(self._history[-2])
        curr = self._get_wrist(self._history[-1])
        return curr.y - prev.y  # negative means moving up in image coords

    def update(self, pose: PoseSnapshot) -> Optional[ShotEvent]:
        """Process a new pose snapshot. Returns a ShotEvent if a shot was detected."""
        self._history.append(pose)
        now = pose.timestamp

        wrist = self._get_wrist(pose)
        shoulder = self._get_shoulder(pose)
        hip = self._get_hip(pose)
        velocity = self._wrist_velocity()

        if self._state == self.IDLE:
            # Detect loading phase: wrist above hip level
            if wrist.y < hip.y and (now - self._last_shot_time) > self.COOLDOWN_MS / 1000:
                self._state = self.LOADING
                self._shot_start_time = now
                self._shot_start_pose = pose

        elif self._state == self.LOADING:
            # Detect shooting phase: wrist above shoulder with upward velocity
            if wrist.y < shoulder.y and velocity < -self.WRIST_VELOCITY_THRESHOLD:
                self._state = self.SHOOTING

            # Timeout: abort if loading takes too long
            elapsed = (now - self._shot_start_time) * 1000
            if elapsed > self.MAX_SHOT_DURATION_MS:
                self._state = self.IDLE

        elif self._state == self.SHOOTING:
            # Detect release: velocity slows (deceleration after peak)
            if velocity > -self.WRIST_VELOCITY_THRESHOLD / 2:
                self._state = self.RELEASED

            elapsed = (now - self._shot_start_time) * 1000
            if elapsed > self.MAX_SHOT_DURATION_MS:
                self._state = self.IDLE

        elif self._state == self.RELEASED:
            elapsed = (now - self._shot_start_time) * 1000

            if elapsed >= self.MIN_SHOT_DURATION_MS and self._shot_start_pose is not None:
                shot = ShotEvent(
                    timestamp=now,
                    start_pose=self._shot_start_pose,
                    release_pose=pose,
                    duration_ms=elapsed,
                    shooting_hand=self._shooting_hand,
                )
                self._shots.append(shot)
                self._last_shot_time = now
                self._state = self.IDLE
                return shot

            self._state = self.IDLE

        return None
