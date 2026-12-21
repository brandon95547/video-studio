# 14. You, from a video: a scanned head on a lifelike body

**Context.** A character made from one picture (ADR 12) looked too little like the owner to use: its shape is a
guess, and it has no skeleton of its own. The owner wants characters that move like real people, and a character of
themself that looks real. Free tools that make a whole rigged person from photos need NVIDIA cards with far more
memory than this Mac or the production server has. Apple's Object Capture, part of macOS 14, was tried on a
16-second phone video of the owner's head turning: it gave a head the owner called realistic, in under a minute.

**Choice.** A character of yourself is made from one video. The studio pulls frames (the sharper of each pair, the
blurriest left out), cuts the person out onto gray with rembg, and has Object Capture (`tools/scanner`, built by
`bin/setup-scanner`) build the head. Blender closes the hood's unseen back, removes an MPFB body's head at the neck,
fits the scan in its place, and ties it to the neck and head bones. The character is **rigged**: drawn by
`person.py` from its own file in every style, so every built-in move works on it. A model brought in whole with the
same bone names is a rigged character too. "From a picture" stays for other characters.

**Why.** It is the only free route on this Mac that looks like the person. The MPFB body is the one the Realistic
style already moves, so the moves, feet and framing need nothing new. Apple's own Vision cut-out was tried first; it
keeps the whole torso, even from behind, and Object Capture then scanned the gray backdrop as a surface. rembg, which
the picture tool already installs, gave clean scans every time.

**Limits.** Mac only. The face is one surface, so it can't talk yet: mouth shapes are to be built on the final scan.
The back of the hood is a smooth guess. The scan's chest piece stays with the chest, so a raised arm can pass
through it. The body is one fixed man in a dark hoodie.
