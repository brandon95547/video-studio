# 4. A local app over the same files

**Context.** Videos should be made without editing files, with a workflow that is professional and still easy.

**Choice.** A page served on this Mac: React and Vite, like the other local apps, over a FastAPI server in the
studio's own Python. Four steps follow how animation is made: script, voice, shots, then draft and final. The
storyboard file stays the one record of a video, so the app, the command line and Claude can all work on it.

**Why.** The voice comes before the shots because it sets their length and the acting. Stills come straight from
Blender, so what is approved is what is rendered. Every clip is named by a fingerprint of all that shapes it, so a
change draws again only the shots it touches. The server answers only this computer, and refuses other websites.
