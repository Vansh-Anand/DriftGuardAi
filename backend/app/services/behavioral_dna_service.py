import random
from datetime import datetime, timezone
from app.database.connection import SessionLocal
from app.models.models import Evaluation, BehavioralDNA

def get_dna_profiles():
    """
    Fetches the current and previous Behavioral DNA profiles.
    Returns 0 for values if no history exists yet.
    """
    db = SessionLocal()
    
    profiles = db.query(BehavioralDNA).order_by(BehavioralDNA.timestamp.desc()).limit(2).all()
    db.close()
    
    if len(profiles) >= 2:
        current = profiles[0]
        previous = profiles[1]
    elif len(profiles) == 1:
        current = profiles[0]
        # Fake a zero previous if we only have one run
        previous = BehavioralDNA(
            faithfulness=0, relevance=0, hallucination_risk=0, format_compliance=0, groundedness=0
        )
    else:
        # Return empty/zero if no evaluation has ever been run
        current = BehavioralDNA(
            faithfulness=0, relevance=0, hallucination_risk=0, format_compliance=0, groundedness=0
        )
        previous = BehavioralDNA(
            faithfulness=0, relevance=0, hallucination_risk=0, format_compliance=0, groundedness=0
        )
    
    data = [
        { "subject": "Faithfulness", "current": round(current.faithfulness), "previous": round(previous.faithfulness) },
        { "subject": "Relevance", "current": round(current.relevance), "previous": round(previous.relevance) },
        { "subject": "Groundedness", "current": round(current.groundedness), "previous": round(previous.groundedness) },
        { "subject": "Format Compliance", "current": round(current.format_compliance), "previous": round(previous.format_compliance) },
        { "subject": "Hallucination Risk", "current": round(current.hallucination_risk), "previous": round(previous.hallucination_risk) }
    ]
    
    return {"dna": data}
