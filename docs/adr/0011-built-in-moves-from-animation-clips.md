# 11. Built-in moves come from recorded clips, put on every skeleton

**Context.** The owner wants standard movement built in: walking, running, jumping and the like. The studio's actions
(stand, wave, dance) are worked out in code, which is fine for small gestures and not for a walk. The drawn characters
had no leg bones, so they couldn't walk at all.

**Choice.** Moves are played from recorded clips: Quaternius's Universal Animation Library 1 and 2, made on one
humanoid skeleton and free to use for anything (CC0). `bin/studio moves` downloads the packs (checked by sha256) and
turns each clip a move names into a file in `library/moves/clips`: for every frame, each bone's turn away from the
pack's T-pose, in the character's own space, and where the hips and ankles are, in leg lengths. Those files are kept
in git, so setup needs no download. A move is a small file naming its clips in order; a new one needs no code.

`motion.py` lays a move out over a shot: clips one after another with a short blend between them, then the clip's
standing loop. `blender/moves.py` puts a pose on any skeleton: each bone first turns from the T-pose's direction to
its own rest, so the same clip plays on a person (whose bones have the pack's names) and on a drawn character (whose
few bones take the nearest ones). Both kinds hold their feet with IK, at the places the clip gives.

The walking clips step on the spot, as games' do, and the jump clips tuck the legs without lifting the body. So the
studio moves the body itself. Each frame it goes as far as the foot on the floor slides back (foot locking), so planted
feet stay put; animators don't slide that foot at an even pace, and a steady speed left it skating about 6 cm a step. A
jump rises and falls under gravity for as long as both feet are off the floor. A character that walks turns toward its
place, walks there at its clip's pace, and turns back to face the way the shot says.

**Why.** Recorded movement looks right in a way worked-out movement doesn't, and these packs are the largest free set
on one skeleton. Keeping moves as data matches styles and characters. Leg bones also let the drawn characters' knees
give when they dance.

**Limits.** A walk goes at its own pace, so it may not reach its place in a short shot. The jog and the run are fast
(about 4.5 and 6 m/s); short legs make the drawn characters cover less ground. Fingers keep their resting curl. A move
plays the whole body, so it replaces the idle breathing and the wave; the face, lip sync and moods go on as before.
