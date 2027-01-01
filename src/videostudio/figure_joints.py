"""Where a figure's joints are guessed: its neck, its legs and each arm's shoulder, elbow and hand.

Plain numpy, so it runs in Blender too (blender/figure_rig.py). The drawn characters' skeleton is stretched to the
figure's height: the neck goes where the shape is narrowest between its body and its head, the legs where it splits
in two near the floor, and each arm where a gap parts it from the body, or without one, out to the widest point below
the neck. An arm that was cut free when the figure was made (figure_arms.py) comes with its gap, from the hand up to
the armpit, which is too thin to be found here.
"""

import numpy as np

REFERENCE = 2.2  # the drawn skeleton's height, to the top of the head
NECK = 1.28  # the drawn skeleton's neck, where its head starts
ARM_GAP = 0.05  # how wide a gap beside the body parts an arm from it, as a part of the neck's height
NARROW = 0.75  # how much narrower than the body and head beside it a drawn neck is
NEAR = 0.95  # ... and, for a real person, whose head is only a little wider than their neck


def band(points, low, high):
    return points[(points[:, 2] >= low) & (points[:, 2] < high)]


def neck(points, tall):
    """How high the neck is: the narrowest slice with something wider above and below, or without one, a guess.

    A drawn character's neck is much narrower than its head; a real person's head is only a little wider than
    their neck, so if no slice is much narrower than both, the narrowest slice above the guessed neck is taken."""
    slices = np.linspace(0.35, 0.92, 58) * tall
    wide = np.array(
        [np.ptp(b[:, 0]) if len(b := band(points, z - 0.015 * tall, z + 0.015 * tall)) else 0 for z in slices]
    )
    guess = NECK / REFERENCE * tall
    found = _narrowest(wide, slices, NARROW, 0) or _narrowest(wide, slices, NEAR, guess)
    return float(found) if found is not None else guess


def _narrowest(wide, slices, factor, above):
    inside = [
        (wide[i], slices[i])
        for i in range(1, len(wide) - 1)
        if slices[i] > above and 0 < wide[i] < factor * min(wide[:i].max(), wide[i + 1 :].max())
    ]
    return min(inside)[1] if inside else None


def legs(points, tall):
    """Where each leg is across: the middle of each side near the floor, or under a robe, a guess."""
    floor = band(points, 0.03 * tall, 0.18 * tall)
    left, right = floor[floor[:, 0] > 0][:, 0], floor[floor[:, 0] < 0][:, 0]
    middle = floor[np.abs(floor[:, 0]) < 0.03 * tall]
    split = len(middle) < 0.04 * len(floor)  # few points down the middle: two legs, not one robe
    if split and len(left) and len(right):
        return float(np.median(left)), float(np.median(right)), True
    return 0.07 * tall, -0.07 * tall, False


def arm(points, neck, middle, side, cut):
    """An arm's joints, and where the gap beside it is: [(high, across)], from the hand up.

    The joints are its shoulder, elbow and hand, as (across, deep, high). Side is 1 for the figure's left, -1 for
    its right. cut is the gap it was given when it was cut free, if it was.
    """
    out = (points[:, 0] - middle) * side
    body = (points[:, 2] > 0.4 * neck) & (points[:, 2] < 0.95 * neck)
    depth = float(np.median(points[body, 1])) if body.any() else 0.0
    reach = float(out[body].max()) if body.any() else 0.5 * neck
    drawn = [
        (middle + side * x / 0.56 * reach, depth, z / NECK * neck) for x, z in ((0.33, 1.12), (0.5, 0.83), (0.56, 0.54))
    ]
    found, gap = [], []
    for z, across in cut:
        arm = points[(np.abs(points[:, 2] - z) < 0.02 * neck) & (out > (across - middle) * side)]
        if len(arm):
            found.append((float(np.median(arm[:, 0])), float(np.median(arm[:, 1])), z))
            gap.append((z, across))
    for z in np.linspace(0.2, 0.75, 23) * neck if not cut else ():
        near = np.abs(points[:, 2] - z) < 0.02 * neck
        across = np.sort(out[near & (out > 0.4 * reach)])  # nearer the middle, a gap is only a hole in the shape
        wide = np.diff(across)
        if len(wide) and wide.max() > ARM_GAP * neck:
            between = across[wide.argmax()] + wide.max() / 2
            arm = points[near & (out > between)]
            found.append((float(np.median(arm[:, 0])), float(np.median(arm[:, 1])), float(z)))
            gap.append((float(z), middle + side * float(between)))
    if len(found) < 5:  # the arms are held against the body: a guess, from the drawn skeleton
        return drawn, []
    shoulder, hand = drawn[0], found[0]
    if shoulder[2] <= found[-1][2]:  # the drawn shoulder sits below the arm the shape has: lift it above it
        shoulder = (shoulder[0], shoulder[1], found[-1][2] + 0.05 * neck)
    halfway = (shoulder[2] + hand[2]) / 2
    elbow = min(found[1:], key=lambda at: abs(at[2] - halfway))  # the elbow is never the hand itself
    return [shoulder, elbow, hand], gap
