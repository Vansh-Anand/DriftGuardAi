import random
from datetime import datetime, timezone
from app.database.connection import SessionLocal
from app.models.models import DriftReport, RootCauseAnalysis, Recommendation
from app.services.root_cause_service import analyze_root_causes

def generate_recommendations():
    """
    Analyzes un-remediated root causes and generates actionable fixes using Gemini AI.
    """
    # Ensure all root causes are analyzed first
    analyze_root_causes()
    
    db = SessionLocal()
    
    all_causes = db.query(RootCauseAnalysis).all()
    existing_recs = db.query(Recommendation).all()
    remediated_cause_ids = {r.root_cause_id for r in existing_recs}
    
    from app.models.models import Trace
    traces = db.query(Trace).order_by(Trace.created_at.desc()).limit(2).all()
    version_context = ""
    if len(traces) == 2:
        new_t, old_t = traces[0], traces[1]
        version_context = f"Prompt Version: {old_t.prompt_version} -> {new_t.prompt_version}\nModel Name: {old_t.model_name} -> {new_t.model_name}\nRetriever Version: {old_t.retriever_version} -> {new_t.retriever_version}"
    
    import os
    import json
    import requests
    import time
    
    groq_key = os.getenv("GROQ_API_KEY")
    
    new_recs = []
    
    for cause in all_causes:
        if cause.id not in remediated_cause_ids:
            report = db.query(DriftReport).filter(DriftReport.id == cause.drift_report_id).first()
            if not report:
                continue
                
            prompt = f"""
Metric Drifted: {report.metric_name}
Old Score: {report.old_value}
New Score: {report.new_value}
Likely Cause: {cause.likely_cause}

{version_context}

Provide:
1. Root cause explanation
2. Severity assessment (Low, Medium, High)
3. Recommended actions
4. Confidence

Return ONLY JSON:
{{
  "actionable_fix": "<combined string of root cause explanation and recommended actions>",
  "expected_impact": "<severity assessment: Low, Medium, or High>"
}}
"""
            actionable_fix = "Review recent system changes."
            expected_impact = "Medium"
            
            try:
                from app.providers.factory import ProviderFactory, get_settings
                provider = ProviderFactory.get_provider()
                settings = get_settings()
                
                system_prompt = "You are an AI diagnostic assistant."
                response_text = provider.generate(prompt, settings.active_model, system_prompt)
                
                if "Error" not in response_text and "Exception" not in response_text:
                    content = response_text.strip().strip("```json").strip("```").strip()
                    scores = json.loads(content)
                    actionable_fix = scores.get("actionable_fix", actionable_fix)
                    expected_impact = scores.get("expected_impact", expected_impact)
                else:
                    print(f"Provider API returned error: {response_text}")
            except Exception as e:
                print(f"Recommendation generation exception: {e}")
            
            rec = Recommendation(
                root_cause_id=cause.id,
                actionable_fix=actionable_fix,
                expected_impact=expected_impact,
                timestamp=datetime.now(timezone.utc)
            )
            db.add(rec)
            new_recs.append(rec)
            
    db.commit()
    db.close()
    return len(new_recs)

def get_recommendations():
    """
    Generates and fetches the joined data of DriftReport + RootCause + Recommendation
    """
    generate_recommendations()
    
    db = SessionLocal()
    recs = db.query(Recommendation).order_by(Recommendation.timestamp.desc()).limit(50).all()
    
    results = []
    for rec in recs:
        cause = db.query(RootCauseAnalysis).filter(RootCauseAnalysis.id == rec.root_cause_id).first()
        if cause:
            report = db.query(DriftReport).filter(DriftReport.id == cause.drift_report_id).first()
            if report:
                results.append({
                    "id": rec.id,
                    "drift_metric": report.metric_name,
                    "severity": report.severity,
                    "likely_cause": cause.likely_cause,
                    "actionable_fix": rec.actionable_fix,
                    "expected_impact": rec.expected_impact,
                    "timestamp": rec.timestamp.strftime("%Y-%m-%d %H:%M") if rec.timestamp else "Unknown"
                })
                
    db.close()
    return {"recommendations": results}
