"""Built-in moves: walking, running, jumping and the rest, played on a timeline.

A move (library/moves/<name>.json) names the clips it plays, in order. A clip
(library/moves/clips/<pack>-<clip>.json) is a recorded body: for each frame, each bone's
turn away from a T-pose, in the character's own space, and where the hips and the feet are,
in leg lengths, so it fits any body. motion.py only decides what pose is due when; putting
it on a skeleton is blender/moves.py's work. Read inside Blender too: standard library only.
"""

import json
import math
from functools import lru_cache

from .paths import LIBRARY

MOVES = LIBRARY / "moves"
IDLE = {"pack": "ual1", "clip": "Idle_Loop", "loop": True}  # what a move rests in once it is done
BLEND = 0.22  # seconds one clip takes to give way to the next
TURN = 0.35  # seconds to turn toward where it walks, and again to face the camera once there
AIR = 0.09  # leg lengths both feet are above their rest when nothing holds the body up
GRAVITY = 9.81  # meters a second; the clips were recorded on a body 1.8 m tall
SOURCE_LEG = 0.92  # meters from the floor to the recorded body's hips


class MoveError(ValueError):
    """A move can't be played as asked. The message says why, in plain words."""


def names():
    return sorted(p.stem for p in MOVES.glob("*.json"))


def travels(name):
    """Whether a move goes somewhere, as walking does."""
    return json.loads((MOVES / f"{name}.json").read_text()).get("travel", False)


@lru_cache(64)
def clip(pack, name):
    file = MOVES / "clips" / f"{pack}-{name}.json"
    if not file.is_file():
        raise MoveError(f"The clip {pack} {name} hasn't been made: run bin/studio moves.")
    return json.loads(file.read_text())


def load(name):
    """A move with its clips filled in, ready to go in a job."""
    move = json.loads((MOVES / f"{name}.json").read_text())
    parts = [p | {"clip": clip(p["pack"], p["clip"])} for p in move["parts"]]
    return move | {"parts": parts, "idle": IDLE | {"clip": clip(IDLE["pack"], IDLE["clip"])}}


# Turns are quaternions (w, x, y, z).


def mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def inverse(q):
    return (q[0], -q[1], -q[2], -q[3])


def mix_turns(a, b, share):
    """Part of the way from one turn to another, the short way round."""
    if sum(x * y for x, y in zip(a, b, strict=True)) < 0:
        b = tuple(-x for x in b)
    q = tuple(x + (y - x) * share for x, y in zip(a, b, strict=True))
    size = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / size for x in q)


def _mix_points(a, b, share):
    return tuple(x + (y - x) * share for x, y in zip(a, b, strict=True))


def _ease(share):
    share = min(1.0, max(0.0, share))
    return share * share * (3 - 2 * share)


def _clip_pose(data, at):
    """A clip's pose at a frame that need not be whole."""
    low = math.floor(at)
    share = at - low
    count = len(data["hips"])

    def frame(i):
        return i % count if data["loop"] else min(max(i, 0), count - 1)

    a, b = frame(low), frame(low + 1)
    return {
        "turns": {bone: mix_turns(qs[a], qs[b], share) for bone, qs in data["turns"].items()},
        "hips": _mix_points(data["hips"][a], data["hips"][b], share),
        "feet": {s: _mix_points(f[a], f[b], share) for s, f in data["feet"].items()},
    }


def mix(a, b, share):
    """Part of the way from one pose to another."""
    return {
        "turns": {bone: mix_turns(a["turns"][bone], b["turns"][bone], share) for bone in a["turns"]},
        "hips": _mix_points(a["hips"], b["hips"], share),
        "feet": {s: _mix_points(a["feet"][s], b["feet"][s], share) for s in a["feet"]},
    }


def _segment(part, seconds=None):
    data = part["clip"]
    first = part.get("from", 0)
    last = part.get("until", len(data["hips"]) - (0 if data["loop"] else 1))
    loop = part.get("loop", data["loop"])
    if seconds is None and "seconds" in part:
        seconds = part["seconds"]
    if seconds is None and not loop:
        seconds = (last - first) / data["fps"]
    return {"clip": data | {"loop": loop}, "from": first, "last": last, "seconds": seconds}


def _heading(dx, dy):
    """The turn, in degrees, that faces a character (which faces -Y) along dx, dy."""
    return math.degrees(math.atan2(dx, -dy))


def _toward(start, end, share):
    gap = (end - start + 180) % 360 - 180
    return start + gap * _ease(share)


def plan(move, seconds, start, to, turn, leg):
    """Lays a move out over a shot: what plays when, and where the character goes.

    start and to are where it stands and where it walks to, in the scene; turn is the way it
    faces when standing; leg is how far its hips are from the floor, in the scene.
    """
    travel = move.get("travel", False)
    if travel and to is None:
        raise MoveError(f"{move['name']} goes somewhere: say where it walks to.")
    if not travel and to is not None:
        raise MoveError(f"{move['name']} stays in one place, so it can't walk anywhere.")
    segments, path = [], None
    if travel:
        dx, dy = to[0] - start[0], to[1] - start[1]
        distance = math.hypot(dx, dy)
        walking = _arrival(move["parts"][0], distance / leg)
        path = {"dx": dx, "dy": dy, "distance": distance, "seconds": walking, "part": move["parts"][0]}
        if walking > 0:
            segments.append(_segment(move["parts"][0], walking))
    else:
        segments += [_segment(p) for p in move["parts"]]
    if not segments or segments[-1]["seconds"] is not None:
        segments.append(_segment(move["idle"]))
    at = 0.0
    for segment in segments:
        segment["start"] = at
        at += segment["seconds"] if segment["seconds"] is not None else math.inf
    laid = {"segments": segments, "path": path, "start": tuple(start), "turn": turn, "leg": leg}
    laid["air"] = _air(laid, seconds)
    return laid


def _gone(part, now):
    """How far a walking clip has carried the body after a while, in leg lengths."""
    data = part["clip"]
    so_far, count = data["travel"], len(data["hips"])

    def at(frame):
        rounds, into = divmod(frame, count)
        whole = int(into)
        return rounds * so_far[-1] + so_far[whole] + (so_far[whole + 1] - so_far[whole]) * (into - whole)

    first = part.get("from", 0)
    return at(first + now * data["fps"]) - at(first)


def _arrival(part, distance):
    """How long the clip takes to carry the body a distance in leg lengths."""
    if distance <= 0 or part["clip"]["speed"] <= 0:
        return 0.0
    step, now = 1 / part["clip"]["fps"], 0.0
    while _gone(part, now + step) < distance:
        now += step
    before, after = _gone(part, now), _gone(part, now + step)
    return now + step * (distance - before) / max(after - before, 1e-9)


def _pose(laid, now):
    segments = laid["segments"]
    index = max(i for i, s in enumerate(segments) if s["start"] <= now)

    def of(segment):
        data = segment["clip"]
        at = segment["from"] + (now - segment["start"]) * data["fps"]
        return _clip_pose(data, at if data["loop"] else min(at, segment["last"]))

    pose = of(segments[index])
    if index and now - segments[index]["start"] < BLEND:
        pose = mix(of(segments[index - 1]), pose, _ease((now - segments[index]["start"]) / BLEND))
    return pose


def _air(laid, seconds):
    """When both feet leave the floor, and so the body flies: [(from, until)] in seconds."""
    fps = laid["segments"][0]["clip"]["fps"]
    spans, up = [], None
    for frame in range(int(seconds * fps) + 2):
        now = frame / fps
        feet = _pose(laid, now)["feet"]
        flying = min(f[2] for f in feet.values()) > AIR
        if flying and up is None:
            up = now
        if not flying and up is not None:
            spans.append((up, now))
            up = None
    if up is not None:
        spans.append((up, max(up + 1 / fps, frame / fps)))
    return spans


def lift(laid, now):
    """How high the body flies, in leg lengths: a fall under gravity that takes as long as the clip's feet are up."""
    for up, down in laid["air"]:
        if up <= now <= down:
            flight = down - up
            share = (now - up) / flight
            peak = GRAVITY * flight * flight / 8 / SOURCE_LEG
            return 4 * peak * share * (1 - share)
    return 0.0


def sample(laid, now):
    """The pose at a moment, and where the character stands and faces in the scene."""
    pose = _pose(laid, now)
    x, y = laid["start"]
    heading = laid["turn"]
    path = laid["path"]
    if path and path["distance"] > 0:
        along = path["distance"] if now >= path["seconds"] else _gone(path["part"], now) * laid["leg"]
        x += path["dx"] * along / path["distance"]
        y += path["dy"] * along / path["distance"]
        going = _heading(path["dx"], path["dy"])
        if now < path["seconds"]:
            heading = _toward(laid["turn"], going, now / TURN)
        else:
            heading = _toward(going, laid["turn"], (now - path["seconds"]) / TURN)
    return pose | {"at": (x, y), "heading": heading, "lift": lift(laid, now) * laid["leg"]}
