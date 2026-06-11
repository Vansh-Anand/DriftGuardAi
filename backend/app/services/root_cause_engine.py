import xgboost as xgb
import shap
import numpy as np
import pandas as pd
import json
import os

# Load model globally to avoid reloading on each request
# We try-except because during tests or before script run it might not exist
model_path = os.path.join(os.path.dirname(__file__), '..', '..', 'models_bin', 'rca_xgboost.json')
model = xgb.XGBClassifier()
explainer = None

if os.path.exists(model_path):
    model.load_model(model_path)
    explainer = shap.TreeExplainer(model)

LABEL_MAP = {
    0: "MODEL_DRIFT",
    1: "PROMPT_DRIFT",
    2: "MULTI_FACTOR_DRIFT",
    3: "DATA_DISTRIBUTION_SHIFT"
}

def determine_root_cause(
    baseline_model: str, 
    candidate_model: str, 
    baseline_prompt: str, 
    candidate_prompt: str, 
    cluster_id: int,
    drift_score: float,
    contradiction_score: float,
    judge_score: float,
    baseline_response: str,
    candidate_response: str
):
    """
    ML-based engine for determining the root cause of drift using SHAP explanations.
    """
    if explainer is None:
        # Fallback if model not trained yet
        return {
            "root_cause": "MODEL_DRIFT",
            "confidence": 50.0,
            "evidence": ["Model not loaded"],
            "recommendation": "Train the RCA model",
            "expected_impact": "Unknown",
            "training_mode": "SYNTHETIC_BOOTSTRAP",
            "real_sample_count": 0,
            "model_version": "RCA-v1.0"
        }

    from app.services.bootstrap_training_service import get_model_metadata
    metadata = get_model_metadata()

    model_changed = 1 if baseline_model != candidate_model else 0
    prompt_changed = 1 if baseline_prompt != candidate_prompt else 0
    
    prompt_length_delta = len(candidate_prompt or "") - len(baseline_prompt or "")
    response_length_delta = len(candidate_response or "") - len(baseline_response or "")
    
    def extract_size(name):
        import re
        match = re.search(r'(\d+)b', (name or "").lower())
        if match:
            return float(match.group(1))
        return 0.0
    
    model_size_delta = extract_size(candidate_model) - extract_size(baseline_model)
    days_since_change = 0 # Defaulting to 0 since historical tracking isn't passed yet
    
    feature_names = [
        'model_changed', 'prompt_changed', 'model_size_delta', 'prompt_length_delta',
        'days_since_change', 'cluster_id', 'drift_score', 'contradiction_score', 'judge_score', 'response_length_delta'
    ]
    
    X_input = pd.DataFrame([[
        model_changed, prompt_changed, model_size_delta, prompt_length_delta,
        days_since_change, cluster_id, drift_score, contradiction_score, judge_score, response_length_delta
    ]], columns=feature_names)
    
    # Predict
    proba = model.predict_proba(X_input)[0]
    pred_idx = int(np.argmax(proba))
    root_cause = LABEL_MAP[pred_idx]
    confidence = float(proba[pred_idx] * 100)
    
    training_mode = metadata.get("training_mode", "SYNTHETIC_BOOTSTRAP")
    if training_mode == "SYNTHETIC_BOOTSTRAP":
        confidence = min(confidence, 80.0)
    elif training_mode == "HYBRID":
        confidence = min(confidence, 90.0)
    
    # SHAP Explanations
    shap_values = explainer.shap_values(X_input)
    # In multi-class XGBoost, shap_values is a list of arrays
    if isinstance(shap_values, list):
        class_shap_values = shap_values[pred_idx][0]
    elif len(shap_values.shape) == 3:
        class_shap_values = shap_values[0, :, pred_idx]
    else:
        # For binary or some versions of SHAP
        class_shap_values = shap_values[0]
        
    class_shap_values = np.array(class_shap_values).flatten()
    
    abs_shap = np.abs(class_shap_values)
    total_shap = np.sum(abs_shap)
    
    evidence = []
    if total_shap > 0:
        percentages = (abs_shap / total_shap) * 100
        sorted_indices = np.argsort(percentages)[::-1]
        
        friendly_names = {
            'model_changed': 'Model Change',
            'prompt_changed': 'Prompt Change',
            'model_size_delta': 'Model Size Delta',
            'prompt_length_delta': 'Prompt Length Delta',
            'days_since_change': 'Days Since Change',
            'cluster_id': 'Cluster Correlation',
            'drift_score': 'Overall Drift Score',
            'contradiction_score': 'Contradiction Signal',
            'judge_score': 'Judge Score Evaluation',
            'response_length_delta': 'Response Length Change'
        }
        
        for idx in sorted_indices:
            if percentages[idx] > 2.0: # Lowered threshold to show more factors
                evidence.append(f"{friendly_names[feature_names[idx]]} → {int(percentages[idx])}%")
    else:
        evidence.append("Insufficient data to explain model decision.")
        
    if root_cause == "MODEL_DRIFT":
        recommendation = f"Keep {baseline_model} for technical workflows. Use {candidate_model} only for simple FAQ queries."
        expected_impact = "High"
    elif root_cause == "PROMPT_DRIFT":
        recommendation = f"Revert prompt from {candidate_prompt} back to {baseline_prompt} to restore behavioral baseline."
        expected_impact = "High"
    elif root_cause == "MULTI_FACTOR_DRIFT":
        recommendation = "Isolate variables: test model upgrade and prompt iteration independently to identify the exact regression source."
        expected_impact = "High"
    else:
        recommendation = "Review and expand retrieval sources to cover new topics."
        expected_impact = "Medium"
        
    return {
        "root_cause": root_cause,
        "confidence": confidence,
        "evidence": evidence,
        "recommendation": recommendation,
        "expected_impact": expected_impact,
        "training_mode": training_mode,
        "real_sample_count": metadata.get("real_sample_count", 0),
        "model_version": metadata.get("model_version", "RCA-v1.0")
    }
