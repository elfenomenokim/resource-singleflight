<div align="center">

<img src="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/logo.svg" width="96" height="96" alt="resource-singleflight logo">

# resource-singleflight

**Ten callers ask at once. The slow read runs once.**

[한국어](https://github.com/elfenomenokim/resource-singleflight/blob/main/README.ko.md) · [Install](#install) · [First use](#first-use) · [Reference](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/reference.md)

[![PyPI](https://img.shields.io/pypi/v/resource-singleflight?label=pypi)](https://pypi.org/project/resource-singleflight/)
[![tests](https://github.com/elfenomenokim/resource-singleflight/actions/workflows/tests.yml/badge.svg)](https://github.com/elfenomenokim/resource-singleflight/actions/workflows/tests.yml)
[![license](https://img.shields.io/github/license/elfenomenokim/resource-singleflight)](https://github.com/elfenomenokim/resource-singleflight/blob/main/LICENSE)

</div>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/demo/dark.gif">
    <img src="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/demo/light.gif" width="820" alt="Ten direct calls run ten reads. Ten calls through one key run one read. A forced refresh gives the earlier caller the fresh answer too.">
  </picture>
</p>

When several threads need the same slow answer at the same moment, each one usually fetches it again. resource-singleflight is a small Python library that lets the first caller in a process do the work and gives everyone else the same result.

Use it to:

- stop ten threads or requests from running the same slow call together
- keep that answer for a few seconds, so the next caller does not fetch it again
- force a fresh read without an older, slower one overwriting it

## Why use it

- **One run for callers that overlap.** Whoever asks while the work is running waits for that run.
- **A late answer cannot win.** After a forced refresh, earlier callers get the new answer, not the old one.
- **One caller giving up does not spoil it.** A timeout in one asyncio task leaves the others waiting normally.
- **Errors are shared, not kept.** Every waiting caller gets the exception, and the next call tries again.
- **Nothing to pull in.** Python 3.9+, standard library only. CI runs on Linux, macOS and Windows.

A decorator with a size-limited cache, or a lock across processes, needs another tool: see the [comparison](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/reference.md#other-tools).

## Install

```sh
python3 -m venv .venv
.venv/bin/pip install resource-singleflight
```

In Windows PowerShell, install with `py -m venv .venv` and `.venv\Scripts\pip install resource-singleflight`. In a uv project: `uv add resource-singleflight`.

## First use

**1. Put this in `refresh.py`.**

```python
import time
from concurrent.futures import ThreadPoolExecutor

from resource_singleflight import ResourceCoordinator

coordinator = ResourceCoordinator()
reads = []

def slow_read():
    reads.append(1)  # counts the real reads
    time.sleep(0.6)
    return "3 files changed"

with ThreadPoolExecutor(10) as panes:
    answers = list(panes.map(lambda n: coordinator.submit("status", slow_read).result(), range(10)))

print(f"10 panes asked, reads run: {len(reads)}, answers: {sorted(set(answers))}")
```

**2. Run it** (Windows: `.venv\Scripts\python refresh.py`).

```sh
.venv/bin/python refresh.py
```

**3. Read the result.** Ten callers, one read:

```text
10 panes asked, reads run: 1, answers: ['3 files changed']
```

**4. Keep or refresh the answer.** Add this to the end of `refresh.py` and run it again:

```python
coordinator.submit("status", slow_read, cache_ttl=5).result()
print(len(reads))  # 2: read, and kept for 5 seconds
coordinator.submit("status", slow_read).result()
print(len(reads))  # 2: no read, the kept value
coordinator.submit("status", slow_read, force=True).result()
print(len(reads))  # 3: read again
```

In asyncio code, write `await asyncio.wrap_future(coordinator.submit("status", slow_read))`.

## Before you use it

- It works inside one process. Two processes each do the work.
- Callers share by key alone. Put everything that changes the result in the key, such as `("user", user_id)`.
- Every waiting caller gets the same object. Copy a list or dict before you change it.
- Each key in progress gets its own thread, with no upper limit.
- Running work cannot be stopped. Give your function its own timeout, or a stuck call keeps its key busy.
- Python does not wait for running work when your program ends. Call `coordinator.wait_for_idle()` first if it must finish.
- A function that asks for its own key waits for itself and never finishes.
- A kept value is returned to any later call, even one without `cache_ttl`, until it expires.
- `invalidate()` and `clear()` make waiting callers get `CancelledError`. Use `force=True` to refresh without that.

Every method and rule is in the [reference](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/reference.md).

[Changelog](https://github.com/elfenomenokim/resource-singleflight/blob/main/CHANGELOG.md) · [Contributing](https://github.com/elfenomenokim/resource-singleflight/blob/main/CONTRIBUTING.md) · [Security](https://github.com/elfenomenokim/resource-singleflight/blob/main/SECURITY.md) · [Report a problem](https://github.com/elfenomenokim/resource-singleflight/issues/new/choose)

---

If it saved your server some repeated work, a [star](https://github.com/elfenomenokim/resource-singleflight) helps others find it.

[MIT licence](https://github.com/elfenomenokim/resource-singleflight/blob/main/LICENSE)
