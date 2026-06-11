from app.providers.factory import get_settings

def _infer_provider(model_name: str) -> str | None:
    if not model_name: return None
    lower_name = model_name.lower()
    if "llama" in lower_name: return "GROQ"
    if "gpt" in lower_name: return "OPENAI"
    if "claude" in lower_name: return "ANTHROPIC"
    if "gemini" in lower_name: return "GEMINI"
    return None

def select_judge_model(baseline_provider: str, candidate_provider: str, baseline_model: str = None, candidate_model: str = None) -> tuple[str, str]:
    """
    Selects a judge provider and model based on the baseline and candidate providers
    to avoid self-preference bias.
    Returns: (judge_provider, judge_model)
    """
    if not baseline_provider:
        baseline_provider = _infer_provider(baseline_model)
    if not candidate_provider:
        candidate_provider = _infer_provider(candidate_model)

    if not baseline_provider or not candidate_provider:
        # Fallback if unknown
        settings = get_settings()
        return settings.active_provider, settings.active_model
        
    base = baseline_provider.upper()
    cand = candidate_provider.upper()
    
    # If they are from the same family
    if base == cand:
        if base in ["GROQ", "LLAMA", "META"]:
            return "ANTHROPIC", "claude-3-haiku-20240307"
        elif base == "OPENAI":
            return "ANTHROPIC", "claude-3-haiku-20240307"
        elif base == "ANTHROPIC":
            return "OPENAI", "gpt-4o-mini"
        elif base == "GEMINI":
            return "ANTHROPIC", "claude-3-haiku-20240307"
        else:
            return "ANTHROPIC", "claude-3-haiku-20240307"
            
    # If mixed family, fallback to system default
    settings = get_settings()
    return settings.active_provider, settings.active_model
