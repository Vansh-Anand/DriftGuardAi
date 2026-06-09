"""
DriftGuard Python SDK
=====================
Send AI traces to DriftGuard for behavioral drift monitoring.

Usage:
    from driftguard import DriftGuard

    dg = DriftGuard(host="http://localhost:8000")

    dg.log_trace(
        query=user_query,
        response=llm_response,
        model_name="gemini-2.5-flash",
        prompt_version="v4",
        retriever_version="v2"
    )
"""

from .client import DriftGuard, log_trace

__all__ = ["DriftGuard", "log_trace"]
__version__ = "0.1.0"
