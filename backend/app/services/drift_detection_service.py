import numpy as np
from datetime import datetime, timezone
from app.database.connection import SessionLocal
from app.models.models import BehavioralDNA, DriftReport

def detect_drift():
    db = SessionLocal()
    
    # Fetch DNA profiles ordered by oldest first
    profiles = db.query(BehavioralDNA).order_by(BehavioralDNA.timestamp.asc()).all()
    
    if len(profiles) < 3:
        # Not enough data for statistical rolling averages or z-scores
        db.close()
        return []
        
    metrics_to_monitor = ["faithfulness", "relevance", "groundedness", "hallucination_risk"]
    new_reports = []
    
    current_profile = profiles[-1]
    historical_profiles = profiles[:-1]
    
    for metric in metrics_to_monitor:
        history_values = [getattr(p, metric) for p in historical_profiles]
        
        mean = np.mean(history_values)
        std_dev = np.std(history_values)
        
        if std_dev == 0:
            std_dev = 1.0 
            
        current_val = getattr(current_profile, metric)
        
        # Calculate Z-Score
        z_score = (current_val - mean) / std_dev
        
        is_drift = False
        severity = "LOW"
        
        if metric == "hallucination_risk":
            if z_score > 2.0 or current_val - mean > 10:
                is_drift = True
                severity = "HIGH" if z_score > 3.0 or current_val - mean > 20 else "MEDIUM"
        else:
            if z_score < -2.0 or mean - current_val > 10:
                is_drift = True
                severity = "HIGH" if z_score < -3.0 or mean - current_val > 20 else "MEDIUM"
                
        if is_drift:
            # Check if a recent report for this metric already exists to prevent spam
            recent_report = db.query(DriftReport).filter(
                DriftReport.metric_name == metric.capitalize()
            ).order_by(DriftReport.timestamp.desc()).first()
            
            # Simple debounce logic: only report if we haven't reported this metric's new value
            if not recent_report or recent_report.new_value != round(current_val, 2):
                report = DriftReport(
                    metric_name=metric.capitalize(),
                    old_value=round(mean, 2),
                    new_value=round(current_val, 2),
                    severity=severity,
                    timestamp=datetime.now(timezone.utc)
                )
                db.add(report)
                new_reports.append(report)
            
    db.commit()
    db.close()
    
    return new_reports

def get_drift_reports():
    detect_drift()
    
    db = SessionLocal()
    reports = db.query(DriftReport).order_by(DriftReport.timestamp.desc()).limit(50).all()
    
    from app.models.models import RootCauseAnalysis
    
    formatted_reports = []
    for r in reports:
        cause = db.query(RootCauseAnalysis).filter(RootCauseAnalysis.drift_report_id == r.id).first()
        formatted_reports.append({
            "id": r.id,
            "metric": r.metric_name,
            "old_value": r.old_value,
            "new_value": r.new_value,
            "severity": r.severity,
            "likely_cause": cause.likely_cause if cause else "Pending Analysis",
            "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M") if r.timestamp else "Unknown"
        })
        
    db.close()
    return formatted_reports
