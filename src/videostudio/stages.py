"""Long work in stages: how far along it is, and the programs it runs, which a person can stop."""

import json
import subprocess
import threading
import time

from .drawing import Stopped


class Progress:
    """How far along work is, in percent, from the stages done and the time spent in this one.

    stages: each stage's name, with how the app names it and the seconds it usually takes. timings: a file
    that learns how long each stage takes on this computer, so the next estimate is closer.
    """

    def __init__(self, report, stages, timings):
        self.report, self.stages, self.timings = report, stages, timings
        self.seconds = {stage: usual for stage, (_, usual) in stages.items()}
        if timings.is_file():
            self.seconds |= {k: v for k, v in json.loads(timings.read_text()).items() if k in self.seconds}
        self.total = sum(self.seconds.values())
        self.stage, self.since, self.took = None, time.monotonic(), {}
        self.ticking = threading.Event()

    def __enter__(self):
        def tick():
            while not self.ticking.wait(0.5):
                self.tick()

        threading.Thread(target=tick, daemon=True).start()
        return self

    def __exit__(self, *failed):
        self.ticking.set()

    def enter(self, stage):
        now = time.monotonic()
        if self.stage:
            self.took[self.stage] = now - self.since
        self.stage, self.since = stage, now
        self.tick()

    def finish(self):
        """The last stage is done: learns from the times seen, and says so."""
        self.took[self.stage] = time.monotonic() - self.since
        self.stage = None
        self.timings.parent.mkdir(parents=True, exist_ok=True)
        # Halfway from what it thought to what it saw.
        learned = {k: round((self.seconds[k] + v) / 2, 1) for k, v in self.took.items() if k in self.seconds}
        self.timings.write_text(json.dumps(learned))
        self.report(100, 100, "Done")

    def tick(self):
        if not self.stage:
            return
        done = sum(self.seconds[s] for s in self.took)
        within = min(0.95, (time.monotonic() - self.since) / self.seconds[self.stage])  # never "done" early
        self.report(
            round(100 * (done + within * self.seconds[self.stage]) / self.total), 100, self.stages[self.stage][0]
        )


def run(command, stop, what, on_line=None, **options):
    """Runs a program until it ends, or until stop() says to. A failure names what stopped, with its last lines."""
    lines = []
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **options) as tool:
        for line in tool.stdout:
            lines.append(line)
            if stop():
                tool.kill()
                raise Stopped("Stopped.")
            if on_line:
                on_line(line)
    if tool.returncode:
        raise RuntimeError(f"{what} stopped:\n" + "".join(lines[-15:]))
    return lines
