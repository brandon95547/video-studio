"""Moves a character, frame by frame, from a performance and an action."""

import math
import random

from mathutils import Euler

from .. import performance as perf
from .character import EYE, _on_head, pose_bone

LID_OPEN, LID_CLOSED = math.radians(-32), math.radians(88)


def _blinks(seconds, seed):
    """When a character blinks on its own: every few seconds, the same on every render."""
    chance, at, times = random.Random(seed), 0.8, []
    while at < seconds:
        times.append(at)
        at += chance.uniform(2.2, 4.5)
    return times


def _own_blink(times, now):
    return max((1 - abs(now - t - 0.08) / 0.08 for t in times if 0 <= now - t <= 0.16), default=0.0)


def _euler(x=0.0, y=0.0, z=0.0):
    return Euler([math.radians(a) for a in (x, y, z)])


def _body(character, action, now, loud, seed):
    breath = math.sin(now * 1.9 + seed)
    sway = math.sin(now * 0.9 + seed * 2)
    turns = {
        "hips": _euler(y=0.8 * sway),
        "chest": _euler(x=0.9 * breath + 2.0 * loud, y=0.9 * sway),
        "upperArm.L": _euler(x=2 * breath - 7 * loud, y=1.5 * breath),
        "upperArm.R": _euler(x=2 * breath - 4 * loud, y=-1.5 * breath),
        "lowerArm.L": _euler(x=-14 * loud),
        "lowerArm.R": _euler(x=-10 * loud),
    }
    if action == "wave":
        up = min(1.0, max(0.0, now - 0.2) / 0.45)
        up = up * up * (3 - 2 * up)
        turns["upperArm.R"] = _euler(y=78 * up)
        turns["lowerArm.R"] = _euler(y=(88 + 20 * math.sin(now * 9)) * up)
    for name, turn in turns.items():
        yield pose_bone(character, name, turn)


def _face(character, get, blink):
    for side, sign in (("Left", 1), ("Right", -1)):
        eye, lid, brow = character.eyes[side], character.lids[side], character.brows[side]
        eye.rotation_euler = _euler(x=-22 * get("lookUp"), z=28 * get("lookSide"))
        closed = min(1.0, max(0.0, blink(side)))
        lid.rotation_euler.x = LID_OPEN + (LID_CLOSED - LID_OPEN) * closed
        lift = 0.06 * get("browUp") - 0.045 * get("browDown")
        brow.location = _on_head(EYE.x * sign, EYE.z + 0.175 + lift, 0.02)
        brow.rotation_euler.y = math.radians(sign * (10 * get("browUp") - 14 * get("browDown") - 4))
        yield eye, "rotation_euler"
        yield lid, "rotation_euler"
        yield brow, "rotation_euler"
        yield brow, "location"


def animate(character, cast, frames, fps, seed):
    """Keys every frame. Without a performance the character idles: it breathes, sways and blinks."""
    played = cast.get("performance") or {"fps": fps, "channels": {}}
    tracked = played["channels"]
    blinks = _blinks(frames / fps, seed)
    mouth = character.mouth.data.shape_keys.key_blocks
    for frame in range(1, frames + 1):
        now = (frame - 1) / fps

        def get(channel, now=now):
            return perf.sample(played, channel, now)

        def blink(side, now=now):
            # A tracker rarely reads past about 0.6 on a fully closed eye.
            return get(f"eyeBlink{side}") * 1.6 if f"eyeBlink{side}" in tracked else _own_blink(blinks, now)

        loud = get("jawOpen")
        for bone in _body(character, cast["action"], now, loud, seed):
            bone.keyframe_insert("rotation_quaternion", frame=frame)
        sway = math.sin(now * 1.1 + seed)
        head = _euler(
            x=get("headNod") + 0.8 * sway + (0 if "headNod" in tracked else 4 * loud),
            y=-get("headTilt") + (0 if "headTilt" in tracked else 2.2 * sway),
            z=get("headTurn") + (0 if "headTurn" in tracked else 3 * math.sin(now * 0.7 + seed)),
        )
        pose_bone(character, "head", head).keyframe_insert("rotation_quaternion", frame=frame)
        for part, path in _face(character, get, blink):
            part.keyframe_insert(path, frame=frame)
        for name in perf.MOUTH:
            mouth[name].value = min(1.0, max(0.0, get(name)))
            mouth[name].keyframe_insert("value", frame=frame)
