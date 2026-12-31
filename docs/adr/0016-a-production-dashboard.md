# 16. The studio works like a production dashboard

**Context.** The workspace of [ADR 13](0013-one-workspace-per-video.md) had the right parts, but its panels covered the
picture, the timeline could only be clicked shot by shot, a mistake could not be taken back, and home didn't say which
videos were made or being made. The owner approved a redesign in three parts, with the colors, the seven tools, saved
videos and links unchanged.

**Choice.** One home per control still holds. What changed:

- **Panels have their own column** beside the picture, with a width that is dragged and remembered in the browser. Where
  there is room for only a panel or the inspector, selecting something closes the panel. On a phone the columns stack.
- **Every edit can be undone** until the page is closed (`history.js`). So a shot is deleted at once, without a
  question. The recording a change drops is kept for a day, so undo can bring it back; after that it is removed.
- **Characters are placed in the picture.** Blender writes where each one stands beside each still (`places.py`), and
  the app turns a drag into the character's place in the storyboard. The picture stays a still per shot.
- **The timeline** gets the shapes of its sounds, its caption phrases and the draft's shots from the server, which
  works them out with the same code that makes the video.
- **One render drawer** lists what is being made, waiting and finished for all videos. Home (`#/videos`) and a video
  open the same one; in a video it starts with that video's own draft and final.
- **Where a video stands** is asked apart from the list of videos (`/api/standings`), since it compares every shot with
  the last render. The cards show at once, and the words follow.

**Why.** Seeing the picture while changing it, and trusting undo, is what makes an editor quick. Keeping one drawer
and one meaning of "changed" (`shelf.py`) means home and the workspace can't disagree.

**Limits.** Undo is lost when the page closes. Play still shows the last draft, not a live preview. A character can be
dragged only once its shot's still has been drawn.
