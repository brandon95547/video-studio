"""Long work in stages: how far along it is, and the programs it runs, which a person can stop."""

import json
import subprocess
import threading
import time

from .drawing import Stopped

GIVING_WAY = ["/usr/bin/nice", "-n", "10"]  # the Mac, and the app, go first when the processor is busy
LATE = 1.5  # times its usual length a stage may take before the app says it is slower than usual


class Progress:
    """How far along work is, in percent, from the stages done and the time spent in this one.

    stages: each stage's name, with how the app names it, the seconds it usually takes, and the step of the
    whole it belongs to ("build" or "finish"). timings: a file that learns how long each stage takes on this
    computer, so the next estimate is closer.
    """

    def __init__(self, report, stages, timings):
        self.report, self.stages, self.timings = report, stages, timings
        self.seconds = {stage: usual for stage, (_, usual, _) in stages.items()}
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
        usual, spent = self.seconds[self.stage], time.monotonic() - self.since
        done += min(0.95 * usual, spent)  # never "done" early
        label, _, step = self.stages[self.stage]
        late = spent > LATE * usual + 5
        self.report(round(100 * done / self.total), 100, label, step=step, left=self.total - done, late=late)


def run(command, stop, what, on_line=None, **options):
    """Runs a program behind everything else on the Mac, until it ends or until stop() says to. A failure names
    what stopped, with its last lines."""
    lines, over = [], threading.Event()
    with subprocess.Popen(
        [*GIVING_WAY, *command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **options
    ) as tool:

        def watch():  # apart from the reading below: a program can work for a minute without a word
            while not over.wait(0.2):
                if stop():
                    tool.kill()
                    return

        threading.Thread(target=watch, daemon=True).start()
        try:
            for line in tool.stdout:
                lines.append(line)
                if on_line:
                    on_line(line)
            tool.wait()
        finally:
            over.set()
    if stop():
        raise Stopped("Stopped.")
    if tool.returncode:
        raise RuntimeError(f"{what} stopped:\n" + "".join(lines[-15:]))
    return lines
