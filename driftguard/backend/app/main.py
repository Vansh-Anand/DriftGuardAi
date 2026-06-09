from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timezone
import uuid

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
    baseline_prompt: str = "v3"
    candidate_prompt: str = "v1"

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="DriftGuard AI API")

# Configure CORS so our React frontend can access the endpoints
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    db = SessionLocal()
    db_trace = models.Trace(
        query=trace.query,
        response=trace.response,
        model_name=trace.model_name,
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
    clusters = generate_clusters()
    return {"clusters": clusters}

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
            "timestamp": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else "Unknown"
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
    db = SessionLocal()
    db_trace = models.Trace(
        query=data.query,
        response=answer,
        model_name=data.model,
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
def analyze_drift(data: AnalyzeDriftInput):
    # Step 2: Generate Two Responses Internally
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
    from app.services.drift_scoring_service import semantic_drift_score
    scores = semantic_drift_score(baseline_response, candidate_response, float(sim))
    
    drift_score = scores["final_drift_score"]
    contradiction_score = scores["contradiction_score"]
    judge_score = scores["judge_score"]
    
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
        
    # Deterministic Root Cause Engine
    from app.services.root_cause_engine import determine_root_cause
    import json
    
    rca_result = determine_root_cause(
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt
    )

    # Step 7: Store Results
    db = SessionLocal()
    result_record = models.DriftResult(
        query=data.query,
        category=category,
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        similarity=float(sim),
        contradiction_score=contradiction_score,
        judge_score=judge_score,
        drift_score=drift_score,
        status=status,
        root_cause=rca_result["root_cause"],
        confidence=rca_result["confidence"],
        evidence=json.dumps(rca_result["evidence"]),
        recommendation=rca_result["recommendation"],
        expected_impact=rca_result["expected_impact"]
    )
    db.add(result_record)
    db.commit()
    db.refresh(result_record)
    
    if drift_score > 20:
        incident_count = db.query(models.Incident).count()
        inc_id = f"INC-{incident_count + 1:03d}"
        new_incident = models.Incident(
            id=inc_id,
            drift_result_id=result_record.id,
            query=data.query,
            drift_score=drift_score,
            status="OPEN",
            root_cause=rca_result["root_cause"],
            confidence=rca_result["confidence"]
        )
        db.add(new_incident)
        db.commit()
        incident_id = inc_id
    else:
        incident_id = None

    experiment_count = db.query(models.Experiment).count()
    exp_id = f"EXP-{experiment_count + 1:03d}"
    new_experiment = models.Experiment(
        experiment_id=exp_id,
        query=data.query,
        baseline_model=data.baseline_model,
        candidate_model=data.candidate_model,
        baseline_prompt=data.baseline_prompt,
        candidate_prompt=data.candidate_prompt,
        baseline_response=baseline_response,
        candidate_response=candidate_response,
        similarity=float(sim),
        contradiction_score=contradiction_score,
        judge_score=judge_score,
        drift_score=drift_score,
        status=status,
        root_cause=rca_result["root_cause"],
        confidence=rca_result["confidence"],
        evidence=json.dumps(rca_result["evidence"]),
        incident_id=incident_id
    )
    db.add(new_experiment)
    db.commit()
        
    db.close()
    
    return {
        "similarity": round(float(sim), 2),
        "contradiction_score": contradiction_score,
        "judge_score": judge_score,
        "drift_score": drift_score,
        "status": status,
        "baseline_response": baseline_response,
        "candidate_response": candidate_response,
        "root_cause": rca_result["root_cause"],
        "confidence": rca_result["confidence"],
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
        "drift_score": drift.drift_score,
        "status": drift.status,
        "baseline_model": drift.baseline_model,
        "candidate_model": drift.candidate_model,
        "root_cause": drift.root_cause,
        "confidence": drift.confidence,
        "evidence": drift.evidence
    }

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
            "drift_score": exp.drift_score,
            "status": exp.status,
            "root_cause": exp.root_cause,
            "confidence": exp.confidence,
            "evidence": json.loads(exp.evidence) if exp.evidence else [],
            "incident_id": exp.incident_id,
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
            "confidence": inc.confidence,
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
        try:
            evidence_list = json.loads(drift_result.evidence)
        except:
            evidence_list = [drift_result.evidence]
            
    db.close()
    
    return {
        "incident": {
            "id": incident.id,
            "query": incident.query,
            "drift_score": incident.drift_score,
            "status": incident.status,
            "root_cause": incident.root_cause,
            "confidence": incident.confidence,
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
    
    # Aggregate from drift_results
    aggregates = db.query(
        models.DriftResult.category,
        func.avg(models.DriftResult.similarity).label('avg_similarity'),
        func.avg(models.DriftResult.drift_score).label('avg_drift')
    ).group_by(models.DriftResult.category).all()
    
    results = []
    for agg in aggregates:
        cat = agg.category or "general"
        avg_sim = agg.avg_similarity or 0.0
        avg_drift = agg.avg_drift or 0.0
        
        status = "LOW_DRIFT"
        if avg_drift >= 40:
            status = "HIGH_DRIFT"
        elif avg_drift >= 20:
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
            "status": status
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
