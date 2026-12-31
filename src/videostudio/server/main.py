"""The app's server. It answers only this computer, and every route calls the studio's own code."""

import io
import logging
import os
import shutil
import subprocess
import tempfile
import threading
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import ClientDisconnect

from .. import figures, library, media, produce, projects, scans, shelf, storyboard
from ..paths import APP, CACHE
from ..storyboard import StoryboardError
from .jobs import Jobs

PORT = int(os.environ.get("PORT", 5210))
MAX_UPLOAD = int(os.environ.get("MAX_UPLOAD_MB", 1000)) * 1_000_000
MAX_PICTURE = int(os.environ.get("MAX_PICTURE_MB", 25)) * 1_000_000
MEDIA = {"audio": "audio", "out": "out", "stills": "build/stills"}
log = logging.getLogger("videostudio")
jobs = Jobs()
pictures = threading.Lock()  # stills and portraits are drawn one Blender at a time


@asynccontextmanager
async def lifespan(_):
    projects.tidy()
    yield
    jobs.stop_all()


api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
api.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@api.middleware("http")
async def only_our_own_page(request: Request, call_next):
    """Another website open in the same browser can't make changes here."""
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and origin.split("://")[-1].split(":")[0] not in ("localhost", "127.0.0.1"):
        return JSONResponse({"error": "Not allowed from another site."}, 403)
    return await call_next(request)


@api.exception_handler(ValueError)
async def mistake(_, error):
    return JSONResponse({"error": str(error)}, 400)


@api.exception_handler(ClientDisconnect)
async def gone(*_):
    """The person canceled while a file was being sent: nobody is left to answer."""
    return Response(status_code=499)


@api.exception_handler(Exception)
async def failure(_, error):
    log.error("request failed", exc_info=error)
    return JSONResponse({"error": "Something went wrong. The studio's window has the details."}, 500)


class NewProject(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    template: str
    format: Literal["vertical", "wide", "square"]


class Speak(BaseModel):
    line: str = Field(max_length=5000)
    voice: str


class Render(BaseModel):
    quality: Literal["draft", "final"]


@api.get("/api/library")
def read_library():
    return {
        "templates": library.everything("templates"),
        "characters": library.everything("characters"),
        "scenes": library.everything("scenes"),
        "styles": library.everything("styles"),
        "moves": {
            name: {k: move.get(k) for k in ("name", "about", "travel")}
            for name, move in library.everything("moves").items()
        },
        "voices": projects.voices(),
    }


@api.put("/api/library/{kind}/{name}")
def save_library(kind: str, name: str, data: dict):
    library.save(kind, name, data)
    return {}


@api.delete("/api/library/{kind}/{name}")
def delete_library(kind: str, name: str):
    library.delete(kind, name)
    return {}


@api.get("/api/library/{kind}/{name}/picture")
def library_picture(kind: str, name: str, style: str = storyboard.STYLE):
    if kind != "styles":
        library.check_kind(kind)
    if name not in library.everything(kind):
        raise StoryboardError(f"There is no {name} in the library.")
    if style not in library.everything("styles"):
        raise StoryboardError(f"There is no {style} style.")
    CACHE.mkdir(exist_ok=True)
    with pictures:
        file = produce.portrait(kind, name, CACHE, style)
    return FileResponse(file, headers={"Cache-Control": "no-cache"})


def _ready_stills(name):
    home = projects.PROJECTS / name / "build" / "stills"
    return {file.name.split(".")[0]: f"/media/{name}/stills/{file.name}" for file in home.glob("*.webp")}


@lru_cache(256)
def _length_of(file, _changed):
    return media.seconds_of(file)


def _heard(data, folder):
    """How long each recording in a video is, in seconds, by its file name."""
    names = [shot.get("audio") for shot in data["shots"]] + [(data.get("music") or {}).get("file")]
    found = {}
    for name in filter(None, names):
        file = folder / "audio" / name
        if file.is_file():
            found[name] = _length_of(str(file), file.stat().st_mtime)
    return found


def _summary(name):
    data, folder = storyboard.read(name)
    first = _ready_stills(name).get(data["shots"][0]["id"])
    changed = (folder / "storyboard.json").stat().st_mtime
    heard = _heard(data, folder)
    seconds = sum(shot.get("seconds") or heard.get(shot.get("audio"), 0) for shot in data["shots"])
    return {
        "name": name,
        "title": data["title"],
        "shots": len(data["shots"]),
        "format": data.get("format", "vertical"),
        "seconds": seconds,
        "picture": first,
        "changed": changed,
    }


@api.get("/api/figures")
def figure_being_made():
    """The character being made from a picture or a video now, so a page opened meanwhile can follow it."""
    job = jobs.first("figure", "scan")
    return {"job": job.view() if job else None}


@api.post("/api/figures/{name}")
async def make_figure(name: str, request: Request, title: str = Query(min_length=1, max_length=60)):
    """Makes a character from a sent picture. The character is saved once its figure is made."""
    storyboard.check_name(name)
    if name in library.everything("characters"):
        raise StoryboardError("There is already a character with that name.")
    if jobs.active(f"figure:{name}"):
        raise StoryboardError("That character is already being made.")
    if not figures.installed():
        raise StoryboardError("Making characters from a picture isn't set up. Run bin/setup-pictures.")
    await _keep_upload(request, figures.keep_picture, name, limit=MAX_PICTURE)

    def work(report, stop):
        try:
            figures.make(name, report, stop)
        except BaseException:
            figures.forget(name)
            raise
        library.save("characters", name, {"name": title.strip(), "about": "Made from a picture", "figure": True})

    return jobs.start(
        f"figure:{name}",
        "figure",
        work,
        busy="That character is already being made.",
        dropped=lambda: figures.forget(name),
        title=title.strip(),
    ).view()


@api.post("/api/scans/{name}")
async def make_scan(name: str, request: Request, title: str = Query(min_length=1, max_length=60)):
    """Makes a character from a sent video of a head turning. The character is saved once it is made."""
    storyboard.check_name(name)
    if name in library.everything("characters"):
        raise StoryboardError("There is already a character with that name.")
    if jobs.active(f"figure:{name}"):
        raise StoryboardError("That character is already being made.")
    if not scans.installed():
        raise StoryboardError(
            "Making characters from a video isn't set up. Run bin/setup-pictures, then bin/setup-scanner."
        )
    await _keep_upload(request, scans.keep_video, name)

    def work(report, stop):
        try:
            scans.make(name, report, stop)
        except BaseException:
            scans.forget(name)
            raise
        library.save("characters", name, {"name": title.strip(), "about": "Made from a video", "rigged": True})

    # Named as a figure's job is, so the app finds the character the same way when it is done.
    return jobs.start(
        f"figure:{name}",
        "scan",
        work,
        busy="That character is already being made.",
        dropped=lambda: scans.forget(name),
        title=title.strip(),
    ).view()


@api.get("/api/figures/{name}/{file}")
def figure_file(name: str, file: str):
    """The picture a figure was made from, without its background, and the light copy of its model the app shows."""
    storyboard.check_name(name)
    if file not in ("picture.png", "view.glb") or not (figures.folder_of(name) / file).is_file():
        return JSONResponse({"error": "That file isn't there."}, 404)
    return FileResponse(figures.folder_of(name) / file)


@api.get("/api/projects")
def list_projects():
    found = []
    for name in projects.names():
        try:
            found.append(_summary(name))
        except (ValueError, KeyError, IndexError):
            log.exception("project %s can't be listed", name)
    return sorted(found, key=lambda p: -p["changed"])


@api.get("/api/standings")
def read_standings():
    """Where each video stands. Asked apart from the list, which shows at once."""
    return shelf.standings()


@api.post("/api/projects")
def create_project(new: NewProject):
    folder = projects.create(projects.slug(new.title), new.template, new.title.strip(), new.format)
    return {"name": folder.name}


@api.get("/api/projects/{name}")
def read_project(name: str):
    data, folder = storyboard.read(name)
    return {"storyboard": data, "stills": _ready_stills(name), "heard": _heard(data, folder)}


@api.put("/api/projects/{name}")
def save_project(name: str, data: dict):
    projects.save(name, data)
    return {}


@api.delete("/api/projects/{name}")
def delete_project(name: str):
    if jobs.active(name):
        raise StoryboardError("This video is being made. Stop that first.")
    projects.delete(name)
    return {}


@api.post("/api/projects/{name}/copy")
def copy_project(name: str):
    return _summary(projects.copy(name).name)


@api.get("/api/projects/{name}/stills")
def draw_stills(name: str):
    with pictures:
        board, folder = storyboard.load(name)
        files = produce.stills(board, folder)
    return {shot: f"/media/{name}/stills/{file.name}" for shot, file in files.items()}


@api.get("/api/projects/{name}/places")
def still_places(name: str):
    """Where the characters are in each still, so they can be picked and moved in the picture."""
    return produce.places(storyboard.folder_of(name))


@api.get("/api/projects/{name}/shots/{shot}/text")
def shot_text(name: str, shot: str):
    """The shot's captions and title, to lay over its still."""
    board, folder = storyboard.load(name)
    found = next((s for s in board.shots if s.id == shot), None)
    if not found:
        raise StoryboardError("That shot isn't in this video.")
    out = io.BytesIO()
    produce.text_preview(board, folder, found).save(out, "WEBP", lossless=True, method=1)
    return Response(out.getvalue(), media_type="image/webp", headers={"Cache-Control": "no-store"})


@api.get("/api/projects/{name}/phrases")
def shot_phrases(name: str):
    """The captions as they come up in each shot, for the timeline."""
    return produce.phrases(*storyboard.load(name))


@api.get("/api/projects/{name}/waves/{file}")
def sound_wave(name: str, file: str):
    """The shape of a recording's sound, for the timeline."""
    sound = storyboard.folder_of(name) / "audio" / Path(file).name
    if not sound.is_file():
        return JSONResponse({"error": "That file isn't there."}, 404)
    return media.wave(sound)


async def _keep_upload(request, keep, *about, limit=MAX_UPLOAD):
    """Takes in a sent file, and hands it to the code that keeps it: keep(*about, file)."""
    with tempfile.TemporaryDirectory() as scratch:
        file, size = Path(scratch) / "recording", 0
        with file.open("wb") as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
                    raise StoryboardError(f"That file is over {limit // 1_000_000} MB.")
                out.write(chunk)
        try:
            return await run_in_threadpool(keep, *about, file)
        except RuntimeError as error:
            log.error("recording can't be read: %s", error)
            raise StoryboardError("That file can't be read. Try an MP4, MOV, MP3, M4A or WAV.") from error


@api.post("/api/projects/{name}/shots/{shot}/recording")
async def add_recording(name: str, shot: str, request: Request, face: bool = False):
    keep = projects.add_face if face else projects.add_voice
    return await _keep_upload(request, keep, storyboard.folder_of(name), storyboard.check_name(shot))


@api.post("/api/projects/{name}/music")
async def add_music(name: str, request: Request):
    """A song for under the whole video. It plays once the storyboard names it."""
    return await _keep_upload(request, projects.add_voice, storyboard.folder_of(name), "music")


@api.post("/api/projects/{name}/shots/{shot}/speak")
def speak(name: str, shot: str, wanted: Speak):
    with tempfile.TemporaryDirectory() as scratch:
        return projects.speak(storyboard.folder_of(name), shot, wanted.line, wanted.voice, Path(scratch))


def _video_url(name, file):
    return f"/media/{name}/out/{file.name}?v={int(file.stat().st_mtime)}"


@api.get("/api/videos")
def finished_videos():
    """The drafts and finals of every video, the newest first."""
    return [
        {k: v for k, v in video.items() if k != "file"} | {"url": _video_url(video["name"], video["file"])}
        for video in shelf.finished()
    ]


@api.get("/api/projects/{name}/videos")
def videos(name: str):
    """Each quality's video: where it is, if it is up to date, and how long making it would take."""
    board, folder = storyboard.load(name)
    found = {}
    for quality, usual in (("draft", 0.25), ("final", 1.7)):
        plan, made = produce.plan(board, folder, quality), produce.record(folder, quality)
        file = produce.output(folder, quality)
        found[quality] = {
            "url": _video_url(name, file) if made else None,
            "current": plan["current"],
            "shots": (made or {}).get("shots"),
            "estimate": plan["frames"] * ((made or {}).get("pace") or usual),
        }
    active = jobs.active(name)
    return found | {"job": active.view() if active else None}


@api.post("/api/projects/{name}/videos")
def make_video(name: str, wanted: Render):
    board, folder = storyboard.load(name)

    def work(report, stop):
        produce.video(board, folder, wanted.quality, report=report, stop=stop)

    return jobs.start(name, wanted.quality, work, title=board.title).view()


@api.post("/api/projects/{name}/videos/reveal")
def reveal(name: str, wanted: Render):
    file = produce.output(storyboard.folder_of(name), wanted.quality)
    if not file.is_file():
        raise StoryboardError("That video hasn't been made yet.")
    subprocess.run(["open", "-R", str(file)], check=True)
    return {}


def _job(job_id):
    job = jobs.get(job_id)
    if not job:
        raise StoryboardError("That job is over.")
    return job


@api.get("/api/jobs")
def video_jobs():
    """The videos being made or waiting, and those that couldn't be made."""
    there = projects.names()
    return [job.view() for job in jobs.listed(*shelf.QUALITIES) if job.project in there]


@api.get("/api/jobs/{job_id}")
def read_job(job_id: str):
    return _job(job_id).view()


@api.delete("/api/jobs/{job_id}")
def stop_job(job_id: str):
    jobs.stop(_job(job_id))
    return {}


@api.get("/media/{name}/{part}/{file}")
def media_file(name: str, part: str, file: str):
    path = storyboard.folder_of(name) / MEDIA.get(part, "none") / Path(file).name
    if not path.is_file():
        return JSONResponse({"error": "That file isn't there."}, 404)
    return FileResponse(path)


if APP.is_dir():
    api.mount("/", StaticFiles(directory=APP, html=True))


def serve():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    for leftover in projects.PROJECTS.glob("*/build/clips/*/"):
        shutil.rmtree(leftover)  # frames of a video the last run didn't finish
    uvicorn.run(api, host="127.0.0.1", port=PORT, log_level="warning")
