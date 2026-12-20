# 3. Face tracking with MediaPipe, pinned to 0.10.21

**Context.** A character should follow a person's face from an ordinary video, without special hardware.

**Choice.** Google's MediaPipe Face Landmarker, run locally. Its result is stored as a performance, the same format
the sound analysis writes.

**Why.** It is free, needs only a normal camera, reports the standard 52 face movements, and keeps the video on this
computer. 0.10.21 is the last release with an Intel Mac build; it needs numpy below 2.
