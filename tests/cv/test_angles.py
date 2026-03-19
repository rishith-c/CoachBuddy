"""Tests for angle calculation utilities."""

import math
from cv.utils.angles import Point, calculate_angle, calculate_distance, midpoint


def test_right_angle():
    """A 90-degree angle should be calculated correctly."""
    a = Point(x=0.0, y=1.0)
    b = Point(x=0.0, y=0.0)
    c = Point(x=1.0, y=0.0)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 90.0) < 0.1


def test_straight_line():
    """Points in a straight line should give 180 degrees."""
    a = Point(x=0.0, y=0.0)
    b = Point(x=1.0, y=0.0)
    c = Point(x=2.0, y=0.0)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 180.0) < 0.1


def test_acute_angle():
    """A 45-degree angle should be calculated correctly."""
    a = Point(x=0.0, y=1.0)
    b = Point(x=0.0, y=0.0)
    c = Point(x=1.0, y=1.0)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 45.0) < 0.5


def test_distance_same_point():
    """Distance between the same point should be zero."""
    p = Point(x=1.0, y=1.0)
    assert calculate_distance(p, p) == 0.0


def test_distance_unit():
    """Distance between (0,0) and (1,0) should be 1."""
    p1 = Point(x=0.0, y=0.0)
    p2 = Point(x=1.0, y=0.0)
    assert abs(calculate_distance(p1, p2) - 1.0) < 0.001


def test_distance_diagonal():
    """Distance for a 3-4-5 triangle."""
    p1 = Point(x=0.0, y=0.0)
    p2 = Point(x=3.0, y=4.0)
    assert abs(calculate_distance(p1, p2) - 5.0) < 0.001


def test_midpoint():
    """Midpoint of (0,0) and (2,2) should be (1,1)."""
    p1 = Point(x=0.0, y=0.0)
    p2 = Point(x=2.0, y=2.0)
    m = midpoint(p1, p2)
    assert abs(m.x - 1.0) < 0.001
    assert abs(m.y - 1.0) < 0.001
