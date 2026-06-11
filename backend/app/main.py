from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timezone
import uuid
import json

from app.database.connection import engine, Base, SessionLocal
from app.models import models
from sqlalchemy import func
from app.services.embedding_service import generate_embedding
from app.services.vector_service import store_trace_vector, search_similar_traces
from app.services.cluster_service import generate_clusters, build_benchmarks
from app.services.evaluation_service import evaluate_benchmarks, get_evaluation_results
from app.services.behavioral_dna_service import get_dna_profiles
from app.services.drift_detection_service import get_drift_reports
from app.services.root_cause_service import get_root_causes
from app.services.recommendation_service import get_recommendations
from app.services.chat_service import ask_gemini

class TraceInput(BaseModel):
    query: str
    response: str
    model_name: str = "gpt-4"

class IngestTraceInput(BaseModel):
    query: str
    response: str
    model_name: str = "gemini-2.0-flash"
    prompt_version: str = "v1"
    retriever_version: str = "v1"

class ChatInput(BaseModel):
    query: str
    model: str = "llama-3.3-70b-versatile"
    prompt_version: str = "v1"

class AnalyzeDriftInput(BaseModel):
    query: str
    baseline_model: str = "llama-3.3-70b-versatile"
    candidate_model: str = "llama-3.1-8b-instant"
    baseline_provider: str = None
    candidate_provider: str = None
    baseline_prompt: str = "v3"
    candidate_prompt: str = "v1"
    baseline_response: str = None
    source_trace_id: str = None
    parameter_changed: bool = False
    temperature_changed: bool = False
    system_prompt_changed: bool = False

# Create database tables is handled by Alembic

app = FastAPI(title="DriftGuard AI API")

# Configure CORS so our React frontend can access the endpoints
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
def shutdown_event():
    try:
        from app.services.vector_service import close_qdrant
        close_qdrant()
    except Exception as e:
        print(f"Error closing qdrant client: {e}")

@app.get("/")
def root():
    return {"message": "DriftGuard API Running"}

@app.get("/health")
def get_health():
    # Fetch actual health metrics
    from app.services.evaluation_service import get_evaluation_results
    eval_res = get_evaluation_results()
    
    db = SessionLocal()
    traces_count = db.query(models.Trace).count()
    from app.models.models import Cluster, DriftReport
    clusters_count = db.query(Cluster).filter(Cluster.is_outlier == False).count()
    drift_count = db.query(DriftReport).filter(DriftReport.severity == "HIGH").count()
    db.close()
    
    return {
        "health_score": eval_res.get("health_score", 0),
        "total_traces": traces_count,
        "clusters_found": clusters_count,
        "drift_alerts": drift_count
    }

@app.get("/system/database-status")
def get_db_health():
    db = SessionLocal()
    from sqlalchemy import text
    try:
        # Check connection
        db.execute(text("SELECT 1")).scalar()
        connection_status = "Connected"
        
        # Dialect
        dialect = engine.dialect.name
        
        db_size_mb = 0.0
        index_health = "Not Evaluated"
        db_name = str(engine.url.database) if engine.url.database else "Unknown"
        
        if dialect == "postgresql":
            # PostgreSQL specific logic
            try:
                # Need to run in separate transactions or single query without failing
                size_res = db.execute(text("SELECT pg_database_size(current_database())")).scalar()
                db_size_mb = round(size_res / (1024 * 1024), 2) if size_res else 0.0
                
                # Check if our specific indexes exist
                indexes = db.execute(text("""
                    SELECT indexname 
                    FROM pg_indexes 
                    WHERE tablename IN ('traces', 'incidents')
                """)).fetchall()
                index_names = [idx[0] for idx in indexes]
                
                if 'idx_traces_timestamp_brin' in index_names and 'idx_incidents_evidence_gin' in index_names:
                    index_health = "Production (GIN + BRIN)"
                else:
                    index_health = "Degraded (Missing Production Indexes)"
                    
            except Exception as e:
                db_size_mb = 0.0
                index_health = "Error checking indexes"
                print(f"PG specific check failed: {e}")
            engine_name = "PostgreSQL"
        elif dialect == "sqlite":
            import os
            try:
                db_path = engine.url.database
                if db_path and os.path.exists(db_path):
                    size_bytes = os.path.getsize(db_path)
                    db_size_mb = round(size_bytes / (1024 * 1024), 2)
                index_health = "Development (SQLite - No GIN/BRIN)"
            except Exception:
                db_size_mb = 0.0
            engine_name = "SQLite"
        else:
            engine_name = dialect
        
        return {
            "engine": engine_name,
            "database_name": db_name,
            "index_health": index_health,
            "database_size_mb": db_size_mb,
            "status": connection_status
        }
    except Exception as e:
        return {
            "engine": "Unknown",
            "database_name": "Unknown",
            "index_health": "Error",
            "database_size_mb": 0.0,
            "status": "Disconnected"
        }
    finally:
        db.close()

@app.get("/traces")
def get_traces():
    db = SessionLocal()
    traces = db.query(models.Trace).order_by(models.Trace.created_at.desc()).limit(100).all()
    results = []
    for t in traces:
        results.append({
            "id": t.id,
            "query": t.query,
            "response": t.response,
            "timestamp": t.created_at.isoformat() if t.created_at else None,
            "model_name": t.model_name,
            "prompt_version": getattr(t, 'prompt_version', 'v1')
        })
    db.close()
    return results

@app.get("/benchmarks")
def get_benchmarks():
    db = SessionLocal()
    from app.models.models import Benchmark, Cluster
    benchmarks = db.query(Benchmark).all()
    results = []
    for b in benchmarks:
        trace = db.query(models.Trace).filter(models.Trace.id == b.trace_id).first()
        cluster = db.query(Cluster).filter(Cluster.id == b.cluster_id).first()
        if trace and cluster:
            results.append({
                "id": b.id,
                "cluster_name": cluster.name,
                "query": trace.query,
                "response": trace.response,
                "model_name": trace.model_name
            })
    db.close()
    return {"benchmarks": results}


@app.post("/embed-trace")
def embed_trace(trace: TraceInput):
    query_emb = generate_embedding(trace.query)
    response_emb = generate_embedding(trace.response)
    
    metadata = {
        "trace_id": str(uuid.uuid4()),
        "query": trace.query,
        "response": trace.response,
        "model_name": trace.model_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "response_length": len(trace.response)
    }
    
    point_id = store_trace_vector(query_emb, response_emb, metadata)
    return {"message": "Trace embedded and stored", "point_id": point_id}

@app.post("/ingest-trace")
def ingest_trace(trace: IngestTraceInput):
    """
    One-shot endpoint: saves trace to Postgres AND embeds it in Qdrant.
    Used by the DriftGuard SDK and any external application.
    """
    # 1. Persist to Postgres
    from app.providers.factory import get_settings
    settings = get_settings()
    
    db = SessionLocal()
    db_trace = models.Trace(
        query=trace.query,
        response=trace.response,
        model_name=trace.model_name,
        provider_name=settings.active_provider,
        prompt_version=trace.prompt_version,
        retriever_version=trace.retriever_version
    )
    db.add(db_trace)
    db.commit()
    db.refresh(db_trace)
    trace_id = db_trace.id
    db.close()

    # 2. Generate embeddings
    query_emb = generate_embedding(trace.query)
    response_emb = generate_embedding(trace.response)

    # 3. Store in Qdrant with full metadata
    metadata = {
        "trace_id": str(trace_id),
        "query": trace.query,
        "response": trace.response,
        "model_name": trace.model_name,
        "provider_name": settings.active_provider,
        "prompt_version": trace.prompt_version,
        "retriever_version": trace.retriever_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "response_length": len(trace.response)
    }
    point_id = store_trace_vector(query_emb, response_emb, metadata)

    return {
        "status": "ok",
        "trace_id": trace_id,
        "qdrant_point_id": point_id,
        "message": "Trace saved to Postgres and indexed in Qdrant"
    }

@app.get("/similar-traces")
def get_similar_traces(query: str):
    query_emb = generate_embedding(query)
    results = search_similar_traces(query_emb, limit=5)
    return {"results": results}

@app.get("/clusters")
def get_clusters():
    db = SessionLocal()
    from app.models.models import Cluster, ClusterDrift
    clusters_db = db.query(Cluster).all()
    results = []
    for c in clusters_db:
        drift = db.query(ClusterDrift).filter(ClusterDrift.category == c.name).first()
        results.append({
            "id": c.id,
            "name": c.name,
            "representative_query": c.representative_query,
            "is_outlier": c.is_outlier,
            "size": c.size,
            "points": c.points or [],
            "avg_drift": drift.avg_drift if drift else 0.0,
            "status": drift.status if drift else "Unknown"
        })
    db.close()
    return {"clusters": results}

@app.post("/clusters/generate")
def generate_clusters_endpoint():
    clusters = generate_clusters()
    return {"clusters": clusters}

@app.get("/clusters/debug")
def get_clusters_debug():
    db = SessionLocal()
    from app.models.models import Cluster, Trace
    cluster_count = db.query(Cluster).filter(Cluster.is_outlier == False).count()
    
    outlier = db.query(Cluster).filter(Cluster.is_outlier == True).first()
    noise_points = outlier.size if outlier else 0
    
    largest = db.query(Cluster).filter(Cluster.is_outlier == False).order_by(Cluster.size.desc()).first()
    largest_cluster = largest.name if largest else "None"
    
    trace_count = db.query(Trace).count()
    db.close()
    
    return {
        "cluster_count": cluster_count,
        "noise_points": noise_points,
        "largest_cluster": largest_cluster,
        "trace_count": trace_count,
        "last_cluster_run": "See traces/clusters table"
    }

@app.post("/generate-benchmark")
def generate_benchmark():
    result = build_benchmarks()
    return result

@app.post("/run-evaluation")
def run_evaluation():
    return evaluate_benchmarks()

@app.get("/evaluation-results")
def fetch_evaluation_results():
    return get_evaluation_results()

@app.get("/behavioral-dna")
def fetch_behavioral_dna():
    return get_dna_profiles()

@app.get("/drift-reports")
def fetch_drift_reports():
    db = SessionLocal()
    drifts = db.query(models.DriftResult).order_by(models.DriftResult.created_at.desc()).limit(50).all()
    results = []
    for d in drifts:
        results.append({
            "id": d.id,
            "query": d.query,
            "baseline_model": d.baseline_model,
            "candidate_model": d.candidate_model,
            "baseline_prompt": d.baseline_prompt,
            "candidate_prompt": d.candidate_prompt,
            "similarity": d.similarity,
            "drift_score": d.drift_score,
            "status": d.status,
            "root_cause": d.root_cause,
            "confidence": d.confidence,
            "evidence": d.evidence,
            "timestamp": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else "Unknown",
            "training_mode": d.training_mode,
            "real_sample_count": d.real_sample_count,
            "model_version": d.model_version
        })
    db.close()
    return {"reports": results}

@app.get("/root-causes")
def fetch_root_causes():
    # Return the exact same DriftResult data, frontend will render it differently
    return fetch_drift_reports()

@app.get("/recommendations")
def fetch_recommendations():
    db = SessionLocal()
    drifts = db.query(models.DriftResult).filter(models.DriftResult.drift_score >= 20).order_by(models.DriftResult.created_at.desc()).limit(50).all()
    results = []
    for d in drifts:
        results.append({
            "id": d.id,
            "root_cause": d.root_cause,
            "baseline_model": d.baseline_model,
            "candidate_model": d.candidate_model,
            "baseline_prompt": d.baseline_prompt,
            "candidate_prompt": d.candidate_prompt,
            "actionable_fix": d.recommendation,
            "expected_impact": d.expected_impact,
            "timestamp": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else "Unknown"
        })
    db.close()
    return {"recommendations": results}

@app.post("/pipeline/run")
def run_full_pipeline():
    """
    Executes the entire DriftGuard pipeline in sequence:
    Clusters -> Benchmarks -> Evaluations -> Behavioral DNA -> Drift Detection -> Root Cause -> Recommendations
    Note: Embedding traces happens independently as traces arrive, but we trigger the analytics here.
    """
    from app.services.cluster_service import generate_clusters, build_benchmarks
    from app.services.evaluation_service import evaluate_benchmarks
    from app.services.drift_detection_service import detect_drift
    from app.services.root_cause_service import analyze_root_causes
    from app.services.recommendation_service import generate_recommendations
    
    # 1. Generate Clusters from existing traces
    clusters = generate_clusters()
    
    # 2. Build Benchmarks from those clusters
    benchmarks_res = build_benchmarks()
    
    # 3. Evaluate the benchmarks (This implicitly updates Behavioral DNA)
    evals_res = evaluate_benchmarks()
    
    # 4. Detect Drift based on new Behavioral DNA
    drifts = detect_drift()
    
    # 5. Analyze Root Causes for any new drift
    causes_res = analyze_root_causes()
    
    # 6. Generate Recommendations for the root causes
    recs_res = generate_recommendations()
    
    return {
        "status": "success",
        "clusters_generated": len(clusters),
        "benchmarks_created": benchmarks_res.get("benchmarks_created", 0),
        "evaluations_run": evals_res.get("evaluations_run", 0),
        "drifts_detected": len(drifts),
        "root_causes_analyzed": causes_res,
        "recommendations_generated": recs_res
    }

@app.post("/chat")
def chat(data: ChatInput):
    answer = ask_gemini(data.query, data.model, data.prompt_version)

    # 1. Persist to Postgres (SQLite)
    from app.providers.factory import get_settings
    settings = get_settings()

    db = SessionLocal()
    db_trace = models.Trace(
        query=data.query,
        response=answer,
        model_name=data.model,
        provider_name=settings.active_provider,
        prompt_version=data.prompt_version,
        retriever_version="v1"
    )
    db.add(db_trace)
    db.commit()
    db.refresh(db_trace)
    trace_id = db_trace.id
    db.close()

    # 2. Generate embeddings
    query_emb = generate_embedding(data.query)
    response_emb = generate_embedding(answer)

    # 3. Store in Qdrant with metadata
    metadata = {
        "trace_id": str(trace_id),
        "query": data.query,
        "response": answer,
        "model_name": data.model,
        "prompt_version": data.prompt_version,
        "retriever_version": "v1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "response_length": len(answer)
    }
    
    store_trace_vector(query_emb, response_emb, metadata)

    return {
        "query": data.query,
        "response": answer
    }

import numpy as np

def cosine_similarity(vec1, vec2):
    dot = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)

@app.post("/analyze-drift")
@app.post("/run-experiment")
def analyze_drift(data: AnalyzeDriftInput, background_tasks: BackgroundTasks = None):
    # Step 2: Generate Two Responses Internally
    if data.baseline_response:
        baseline_response = data.baseline_response
    else:
        baseline_response = ask_gemini(
            query=data.query,
            model=data.baseline_model,
            prompt_version=data.baseline_prompt
        )
    
    candidate_response = ask_gemini(
        query=data.query,
        model=data.candidate_model,
        prompt_version=data.candidate_prompt
    )
    
    # Step 3: Compute Embeddings
    embedding_A = generate_embedding(baseline_response)
    embedding_B = generate_embedding(candidate_response)
    
    # Step 4: Cosine Similarity
    sim = cosine_similarity(embedding_A, embedding_B)
    
    # Step 6: Detect Drift using Semantic Quality Scoring
    from app.services.drift_scoring_service import semantic_drift_score, compute_configuration_drift_score
    scores = semantic_drift_score(
        baseline_response, 
        candidate_response, 
        float(sim), 
        data.baseline_provider, 
        data.candidate_provider,
        data.baseline_model,
        data.candidate_model
    )
    
    drift_score = scores["final_drift_score"]
    contradiction_score = scores["contradiction_score"]
    judge_score = scores["judge_score"]
    disagreement_score = scores.get("disagreement_score")
    judge_provider = scores.get("judge_provider")
    judge_model = scores.get("judge_model")
    chunk_count = scores.get("chunk_count", 1)
    max_contradiction = scores.get("max_contradiction")
    mean_contradiction = scores.get("mean_contradiction")
    is_truncated = scores.get("is_truncated", False)
    
    configuration_drift_score = compute_configuration_drift_score(
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_provider=data.baseline_provider,
        candidate_provider=data.candidate_provider,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        parameter_changed=data.parameter_changed,
        temperature_changed=data.temperature_changed,
        system_prompt_changed=data.system_prompt_changed
    )
    
    status = scores.get("status", "OK")
    if status == "OK":
        if drift_score < 20:
            status = "LOW_DRIFT"
        elif drift_score < 40:
            status = "MEDIUM_DRIFT"
        else:
            status = "HIGH_DRIFT"
        
    # Categorize trace by keyword rules
    ql = data.query.lower()
    if "password" in ql:
        category = "authentication"
    elif "refund" in ql or "fee" in ql:
        category = "payments"
    elif "admission" in ql:
        category = "admissions"
    else:
        category = "general"
        
    # Deterministic Root Cause Engine -> ML Root Cause Engine
    from app.services.root_cause_engine import determine_root_cause
    from app.services.drift_scoring_service import bootstrap_drift_ci, get_cluster_threshold
    import json
    from datetime import datetime, timedelta, timezone
    
    # We pass the category as cluster_id (using a simple hash for ML)
    cluster_id = abs(hash(category)) % 10
    
    rca_result = determine_root_cause(
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        cluster_id=cluster_id,
        drift_score=drift_score,
        contradiction_score=contradiction_score,
        judge_score=judge_score,
        baseline_response=baseline_response,
        candidate_response=candidate_response
    )

    db = SessionLocal()
    
    # Get historical drift scores for this category (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    historical_drifts = db.query(models.DriftResult.drift_score).filter(
        models.DriftResult.category == category,
        models.DriftResult.created_at >= thirty_days_ago
    ).all()
    historical_scores = [d[0] for d in historical_drifts] + [drift_score]
    
    ci_stats = bootstrap_drift_ci(historical_scores)
    sample_count = ci_stats["sample_count"]
    ci_lower = ci_stats["ci_lower"]
    
    cluster_threshold_data = get_cluster_threshold(category, historical_scores)
    dynamic_threshold = cluster_threshold_data["threshold"]
    
    # Determine the status overriding static threshold logic, but preserve AMBIGUOUS_DRIFT
    if scores.get("status") == "AMBIGUOUS_DRIFT":
        status = "AMBIGUOUS_DRIFT"
    else:
        if drift_score > dynamic_threshold:
            status = "HIGH_DRIFT"
        elif drift_score > (dynamic_threshold * 0.75):
            status = "MEDIUM_DRIFT"
        else:
            status = "LOW_DRIFT"

    if sample_count < 30:
        # Confidence penalty for insufficient sample
        if "confidence" in rca_result and rca_result["confidence"] is not None:
            rca_result["confidence"] = round(rca_result["confidence"] * 0.8, 2)
        
        # Add warning
        warning_msg = "LOW_SAMPLE_CONFIDENCE: Less than 30 experiments"
        if isinstance(rca_result.get("evidence"), list):
            rca_result["evidence"].append(warning_msg)
        elif isinstance(rca_result.get("evidence"), dict):
            rca_result["evidence"]["warning"] = warning_msg
        elif isinstance(rca_result.get("evidence"), str):
            rca_result["evidence"] += f" | {warning_msg}"

    # Step 7: Store Results
    from app.providers.factory import get_settings
    settings = get_settings()
    
    result_record = models.DriftResult(
        query=data.query,
        category=category,
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_provider=data.baseline_provider,
        candidate_provider=data.candidate_provider,
        provider_name=settings.active_provider,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        similarity=float(sim),
        contradiction_score=contradiction_score,
        judge_score=judge_score,
        drift_score=drift_score,
        configuration_drift_score=configuration_drift_score,
        status=status,
        root_cause=rca_result["root_cause"],
        confidence=rca_result["confidence"],
        evidence=json.dumps(rca_result["evidence"]),
        disagreement_score=disagreement_score,
        judge_provider=judge_provider,
        judge_model=judge_model,
        recommendation=rca_result["recommendation"],
        expected_impact=rca_result["expected_impact"],
        training_mode=rca_result.get("training_mode"),
        real_sample_count=rca_result.get("real_sample_count"),
        model_version=rca_result.get("model_version"),
        chunk_count=chunk_count,
        max_contradiction=max_contradiction,
        mean_contradiction=mean_contradiction,
        is_truncated=is_truncated
    )
    db.add(result_record)
    db.commit()
    db.refresh(result_record)
    
    # Incident Logic
    incident_id = None
    if status == "HIGH_DRIFT":
        incident_count = db.query(models.Incident).count()
        inc_id = f"INC-{incident_count + 1:03d}"
        new_incident = models.Incident(
            id=inc_id,
            drift_result_id=result_record.id,
            query=data.query,
            baseline_provider=data.baseline_provider,
            candidate_provider=data.candidate_provider,
            provider_name=settings.active_provider,
            drift_score=drift_score,
            status="OPEN",
            root_cause=rca_result["root_cause"],
            confidence=rca_result["confidence"],
            mean_drift=ci_stats.get("mean", drift_score),
            ci_lower=ci_stats.get("ci_lower", drift_score),
            ci_upper=ci_stats.get("ci_upper", drift_score),
            sample_count=sample_count,
            training_mode=rca_result.get("training_mode"),
            real_sample_count=rca_result.get("real_sample_count"),
            model_version=rca_result.get("model_version"),
            evidence=json.dumps(rca_result.get("evidence", []))
        )
        db.add(new_incident)
        db.commit()
        incident_id = new_incident.id

    elif status == "AMBIGUOUS_DRIFT":
        incident_count = db.query(models.Incident).count()
        inc_id = f"INC-{incident_count + 1:03d}"
        new_incident = models.Incident(
            id=inc_id,
            drift_result_id=result_record.id,
            query=data.query,
            baseline_provider=data.baseline_provider,
            candidate_provider=data.candidate_provider,
            provider_name=settings.active_provider,
            drift_score=drift_score,
            status="NEEDS_REVIEW",
            root_cause="AMBIGUOUS",
            confidence=0.0,
            mean_drift=drift_score,
            ci_lower=drift_score,
            ci_upper=drift_score,
            sample_count=sample_count,
            training_mode=rca_result.get("training_mode"),
            real_sample_count=rca_result.get("real_sample_count"),
            model_version=rca_result.get("model_version"),
            evidence=json.dumps(rca_result.get("evidence", []))
        )
        db.add(new_incident)
        db.commit()
        incident_id = new_incident.id

    experiment_count = db.query(models.Experiment).count()
    exp_id = f"EXP-{experiment_count + 1:03d}"
    
    # Audit logging for incident logic
    print(f"[AUDIT LOG] experiment_id={exp_id} | status={status} | drift_score={drift_score} | threshold={dynamic_threshold} | incident_created={bool(incident_id)}")
    
    new_experiment = models.Experiment(
        experiment_id=exp_id,
        query=data.query,
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_provider=data.baseline_provider,
        candidate_provider=data.candidate_provider,
        provider_name=settings.active_provider,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        baseline_response=baseline_response,
        candidate_response=candidate_response,
        similarity=float(sim),
        contradiction_score=contradiction_score,
        judge_score=judge_score,
        drift_score=drift_score,
        configuration_drift_score=configuration_drift_score,
        status=status,
        root_cause=rca_result["root_cause"],
        confidence=rca_result["confidence"],
        evidence=json.dumps(rca_result["evidence"]),
        incident_id=incident_id,
        disagreement_score=disagreement_score,
        judge_provider=judge_provider,
        judge_model=judge_model,
        training_mode=rca_result.get("training_mode"),
        real_sample_count=rca_result.get("real_sample_count"),
        model_version=rca_result.get("model_version"),
        chunk_count=chunk_count,
        max_contradiction=max_contradiction,
        mean_contradiction=mean_contradiction,
        is_truncated=is_truncated,
        source_trace_id=data.source_trace_id
    )
    db.add(new_experiment)
    db.commit()
    
    # Trigger background retraining if we hit milestones
    if background_tasks and experiment_count + 1 in [30, 100]:
        from app.services.bootstrap_training_service import retrain_xgboost_with_real_data
        background_tasks.add_task(retrain_xgboost_with_real_data)
        
    db.close()
    
    return {
        "similarity": round(float(sim), 2),
        "contradiction_score": contradiction_score,
        "judge_score": judge_score,
        "disagreement_score": disagreement_score,
        "drift_score": drift_score,
        "configuration_drift_score": configuration_drift_score,
        "status": status,
        "judge_provider": judge_provider,
        "judge_model": judge_model,
        "chunk_count": chunk_count,
        "baseline_response": baseline_response,
        "candidate_response": candidate_response,
        "root_cause": rca_result["root_cause"],
        "confidence": _cap_confidence(rca_result["confidence"], rca_result.get("training_mode")),
        "evidence": rca_result["evidence"],
        "recommendation": rca_result["recommendation"],
        "incident_id": incident_id
    }

@app.get("/latest-drift")
def get_latest_drift():
    db = SessionLocal()
    drift = db.query(models.DriftResult).order_by(models.DriftResult.created_at.desc()).first()
    db.close()
    if not drift:
        return {}
    return {
        "similarity": drift.similarity,
        "contradiction_score": drift.contradiction_score,
        "judge_score": drift.judge_score,
        "disagreement_score": drift.disagreement_score,
        "drift_score": drift.drift_score,
        "configuration_drift_score": getattr(drift, "configuration_drift_score", None),
        "status": drift.status,
        "judge_provider": drift.judge_provider,
        "judge_model": drift.judge_model,
        "chunk_count": drift.chunk_count,
        "baseline_model": drift.baseline_model,
        "candidate_model": drift.candidate_model,
        "root_cause": drift.root_cause,
        "confidence": _cap_confidence(drift.confidence, getattr(drift, "training_mode", None)),
        "evidence": drift.evidence
    }

def _parse_evidence(evidence_data):
    if not evidence_data:
        return []
    if isinstance(evidence_data, (list, dict)):
        return evidence_data
    if isinstance(evidence_data, str):
        try:
            return json.loads(evidence_data)
        except Exception:
            return [evidence_data]
    return []

def _cap_confidence(confidence: float, training_mode: str) -> float:
    if confidence is None:
        return 0.0
    mode = training_mode or "SYNTHETIC_BOOTSTRAP"
    if mode == "SYNTHETIC_BOOTSTRAP":
        return min(confidence, 80.0)
    elif mode == "HYBRID":
        return min(confidence, 90.0)
    return confidence

@app.get("/experiments")
def get_experiments():
    db = SessionLocal()
    experiments = db.query(models.Experiment).order_by(models.Experiment.created_at.desc()).all()
    db.close()
    return [
        {
            "experiment_id": exp.experiment_id,
            "query": exp.query,
            "baseline_model": exp.baseline_model,
            "candidate_model": exp.candidate_model,
            "baseline_prompt": exp.baseline_prompt,
            "candidate_prompt": exp.candidate_prompt,
            "baseline_response": exp.baseline_response,
            "candidate_response": exp.candidate_response,
            "similarity": exp.similarity,
            "contradiction_score": exp.contradiction_score,
            "judge_score": exp.judge_score,
            "disagreement_score": exp.disagreement_score,
            "drift_score": exp.drift_score,
            "configuration_drift_score": getattr(exp, "configuration_drift_score", None),
            "status": exp.status,
            "judge_provider": exp.judge_provider,
            "judge_model": exp.judge_model,
            "chunk_count": exp.chunk_count,
            "root_cause": exp.root_cause,
            "confidence": _cap_confidence(exp.confidence, exp.training_mode),
            "evidence": _parse_evidence(exp.evidence),
            "incident_id": exp.incident_id,
            "training_mode": exp.training_mode,
            "real_sample_count": exp.real_sample_count,
            "model_version": exp.model_version,
            "created_at": exp.created_at.isoformat()
        } for exp in experiments
    ]

@app.get("/incidents")
def get_incidents():
    db = SessionLocal()
    incidents = db.query(models.Incident).order_by(models.Incident.created_at.desc()).all()
    results = []
    for inc in incidents:
        results.append({
            "id": inc.id,
            "query": inc.query,
            "drift_score": inc.drift_score,
            "root_cause": inc.root_cause,
            "confidence": _cap_confidence(inc.confidence, inc.training_mode),
            "status": inc.status
        })
    db.close()
    return results

@app.get("/incidents/{incident_id}")
def get_incident_detail(incident_id: str):
    db = SessionLocal()
    incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not incident:
        db.close()
        return {"error": "Incident not found"}
        
    drift_result = db.query(models.DriftResult).filter(models.DriftResult.id == incident.drift_result_id).first()
    
    import json
    evidence_list = []
    if drift_result and drift_result.evidence:
        if isinstance(drift_result.evidence, (list, dict)):
            evidence_list = drift_result.evidence
        else:
            try:
                evidence_list = json.loads(drift_result.evidence)
            except:
                evidence_list = [drift_result.evidence]
            
    db.close()
    
    return {
        "baseline_provider": incident.baseline_provider,
        "candidate_provider": incident.candidate_provider,
        "provider_name": incident.provider_name,
        "drift_score": incident.drift_score,
        "status": incident.status,
        "root_cause": incident.root_cause,
        "confidence": _cap_confidence(incident.confidence, incident.training_mode),
        "mean_drift": incident.mean_drift,
        "ci_lower": incident.ci_lower,
        "ci_upper": incident.ci_upper,
        "incident": {
            "id": incident.id,
            "query": incident.query,
            "drift_score": incident.drift_score,
            "status": incident.status,
            "root_cause": incident.root_cause,
            "confidence": _cap_confidence(incident.confidence, incident.training_mode),
            "created_at": incident.created_at.isoformat() if incident.created_at else None
        },
        "drift_report": {
            "baseline_model": drift_result.baseline_model if drift_result else None,
            "candidate_model": drift_result.candidate_model if drift_result else None,
            "baseline_prompt": drift_result.baseline_prompt if drift_result else None,
            "candidate_prompt": drift_result.candidate_prompt if drift_result else None,
            "similarity": drift_result.similarity if drift_result else None
        },
        "root_cause": incident.root_cause,
        "evidence": evidence_list,
        "recommendation": drift_result.recommendation if drift_result else None
    }

@app.get("/cluster-drift")
def get_cluster_drift():
    db = SessionLocal()
    from app.services.drift_scoring_service import get_cluster_threshold
    from datetime import datetime, timedelta, timezone
    
    # Aggregate from drift_results
    aggregates = db.query(
        models.DriftResult.category,
        func.avg(models.DriftResult.similarity).label('avg_similarity'),
        func.avg(models.DriftResult.drift_score).label('avg_drift')
    ).group_by(models.DriftResult.category).all()
    
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    
    results = []
    for agg in aggregates:
        cat = agg.category or "general"
        avg_sim = agg.avg_similarity or 0.0
        avg_drift = agg.avg_drift or 0.0
        
        # Calculate dynamic threshold for this cluster
        historical_drifts = db.query(models.DriftResult.drift_score).filter(
            models.DriftResult.category == cat,
            models.DriftResult.created_at >= thirty_days_ago
        ).all()
        historical_scores = [d[0] for d in historical_drifts]
        
        threshold_data = get_cluster_threshold(cat, historical_scores)
        dynamic_threshold = threshold_data["threshold"]
        p90_drift = threshold_data["p90"]
        
        status = "LOW_DRIFT"
        if avg_drift > dynamic_threshold:
            status = "HIGH_DRIFT"
        elif avg_drift > (dynamic_threshold * 0.75):
            status = "MEDIUM_DRIFT"
            
        # Update or insert into cluster_drift
        cluster = db.query(models.ClusterDrift).filter(models.ClusterDrift.category == cat).first()
        if not cluster:
            cluster = models.ClusterDrift(category=cat)
            db.add(cluster)
        
        cluster.avg_similarity = avg_sim
        cluster.avg_drift = avg_drift
        cluster.status = status
        
        results.append({
            "category": cat,
            "avg_similarity": round(avg_sim, 2),
            "avg_drift": round(avg_drift, 2),
            "status": status,
            "current_threshold": dynamic_threshold,
            "p90_drift": p90_drift
        })
        
    db.commit()
    db.close()
    
    # Sort by avg_drift descending
    results.sort(key=lambda x: x["avg_drift"], reverse=True)
    return results

@app.get("/drift-trends")
def get_drift_trends():
    db = SessionLocal()
    drifts = db.query(models.DriftResult).order_by(models.DriftResult.created_at.asc()).limit(50).all()
    results = []
    for d in drifts:
        results.append({
            "timestamp": d.created_at.strftime("%H:%M") if d.created_at else "",
            "drift_score": d.drift_score
        })
    db.close()
    return results

class SettingsUpdate(BaseModel):
    active_provider: str
    active_model: str
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    drift_alert_threshold: float | None = None

@app.get("/settings")
def fetch_settings():
    from app.providers.factory import get_settings
    settings = get_settings()
    return {
        "active_provider": settings.active_provider,
        "active_model": settings.active_model,
        "groq_api_key": settings.groq_api_key,
        "openai_api_key": settings.openai_api_key,
        "anthropic_api_key": settings.anthropic_api_key,
        "gemini_api_key": settings.gemini_api_key,
        "drift_alert_threshold": settings.drift_alert_threshold
    }

@app.post("/settings")
def update_settings(payload: SettingsUpdate):
    db = SessionLocal()
    settings = db.query(models.SystemSettings).first()
    if not settings:
        settings = models.SystemSettings()
        db.add(settings)
        
    if payload.active_provider:
        settings.active_provider = payload.active_provider
    if payload.active_model:
        settings.active_model = payload.active_model
    if payload.groq_api_key is not None:
        settings.groq_api_key = payload.groq_api_key
    if payload.openai_api_key is not None:
        settings.openai_api_key = payload.openai_api_key
    if payload.anthropic_api_key is not None:
        settings.anthropic_api_key = payload.anthropic_api_key
    if payload.gemini_api_key is not None:
        settings.gemini_api_key = payload.gemini_api_key
    if payload.drift_alert_threshold is not None:
        settings.drift_alert_threshold = payload.drift_alert_threshold
        
    db.commit()
    db.close()
    return {"status": "success"}

from fastapi import BackgroundTasks
from app.services.validation_service import start_validation_run

class ValidationRequest(BaseModel):
    dataset: str
    sample_size: int
    baseline_provider: str
    baseline_model: str
    candidate_provider: str
    candidate_model: str

@app.post("/validation/run")
def run_validation(payload: ValidationRequest, background_tasks: BackgroundTasks):
    return start_validation_run(
        payload.dataset, 
        payload.sample_size, 
        payload.baseline_provider, 
        payload.baseline_model, 
        payload.candidate_provider, 
        payload.candidate_model, 
        background_tasks
    )

@app.get("/validation/history")
def get_validation_history():
    db = SessionLocal()
    runs = db.query(models.ValidationRun).order_by(models.ValidationRun.created_at.desc()).all()
    results = []
    for r in runs:
        results.append({
            "id": r.id,
            "dataset_name": r.dataset_name,
            "models": f"{r.baseline_model} vs {r.candidate_model}",
            "sample_count": r.sample_count,
            "validation_score": r.validation_score,
            "risk_level": r.risk_level,
            "judge_model": r.judge_model,
            "judge_provider": r.judge_provider,
            "status": r.status,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else ""
        })
    db.close()
    return {"runs": results}

@app.get("/validation/{run_id}")
def get_validation_run(run_id: int):
    db = SessionLocal()
    r = db.query(models.ValidationRun).filter(models.ValidationRun.id == run_id).first()
    if not r:
        db.close()
        return {"error": "Not found"}
        
    clusters = db.query(models.ValidationCluster).filter(models.ValidationCluster.validation_run_id == run_id).all()
    cluster_data = [{"cluster_name": c.cluster_name, "cluster_size": c.cluster_size, "avg_drift": c.avg_drift} for c in clusters]
    
    data = {
        "id": r.id,
        "dataset_name": r.dataset_name,
        "baseline_provider": r.baseline_provider,
        "baseline_model": r.baseline_model,
        "candidate_provider": r.candidate_provider,
        "candidate_model": r.candidate_model,
        "sample_count": r.sample_count,
        "processed_samples": r.processed_samples,
        "mean_drift": r.mean_drift,
        "median_drift": r.median_drift,
        "ci_lower": r.ci_lower,
        "ci_upper": r.ci_upper,
        "incident_count": r.incident_count,
        "cluster_instability": r.cluster_instability,
        "validation_score": r.validation_score,
        "risk_level": r.risk_level,
        "runtime_seconds": r.runtime_seconds,
        "judge_model": r.judge_model,
        "judge_provider": r.judge_provider,
        "status": r.status,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
        "clusters": cluster_data
    }
    db.close()
    return data
