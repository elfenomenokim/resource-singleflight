# resource-singleflight 참고 문서

[README](https://github.com/elfenomenokim/resource-singleflight/blob/main/README.ko.md) · [English](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/reference.md)

```python
from resource_singleflight import ResourceCoordinator, env_flag
```

## ResourceCoordinator

`ResourceCoordinator(thread_name_prefix="singleflight")`. 하나를 만들어 함께 씁니다. 라이브러리가 따로 전역 객체를 두지는 않습니다. 작업 스레드 이름은 `<prefix>-<key>`입니다.

| 메서드 | 하는 일 |
| --- | --- |
| `submit(key, function, *, cache_ttl=0.0, force=False)` | `concurrent.futures.Future`를 돌려줍니다. `key`로 돌고 있는 작업에 함께하거나, 저장한 값을 주거나, 새 스레드에서 `function`을 시작합니다. |
| `invalidate(key)` | 저장한 값을 버리고, 돌고 있는 작업의 `Future`를 취소합니다. 다음 `submit`은 새로 시작합니다. |
| `clear()` | 모든 키에 같은 일을 합니다. |
| `wait_for_idle(timeout=None)` | 모든 작업 스레드가 끝날 때까지 기다립니다. 시간이 넘으면 `False`입니다. |

`key`는 해시할 수 있는 값이면 됩니다. `function`은 인자를 받지 않습니다. 값을 넘기려면 lambda나 `functools.partial`을 쓰세요.

## 규칙

- **함께 기다리기.** 작업이 도는 동안 `submit`은 그 작업의 `Future`를 줍니다. 새 호출의 `function`과 `cache_ttl`은 쓰지 않습니다.
- **저장한 값.** `cache_ttl`은 작업을 시작한 호출의 것을 씁니다. 만료 전까지 강제가 아닌 호출은 모두 그 값을 이미 끝난 `Future`로 받습니다. 객체는 매번 다르니, 객체가 아니라 결과를 비교하세요.
- **강제와 저장.** `force=True`는 저장한 값을 먼저 버립니다. 새 값은 그 호출에 `cache_ttl`을 줄 때만 저장합니다.
- **같은 객체.** 한 작업을 기다린 모두와, 저장한 값을 나중에 읽는 호출은 같은 객체를 받습니다. 고치기 전에 복사하세요.
- **예외**는 그 작업을 기다리던 모두에게 가고, 남기지 않습니다.
- **취소.** 다른 호출과 함께 쓰는 것이라, 돌고 있는 `Future`처럼 `future.cancel()`은 `False`를 돌려줍니다. 한 곳이 기다리기를 그만둬도(`result(timeout=...)`, `asyncio.wait_for`) 다른 곳에는 영향이 없습니다.
- **강제 새로 읽기.** `force=True`는 작업이 돌고 있어도 새로 시작합니다. 앞서 나간 `Future`는 새 작업의 결과나 예외를 받습니다. 옛 함수는 계속 돌지만, 그 결과는 전달하지도 저장하지도 않습니다.
- **invalidate와 clear**는 돌고 있는 작업의 `Future`를 취소합니다. `result()`는 `CancelledError`를 내고, `wait()`와 `as_completed()`는 끝난 것으로 봅니다. 함수 자체는 돌아올 때까지 계속 돕니다.
- **스레드.** 작업마다 데몬 스레드를 하나 씁니다. 풀도 개수 제한도 없습니다. 프로그램이 끝날 때 파이썬은 이 스레드를 기다리지 않습니다.

## env_flag

`env_flag(names, *, default=True)`는 `names` 가운데 처음 설정된 환경 변수로 켜고 끕니다. 설정이 없으면 `default`입니다. `0`, `false`, `no`, `off`는 끔이고 나머지는 켬입니다. 오타 하나로 기능이 꺼지지 않습니다.

## 한계

- 프로세스 하나 안에서만 됩니다.
- 돌아오지 않는 작업은 그 키를 계속 붙잡습니다. `invalidate`는 키를 풀 뿐 스레드를 멈추지 못합니다.
- 함수 안에서 자기 키를 다시 제출하고 기다리면 끝나지 않습니다.
- 캐시는 크기 제한이 없는 메모리 사전입니다. 만료된 값은 같은 키를 다시 물을 때 지워지고, 디스크에는 저장하지 않습니다.
- 시간이 겹치는 호출만 작업을 함께 씁니다. `cache_ttl`이 없으면, 작업이 끝난 뒤의 호출은 다시 시작합니다.

## 잰 값

2026-11-19, macOS arm64(M5 Pro), Python 3.12.8에서 `docs/bench/coalesce.py`로 쟀습니다.

| 항목 | 결과 |
| --- | --- |
| 스레드 50개가 키 하나를 요청, 작업 20ms | 작업 1번, 전체 4.6ms |
| 저장한 값 요청 | 한 번에 3.3µs |

## 다른 도구

| 필요한 것 | 더 맞는 도구 |
| --- | --- |
| Go에서 같은 일 | [golang.org/x/sync/singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight) |
| 크기 제한이 있는 캐시 데코레이터 | [cachetools](https://cachetools.readthedocs.io/en/stable/)의 `cached(..., condition=...)` |
| 작업 스레드 없이 코루틴이나 gevent로 | [singleflight](https://pypi.org/project/singleflight/) |
| 호출이 겹치지 않는 단순 캐시 | `functools.lru_cache` |
| 여러 프로세스나 컴퓨터에서 한 번만 | 데이터베이스나 Redis의 잠금 |
