<div align="center">

<img src="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/logo.svg" width="96" height="96" alt="resource-singleflight logo">

# resource-singleflight

**열 곳에서 한꺼번에 물어도, 느린 작업은 한 번만 합니다.**

[English](https://github.com/elfenomenokim/resource-singleflight/blob/main/README.md) · [설치](#설치) · [처음 쓰기](#처음-쓰기) · [참고 문서](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/ko/reference.md)

[![PyPI](https://img.shields.io/pypi/v/resource-singleflight?label=pypi)](https://pypi.org/project/resource-singleflight/)
[![tests](https://github.com/elfenomenokim/resource-singleflight/actions/workflows/tests.yml/badge.svg)](https://github.com/elfenomenokim/resource-singleflight/actions/workflows/tests.yml)
[![license](https://img.shields.io/github/license/elfenomenokim/resource-singleflight)](https://github.com/elfenomenokim/resource-singleflight/blob/main/LICENSE)

</div>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/demo/dark.gif">
    <img src="https://raw.githubusercontent.com/elfenomenokim/resource-singleflight/main/docs/demo/light.gif" width="820" alt="바로 부르면 열 번 읽고, 키 하나로 묶으면 한 번만 읽습니다. 강제로 새로 읽으면 먼저 기다리던 쪽도 새 답을 받습니다.">
  </picture>
</p>

여러 스레드가 같은 순간에 같은 것을 물으면, 느린 조회가 그 수만큼 돌아갑니다. resource-singleflight는 처음 물은 쪽만 일하게 하고, 같은 프로세스의 나머지에게는 그 결과를 나눠 주는 작은 파이썬 라이브러리입니다.

이럴 때 씁니다.

- 여러 요청이 같은 느린 호출을 동시에 돌리는 것을 막을 때
- 받은 답을 몇 초 동안 저장해 두고 다시 묻지 않게 할 때
- 늦게 끝난 옛 답에 덮이지 않고 새로 읽고 싶을 때

## 왜 쓰나

- **함께 물으면 한 번만 일합니다.** 일하는 동안 들어온 호출은 그 결과를 같이 기다립니다.
- **늦게 온 옛 답에 덮이지 않습니다.** 강제로 새로 읽으면 먼저 기다리던 쪽도 새 답을 받습니다.
- **한 곳이 포기해도 나머지는 괜찮습니다.** asyncio 작업 하나가 시간 초과되어도 다른 곳은 답을 받습니다.
- **오류는 나눠 받고, 남기지 않습니다.** 기다리던 모두가 같은 예외를 받고, 다음 호출은 다시 시도합니다.
- **다른 패키지가 필요 없습니다.** 파이썬 3.9 이상, 표준 라이브러리만 씁니다. Linux, macOS, Windows에서 검사합니다.

크기 제한이 있는 캐시 데코레이터나 여러 프로세스에 걸친 잠금이 필요하면 [다른 도구 비교](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/ko/reference.md#다른-도구)를 보세요.

## 설치

```sh
python3 -m venv .venv
.venv/bin/pip install resource-singleflight
```

Windows PowerShell에서는 `py -m venv .venv`, `.venv\Scripts\pip install resource-singleflight` 순서로 설치합니다. uv 프로젝트에서는 `uv add resource-singleflight`면 됩니다.

## 처음 쓰기

**1. 아래 내용을 `refresh.py`로 저장합니다.**

```python
import time
from concurrent.futures import ThreadPoolExecutor

from resource_singleflight import ResourceCoordinator

coordinator = ResourceCoordinator()
reads = []

def slow_read():
    reads.append(1)  # 실제로 읽은 횟수를 셉니다
    time.sleep(0.6)
    return "3 files changed"

with ThreadPoolExecutor(10) as panes:
    answers = list(panes.map(lambda n: coordinator.submit("status", slow_read).result(), range(10)))

print(f"10 panes asked, reads run: {len(reads)}, answers: {sorted(set(answers))}")
```

**2. 실행합니다.** Windows에서는 `.venv\Scripts\python refresh.py`입니다.

```sh
.venv/bin/python refresh.py
```

**3. 결과를 봅니다.** 열 곳이 물었고, 읽기는 한 번입니다.

```text
10 panes asked, reads run: 1, answers: ['3 files changed']
```

**4. 답을 저장하거나 새로 읽어 봅니다.** `refresh.py` 끝에 붙이고 다시 실행합니다.

```python
coordinator.submit("status", slow_read, cache_ttl=5).result()
print(len(reads))  # 2: 읽고, 5초 동안 저장합니다
coordinator.submit("status", slow_read).result()
print(len(reads))  # 2: 읽지 않고 저장한 값을 줍니다
coordinator.submit("status", slow_read, force=True).result()
print(len(reads))  # 3: 새로 읽습니다
```

asyncio 코드에서는 `await asyncio.wrap_future(coordinator.submit("status", slow_read))`로 씁니다.

## 알아 둘 것

- 프로세스 하나 안에서만 됩니다. 프로세스가 둘이면 각자 일합니다.
- 결과는 키만 보고 나눕니다. `("user", user_id)`처럼 결과를 바꾸는 값은 모두 키에 넣으세요.
- 함께 기다린 쪽은 같은 객체를 받습니다. 목록이나 사전은 복사한 뒤에 고치세요.
- 일하는 키마다 스레드가 하나씩 생기고, 개수 제한은 없습니다.
- 돌고 있는 작업은 멈출 수 없습니다. 함수에 시간 제한을 두지 않으면, 멈춘 호출이 그 키를 계속 붙잡습니다.
- 프로그램이 끝날 때 돌던 작업을 기다리지 않습니다. 끝까지 해야 하면 `coordinator.wait_for_idle()`을 먼저 부르세요.
- 함수 안에서 자기 키를 다시 물으면, 자기 자신을 기다리며 끝나지 않습니다.
- 저장한 값은 만료 전까지 이후 모든 호출이 받습니다. `cache_ttl` 없이 불러도 마찬가지입니다.
- 저장한 값을 지우는 `invalidate()`, `clear()`를 부르면, 기다리던 곳은 `CancelledError`를 받습니다. 그것을 피해 새로 읽으려면 `force=True`를 쓰세요.

모든 메서드와 규칙은 [참고 문서](https://github.com/elfenomenokim/resource-singleflight/blob/main/docs/ko/reference.md)에 있습니다.

[변경 기록](https://github.com/elfenomenokim/resource-singleflight/blob/main/CHANGELOG.md) · [기여하기](https://github.com/elfenomenokim/resource-singleflight/blob/main/CONTRIBUTING.md) · [보안](https://github.com/elfenomenokim/resource-singleflight/blob/main/SECURITY.md) · [문제 알리기](https://github.com/elfenomenokim/resource-singleflight/issues/new/choose)

---

같은 일을 여러 번 하던 수고를 덜었다면 [별](https://github.com/elfenomenokim/resource-singleflight) 하나가 다른 사람이 찾는 데 도움이 됩니다.

[MIT 라이선스](https://github.com/elfenomenokim/resource-singleflight/blob/main/LICENSE)
