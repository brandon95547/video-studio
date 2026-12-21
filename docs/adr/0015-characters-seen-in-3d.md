# 15. A character's own model is seen in 3D, with three.js

**Context.** A character with a model of its own (one made from a picture or a video, or brought in whole) was shown
as eight pictures Blender drew around it, which the app flipped through. The owner wants to look at a character
properly: turn it smoothly, zoom in on the face, move it about, and see it under different light.

**Choice.** When a character is made, Blender saves a light copy of its model, `view.glb` (no skeleton or face
shapes, pictures at most 1024 px), and the character's page shows it with three.js (pinned, 0.187.0): drag to turn,
scroll or pinch to zoom, right-drag to move, buttons to zoom and return to the front, and four lights to check it
under. It stays still until someone moves it. The eight pictures and the script that drew them are gone.

**Why.** Only a live model zooms and turns freely. three.js is the usual library for this, kept up, and needs no
other packages. A shot is still drawn by Blender, so what a video looks like doesn't change; the viewer's light is
for looking only, and is said to be.

**Size.** The viewer's chunk is about 160 KB gzipped, over the 100 KB the global rules give a chunk loaded on
demand. three.js's renderer can't be split smaller. It loads only when a character with its own model is opened,
never on the home page or a video's workspace, so no other screen pays for it.
