# 5. Captions come from the script, and go on after drawing

How the moments are found is replaced by [6](0006-each-sound-found-in-the-recording.md). The rest stands.

**Context.** Captions need words and the moment each is said. Speech recognition gives both, at the cost of another
model to download, and it mishears names.

**Choice.** The words are the script's. Their moments come from the recording's own speech and pauses: longer words
take longer, and pauses fall at punctuation. Captions and titles are drawn with Pillow and laid over each finished
clip.

**Why.** The script is already known and spelled right. Against two of the Mac's voices, a word's end was typically
within about 0.1 s and at worst 0.35 s off (2026-12-20). Laid on afterward, text can change in seconds without
Blender drawing anything again, and the app's preview is the same picture the video gets. The limit is that someone
who strays from the script gets captions that don't match; recognizing speech would be the next step if that matters.
