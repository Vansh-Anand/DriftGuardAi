import random
from datetime import datetime, timezone
from app.database.connection import SessionLocal
from app.models.models import DriftReport, RootCauseAnalysis

def analyze_root_causes():
    """
    Analyzes un-attributed drift reports and assigns a root cause.
    Uses real metadata changes (prompt_version, model_name, retriever_version) from Trace history.
    """
    db = SessionLocal()
    
    all_reports = db.query(DriftReport).all()
    existing_causes = db.query(RootCauseAnalysis).all()
    analyzed_report_ids = {c.drift_report_id for c in existing_causes}
    
    from app.models.models import Trace
    traces = db.query(Trace).order_by(Trace.created_at.desc()).limit(20).all()
    
    prompt_changed = False
    model_changed = False
    retriever_changed = False
    
    # Simple heuristic: Check if there's >1 unique version in the recent trace history
    if len(traces) > 1:
        latest_prompt = traces[0].prompt_version
        latest_model = traces[0].model_name
        latest_retriever = traces[0].retriever_version
        
        for t in traces[1:]:
            if t.prompt_version != latest_prompt:
                prompt_changed = True
            if t.model_name != latest_model:
                model_changed = True
            if t.retriever_version != latest_retriever:
                retriever_changed = True
    
    new_analyses = []
    
    for report in all_reports:
        if report.id not in analyzed_report_ids:
            
            likely_cause = "Unknown Drift"
            confidence = 50.0
            
            if prompt_changed:
                likely_cause = "Prompt Drift"
                confidence = 95.0
            elif model_changed:
                likely_cause = "Model Drift"
                confidence = 92.0
            elif retriever_changed:
                likely_cause = "Retrieval Drift"
                confidence = 90.0
            else:
                likely_cause = "Data Distribution Shift"
                confidence = 80.0
                
            analysis = RootCauseAnalysis(
                drift_report_id=report.id,
                likely_cause=likely_cause,
                confidence_score=confidence,
                timestamp=datetime.now(timezone.utc)
            )
            db.add(analysis)
            new_analyses.append(analysis)
            
    db.commit()
    db.close()
    return len(new_analyses)

def get_root_causes():
    """
    Triggers analysis and returns the joined data of DriftReport + RootCauseAnalysis
    """
    analyze_root_causes()
    
    db = SessionLocal()
    causes = db.query(RootCauseAnalysis).order_by(RootCauseAnalysis.timestamp.desc()).limit(50).all()
    
    results = []
    for cause in causes:
        report = db.query(DriftReport).filter(DriftReport.id == cause.drift_report_id).first()
        
        if report:
            results.append({
                "id": cause.id,
                "drift_report_id": report.id,
                "metric": report.metric_name,
                "old_value": report.old_value,
                "new_value": report.new_value,
                "severity": report.severity,
                "drift_timestamp": report.timestamp.strftime("%Y-%m-%d %H:%M") if report.timestamp else "Unknown",
                "likely_cause": cause.likely_cause,
                "confidence": cause.confidence_score,
                "analysis_timestamp": cause.timestamp.strftime("%Y-%m-%d %H:%M") if cause.timestamp else "Unknown"
            })
            
    db.close()
    return {"root_causes": results}
