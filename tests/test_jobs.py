"""The queue of long work: waiting, stopping, and what a failure says."""

import threading
import time

from videostudio.drawing import Stopped
from videostudio.server.jobs import Jobs


def ended(job):
    for _ in range(200):
        if job.state not in ("waiting", "running"):
            return job.state
        time.sleep(0.01)
    raise AssertionError(f"still {job.state}")


def test_a_waiting_job_stops_at_once_and_clears_up_after_itself():
    jobs, go, cleared, ran = Jobs(), threading.Event(), [], []
    first = jobs.start("a", "figure", lambda report, stop: go.wait(5))
    second = jobs.start("b", "figure", lambda report, stop: ran.append("b"), dropped=lambda: cleared.append("b"))
    jobs.stop(second)
    assert second.state == "stopped" and cleared == ["b"]
    assert jobs.active("b") is None  # the same one can be tried again
    go.set()
    assert ended(first) == "done"
    third = jobs.start("c", "figure", lambda report, stop: None)
    assert ended(third) == "done" and ran == []


def test_a_running_job_hears_the_stop_and_isnt_cleared_twice():
    jobs, cleared, began = Jobs(), [], threading.Event()

    def work(report, stop):
        report(10, 100, "Building", step="build", left=42.0)
        began.set()
        while not stop():
            time.sleep(0.01)
        raise Stopped("Stopped.")

    job = jobs.start("a", "figure", work, dropped=lambda: cleared.append("a"))
    assert began.wait(5)
    view = job.view()
    assert (view["step"], view["secondsLeft"], view["late"]) == ("build", 42.0, False)
    jobs.stop(job)
    assert ended(job) == "stopped" and cleared == []


def test_a_failure_says_whether_the_same_try_may_work():
    def breaks(error):
        def work(report, stop):
            raise error

        return work

    jobs = Jobs()
    fixable = jobs.start("a", "figure", breaks(ValueError("Too small.")))
    assert ended(fixable) == "failed"
    assert (fixable.view()["error"], fixable.view()["again"]) == ("Too small.", False)
    broken = jobs.start("b", "figure", breaks(RuntimeError("Traceback /private/path")))
    assert ended(broken) == "failed"
    assert broken.view()["again"] and "/private" not in broken.view()["error"]


def test_a_page_opened_meanwhile_finds_the_character_being_made():
    jobs, go = Jobs(), threading.Event()
    video = jobs.start("a-video", "draft", lambda report, stop: go.wait(5))
    assert jobs.first("figure", "scan") is None  # a video isn't a character
    figure = jobs.start("figure:otter", "figure", lambda report, stop: None, title="Otter")
    assert jobs.first("figure", "scan") is figure and figure.view()["title"] == "Otter"
    go.set()
    assert (ended(video), ended(figure)) == ("done", "done")
    assert jobs.first("figure", "scan") is None
