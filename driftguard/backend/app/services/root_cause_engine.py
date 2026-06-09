def determine_root_cause(baseline_model: str, candidate_model: str, baseline_prompt: str, candidate_prompt: str, retriever_version_changed: bool = False):
    """
    Deduction-based engine for determining the root cause of drift.
    """
    evidence = []
    
    model_changed = baseline_model != candidate_model
    prompt_changed = baseline_prompt != candidate_prompt
    
    if model_changed:
        evidence.append(f"Model changed from {baseline_model} to {candidate_model}")
    else:
        evidence.append(f"Model remained {baseline_model}")
        
    if prompt_changed:
        evidence.append(f"Prompt changed from {baseline_prompt} to {candidate_prompt}")
    else:
        evidence.append(f"Prompt version remained {baseline_prompt}")
        
    if retriever_version_changed:
        evidence.append("Retriever version changed")
    
    if model_changed and not prompt_changed:
        root_cause = "MODEL DRIFT"
        confidence = 95.0
    elif prompt_changed and not model_changed:
        root_cause = "PROMPT DRIFT"
        confidence = 95.0
    elif retriever_version_changed:
        root_cause = "RETRIEVAL DRIFT"
        confidence = 90.0
    elif model_changed and prompt_changed:
        root_cause = "MULTI FACTOR DRIFT"
        confidence = 85.0
    else:
        root_cause = "DATA DISTRIBUTION SHIFT"
        evidence.append("Both model and prompt are unchanged. Assuming underlying data or retriever content shift.")
        confidence = 80.0
        
    # Recommendations & Impact
    if root_cause == "MODEL DRIFT":
        recommendation = f"Keep {baseline_model} for technical workflows. Use {candidate_model} only for simple FAQ queries."
        expected_impact = "High"
    elif root_cause == "PROMPT DRIFT":
        recommendation = f"Revert prompt from {candidate_prompt} back to {baseline_prompt} to restore behavioral baseline."
        expected_impact = "High"
    elif root_cause == "MULTI FACTOR DRIFT":
        recommendation = "Isolate variables: test model upgrade and prompt iteration independently to identify the exact regression source."
        expected_impact = "High"
    elif root_cause == "RETRIEVAL DRIFT":
        recommendation = "Rollback retriever to previous version or review chunking strategies."
        expected_impact = "High"
    else:
        recommendation = "Review and expand retrieval sources to cover new topics."
        expected_impact = "Medium"
        
    return {
        "root_cause": root_cause,
        "confidence": confidence,
        "evidence": evidence,
        "recommendation": recommendation,
        "expected_impact": expected_impact
    }
