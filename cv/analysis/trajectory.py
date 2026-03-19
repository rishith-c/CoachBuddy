"""Ball trajectory estimation using wrist position as a proxy.

In the absence of dedicated ball detection, we estimate the ball's
release trajectory from the shooting wrist position and velocity
at the moment of release.
"""

import math
from dataclasses import dataclass
from collections import deque
from typing import Optional

from cv.utils.angles import Point


@dataclass(frozen=True)
class TrajectoryEstimate:
    """Immutable estimated release trajectory."""
    release_point: Point
    velocity_x: float
    velocity_y: float
    release_speed: float
    launch_angle_deg: float
    estimated_arc_height: float


class TrajectoryTracker:
    """Tracks wrist positions to estimate ball release trajectory."""

    def __init__(self, smoothing_window: int = 5) -> None:
        self._positions: deque[tuple[float, Point]] = deque(maxlen=smoothing_window * 2)

    def add_position(self, timestamp: float, wrist: Point) -> None:
        """Record a wrist position at the given timestamp."""
        self._positions.append((timestamp, wrist))

    def estimate_at_release(self) -> Optional[TrajectoryEstimate]:
        """Estimate the trajectory at the most recent position.

        Uses finite differences over the last few frames to compute
        velocity and launch angle.
        """
        if len(self._positions) < 3:
            return None

        positions = list(self._positions)

        # Average velocity over last 3 frames for smoothing
        vx_sum = 0.0
        vy_sum = 0.0
        count = 0

        for i in range(len(positions) - 3, len(positions) - 1):
            if i < 0:
                continue
            t0, p0 = positions[i]
            t1, p1 = positions[i + 1]
            dt = t1 - t0
            if dt <= 0:
                continue
            vx_sum += (p1.x - p0.x) / dt
            vy_sum += (p1.y - p0.y) / dt
            count += 1

        if count == 0:
            return None

        vx = vx_sum / count
        vy = vy_sum / count

        # In image coordinates, y increases downward, so negative vy = upward
        speed = math.sqrt(vx ** 2 + vy ** 2)
        launch_angle = math.degrees(math.atan2(-vy, vx)) if speed > 0 else 0.0

        # Rough arc height estimate (proportional to vertical velocity)
        arc_height = abs(vy) * 0.5  # normalized, not physical units

        _, release_point = positions[-1]

        return TrajectoryEstimate(
            release_point=release_point,
            velocity_x=vx,
            velocity_y=vy,
            release_speed=speed,
            launch_angle_deg=launch_angle,
            estimated_arc_height=arc_height,
        )

    def reset(self) -> None:
        """Clear the position history."""
        self._positions.clear()
