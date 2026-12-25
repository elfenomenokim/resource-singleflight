# resource-singleflight reference

[README](https://github.com/elfenomenokim/resource-singleflight/blob/main/README.md) · [한국어](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/ko/reference.md)

```python
from resource_singleflight import ResourceCoordinator, env_flag
```

## ResourceCoordinator

`ResourceCoordinator(thread_name_prefix="singleflight")`. Make one and share it; the library keeps no global instance. Worker threads are named `<prefix>-<key>`.

| Method | What it does |
| --- | --- |
| `submit(key, function, *, cache_ttl=0.0, force=False)` | Returns a `concurrent.futures.Future`. Joins the run in progress for `key`, or returns the kept value, or starts `function` on a new thread. |
| `invalidate(key)` | Drops the kept value and cancels the `Future` of a run in progress. The next `submit` starts again. |
| `clear()` | The same for every key. |
| `wait_for_idle(timeout=None)` | Waits until every worker thread has ended. Returns `False` on timeout. |

`key` is any hashable value. `function` takes no arguments; use a lambda or `functools.partial` to pass some.

## Rules

- **Joining.** While a run is in progress, `submit` returns that run's `Future`. The new call's `function` and `cache_ttl` are ignored.
- **Kept values.** `cache_ttl` comes from the call that started the run. Until it expires, every non-forced call gets the value as an already finished `Future`, a different object each time. Compare results, not objects.
- **Forced and kept.** `force=True` drops the kept value first, and keeps the new one only if that call gives `cache_ttl`.
- **The same object.** Every caller of one run, and every later read of a kept value, gets the same object. Copy it before changing it.
- **Exceptions** reach every caller of that run and are never kept.
- **Cancel.** `future.cancel()` returns `False`, as for any running `Future`, because other callers share it. A caller that stops waiting (`result(timeout=...)`, `asyncio.wait_for`) changes nothing for the others.
- **Force.** `force=True` starts a new run even while one is going. The earlier `Future` receives the new run's result or exception. The old function keeps running, but its result is neither delivered nor kept.
- **invalidate and clear** cancel the `Future` of the run in progress: `result()` raises `CancelledError`, and `wait()` and `as_completed()` see it as done. The function itself keeps running until it returns.
- **Threads.** Each run has its own daemon thread. There is no pool and no upper limit. At exit, Python does not wait for them.

## env_flag

`env_flag(names, *, default=True)` reads an on/off switch from the first of `names` set in the environment. Unset gives `default`. `0`, `false`, `no` and `off` mean off; anything else means on, so a typo does not switch your coordination off.

## Limits

- One process only.
- A run that never returns keeps its key busy. `invalidate` frees the key, not the thread.
- A function that submits its own key and waits for it never finishes.
- The cache is an in-memory dictionary with no size limit; an expired value is removed when its key is asked again. Nothing is saved to disk.
- Only calls that overlap share a run. Without `cache_ttl`, a call made after the run ended starts another.

## Numbers

Measured on 2026-11-19 on macOS arm64 (M5 Pro) with Python 3.12.8, by `docs/bench/coalesce.py`.

| What | Result |
| --- | --- |
| 50 threads asking one key, one 20 ms job | 1 run, 4.6 ms in total |
| Asking for a kept value | 3.3 µs per call |

## Other tools

| Need | Better fit |
| --- | --- |
| The same in Go | [golang.org/x/sync/singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight) |
| A decorator with a size-limited cache | [cachetools](https://cachetools.readthedocs.io/en/stable/) `cached(..., condition=...)` |
| Coroutines or gevent without worker threads | [singleflight](https://pypi.org/project/singleflight/) |
| Plain caching with no overlapping calls | `functools.lru_cache` |
| One run across processes or machines | a lock in a database or Redis |
