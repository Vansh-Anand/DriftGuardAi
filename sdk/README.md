# DriftGuard SDK

Python SDK for [DriftGuard](https://github.com/yourname/driftguard) — AI Behavioral Drift Monitoring.

## Installation

```bash
pip install driftguard-sdk
```

Or directly from source:
```bash
pip install ./sdk
```

## Quick Start

```python
from driftguard import log_trace

# Single call — that's it
log_trace(
    query="What is the hostel fee?",
    response="The hostel fee is ₹45,000 per semester.",
    model_name="gemini-2.5-flash",
    prompt_version="v4",
    retriever_version="v2"
)
```

## Configuration

By default the SDK sends traces to `http://localhost:8000`.

To point at a remote DriftGuard instance:

```python
import driftguard

driftguard.configure(host="http://my-server.com:8000")

# All subsequent log_trace() calls go there
```

Or use the class directly:

```python
from driftguard import DriftGuard

dg = DriftGuard(host="http://my-server.com:8000")
dg.log_trace(query=..., response=..., model_name=...)
```

## Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `query` | str | required | The user's input / question |
| `response` | str | required | The LLM's answer |
| `model_name` | str | `"unknown"` | Model identifier e.g. `"gemini-2.5-flash"` |
| `prompt_version` | str | `"v1"` | Prompt template version tag |
| `retriever_version` | str | `"v1"` | RAG / retriever version tag |

## Silent by Default

The SDK **never crashes your application**. If the DriftGuard backend is unreachable,
it emits a `UserWarning` and returns `None` — your app continues normally.

To raise exceptions instead:

```python
from driftguard import DriftGuard
dg = DriftGuard(silent=False)
```

## Why Track Versions?

DriftGuard uses `prompt_version` and `retriever_version` for **root cause attribution**.
If faithfulness drops after a prompt update, DriftGuard will say:

```
Metric: Faithfulness  |  OLD: 0.92  →  NEW: 0.71
Likely Cause: Prompt Drift (prompt_version changed v1 → v2)
```
