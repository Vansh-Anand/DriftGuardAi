"""
DriftGuard Client

Core client logic for sending traces to a DriftGuard backend.
"""

import warnings
from typing import Optional

try:
    import requests as _requests
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

try:
    import urllib.request as _urllib
    import json as _json
    _HAS_URLLIB = True
except ImportError:
    _HAS_URLLIB = False


class DriftGuard:
    """
    DriftGuard client for logging AI traces.

    Args:
        host (str): Base URL of the DriftGuard backend.
                    Defaults to "http://localhost:8000".
        timeout (int): Request timeout in seconds. Defaults to 10.
        silent (bool): If True, swallows all errors silently.
                       Defaults to True — never break your app.

    Example::

        from driftguard import DriftGuard

        dg = DriftGuard(host="http://localhost:8000")

        dg.log_trace(
            query="What is the return policy?",
            response="Items can be returned within 30 days.",
            model_name="gemini-2.5-flash",
            prompt_version="v3",
            retriever_version="v1"
        )
    """

    def __init__(
        self,
        host: str = "http://localhost:8000",
        timeout: int = 10,
        silent: bool = True,
    ):
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.silent = silent
        self._endpoint = f"{self.host}/ingest-trace"

    def log_trace(
        self,
        query: str,
        response: str,
        model_name: str = "unknown",
        prompt_version: str = "v1",
        retriever_version: str = "v1",
    ) -> Optional[dict]:
        """
        Log a single query-response trace to DriftGuard.

        Args:
            query: The input sent to the LLM.
            response: The LLM's output.
            model_name: Identifier for the model used (e.g. "gemini-2.5-flash").
            prompt_version: Version tag for the prompt template (e.g. "v4").
            retriever_version: Version tag for the retriever/RAG pipeline (e.g. "v2").

        Returns:
            dict with trace_id and status, or None if silent and error occurred.
        """
        payload = {
            "query": query,
            "response": response,
            "model_name": model_name,
            "prompt_version": prompt_version,
            "retriever_version": retriever_version,
        }

        try:
            if _HAS_REQUESTS:
                res = _requests.post(
                    self._endpoint,
                    json=payload,
                    timeout=self.timeout
                )
                res.raise_for_status()
                return res.json()
            elif _HAS_URLLIB:
                data = _json.dumps(payload).encode("utf-8")
                req = _urllib.Request(
                    self._endpoint,
                    data=data,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with _urllib.urlopen(req, timeout=self.timeout) as resp:
                    return _json.loads(resp.read().decode("utf-8"))
            else:
                raise RuntimeError(
                    "No HTTP library available. Install 'requests': pip install requests"
                )
        except Exception as exc:
            if self.silent:
                warnings.warn(
                    f"[DriftGuard] Failed to log trace (silent=True): {exc}",
                    stacklevel=2
                )
                return None
            raise


# Module-level convenience instance (uses default localhost)
_default_client: Optional[DriftGuard] = None


def configure(host: str = "http://localhost:8000", **kwargs):
    """
    Configure the default module-level DriftGuard client.

    Call this once at startup:

        import driftguard
        driftguard.configure(host="http://my-driftguard-server:8000")
    """
    global _default_client
    _default_client = DriftGuard(host=host, **kwargs)


def log_trace(
    query: str,
    response: str,
    model_name: str = "unknown",
    prompt_version: str = "v1",
    retriever_version: str = "v1",
) -> Optional[dict]:
    """
    Module-level shortcut for logging a trace.

    Uses http://localhost:8000 by default.
    Call driftguard.configure(host="...") first to change the target.

    Example::

        from driftguard import log_trace

        log_trace(
            query=user_query,
            response=llm_response,
            model_name="gemini-2.5-flash",
            prompt_version="v4",
            retriever_version="v2"
        )
    """
    global _default_client
    if _default_client is None:
        _default_client = DriftGuard()
    return _default_client.log_trace(
        query=query,
        response=response,
        model_name=model_name,
        prompt_version=prompt_version,
        retriever_version=retriever_version,
    )
