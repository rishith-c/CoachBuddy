"""Joint angle calculation utilities for pose analysis."""

import numpy as np
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    """Immutable 2D/3D point from a pose landmark."""
    x: float
    y: float
    z: float = 0.0
    visibility: float = 0.0

    @staticmethod
    def from_landmark(landmark) -> "Point":
        return Point(
            x=landmark.x,
            y=landmark.y,
            z=getattr(landmark, "z", 0.0),
            visibility=getattr(landmark, "visibility", 0.0),
        )


def calculate_angle(a: Point, b: Point, c: Point) -> float:
    """Calculate the angle at point b formed by points a-b-c.

    Returns angle in degrees [0, 180].
    """
    vec_ba = np.array([a.x - b.x, a.y - b.y])
    vec_bc = np.array([c.x - b.x, c.y - b.y])

    cos_angle = np.dot(vec_ba, vec_bc) / (
        np.linalg.norm(vec_ba) * np.linalg.norm(vec_bc) + 1e-8
    )
    cos_angle = np.clip(cos_angle, -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_angle)))


def calculate_distance(p1: Point, p2: Point) -> float:
    """Euclidean distance between two points (2D)."""
    return math.sqrt((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2)


def calculate_vertical_angle(a: Point, b: Point) -> float:
    """Angle of line a->b relative to vertical (0° = straight up)."""
    dx = b.x - a.x
    dy = b.y - a.y
    return float(np.degrees(np.arctan2(abs(dx), -dy)))


def midpoint(a: Point, b: Point) -> Point:
    """Return the midpoint between two points."""
    return Point(
        x=(a.x + b.x) / 2.0,
        y=(a.y + b.y) / 2.0,
        z=(a.z + b.z) / 2.0,
    )
