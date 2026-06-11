def chunk_text(text: str, max_words: int = 400, overlap: int = 50) -> list[str]:
    """
    Splits text into sliding-window chunks based on word count.
    Used to bypass token limits in NLI models.
    """
    words = text.split()
    if not words:
        return [""]
        
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + max_words])
        chunks.append(chunk)
        i += (max_words - overlap)
        
    return chunks

def evaluate_chunks(baseline: str, candidate: str) -> dict:
    """
    Evaluates NLI contradiction over all pairs of chunks.
    Returns max_contradiction, mean_contradiction, and chunk_count.
    """
    from app.services.drift_scoring_service import get_nli_pipeline
    nli_pipe = get_nli_pipeline()
    
    baseline_chunks = chunk_text(baseline)
    candidate_chunks = chunk_text(candidate)
    
    pairs = []
    for b_chunk in baseline_chunks:
        for c_chunk in candidate_chunks:
            pairs.append({"text": b_chunk, "text_pair": c_chunk})
            
    chunk_count = len(pairs)
    
    # Run batch inference if there are pairs
    if chunk_count == 0:
        return {
            "max_contradiction": 0.0,
            "mean_contradiction": 0.0,
            "chunk_count": 0,
            "is_truncated": False
        }
        
    # Batch inference
    results = nli_pipe(pairs)
    
    contradiction_scores = []
    # pipeline returns list of dicts (or list of list of dicts if top_k is None depending on transformers version)
    for res in results:
        # If top_k=None is passed, it might return a list of scores for each class
        if isinstance(res, list):
            c_score = next((item['score'] for item in res if item['label'].lower() == 'contradiction'), 0.0)
        else:
            # Single top class return
            c_score = res['score'] if res['label'].lower() == 'contradiction' else 0.0
        contradiction_scores.append(c_score)
        
    max_contradiction = max(contradiction_scores)
    mean_contradiction = sum(contradiction_scores) / chunk_count
    
    # Simple heuristic: if original texts were > 400 words, they were chunked
    is_truncated = len(baseline.split()) > 400 or len(candidate.split()) > 400
    
    return {
        "max_contradiction": round(max_contradiction, 4),
        "mean_contradiction": round(mean_contradiction, 4),
        "chunk_count": chunk_count,
        "is_truncated": is_truncated
    }
