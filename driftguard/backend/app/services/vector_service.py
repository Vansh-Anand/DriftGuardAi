from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import uuid

# Initialize Qdrant Client (persistent mode to survive backend restarts)
qdrant_client = QdrantClient(path="qdrant_data")

COLLECTION_NAME = "traces"

def init_qdrant():
    """Create collection if it doesn't exist"""
    try:
        collections = qdrant_client.get_collections().collections
        if not any(c.name == COLLECTION_NAME for c in collections):
            qdrant_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
    except Exception as e:
        print(f"Failed to initialize Qdrant. Is Docker running? Error: {e}")

# Try initializing collection
init_qdrant()

def store_trace_vector(query_embedding: list[float], response_embedding: list[float], metadata: dict):
    """
    Stores embeddings for both query and response. 
    The query_embedding is used as the primary vector for searching similar user queries.
    """
    
    # Store response embedding in payload for behavioral fingerprinting later
    metadata["response_embedding"] = response_embedding
    
    point_id = str(uuid.uuid4())
    qdrant_client.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            PointStruct(
                id=point_id,
                vector=query_embedding,
                payload=metadata
            )
        ]
    )
    return point_id

def search_similar_traces(query_embedding: list[float], limit: int = 5):
    """
    Searches for semantically similar traces based on the query_embedding.
    """
    search_result = qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_embedding,
        limit=limit
    )
    
    results = []
    for hit in search_result.points:
        results.append({
            "score": hit.score,
            "metadata": hit.payload
        })
    return results
