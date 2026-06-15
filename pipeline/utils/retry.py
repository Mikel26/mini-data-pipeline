"""Reusable exponential-backoff retry decorator built on tenacity."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

import httpx
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from pipeline.utils.logging import get_logger

log = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

# Transport failures and HTTP error responses are worth retrying for a
# portfolio-scale pipeline hitting public APIs.
RETRYABLE_EXC = (httpx.TransportError, httpx.HTTPStatusError)


def _log_before_sleep(retry_state: RetryCallState) -> None:
    exc = retry_state.outcome.exception() if retry_state.outcome else None
    sleep = retry_state.next_action.sleep if retry_state.next_action else None
    log.warning(
        "retry.attempt",
        attempt=retry_state.attempt_number,
        wait=round(sleep, 2) if sleep is not None else None,
        error=str(exc) if exc else None,
    )


def with_retry(
    max_attempts: int = 3,
    *,
    min_wait: float = 1.0,
    max_wait: float = 10.0,
) -> Callable[[F], F]:
    """Decorate a function that performs HTTP I/O with retry + backoff."""

    def decorator(func: F) -> F:
        wrapped = retry(
            reraise=True,
            stop=stop_after_attempt(max_attempts),
            wait=wait_exponential(multiplier=min_wait, max=max_wait),
            retry=retry_if_exception_type(RETRYABLE_EXC),
            before_sleep=_log_before_sleep,
        )(func)
        return wrapped

    return decorator
