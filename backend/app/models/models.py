from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Index, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.dialects.postgresql import JSONB

class Trace(Base):
    __tablename__ = "traces"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String, nullable=False)
    response = Column(String, nullable=False)
    model_name = Column(String, nullable=True)
    provider_name = Column(String, nullable=True)
    prompt_version = Column(String, default="v1")
    retriever_version = Column(String, default="v1")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    cluster_id = Column(Integer, ForeignKey("clusters.id"), nullable=True)
    
    __table_args__ = (
        Index('idx_traces_timestamp_brin', 'created_at', postgresql_using='brin'),
    )

class Cluster(Base):
    __tablename__ = "clusters"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, default="Unnamed Cluster")
    representative_query = Column(String, nullable=True)
    is_outlier = Column(Boolean, default=False)
    size = Column(Integer, default=0)
    points = Column(JSON().with_variant(JSONB, 'postgresql'), nullable=True)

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
    baseline_provider = Column(String, nullable=True)
    candidate_provider = Column(String, nullable=True)
    provider_name = Column(String, nullable=True)
    baseline_prompt = Column(String, nullable=True)
    candidate_prompt = Column(String, nullable=True)
    similarity = Column(Float, nullable=False)
    contradiction_score = Column(Float, nullable=True)
    judge_score = Column(Float, nullable=True)
    drift_score = Column(Float, nullable=False)
    configuration_drift_score = Column(Float, nullable=True)
    status = Column(String, nullable=False)
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True, default=0.0)
    evidence = Column(JSON().with_variant(JSONB, 'postgresql'), nullable=True)
    disagreement_score = Column(Float, nullable=True)
    chunk_count = Column(Integer, nullable=True, default=1)
    max_contradiction = Column(Float, nullable=True)
    mean_contradiction = Column(Float, nullable=True)
    is_truncated = Column(Boolean, nullable=True, default=False)
    judge_provider = Column(String, nullable=True)
    judge_model = Column(String, nullable=True)
    recommendation = Column(String, nullable=True)
    expected_impact = Column(String, nullable=True)
    training_mode = Column(String, nullable=True)
    real_sample_count = Column(Integer, nullable=True)
    model_version = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('idx_drift_results_status', 'status'),
    )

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
    baseline_provider = Column(String, nullable=True)
    candidate_provider = Column(String, nullable=True)
    provider_name = Column(String, nullable=True)
    drift_score = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="OPEN") # OPEN, RESOLVED, IGNORED
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    mean_drift = Column(Float, nullable=True)
    ci_lower = Column(Float, nullable=True)
    ci_upper = Column(Float, nullable=True)
    sample_count = Column(Integer, nullable=True)
    training_mode = Column(String, nullable=True)
    real_sample_count = Column(Integer, nullable=True)
    model_version = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    evidence = Column(JSON().with_variant(JSONB, 'postgresql'), nullable=True)

    __table_args__ = (
        Index('idx_incidents_evidence_gin', 'evidence', postgresql_using='gin'),
        Index('idx_incidents_status', 'status'),
    )

class Experiment(Base):
    __tablename__ = "experiments"
    
    experiment_id = Column(String, primary_key=True, index=True) # e.g. EXP-001
    query = Column(String, nullable=False)
    baseline_model = Column(String, nullable=False)
    candidate_model = Column(String, nullable=False)
    baseline_provider = Column(String, nullable=True)
    candidate_provider = Column(String, nullable=True)
    provider_name = Column(String, nullable=True)
    baseline_prompt = Column(String, nullable=True)
    candidate_prompt = Column(String, nullable=True)
    baseline_response = Column(String, nullable=True)
    candidate_response = Column(String, nullable=True)
    similarity = Column(Float, nullable=False)
    contradiction_score = Column(Float, nullable=True)
    judge_score = Column(Float, nullable=True)
    drift_score = Column(Float, nullable=False)
    configuration_drift_score = Column(Float, nullable=True)
    status = Column(String, nullable=False)
    root_cause = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    evidence = Column(JSON().with_variant(JSONB, 'postgresql'), nullable=True)
    incident_id = Column(String, nullable=True)
    disagreement_score = Column(Float, nullable=True)
    chunk_count = Column(Integer, nullable=True, default=1)
    max_contradiction = Column(Float, nullable=True)
    mean_contradiction = Column(Float, nullable=True)
    is_truncated = Column(Boolean, nullable=True, default=False)
    judge_provider = Column(String, nullable=True)
    judge_model = Column(String, nullable=True)
    training_mode = Column(String, nullable=True)
    real_sample_count = Column(Integer, nullable=True)
    model_version = Column(String, nullable=True)
    source_trace_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('idx_experiments_created_at', 'created_at'),
    )

class SystemSettings(Base):
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    active_provider = Column(String, nullable=False, default="GROQ")
    active_model = Column(String, nullable=False, default="llama-3.3-70b-versatile")
    groq_api_key = Column(String, nullable=True)
    openai_api_key = Column(String, nullable=True)
    anthropic_api_key = Column(String, nullable=True)
    gemini_api_key = Column(String, nullable=True)
    drift_alert_threshold = Column(Float, nullable=False, default=30.0)

class ValidationRun(Base):
    __tablename__ = "validation_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    dataset_name = Column(String, nullable=False)
    baseline_provider = Column(String, nullable=False)
    baseline_model = Column(String, nullable=False)
    candidate_provider = Column(String, nullable=False)
    candidate_model = Column(String, nullable=False)
    sample_count = Column(Integer, nullable=False)
    processed_samples = Column(Integer, default=0)
    ambiguous_runs = Column(Integer, default=0)
    judge_provider = Column(String, nullable=True)
    judge_model = Column(String, nullable=True)
    
    mean_drift = Column(Float, nullable=True)
    median_drift = Column(Float, nullable=True)
    ci_lower = Column(Float, nullable=True)
    ci_upper = Column(Float, nullable=True)
    incident_count = Column(Integer, default=0)
    cluster_instability = Column(Float, nullable=True)
    validation_score = Column(Float, nullable=True)
    risk_level = Column(String, nullable=True)
    runtime_seconds = Column(Float, default=0.0)
    status = Column(String, default="PENDING")
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('idx_validation_runs_created_at', 'created_at'),
    )

class ValidationCluster(Base):
    __tablename__ = "validation_clusters"
    
    id = Column(Integer, primary_key=True, index=True)
    validation_run_id = Column(Integer, index=True)
    cluster_name = Column(String, nullable=False)
    cluster_size = Column(Integer, nullable=False)
    avg_drift = Column(Float, nullable=False)
    threshold = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class MigrationAuditLog(Base):
    __tablename__ = "migration_audit_log"
    
    id = Column(Integer, primary_key=True, index=True)
    migration_version = Column(String, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String, nullable=False)
