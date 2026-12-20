"""Follows a face in a video and turns it into a performance.

Runs on this computer with Google's MediaPipe; the video is never sent anywhere.
"""

import cv2
import mediapipe as mp
import numpy as np

from .. import performance
from ..paths import FACE_MODEL


class NoFaceError(ValueError):
    pass


def _angles(matrix):
    """Turn, nod and tilt in degrees from MediaPipe's head position (y up, z to the camera)."""
    turn = np.arctan2(matrix[0, 2], matrix[2, 2])
    nod = np.arcsin(np.clip(-matrix[1, 2], -1, 1))
    tilt = np.arctan2(matrix[1, 0], matrix[1, 1])
    return np.degrees([turn, nod, tilt])


def _channels(scores, matrix):
    s = scores
    turn, nod, tilt = _angles(matrix)
    return {
        "jawOpen": s["jawOpen"],
        "mouthSmile": (s["mouthSmileLeft"] + s["mouthSmileRight"]) / 2,
        "mouthPucker": s["mouthPucker"],
        "mouthFunnel": s["mouthFunnel"],
        "mouthWide": (s["mouthStretchLeft"] + s["mouthStretchRight"]) / 2,
        "mouthClose": s["mouthClose"],
        "lipBite": s["mouthRollLower"],
        "mouthFrown": (s["mouthFrownLeft"] + s["mouthFrownRight"]) / 2,
        "eyeBlinkLeft": s["eyeBlinkLeft"],
        "eyeBlinkRight": s["eyeBlinkRight"],
        "browUp": max(s["browInnerUp"], (s["browOuterUpLeft"] + s["browOuterUpRight"]) / 2),
        "browDown": (s["browDownLeft"] + s["browDownRight"]) / 2,
        "lookSide": (s["eyeLookOutLeft"] + s["eyeLookInRight"] - s["eyeLookInLeft"] - s["eyeLookOutRight"]) / 2,
        "lookUp": (s["eyeLookUpLeft"] + s["eyeLookUpRight"] - s["eyeLookDownLeft"] - s["eyeLookDownRight"]) / 2,
        "headTurn": turn,
        "headNod": nod,
        "headTilt": tilt,
    }


def _fill(values):
    """Bridges frames where the face was lost."""
    known = np.flatnonzero(~np.isnan(values))
    return np.interp(np.arange(len(values)), known, values[known])


def _smooth(values):
    """Takes out the tracker's shiver, and keeps blinks."""
    padded = np.pad(values, 1, mode="edge")
    return padded[:-2] * 0.25 + padded[1:-1] * 0.5 + padded[2:] * 0.25


def from_video(file):
    """The performance in a video, and the share of its frames that showed a face."""
    video = cv2.VideoCapture(str(file))
    fps = video.get(cv2.CAP_PROP_FPS)
    if not video.isOpened() or not fps:
        raise ValueError(f"{file} can't be read as a video.")
    vision = mp.tasks.vision
    options = vision.FaceLandmarkerOptions(
        # Read here, not by path: MediaPipe's own file loading differs between systems.
        base_options=mp.tasks.BaseOptions(model_asset_buffer=FACE_MODEL.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        output_face_blendshapes=True,
        output_facial_transformation_matrixes=True,
    )
    frames = []
    with vision.FaceLandmarker.create_from_options(options) as tracker:
        while True:
            ok, picture = video.read()
            if not ok:
                break
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(picture, cv2.COLOR_BGR2RGB))
            found = tracker.detect_for_video(image, int(len(frames) / fps * 1000))
            if found.face_blendshapes:
                scores = {c.category_name: c.score for c in found.face_blendshapes[0]}
                frames.append(_channels(scores, found.facial_transformation_matrixes[0]))
            else:
                frames.append(None)
    video.release()
    seen = [f for f in frames if f]
    if not seen:
        raise NoFaceError("No face was found in that video. Try one that is well lit and facing the camera.")
    channels = {
        name: _smooth(_fill(np.array([f[name] if f else np.nan for f in frames], dtype=float))) for name in seen[0]
    }
    # The way the person usually holds their head is "straight ahead".
    for name in performance.HEAD:
        channels[name] = channels[name] - np.median(channels[name])
    return performance.make(fps, channels), len(seen) / len(frames)
