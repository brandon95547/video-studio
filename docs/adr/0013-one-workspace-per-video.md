# 13. A video is edited in one workspace, laid out like an editing suite

**Partly replaced by [ADR 16](0016-a-production-dashboard.md):** the panels' place, the limits and home.

**Context.** The app took a video through six tabs (Script, Sound, Style, Shots, Text, Watch). The owner asked whether
it should look more like a real production dashboard, clean, with slide-out panels and everything needed in view. A
review against the UI Bible found tabs used as a sequence, wasted width, no lasting picture or inspector, and a bare
home screen. A clickable mockup (`docs/design/studio-layout.html`) was approved.

**Choice.** Home starts a video from a template and shows recent videos, characters and scenes. A video opens in one
workspace: the shot's picture in the middle, a timeline of shots, voice, music, titles and captions under it, an
inspector on the right for whatever is selected, seven tools down the left that each open a panel over the edge,
and a drawer of the videos made. The top bar holds the title, the shape and Make draft or final. The UI Bible's dark
tokens, 4 px spacing, control heights and 260 ms slide are used throughout.

Each control has one home. Values of a shot, a character in it, a recording, the song, a title and the captions are
changed in the inspector. Panels hold what adds or chooses: lines, characters to drag in, moves, recording, the art
style and the lettering. Where a panel shows a value it links to the inspector, and the reverse. New characters and
scenes are made only on their own pages; home and the panels link there. ⌘K only takes you places.

The address keeps the open panel (`#/video/name/moves`), and the old step addresses open the matching panel. Each
panel, the drawer, ⌘K and the recorder load the first time they open; the workspace and the library page load with
their own page.

**Why.** Seeing the picture, the timing and the settings together is how editing suites work, and it stops the
back-and-forth between steps. One home per control keeps the screen honest as it grows.

**Limits.** The picture is a still per shot, not a live preview; Play shows the last draft. A character is put in a
shot by dropping it anywhere on the stage or with its button, not placed by dragging on the picture. On a phone the
columns stack and the top bar takes two rows.
