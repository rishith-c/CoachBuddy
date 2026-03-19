"""Visualization overlay utilities for the CV analysis feed."""

import cv2
import numpy as np
from typing import Optional
from dataclasses import dataclass


@dataclass(frozen=True)
class Color:
    """BGR color constants."""
    GREEN = (0, 255, 0)
    RED = (0, 0, 255)
    BLUE = (255, 0, 0)
    YELLOW = (0, 255, 255)
    CYAN = (255, 255, 0)
    MAGENTA = (255, 0, 255)
    WHITE = (255, 255, 255)
    GRAY = (128, 128, 128)
    DARK = (40, 40, 40)


def draw_score_badge(
    frame: np.ndarray,
    label: str,
    score: float,
    x: int,
    y: int,
    max_score: float = 100.0,
) -> np.ndarray:
    """Draw a colored score badge on the frame. Returns new frame."""
    output = frame.copy()
    ratio = min(score / max_score, 1.0)

    if ratio >= 0.8:
        color = Color.GREEN
    elif ratio >= 0.6:
        color = Color.YELLOW
    else:
        color = Color.RED

    # Background
    cv2.rectangle(output, (x, y), (x + 160, y + 40), Color.DARK, -1)
    cv2.rectangle(output, (x, y), (x + 160, y + 40), color, 2)

    # Label and score
    cv2.putText(
        output, label, (x + 5, y + 15),
        cv2.FONT_HERSHEY_SIMPLEX, 0.4, Color.WHITE, 1,
    )
    cv2.putText(
        output, f"{score:.0f}%", (x + 110, y + 30),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2,
    )

    # Progress bar
    bar_width = int(100 * ratio)
    cv2.rectangle(output, (x + 5, y + 28), (x + 5 + bar_width, y + 35), color, -1)

    return output


def draw_angle_arc(
    frame: np.ndarray,
    center: tuple[int, int],
    angle: float,
    ideal_min: float,
    ideal_max: float,
    radius: int = 30,
) -> np.ndarray:
    """Draw an angle arc indicator. Green if in ideal range, red otherwise."""
    output = frame.copy()
    in_range = ideal_min <= angle <= ideal_max
    color = Color.GREEN if in_range else Color.RED

    cv2.ellipse(
        output, center, (radius, radius),
        0, -90, -90 + int(angle), color, 2,
    )
    cv2.putText(
        output, f"{angle:.0f}", (center[0] + radius + 5, center[1]),
        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1,
    )

    return output


def draw_header(
    frame: np.ndarray,
    shot_count: int,
    avg_score: float,
    is_recording: bool,
) -> np.ndarray:
    """Draw the top-of-screen HUD header."""
    output = frame.copy()
    h, w = output.shape[:2]

    # Semi-transparent header bar
    overlay = output.copy()
    cv2.rectangle(overlay, (0, 0), (w, 50), Color.DARK, -1)
    cv2.addWeighted(overlay, 0.7, output, 0.3, 0, output)

    # Title
    cv2.putText(
        output, "CoachBuddy", (10, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 0.8, Color.WHITE, 2,
    )

    # Stats
    cv2.putText(
        output, f"Shots: {shot_count}", (200, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, Color.CYAN, 1,
    )
    cv2.putText(
        output, f"Avg: {avg_score:.0f}%", (340, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, Color.GREEN, 1,
    )

    # Recording indicator
    if is_recording:
        cv2.circle(output, (w - 25, 25), 8, Color.RED, -1)

    return output
