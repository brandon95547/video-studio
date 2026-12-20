# 8. An art style is light and color in Blender, then paint on the frames

**Context.** Videos should come in many art styles, starting from the list in the owner's book app, with the same
characters and acting in each.

**Choice.** A style belongs to the whole video. Blender gives things its light, palette and proportions, and draws
each part in a plain color to a second picture. Python then paints the frame: ink where those colors meet, brush
strokes, dots, backdrops, paper, film.

**Why.** Ink and brushwork belong to the whole picture, so they can't be one character's. Blender's Line Art and
Freestyle are heavy over a scene, while finding edges between plain colors costs little and gives even lines. Painting
in Python can be tested without Blender. Strokes are the same on every frame, so they don't boil.

**Limits.** Realism isn't offered: simple shapes under paint don't make a real person. Styles with their own backdrop
(Surrealism, Art Deco and others) replace the scene's wall and keep its props.
