"""A performance: movement over time, whatever it came from.

A face on video and a voice recording both become this one shape, so any source can
drive any character. Each channel is one number per frame. Face channels run 0 to 1 and
use MediaPipe's names; head turns are in degrees; band1 to band8 are the sound's
loudness from bass to treble.
"""

import json

MOUTH = (
    "jawOpen", "mouthSmile", "mouthPucker", "mouthFunnel", "mouthWide", "mouthClose", "lipBite", "tongueUp",
    "mouthFrown",
)  # fmt: skip
EYES = ("eyeBlinkLeft", "eyeBlinkRight", "browUp", "browDown", "lookSide", "lookUp")
HEAD = ("headTurn", "headNod", "headTilt")
BANDS = tuple(f"band{i}" for i in range(1, 9))
CHANNELS = MOUTH + EYES + HEAD + BANDS


def make(fps, channels):
    unknown = set(channels) - set(CHANNELS)
    if unknown:
        raise ValueError(f"unknown channels: {', '.join(sorted(unknown))}")
    if len({len(v) for v in channels.values()}) > 1:
        raise ValueError("channels have different lengths")
    return {"fps": fps, "channels": {k: [round(float(x), 4) for x in v] for k, v in channels.items()}}


def save(performance, file):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(performance))


def sample(performance, channel, seconds, default=0.0):
    """A channel's value at a moment, between its frames. Holds the last value at the end."""
    values = performance["channels"].get(channel)
    if not values:
        return default
    at = max(0.0, seconds * performance["fps"])
    first = min(int(at), len(values) - 1)
    second = min(first + 1, len(values) - 1)
    return values[first] + (values[second] - values[first]) * min(at - first, 1.0)
