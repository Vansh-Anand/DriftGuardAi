from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from datetime import datetime, timezone
from app.database.connection import Base

class Trace(Base):
    __tablename__ = "traces"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String, nullable=False)
    response = Column(String, nullable=False)
    model_name = Column(String, nullable=True)
    prompt_version = Column(String, default="v1")
    retriever_version = Column(String, default="v1")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    cluster_id = Column(Integer, ForeignKey("clusters.id"), nullable=True)

class Cluster(Base):
    __tablename__ = "clusters"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, default="Unnamed Cluster")
    representative_query = Column(String, nullable=True)
    is_outlier = Column(Boolean, default=False)
    size = Column(Integer, default=0)

class Benchmark(Base):
    __tablename__ = "benchmarks"
    
    id = Column(Integer, primary_key=True, index=True)
    cluster_id = Column(Integer, ForeignKey("clusters.id"), nullable=False)
    trace_id = Column(Integer, ForeignKey("traces.id"), nullable=False)

class Evaluation(Base):
    __tablename__ = "evaluations"
    
    id = Column(Integer, primary_key=True, index=True)
    trace_id = Column(Integer, ForeignKey("traces.id"), nullable=False)
    faithfulness = Column(Float, nullable=True)
    relevance = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class DriftReport(Base):
    __tablename__ = "drift_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String, nullable=False)
    old_value = Column(Float, nullable=False)
    new_value = Column(Float, nullable=False)
    severity = Column(String, nullable=False, default="MEDIUM")
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class BehavioralDNA(Base):
    __tablename__ = "behavioral_dnas"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    faithfulness = Column(Float, nullable=False)
    relevance = Column(Float, nullable=False)
    hallucination_risk = Column(Float, nullable=False)
    format_compliance = Column(Float, nullable=False)
    groundedness = Column(Float, nullable=False)

class RootCauseAnalysis(Base):
    __tablename__ = "root_causes"
    
    id = Column(Integer, primary_key=True, index=True)
    drift_report_id = Column(Integer, ForeignKey("drift_reports.id"), nullable=False)
    likely_cause = Column(String, nullable=False)
    confidence_score = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    root_cause_id = Column(Integer, ForeignKey("root_causes.id"), nullable=False)
    actionable_fix = Column(String, nullable=False)
    expected_impact = Column(String, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DriftResult(Base):
    __tablename__ = "drift_results"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String, nullable=False)
    category = Column(String, nullable=True)
    baseline_model = Column(String, nullable=False)
    candidate_model = Column(String, nullable=False)
    baseline_prompt = Column(String, nullable=True)
    candidate_prompt = Column(String, nullable=True)
    similarity = Column(Float, nullable=False)
    contradiction_score = Column(Float, nullable=True)
    judge_score = Column(Float, nullable=True)
    drift_score = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True, default=0.0)
    evidence = Column(String, nullable=True, default="[]")
    recommendation = Column(String, nullable=True)
    expected_impact = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class ClusterDrift(Base):
    __tablename__ = "cluster_drift"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, nullable=False, unique=True)
    avg_similarity = Column(Float, nullable=False)
    avg_drift = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String, primary_key=True, index=True) # e.g. INC-001
    drift_result_id = Column(Integer, ForeignKey("drift_results.id"), nullable=False)
    query = Column(String, nullable=False)
    drift_score = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="OPEN") # OPEN, RESOLVED, IGNORED
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class Experiment(Base):
    __tablename__ = "experiments"
    
    experiment_id = Column(String, primary_key=True, index=True) # e.g. EXP-001
    query = Column(String, nullable=False)
    baseline_model = Column(String, nullable=False)
    candidate_model = Column(String, nullable=False)
    baseline_prompt = Column(String, nullable=True)
    candidate_prompt = Column(String, nullable=True)
    baseline_response = Column(String, nullable=True)
    candidate_response = Column(String, nullable=True)
    similarity = Column(Float, nullable=False)
    contradiction_score = Column(Float, nullable=True)
    judge_score = Column(Float, nullable=True)
    drift_score = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    evidence = Column(String, nullable=True)
    incident_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
