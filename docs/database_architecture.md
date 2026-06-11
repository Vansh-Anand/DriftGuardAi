# DriftGuard Database Architecture

## Overview
DriftGuard relies on a dual-database strategy depending on the environment context:
- **Development Environment**: SQLite
- **Production Environment**: PostgreSQL

This architecture enables frictionless local development while ensuring robust performance, high concurrency, and advanced JSON/index capabilities in production.

## Why PostgreSQL for Production?
As DriftGuard scales to support enterprise AI Observability workloads, the following constraints make SQLite insufficient:
1. **Concurrent Writes**: SQLite locks the entire database for writes, which bottlenecks high-throughput ingestion from production LLM tracing and real-time evaluation.
2. **Advanced JSON Processing**: Incident forensics and complex causal evidence logs are stored as JSON. PostgreSQL’s `JSONB` native binary storage format allows fast querying and indexing within the document structure.
3. **Advanced Indexing**: DriftGuard leverages PostgreSQL-specific indexing mechanisms (BRIN and GIN) for performance at scale.

## Indexing Strategy

### 1. BRIN Index on `Trace.created_at`
- **Name**: `idx_traces_timestamp_brin`
- **Purpose**: Time-series telemetry scanning.
- **Why BRIN?**: Block Range Indexes (BRIN) are highly optimal for columns where the data is naturally ordered (like timestamps). They consume a fraction of the space of B-Trees and dramatically accelerate time-range queries (e.g., "Give me all traces in the last hour").

### 2. GIN Index on `Incident.evidence`
- **Name**: `idx_incidents_evidence_gin`
- **Purpose**: Fast search across root cause analysis JSON structures.
- **Why GIN?**: Generalized Inverted Indexes (GIN) map keys/values inside the `JSONB` structure back to their rows, allowing for instant filtering of incidents based on specific extracted variables (like finding all incidents where `model_version == "llama-3.3-70b"` inside the JSON payload).

## Scaling Expectations
With this architecture, DriftGuard is equipped to handle:
- Continuous asynchronous streaming of LLM traces.
- Real-time aggregation of Drift Reports and Behavioral DNA via concurrent database sessions.
- Large historical data lakes querying seamlessly via BRIN indices without loading gigabytes of indices into memory.

## Migration Steps (via Alembic)
All structural changes to the database are managed by Alembic.

To apply migrations on a new environment:
```bash
# 1. Ensure DATABASE_URL is set to a PostgreSQL string in .env
# 2. Run the upgrade command:
alembic upgrade head
```

*Note: Migrating existing SQLite development data to a PostgreSQL production instance requires a custom ETL pipeline, as Alembic migrations only instantiate the schema.*
