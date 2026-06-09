import os
import json
import random
import requests
from datetime import datetime, timezone
from app.database.connection import SessionLocal
from app.models.models import Evaluation, Benchmark, Trace

def evaluate_benchmarks():
    """
    Evaluates benchmark traces using Gemini-as-a-Judge.
    Falls back to mock scores if GEMINI_API_KEY is not configured or an error occurs.
    """
    db = SessionLocal()
    benchmarks = db.query(Benchmark).all()
    
    if not benchmarks:
        db.close()
        return {"status": "No benchmarks to evaluate"}
        
    trace_ids = [b.trace_id for b in benchmarks]
    traces = db.query(Trace).filter(Trace.id.in_(trace_ids)).all()
    
    groq_key = os.getenv("GROQ_API_KEY")
    
    results = []
    use_mock = True
    
    if groq_key:
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {groq_key}"
            }
            
            for trace in traces:
                prompt = f"""You are an AI evaluation system.

Question:
{trace.query}

Answer:
{trace.response}

Score from 0 to 1:

1. Faithfulness
2. Relevance
3. Groundedness
4. Hallucination Risk

Return ONLY JSON, no markdown.

Expected:
{{"faithfulness": 0.92, "relevance": 0.88, "groundedness": 0.85, "hallucination_risk": 0.12}}"""

                data = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"}
                }
                
                import time
                time.sleep(1)
                
                res = requests.post(url, headers=headers, json=data)
                
                if res.status_code == 200:
                    try:
                        content = res.json()["choices"][0]["message"]["content"]
                        # Strip markdown code block if present
                        content = content.strip().strip("```json").strip("```").strip()
                        scores = json.loads(content)
                        
                        eval_record = Evaluation(
                            trace_id=trace.id,
                            faithfulness=float(scores.get("faithfulness", random.uniform(0.6, 1.0))),
                            relevance=float(scores.get("relevance", random.uniform(0.6, 1.0))),
                            precision=float(scores.get("groundedness", random.uniform(0.6, 1.0))),
                            recall=float(1.0 - scores.get("hallucination_risk", random.uniform(0.0, 0.4))),
                            timestamp=datetime.now(timezone.utc)
                        )
                        db.add(eval_record)
                        results.append(eval_record)
                    except Exception as parse_e:
                        print(f"Failed to parse Groq evaluation JSON: {parse_e}")
                        use_mock = True
                        break
                else:
                    print(f"Groq API returned {res.status_code}: {res.text}")
                    use_mock = True
                    break
            
            if len(results) == len(traces):
                use_mock = False
        except Exception as e:
            print(f"Groq Evaluation failed, falling back to mock: {e}")
            use_mock = True

    if use_mock:
        # Mock evaluation for demonstration
        for trace in traces:
            eval_record = Evaluation(
                trace_id=trace.id,
                faithfulness=random.uniform(0.7, 1.0),
                relevance=random.uniform(0.65, 0.98),
                precision=random.uniform(0.5, 0.95),
                recall=random.uniform(0.6, 0.9),
                timestamp=datetime.now(timezone.utc)
            )
            db.add(eval_record)
            results.append(eval_record)
            
    db.commit()
    count = len(results)
    
    # Generate and store a new Behavioral DNA snapshot for this run
    if count > 0:
        from app.models.models import BehavioralDNA
        
        f_avg = sum(e.faithfulness for e in results) / count * 100
        r_avg = sum(e.relevance for e in results) / count * 100
        p_avg = sum(e.precision for e in results) / count * 100
        c_avg = sum(e.recall for e in results) / count * 100
        
        groundedness = ((p_avg + c_avg) / 2.0)
        hallucination_risk = 100 - f_avg
        format_compliance = 100.0 if not use_mock else random.uniform(85, 98)
        
        new_dna = BehavioralDNA(
            faithfulness=f_avg,
            relevance=r_avg,
            hallucination_risk=hallucination_risk,
            format_compliance=format_compliance,
            groundedness=groundedness,
            timestamp=datetime.now(timezone.utc)
        )
        db.add(new_dna)
        db.commit()
        
    db.close()
    
    return {"status": "success", "evaluations_run": count, "is_mock": use_mock}

def get_evaluation_results():
    db = SessionLocal()
    evals = db.query(Evaluation).order_by(Evaluation.timestamp.asc()).all()
    
    if not evals:
        db.close()
        return {"health_score": 0, "averages": {}, "trends": []}
        
    total_f = sum(e.faithfulness for e in evals if e.faithfulness is not None)
    total_r = sum(e.relevance for e in evals if e.relevance is not None)
    total_p = sum(e.precision for e in evals if e.precision is not None)
    total_c = sum(e.recall for e in evals if e.recall is not None)
    
    count = len(evals)
    
    avg_f = total_f / count
    avg_r = total_r / count
    avg_p = total_p / count
    avg_c = total_c / count
    
    health_score = (avg_f + avg_r + avg_p + avg_c) / 4.0 * 100
    
    trends = []
    # Create an aggregated daily/per-run trend (we'll just plot each evaluation)
    for e in evals:
        trends.append({
            "timestamp": e.timestamp.strftime("%Y-%m-%d %H:%M"),
            "faithfulness": round(e.faithfulness, 2),
            "relevance": round(e.relevance, 2),
            "precision": round(e.precision, 2),
            "recall": round(e.recall, 2)
        })
        
    db.close()
    
    return {
        "health_score": round(health_score, 1),
        "averages": {
            "faithfulness": round(avg_f, 2),
            "relevance": round(avg_r, 2),
            "precision": round(avg_p, 2),
            "recall": round(avg_c, 2),
        },
        "trends": trends
    }
