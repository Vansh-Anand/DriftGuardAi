from sentence_transformers import SentenceTransformer

# Load model lazily to avoid hanging uvicorn startup
model = None

def generate_embedding(text: str) -> list[float]:
    """
    Generates a 384-dimensional embedding vector for the input text.
    """
    global model
    if not text:
        return []
    if model is None:
        model = SentenceTransformer('all-MiniLM-L6-v2')
    embedding = model.encode(text)
    return embedding.tolist()
