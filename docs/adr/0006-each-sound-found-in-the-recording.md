# 6. Each sound is found in the recording, and the mouth is shaped for it

**Context.** A mouth that only opens with the loudness looks like a puppet's. Real lips meet on "m", touch the teeth
on "f" and round on "oo", so the studio has to know which sound is said when.

**Choice.** PocketSphinx lays the script's words over the recording and gives the time of every sound in them. Each
sound has a mouth shape (`capture/lips.py`), and shapes flow into their neighbors. The mouth is one mesh of lips,
teeth and tongue, worked out anew for every frame (`blender/mouth.py`). Captions use the same times.

**Why.** It runs on this computer, has a wheel for Intel Macs, is BSD licensed, and takes a fraction of a second. On
recordings made with the word starts known exactly (two Mac voices, three lines each, 2026-12-20), it was typically
0.01 to 0.02 s off and at worst 0.08 s, where the earlier method was 0.07 to 0.42 s off and at worst 0.68 s. Fixed
poses mixed together were not used: between poses, teeth came through lips.

**Limits.** It knows English. It can't tell a recording that says something else unless the words plainly don't fill
it, so the script has to match. Where it finds no fit, the mouth follows the loudness and captions use the method
in 5. A filmed face still drives the mouth itself.
