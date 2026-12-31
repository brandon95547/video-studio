"""All the videos at once: where each one stands, and the ones that are finished."""

import logging

from . import produce, projects, storyboard

QUALITIES = ("draft", "final")
log = logging.getLogger("videostudio")


def standing(name):
    """Where a video stands: "new" (nothing made yet), "draft" or "final" (that one is ready), or "changed" since."""
    folder = storyboard.folder_of(name)
    made = [quality for quality in reversed(QUALITIES) if produce.record(folder, quality)]
    if not made:
        return "new"
    board, folder = storyboard.load(name)
    return next((quality for quality in made if produce.plan(board, folder, quality)["current"]), "changed")


def standings():
    """Where every video stands: {name: standing}. One that can't be read is left out."""
    found = {}
    for name in projects.names():
        try:
            found[name] = standing(name)
        except (ValueError, KeyError, OSError, RuntimeError):
            log.exception("where project %s stands can't be told", name)
    return found


def finished(limit=20):
    """The drafts and finals there are now, the newest first: [{name, title, format, quality, made, file}]."""
    found = []
    for name in projects.names():
        try:
            data, folder = storyboard.read(name)
            about = {"name": name, "title": data["title"], "format": data.get("format", "vertical")}
            for quality in QUALITIES:
                made = produce.record(folder, quality)
                if made:
                    file = produce.output(folder, quality)
                    when = made.get("made") or file.stat().st_mtime
                    found.append(about | {"quality": quality, "made": when, "file": file})
        except (ValueError, KeyError, OSError):
            log.exception("the videos made of project %s can't be listed", name)
    return sorted(found, key=lambda video: -video["made"])[:limit]
