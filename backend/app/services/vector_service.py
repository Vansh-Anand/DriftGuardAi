import os
import time
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import uuid

COLLECTION_NAME = "traces"

_qdrant_client = None

def get_qdrant_client():
    global _qdrant_client
    if _qdrant_client is not None:
        return _qdrant_client
        
    lock_path = os.path.join("qdrant_data", ".lock")
    max_retries = 5
    for i in range(max_retries):
        try:
            if os.path.exists(lock_path):
                os.remove(lock_path)
            _qdrant_client = QdrantClient(path="qdrant_data")
            
            # Initialize collection if needed
            collections = _qdrant_client.get_collections().collections
            if not any(c.name == COLLECTION_NAME for c in collections):
                _qdrant_client.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=VectorParams(size=384, distance=Distance.COSINE),
                )
            return _qdrant_client
        except Exception as e:
            if i == max_retries - 1:
                print(f"Failed to initialize Qdrant. Error: {e}")
                # Fallback to in-memory to prevent crashing
                _qdrant_client = QdrantClient(":memory:")
                _qdrant_client.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=VectorParams(size=384, distance=Distance.COSINE),
                )
                return _qdrant_client
            time.sleep(1)
            
    return _qdrant_client

def store_trace_vector(query_embedding: list[float], response_embedding: list[float], metadata: dict):
    client = get_qdrant_client()
    metadata["response_embedding"] = response_embedding
    point_id = str(uuid.uuid4())
    client.upsert(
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
    client = get_qdrant_client()
    search_result = client.query_points(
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

def close_qdrant():
    global _qdrant_client
    if _qdrant_client is not None:
        _qdrant_client.close()
        _qdrant_client = None

