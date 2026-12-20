"""Long work: one video is drawn at a time, and the app asks how far it is."""

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from ..drawing import Stopped

log = logging.getLogger("videostudio")


@dataclass
class Job:
    project: str
    quality: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    state: str = "waiting"  # waiting, running, done, failed or stopped
    done: int = 0
    total: int = 0
    stage: str | None = None  # what it is doing now, in words, when the work says
    started: float | None = None
    error: str | None = None
    stop: threading.Event = field(default_factory=threading.Event, repr=False)

    def view(self):
        left = None
        if self.state == "running" and self.done >= 5:
            left = (time.monotonic() - self.started) / self.done * (self.total - self.done)
        keys = ("id", "project", "quality", "state", "done", "total", "stage", "error")
        return {key: getattr(self, key) for key in keys} | {"secondsLeft": left}


class Jobs:
    def __init__(self):
        self._pool = ThreadPoolExecutor(1)
        self._jobs = {}
        self._lock = threading.Lock()

    def active(self, project):
        return next(
            (j for j in self._jobs.values() if j.project == project and j.state in ("waiting", "running")), None
        )

    def get(self, job_id):
        return self._jobs.get(job_id)

    def start(self, project, quality, work, busy="This video is already being made."):
        """Runs work(report, stop) when its turn comes. A project has one job at a time.

        One job runs at a time, whatever it makes: each takes all the processor it can get.
        """
        with self._lock:
            if self.active(project):
                raise ValueError(busy)
            job = Job(project, quality)
            self._jobs[job.id] = job
        self._pool.submit(self._run, job, work)
        return job

    def _run(self, job, work):
        if job.stop.is_set():
            job.state = "stopped"
            return
        job.state, job.started = "running", time.monotonic()

        def report(done, total, stage=None):
            job.done, job.total, job.stage = done, total, stage

        try:
            work(report, job.stop.is_set)
            job.state = "done"
        except Stopped:
            job.state = "stopped"
        except ValueError as error:  # a mistake the person can fix, said plainly
            job.state, job.error = "failed", str(error)
        except Exception:
            log.exception("making %s failed", job.project)
            job.state, job.error = "failed", f"The {job.quality} couldn't be made. The studio's window has the details."

    def stop_all(self):
        for job in self._jobs.values():
            job.stop.set()
