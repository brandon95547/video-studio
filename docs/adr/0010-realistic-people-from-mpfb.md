# 10. Realistic people come from MPFB, and five styles are offered

**Context.** The owner chose five styles: Realistic, Cartoon, Anime, Stylized 3D and Illustrated. The other fifteen
from the first pass were removed, with the paint steps only they used. A realistic person can't be built from the
studio's simple shapes, and image-to-3D models need an NVIDIA card this Mac doesn't have.

**Choice.** MPFB 2.0.18, the MakeHuman add-on for Blender, makes each person: body, skin, hair, eyes, teeth, clothes,
a skeleton with legs and fingers, and the 52 ARKit face shapes. It runs once per person, in its own Blender, and the
result is kept in `cache/people`; drawing loads that file and needs no add-on. Colors are set when a shot is drawn, so
a new shirt color makes nothing anew. The person answers to the same turns and face channels as a drawn character,
so lip sync, face tracking, moods and actions work on both. Its feet are held by IK, so the hips can move.

**Why.** MPFB's code is GPL, which only matters for the add-on itself; its assets are CC0, and the MakeHuman team
claims nothing over renders. It works with Blender 4.5 and builds a person in about ten seconds.

**Limits.** These are game-quality people, short of film: hair is cards, not strands, and the clothes are a small
set. Cap, headphones and beard don't show on a person; glasses do. A Stylized 3D made from the same people (bigger
head and eyes) was tried and dropped: enlarging the eyes broke the eyeballs. Stylized 3D keeps the drawn characters.
