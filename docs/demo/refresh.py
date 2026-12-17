#!/usr/bin/env python3
"""Ten panes refresh the same resource at once, without and with the coordinator.

Run from the repository root: python3 docs/demo/refresh.py
"""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from resource_singleflight import ResourceCoordinator

PANES = 10
reads = []


def slow_read():
    reads.append(1)
    time.sleep(0.6)
    return "3 files changed"


def refresh(ask):
    reads.clear()
    answers = [None] * PANES
    begin = threading.Barrier(PANES)

    def pane(number):
        begin.wait()
        answers[number] = ask()

    threads = [threading.Thread(target=pane, args=(number,)) for number in range(PANES)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return f"{PANES} panes asked  reads run: {len(reads):<2}  answers: {sorted(set(answers))}"


coordinator = ResourceCoordinator()
print("direct calls ", refresh(slow_read), flush=True)
print("one key      ", refresh(lambda: coordinator.submit("status", slow_read).result()), flush=True)

old = coordinator.submit("status", lambda: time.sleep(0.5) or "stale")
new = coordinator.submit("status", lambda: "fresh", force=True)
print("forced       ", f"replacement: {new.result()}  earlier Future: {old.result()}")
coordinator.wait_for_idle(2)
