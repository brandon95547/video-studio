"""Draws the words on screen, captions and titles, as see-through pictures over a shot."""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import captions

SYSTEM = Path("/System/Library/Fonts")
FONTS = {  # the file, and which of its faces
    "rounded": (SYSTEM / "Supplemental" / "Arial Rounded Bold.ttf", 0),
    "clean": (SYSTEM / "Avenir Next.ttc", 8),
    "impact": (SYSTEM / "Supplemental" / "Impact.ttf", 0),
}
WHITE, DARK = (255, 255, 255, 255), (12, 12, 16, 255)
BOX = (12, 12, 16, 205)
# Sizes are shares of the picture's shorter side, places are shares of its height. In a vertical
# video the lowest fifth is left alone: TikTok, Reels and Shorts put their own words there.
CAPTION, TITLE, ONE_WORD = 0.075, 0.1, 0.13
LOW = {"vertical": 0.76, "wide": 0.86, "square": 0.86}
TOP = {"vertical": 0.12, "wide": 0.16, "square": 0.15}
WIDEST, BOXED = 0.84, 0.76  # how much of the width words may fill, alone and in a box
FADE = 0.25  # seconds a title takes to arrive and to leave


@lru_cache(64)
def _font(name, size):
    file, face = FONTS[name]
    return ImageFont.truetype(str(file), max(8, round(size)), index=face)


def _lines(words, font, width):
    """Words broken into lines that fit, as lists of word numbers."""
    lines = [[]]
    for i, _ in enumerate(words):
        if lines[-1] and font.getlength(" ".join(words[j] for j in [*lines[-1], i])) > width:
            lines.append([])
        lines[-1].append(i)
    return lines


def _fitting(words, name, size, width):
    """The font at this size, or smaller if one word alone would be too wide."""
    widest = max(_font(name, size).getlength(w) for w in words)
    return _font(name, size * min(1, width / widest))


def _block(ink, words, font, middle, size, colors, box=False):
    """Centered lines of words around a height. colors gives each word's color."""
    lines = _lines(words, font, size[0] * (BOXED if box else WIDEST))
    tall = font.size * 1.2
    top = middle - tall * len(lines) / 2
    stroke = 0 if box else max(1, round(font.size * 0.09))
    space = font.getlength(" ")
    wide = [font.getlength(" ".join(words[i] for i in line)) for line in lines]
    if box:
        pad = font.size * 0.4
        left = (size[0] - max(wide)) / 2
        shape = (left - pad, top - pad * 0.6, left + max(wide) + pad, top + tall * len(lines) + pad * 0.6)
        ink.rounded_rectangle(shape, font.size * 0.35, fill=BOX)
    for row, (line, width) in enumerate(zip(lines, wide, strict=True)):
        x, y = (size[0] - width) / 2, top + tall * (row + 0.5)
        for i in line:
            ink.text((x, y), words[i], colors[i], font, anchor="lm", stroke_width=stroke, stroke_fill=DARK)
            x += font.getlength(words[i]) + space
    return top + tall * len(lines)


def _clear(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


class Lettering:
    """The words of one shot: what shows at each moment, and the picture of it."""

    def __init__(self, shot, look, shape, size, seconds, sound):
        self.look, self.shape, self.size, self.seconds = look, shape, size, seconds
        self.title = captions.words_of(shot.title)
        self.title_place = shot.title_place
        timed = captions.time_words(shot.line, sound, seconds) if look.captions != "none" else []
        self.phrases = captions.phrases(timed)

    def __bool__(self):
        return bool(self.title or self.phrases)

    def at(self, now):
        """What shows at a moment, as a key: the same key is the same picture."""
        title = 0.0
        if self.title:
            title = round(max(0.0, min(1.0, (now + 0.04) / FADE, (self.seconds - now) / FADE)), 2)
        phrase = word = pop = None
        for i, group in enumerate(self.phrases):
            # A phrase stays up until the next one, or a little past its last word.
            until = group[-1].end + 0.35
            if i + 1 < len(self.phrases):
                until = min(until, self.phrases[i + 1][0].start)
            if group[0].start <= now < until:
                said = [j for j, w in enumerate(group) if w.start <= now]
                phrase, word = i, said[-1]
                since = now - group[word].start
                pop = round(min(1.0, since / 0.1), 1) if self.look.captions == "word" else None
                if self.look.captions == "box":
                    word = None
        return title, phrase, word, pop

    def picture(self, key):
        title, phrase, word, pop = key
        page = _clear(self.size)
        if title:
            page.alpha_composite(self._title(title))
        if phrase is not None:
            self._caption(ImageDraw.Draw(page), [w.text for w in self.phrases[phrase]], word, pop)
        return page

    def _title(self, shown):
        page = _clear(self.size)
        short, (width, height) = min(self.size), self.size
        font = _fitting(self.title, self.look.font, short * TITLE, width * WIDEST)
        middle = height * (TOP[self.shape] if self.title_place == "top" else 0.5)
        middle += (1 - shown) ** 2 * short * 0.04
        ink = ImageDraw.Draw(page)
        under = _block(ink, self.title, font, middle, self.size, [WHITE] * len(self.title))
        line, tall = short * 0.09 * shown, short * 0.012
        y = under + short * 0.015
        ink.rounded_rectangle((width / 2 - line, y, width / 2 + line, y + tall), tall / 2, fill=self.look.color)
        if shown < 1:
            page.putalpha(page.getchannel("A").point(lambda a: round(a * shown)))
        return page

    def _caption(self, ink, words, word, pop):
        short, (width, height) = min(self.size), self.size
        # A title in the center has that place, so the captions go low.
        low = self.look.place == "low" or (self.title and self.title_place == "center")
        middle = height * (LOW[self.shape] if low else 0.5)
        if self.look.captions == "word":
            words, word = [words[word]], 0
            font = _fitting(words, self.look.font, short * ONE_WORD * (0.8 + 0.2 * pop), width * WIDEST)
        else:
            share = BOXED if self.look.captions == "box" else WIDEST
            font = _fitting(words, self.look.font, short * CAPTION, width * share)
        colors = [
            self.look.color if i == word and self.look.captions == "highlight" else WHITE for i in range(len(words))
        ]
        _block(ink, words, font, middle, self.size, colors, box=self.look.captions == "box")

    def preview(self):
        """The picture that shows the most: every kind of text this shot has, at its fullest."""
        now = self.seconds / 2
        if self.phrases:
            middle = min(self.phrases, key=lambda g: abs((g[0].start + g[-1].end) / 2 - now))
            now = middle[len(middle) // 2].start + 0.1
        title, *rest = self.at(now)
        return self.picture((1.0 if self.title else title, *rest))

    def write(self, folder, fps):
        """Draws the whole shot: [(picture file, seconds it shows)]."""
        runs = []
        for frame in range(max(1, round(self.seconds * fps))):
            key = self.at(frame / fps)
            if runs and runs[-1][0] == key:
                runs[-1][1] += 1
            else:
                runs.append([key, 1])
        files = {}
        for key, _ in runs:
            if key not in files:
                files[key] = folder / f"{len(files):04d}.png"
                self.picture(key).save(files[key], compress_level=1)
        return [(files[key], frames / fps) for key, frames in runs]
