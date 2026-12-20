"""Moves a character, frame by frame, from a performance and an action."""

import math
import random

from mathutils import Euler

from .. import performance as perf
from . import mouth
from .character import EYE, HEAD_CENTER, HEAD_SIZE, on_head, pose_bone

LID_OPEN, LID_CLOSED = math.radians(-32), math.radians(88)
MOODS = {  # what each mood adds to the face, under whatever it is performing
    "neutral": {},
    "happy": {"mouthSmile": 0.6, "browUp": 0.25},
    "sad": {"mouthFrown": 0.9, "browSad": 1.0, "droop": 0.12, "headNod": 7},
    "angry": {"mouthFrown": 0.6, "browDown": 1.0, "headNod": 4},
    "surprised": {"browUp": 1.0, "jawOpen": 0.35, "mouthPucker": 0.35},
    "sleepy": {"droop": 0.28, "headNod": 6, "headTilt": 5},
}


def _blinks(seconds, seed):
    """When a character blinks on its own: every few seconds, the same on every render."""
    chance, at, times = random.Random(seed), 0.8, []
    while at < seconds:
        times.append(at)
        at += chance.uniform(2.2, 4.5)
    return times


def _own_blink(times, now):
    """Shut in about 70 ms, and open again at half that speed."""
    return max((min((now - t) / 0.07, 1 - (now - t - 0.09) / 0.14) for t in times if 0 <= now - t <= 0.23), default=0.0)


def _gaze(seconds, seed):
    """Where the eyes rest, and since when: [(time, side, up)], the same on every render.

    Eyes jump and hold. Mostly they search the face they talk to, in small steps; every few
    seconds they look away to think, and come back.
    """
    chance, at, rests = random.Random(seed * 31 + 7), 0.0, [(0.0, 0.0, 0.0)]
    away = chance.uniform(2.5, 5.5)
    while at < seconds:
        if at >= away:
            rests.append((at, chance.choice((-1, 1)) * chance.uniform(0.35, 0.6), chance.uniform(-0.3, 0.45)))
            at += chance.uniform(0.45, 0.95)
            away = at + chance.uniform(3, 7)
        else:
            rests.append((at, chance.uniform(-0.13, 0.13), chance.uniform(-0.09, 0.07)))
            at += chance.uniform(0.5, 1.7)
    return rests


JUMP = 0.06  # seconds the eyes take from one rest to the next


def _looks(rests, now):
    at = max(i for i, rest in enumerate(rests) if rest[0] <= now)
    done = min(1.0, (now - rests[at][0]) / JUMP)
    before, after = rests[max(0, at - 1)], rests[at]
    return tuple(b + (a - b) * done for b, a in zip(before[1:], after[1:], strict=True))


def _euler(x=0.0, y=0.0, z=0.0):
    return Euler([math.radians(a) for a in (x, y, z)])


def _body(character, action, now, loud, beat, seed):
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
    if action == "dance":
        # The bass drops the hips, the middle lifts the arms and the treble shakes the hands.
        bass, middle, treble = beat
        swing = math.sin(now * math.pi * 2 + seed)
        turns["hips"] = _euler(y=7 * swing, z=9 * swing)
        turns["chest"] = _euler(x=7 * bass, y=-9 * swing, z=-7 * swing)
        for side, sign in (("L", -1), ("R", 1)):
            lift = 24 + 52 * middle + 14 * swing * sign
            turns[f"upperArm.{side}"] = _euler(x=-16 * bass, y=lift * sign)
            turns[f"lowerArm.{side}"] = _euler(x=-35, y=(38 + 42 * treble) * sign)
    for name, turn in turns.items():
        yield pose_bone(character, name, turn)


def _face(character, get, blink, gaze):
    side_look, up_look = gaze
    for side, sign in (("Left", 1), ("Right", -1)):
        eye, lid, brow = character.eyes[side], character.lids[side], character.brows[side]
        eye.rotation_euler = _euler(x=-22 * up_look, z=28 * side_look)
        closed = min(1.0, max(get("droop"), blink(side)))
        lid.rotation_euler.x = LID_OPEN - math.radians(10) * up_look * (1 - closed) + (LID_CLOSED - LID_OPEN) * closed
        lift = 0.06 * get("browUp") - 0.045 * get("browDown")
        brow.location = on_head(EYE.x * sign, character.brow_height + lift, 0.02)
        brow.rotation_euler.y = math.radians(
            sign * (10 * get("browUp") - 14 * get("browDown") - 4 + 22 * get("browSad"))
        )
        yield eye, "rotation_euler"
        yield lid, "rotation_euler"
        yield brow, "rotation_euler"
        yield brow, "location"


def animate(character, cast, length, frames, fps, seed):
    """Keys the frames given, of a shot length frames long.

    Without a performance the character idles: it breathes, sways and blinks.
    """
    played = cast.get("performance") or {"fps": fps, "channels": {}}
    tracked = played["channels"]
    mood, sound = MOODS[cast.get("mood", "neutral")], cast.get("sound")
    blinks, rests = _blinks(length / fps, seed), _gaze(length / fps, seed)
    jaw, faces = character.head.data.shape_keys.key_blocks["jawOpen"], []
    for frame in frames:
        now = (frame - 1) / fps

        def get(channel, now=now):
            return perf.sample(played, channel, now) + mood.get(channel, 0.0)

        def band(*numbers, now=now):
            return sum(perf.sample(sound, f"band{n}", now) for n in numbers) / len(numbers) if sound else 0.0

        def blink(side, now=now):
            # A tracker rarely reads past about 0.6 on a fully closed eye.
            return get(f"eyeBlink{side}") * 1.6 if f"eyeBlink{side}" in tracked else _own_blink(blinks, now)

        loud = perf.sample(played, "jawOpen", now)
        for bone in _body(character, cast["action"], now, loud, (band(1, 2), band(3, 4, 5), band(6, 7, 8)), seed):
            bone.keyframe_insert("rotation_quaternion", frame=frame)
        sway = math.sin(now * 1.1 + seed)
        head = _euler(
            x=get("headNod") + 0.8 * sway + (0 if "headNod" in tracked else 4 * loud),
            y=-get("headTilt") + (0 if "headTilt" in tracked else 2.2 * sway),
            z=get("headTurn") + (0 if "headTurn" in tracked else 3 * math.sin(now * 0.7 + seed)),
        )
        pose_bone(character, "head", head).keyframe_insert("rotation_quaternion", frame=frame)
        gaze = (get("lookSide"), get("lookUp")) if "lookSide" in tracked else _looks(rests, now)
        for part, path in _face(character, get, blink, gaze):
            part.keyframe_insert(path, frame=frame)
        faces.append({name: get(name) for name in mouth.CHANNELS})
        # Lips that meet hold the jaw up, however open it was about to be.
        jaw.value = min(1.0, max(0.0, faces[-1]["jawOpen"])) * (1 - 0.6 * min(1.0, faces[-1]["mouthClose"]))
        jaw.keyframe_insert("value", frame=frame)
        faces[-1]["jawOpen"] = jaw.value
    mouth.perform(character.mouth, faces, frames, HEAD_SIZE, HEAD_CENTER.z)
