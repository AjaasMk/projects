"""Langfuse tracing: off by default, on only when keys are present."""

from __future__ import annotations

import os
from contextlib import AbstractContextManager, nullcontext
from typing import NamedTuple

from dotenv import load_dotenv
from loguru import logger

load_dotenv(override=True)

_instrumented = False


class TracingStatus(NamedTuple):
    enabled: bool
    detail: str


def configure_tracing() -> TracingStatus:
    global _instrumented

    public_key = (os.getenv("LANGFUSE_PUBLIC_KEY") or "").strip()
    secret_key = (os.getenv("LANGFUSE_SECRET_KEY") or "").strip()

    if not public_key or not secret_key:
        return TracingStatus(
            False, "LANGFUSE_PUBLIC_KEY/LANGFUSE_SECRET_KEY not set, tracing stays off"
        )

    if not _instrumented:
        from opentelemetry.instrumentation.anthropic import AnthropicInstrumentor

        AnthropicInstrumentor().instrument()
        _instrumented = True

    from langfuse import get_client

    client = get_client()
    try:
        if not client.auth_check():
            return TracingStatus(False, "Langfuse auth_check() failed, check your keys/host")
    except Exception as exc:
        return TracingStatus(False, f"Langfuse auth_check() raised {type(exc).__name__}: {exc}")

    host = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")
    return TracingStatus(True, f"tracing to {host}")


def session_scope(session_id: str, *, enabled: bool) -> AbstractContextManager[None]:
    if not enabled:
        return nullcontext()

    from langfuse import propagate_attributes

    return propagate_attributes(session_id=session_id)


def flush_tracing() -> None:
    if not _instrumented:
        return
    try:
        from langfuse import get_client

        get_client().flush()
    except Exception as exc:
        logger.warning(f"Langfuse flush failed: {type(exc).__name__}: {exc}")
