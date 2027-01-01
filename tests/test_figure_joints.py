"""Guessing where a figure's joints are from its shape. Needs only numpy, like Blender."""

import numpy as np

from videostudio import figure_joints

TALL = 1.7


def shape(zs, half):
    """Points of a shape as wide as half(z) at each height z: both sides, front and back."""
    return np.array(
        [[x, y, z] for z in zs for x, y in ((half(z), 0), (-half(z), 0), (0, 0.05), (0, -0.05))], dtype=float
    )


def person_half(z):
    """A real person's half width: a body, a neck, and a head only a little wider than the neck."""
    return 0.12 if z < 1.45 else 0.07 if z < 1.55 else 0.09


def test_a_real_peoples_neck_is_found_where_their_head_just_widens():
    found = figure_joints.neck(shape(np.linspace(0.05, TALL, 67), person_half), TALL)
    assert 1.45 <= found <= 1.55  # not the guessed 0.58 of its height, below the shoulders


def test_a_drawn_characters_neck_is_still_the_narrowest_between_body_and_head():
    def half(z):
        return 0.3 if z < 0.8 else 0.12 if z < 0.95 else 0.45  # body, neck, big head

    found = figure_joints.neck(shape(np.linspace(0.05, TALL, 67), half), TALL)
    assert 0.8 <= found <= 0.95


def test_a_real_peoples_arm_cut_free_fits_the_arm_and_not_its_hand():
    arm_z = np.linspace(0.9, 1.2, 7)
    arm = np.array([[x, y, z] for z in arm_z for x, y in ((0.2, 0), (0.2, 0.04), (0.2, -0.04))])
    points = np.vstack([shape(np.linspace(0.05, TALL, 67), person_half), arm])
    cut = [(float(z), 0.12) for z in arm_z]  # the gap beside the body, from the hand up to the armpit
    neck = figure_joints.neck(points, TALL)
    middle = float(np.median(figure_joints.band(points, 0.8 * neck, 0.95 * neck)[:, 0]))
    for at in (neck, 0.99):  # even with the neck guessed low, below the hand
        shoulder, elbow, hand = figure_joints.arm(points, at, middle, 1, cut)[0]
        assert hand[2] == 0.9 and shoulder[2] > 1.2  # the shoulder sits above the armpit the cut found
        assert shoulder[2] > elbow[2] > hand[2]  # and the elbow is a joint of its own, never the hand again
