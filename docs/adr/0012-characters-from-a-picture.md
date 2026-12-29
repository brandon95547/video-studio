# 12. Characters from a picture are made by Stable Fast 3D, as figures

**Context.** The owner wants to make a character from a picture, with a proper progress bar. This Mac has an Intel
processor and a 4 GB AMD graphics card, so the image-to-3D tools that need NVIDIA cards are out. Stable Fast 3D
(Stability AI) was tried on sample pictures: about two minutes a figure on the processor, close to the picture from
the front, softer and guessed from behind. Its graphics-card path needed more memory than the card has.

**Choice.** A character can be made from one picture. The studio keeps the picture, runs Stable Fast 3D in its own
Python (`cache/stable-fast-3d`, set up by `bin/setup-pictures` from pinned packages and a small patch), and has
Blender draw the figure from eight sides for the app to turn. The run says each stage as it starts; the studio turns
that into a percent from how long each stage took last time, so the bar moves steadily and the time left learns this
Mac's pace. A figure waits its turn in the same queue as videos: both use every core. Pictures and figures stay in
`library/figures`, out of git, since a picture may be of a real person, and go with the character when it is deleted.

A figure is one painted shape with no skeleton or face, so it stands, sways and dances as a whole, and keeps its own
painted colors in every style; the style's ink and paint go over it. As an opt-in, `skeleton` fits the drawn
characters' skeleton inside it (stretched to its height, legs where the shape splits near the floor, arms to its widest
point) and weights each point to its nearest bones, so it can play every built-in move.

**Why.** It is the only image-to-3D model that runs on this Mac in minutes. Running it apart keeps its old PyTorch
(2.2, the last for Intel Macs) away from the studio's packages. A figure that only stands is honest about what one
picture can give; the skeleton is offered, not forced, because it bends roughly.

**Update.** The tool sees the picture at 512 px and guesses every color, so a person's face came out as a smear. Its shape lines up with the picture, though, from a fixed camera, so `figure_paint.py` now paints every part of the figure that camera sees straight from the picture, kept up to 2048 px, and shifts the guessed colors of the rest to match. Faces, prints and true colors now hold from the front; the seam shows where the picture stops, under the chin and at the sides.

**Update.** Making one shows three steps: uploading, building the model, finishing up. Sending the file is the app's own
step and the first 5% of the bar; each stage in `STAGES` names the step it belongs to. The time left comes from the same
stage times as the percent, and the app says so when a stage runs well past its usual time. Cancel stops a silent
program within a second, or a waiting one at once, and clears the kept picture. A job that failed through no fault of
the picture is marked `again`, and the app then offers to try the same picture again; other refusals go back to the form.

**Update.** Figures stand in any shot, in any style. The skeleton is now read from the shape: the neck where it is
narrowest, each arm where a gap parts it from the body. All above the neck follows the head alone, since ears and
headphones reach as far out as hands. It is fitted in the figure's own space, so it holds wherever the figure starts.
A shot with a figure is framed as the drawn characters are, even in the realistic style, because a figure may be mostly
head. The outlines' part colors are drawn as a second view layer: asked for in the picture's own layer, they left gaps
between the small triangles of a figure.

**Update.** A build no longer holds the person or the app. It was already a job in its own process, but its dialog had
to stay open, closing it cancelled the build, and a reload lost track of it. Now the app's shell follows the build: the
dialog can be closed, the top bar of every page shows how far it is and opens the dialog again, and `GET /api/figures`
tells a page that has just loaded what is being made. Only Cancel stops it. These programs run at a lower priority
(`GIVING_WAY` in `stages.py`), so the app and the rest of the Mac go first. One job still runs at a time: a second build
would fight the first for the graphics chip, so a video started meanwhile waits its turn.

**Update.** The back and sides no longer keep the tool's own colors, which were a blur of everything they might be.
`figure_hidden.py` sorts the picture into its few main colors and carries each round from where the front ends, at about
the same height, so a scarf goes all the way round and a sweater still ends at the waist. The tool's guess and the
neighboring spots only help choose between them. Tools that draw the unseen sides with a second model were left out:
their licenses rule out commercial use or they need an NVIDIA card. Cutting the shape to the picture's outline, to free
the arms, was tried and dropped: the tool already keeps to the outline, so it freed nothing and roughened the edges.

**Limits.** The back is a likely one, not a true one: it has the picture's colors but no pattern, pocket or hair of its
own, and a color that covers much of the head's edge can reach too far round. Arms or props held against the body in
the picture are fused to it; arms with background showing beside them come out free. With a skeleton, a
robe or tail is pulled along by the nearest leg and the figure smears where the guess is wrong, worst from the side.
No figure has a face that moves, so it can't lip-sync. The license (Stability AI Community) covers people and
companies earning under $1M a year.
