from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Callable, TypeVar

T = TypeVar("T")

_EXECUTOR = ThreadPoolExecutor(max_workers=4)

LLM_TIMEOUT_FALLBACK = (
    "I’m having trouble reaching the model quickly right now.\n\n"
    "Please send:\n\n"
    "1. What you’re trying to do\n"
    "2. The exact command or file involved\n"
    "3. The error message or validation result"
)


def run_with_timeout(fn: Callable[[], T], timeout_sec: int = 12) -> T:
    future = _EXECUTOR.submit(fn)
    return future.result(timeout=timeout_sec)


def run_llm_with_timeout(fn: Callable[[], str], timeout_sec: int = 8) -> str:
    try:
        return run_with_timeout(fn, timeout_sec=timeout_sec)
    except FuturesTimeoutError:
        return LLM_TIMEOUT_FALLBACK
