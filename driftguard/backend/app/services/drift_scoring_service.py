import os
import requests
import json
import re
from transformers import pipeline

# Load NLI model pipeline
# We use top_k=None to get probabilities for all labels (contradiction, entailment, neutral)
nli_pipeline = pipeline("text-classification", model="cross-encoder/nli-deberta-v3-small", top_k=None)

def get_nli_score(baseline: str, candidate: str) -> float:
    """
    Returns the contradiction probability between baseline and candidate.
    """
    try:
        # The cross encoder takes "premise" and "hypothesis"
        # We will treat baseline as premise, candidate as hypothesis
        results = nli_pipeline([{"text": baseline, "text_pair": candidate}])
        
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

def get_judge_score(baseline: str, candidate: str) -> float:
    """
    Uses Groq Llama 3.3 70B to evaluate semantic equivalence and return a score from 0.0 to 1.0.
    1.0 means perfectly equivalent in meaning. 0.0 means completely different/wrong.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("GROQ_API_KEY missing, defaulting judge score to 1.0")
        return 1.0

    system_prompt = """
    You are an expert AI judge evaluating the semantic equivalence of two AI responses.
    You will be given a Baseline Response and a Candidate Response.
    Rate how semantically equivalent the Candidate is to the Baseline.
    Consider factual consistency, missing information, and contradictions.
    Respond with ONLY a valid JSON object containing a single key "judge_score" with a float value between 0.0 and 1.0.
    Example: {"judge_score": 0.85}
    """

    user_message = f"Baseline Response:\n{baseline}\n\nCandidate Response:\n{candidate}"

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1
    }

    try:
        res = requests.post(url, headers=headers, json=data)
        if res.status_code == 200:
            content = res.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return float(parsed.get("judge_score", 1.0))
        else:
            print(f"Judge API Error {res.status_code}: {res.text}")
            return 1.0
    except Exception as e:
        print(f"Judge Exception: {e}")
        return 1.0

def semantic_drift_score(baseline_response: str, candidate_response: str, embedding_similarity: float) -> dict:
    """
    Computes a composite semantic drift score.
    Returns individual components and final drift score (0 to 100 scale).
    """
    # 1. Get NLI Contradiction Score (0.0 to 1.0)
    contradiction_score = get_nli_score(baseline_response, candidate_response)

    # 2. Get Judge Score (0.0 to 1.0)
    judge_score = get_judge_score(baseline_response, candidate_response)

    # 3. Calculate Composite Drift Score (0.0 to 1.0)
    # Formula: drift = (contradiction_score * 0.5) + ((1 - embedding_similarity) * 0.2) + ((1 - judge_score) * 0.3)
    drift = (contradiction_score * 0.5) + ((1.0 - embedding_similarity) * 0.2) + ((1.0 - judge_score) * 0.3)
    
    # Bound between 0.0 and 1.0 just in case
    drift = max(0.0, min(1.0, drift))

    # Convert to 0-100 percentage scale for UI
    final_drift_score = round(drift * 100, 2)

    return {
        "contradiction_score": round(contradiction_score, 4),
        "embedding_similarity": round(embedding_similarity, 4),
        "judge_score": round(judge_score, 4),
        "final_drift_score": final_drift_score
    }
