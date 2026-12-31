"""Long work: one video is drawn at a time, and the app asks how far it is."""

import logging
import threading
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from ..drawing import Stopped

log = logging.getLogger("videostudio")


@dataclass
class Job:
    project: str
    quality: str
    title: str | None = None  # what the person calls the thing being made
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    state: str = "waiting"  # waiting, running, done, failed or stopped
    done: int = 0
    total: int = 0
    stage: str | None = None  # what it is doing now, in words, when the work says
    step: str | None = None  # the part of the whole that stage belongs to, when the work has parts
    left: float | None = None  # seconds to go, when the work can tell
    late: bool = False  # this stage is taking longer than it usually does
    started: float | None = None
    error: str | None = None
    again: bool = False  # it failed for no fault of the person's, so the same try may work
    dropped: Callable[[], None] | None = field(default=None, repr=False)  # clears up if it is stopped before its turn
    stop: threading.Event = field(default_factory=threading.Event, repr=False)

    def view(self):
        left = self.left
        if left is None and self.state == "running" and self.done >= 5:
            left = (time.monotonic() - self.started) / self.done * (self.total - self.done)
        keys = ("id", "project", "quality", "title", "state", "done", "total")
        keys += ("stage", "step", "late", "error", "again")
        return {key: getattr(self, key) for key in keys} | {"secondsLeft": left}


class Jobs:
    def __init__(self):
        self._pool = ThreadPoolExecutor(1)
        self._jobs = {}
        self._lock = threading.Lock()

    def _going(self):
        return (job for job in list(self._jobs.values()) if job.state in ("waiting", "running"))

    def active(self, project):
        return next((job for job in self._going() if job.project == project), None)

    def first(self, *qualities):
        """The first job still going that makes one of these, such as a figure."""
        return next((job for job in self._going() if job.quality in qualities), None)

    def listed(self, *qualities):
        """The jobs making one of these: those still going, in the order they get their turn, and those that
        failed and haven't been tried again."""
        latest = {}
        for job in list(self._jobs.values()):
            if job.quality in qualities:
                latest.pop((job.project, job.quality), None)  # so a new try takes its own place in the line
                latest[job.project, job.quality] = job
        shown = [job for job in latest.values() if job.state in ("waiting", "running", "failed")]
        return sorted(shown, key=lambda job: ("running", "waiting", "failed").index(job.state))

    def get(self, job_id):
        return self._jobs.get(job_id)

    def start(self, project, quality, work, busy="This video is already being made.", dropped=None, title=None):
        """Runs work(report, stop) when its turn comes. A project has one job at a time. dropped() is called
        instead if the job is stopped while it waits.

        One job runs at a time, whatever it makes: each takes all the processor it can get.
        """
        with self._lock:
            if self.active(project):
                raise ValueError(busy)
            job = Job(project, quality, title=title, dropped=dropped)
            self._jobs[job.id] = job
        self._pool.submit(self._run, job, work)
        return job

    def _run(self, job, work):
        with self._lock:
            if job.state == "stopped":
                return
            job.state, job.started = "running", time.monotonic()

        def report(done, total, stage=None, *, step=None, left=None, late=False):
            job.done, job.total, job.stage = done, total, stage
            job.step, job.left, job.late = step or job.step, left, late

        try:
            work(report, job.stop.is_set)
            job.state = "done"
        except Stopped:
            job.state = "stopped"
        except ValueError as error:  # a mistake the person can fix, said plainly
            job.state, job.error = "failed", str(error)
        except Exception:
            log.exception("making %s failed", job.project)
            job.again = True
            job.state, job.error = "failed", f"The {job.quality} couldn't be made. The studio's window has the details."

    def stop(self, job):
        """Stops a job: one that is waiting at once, one that is running as soon as its work hears."""
        with self._lock:
            job.stop.set()
            waiting = job.state == "waiting"
            if waiting:
                job.state = "stopped"
        if waiting and job.dropped:
            job.dropped()

    def stop_all(self):
        for job in list(self._jobs.values()):
            self.stop(job)
