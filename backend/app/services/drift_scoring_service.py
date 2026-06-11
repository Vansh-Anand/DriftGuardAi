import os
import requests
import json
import re
from transformers import pipeline

# Load NLI model pipeline lazily
_nli_pipeline = None

def get_nli_pipeline():
    global _nli_pipeline
    if _nli_pipeline is None:
        _nli_pipeline = pipeline("text-classification", model="cross-encoder/nli-deberta-v3-small", top_k=None)
    return _nli_pipeline

def get_nli_score(baseline: str, candidate: str) -> float:
    """
    Returns the contradiction probability between baseline and candidate.
    """
    try:
        nli_pipe = get_nli_pipeline()
        # The cross encoder takes "premise" and "hypothesis"
        # We will treat baseline as premise, candidate as hypothesis
        results = nli_pipe([{"text": baseline, "text_pair": candidate}])
        
        # results is a list of lists of dicts: [[{'label': 'contradiction', 'score': 0.9}, ...]]
        contradiction_score = 0.0
        for item in results[0]:
            if item['label'].lower() == 'contradiction':
                contradiction_score = item['score']
                break
        return contradiction_score
    except Exception as e:
        print(f"Error in NLI scoring: {e}")
        return 0.0

def get_judge_score(baseline: str, candidate: str, judge_provider_name: str = None, judge_model_name: str = None) -> float:
    """
    Uses LLM Provider to evaluate semantic equivalence and return a score from 0.0 to 1.0.
    1.0 means perfectly equivalent in meaning. 0.0 means completely different/wrong.
    """
    system_prompt = """
    You are an expert AI judge evaluating the semantic equivalence of two AI responses.
    You will be given a Baseline Response and a Candidate Response.
    Rate how semantically equivalent the Candidate is to the Baseline.
    Consider factual consistency, missing information, and contradictions.
    Respond with ONLY a valid JSON object containing a single key "judge_score" with a float value between 0.0 and 1.0.
    Example: {"judge_score": 0.85}
    """

    user_message = f"Baseline Response:\n{baseline}\n\nCandidate Response:\n{candidate}"

    try:
        from app.providers.factory import ProviderFactory
        if judge_provider_name:
            provider = ProviderFactory.get(judge_provider_name)
        else:
            provider = ProviderFactory.get_provider()
            
        if judge_model_name:
            response_text = provider.judge(user_message, model=judge_model_name)
        else:
            response_text = provider.judge(user_message)
        
        
        import json
        import re
        
        # Clean response text
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
            
        data = json.loads(response_text)
        val = data.get("judge_score", 1.0)
        if val is None:
            return 1.0
        val = float(val)
        import math
        if math.isnan(val):
            return 1.0
        return val
    except Exception as e:
        print(f"LLM Judge API Exception: {str(e)}")
        return 1.0

def semantic_drift_score(baseline_response: str, candidate_response: str, embedding_similarity: float, baseline_provider: str = None, candidate_provider: str = None, baseline_model: str = None, candidate_model: str = None) -> dict:
    """
    Computes a composite semantic drift score.
    Returns individual components and final drift score (0 to 100 scale).
    """
    # 1. Get Chunked NLI Contradiction Scores
    from app.services.chunked_nli_service import evaluate_chunks
    nli_metrics = evaluate_chunks(baseline_response, candidate_response)
    contradiction_score = nli_metrics["max_contradiction"]

    # 2. Get Judge Score (0.0 to 1.0)
    from app.services.judge_selection_service import select_judge_model
    judge_provider, judge_model = select_judge_model(baseline_provider, candidate_provider, baseline_model, candidate_model)
    
    judge_score = get_judge_score(baseline_response, candidate_response, judge_provider, judge_model)

    # 3. Calculate Composite Drift Score (0.0 to 1.0)
    # Formula: drift = (contradiction_score * 0.5) + ((1 - embedding_similarity) * 0.2) + ((1 - judge_score) * 0.3)
    drift = (contradiction_score * 0.5) + ((1.0 - embedding_similarity) * 0.2) + ((1.0 - judge_score) * 0.3)
    
    # Bound between 0.0 and 1.0 just in case
    drift = max(0.0, min(1.0, drift))

    # Convert to 0-100 percentage scale for UI
    final_drift_score = round(drift * 100, 2)
    
    # 4. Detect Ambiguous Drift
    # NLI measures contradiction (1.0 = highly contradicting/drift).
    # Judge measures equivalence (1.0 = perfectly equivalent). So 1.0 - judge_score is judge's drift probability.
    judge_drift_prob = 1.0 - judge_score
    disagreement_score = abs(contradiction_score - judge_drift_prob)
    
    status = "OK"
    if final_drift_score >= 30:
        status = "HIGH_DRIFT"
    
    if disagreement_score > 0.30:
        # Check if one indicates high drift and other indicates low drift
        if (contradiction_score > 0.5 and judge_drift_prob < 0.3) or (contradiction_score < 0.3 and judge_drift_prob > 0.5):
            status = "AMBIGUOUS_DRIFT"

    import math
    if math.isnan(disagreement_score):
        disagreement_score = None
    elif math.isinf(disagreement_score):
        disagreement_score = None

    return {
        "contradiction_score": round(contradiction_score, 4),
        "embedding_similarity": round(embedding_similarity, 4),
        "judge_score": round(judge_score, 4),
        "disagreement_score": round(disagreement_score, 4) if disagreement_score is not None else None,
        "final_drift_score": final_drift_score,
        "status": status,
        "judge_provider": judge_provider,
        "judge_model": judge_model,
        "chunk_count": nli_metrics["chunk_count"],
        "max_contradiction": nli_metrics["max_contradiction"],
        "mean_contradiction": nli_metrics["mean_contradiction"],
        "is_truncated": nli_metrics["is_truncated"]
    }

def bootstrap_drift_ci(drift_scores: list[float], n_boot: int = 1000, confidence: float = 0.95):
    """
    Calculates the bootstrapped confidence interval for a list of drift scores.
    """
    import numpy as np
    sample_count = len(drift_scores)
    
    if sample_count == 0:
        return {
            "mean": 0.0,
            "ci_lower": 0.0,
            "ci_upper": 0.0,
            "sample_count": 0
        }
        
    scores_array = np.array(drift_scores)
    mean_val = np.mean(scores_array)
    
    if sample_count < 2:
        return {
            "mean": float(mean_val),
            "ci_lower": float(mean_val),
            "ci_upper": float(mean_val),
            "sample_count": sample_count
        }
        
    boot_means = []
    for _ in range(n_boot):
        sample = np.random.choice(scores_array, size=sample_count, replace=True)
        boot_means.append(np.mean(sample))
        
    alpha = 1.0 - confidence
    lower_percentile = (alpha / 2.0) * 100
    upper_percentile = (1.0 - alpha / 2.0) * 100
    
    ci_lower = np.percentile(boot_means, lower_percentile)
    ci_upper = np.percentile(boot_means, upper_percentile)
    
    return {
        "mean": float(round(mean_val, 2)),
        "ci_lower": float(round(ci_lower, 2)),
        "ci_upper": float(round(ci_upper, 2)),
        "sample_count": sample_count
    }

def get_cluster_threshold(cluster_id: str, historical_scores: list[float]) -> dict:
    """
    Calculates dynamic threshold for a specific cluster based on the last 30 days of data.
    If sample count < 30, it returns a global default threshold (20%).
    Else, returns the cluster P90 as the threshold.
    """
    import numpy as np
    sample_count = len(historical_scores)
    
    if sample_count < 30:
        return {
            "threshold": 20.0,
            "mean": round(float(np.mean(historical_scores)), 2) if sample_count > 0 else 0.0,
            "std": round(float(np.std(historical_scores)), 2) if sample_count > 0 else 0.0,
            "p90": round(float(np.percentile(historical_scores, 90)), 2) if sample_count > 0 else 0.0,
            "p95": round(float(np.percentile(historical_scores, 95)), 2) if sample_count > 0 else 0.0,
            "sample_count": sample_count
        }
        
    arr = np.array(historical_scores)
    p90 = round(float(np.percentile(arr, 90)), 2)
    
    return {
        "threshold": p90,
        "mean": round(float(np.mean(arr)), 2),
        "std": round(float(np.std(arr)), 2),
        "p90": p90,
        "p95": round(float(np.percentile(arr, 95)), 2),
        "sample_count": sample_count
    }

def compute_configuration_drift_score(
    baseline_model: str, candidate_model: str,
    baseline_provider: str, candidate_provider: str,
    baseline_prompt: str, candidate_prompt: str,
    parameter_changed: bool = False,
    temperature_changed: bool = False,
    system_prompt_changed: bool = False
) -> float:
    """
    Computes a configuration drift score based on metadata changes, independent of behavioral output.
    """
    score = 0.0
    
    if baseline_model != candidate_model:
        score += 30.0
    if baseline_provider != candidate_provider:
        score += 20.0
    if baseline_prompt != candidate_prompt:
        score += 20.0
    if system_prompt_changed:
        score += 15.0
    if parameter_changed:
        score += 10.0
    if temperature_changed:
        score += 5.0
        
    return min(100.0, float(round(score, 2)))
