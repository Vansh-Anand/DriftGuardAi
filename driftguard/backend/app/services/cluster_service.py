import pandas as pd
import numpy as np
from sklearn.cluster import HDBSCAN
import umap
import os
from app.services.vector_service import qdrant_client, COLLECTION_NAME
from app.database.connection import SessionLocal
from app.models.models import Cluster, Trace, Benchmark

def fetch_all_traces():
    """Fetch all traces from Qdrant and DB"""
    try:
        records = qdrant_client.scroll(
            collection_name=COLLECTION_NAME,
            limit=10000,
            with_payload=True,
            with_vectors=True
        )[0]
    except Exception as e:
        print("Failed to fetch from Qdrant:", e)
        return []
        
    if not records:
        return []
        
    data = []
    for r in records:
        data.append({
            "id": r.id,
            "vector": r.vector,
            "trace_id": r.payload.get("trace_id"),
            "query": r.payload.get("query"),
            "response": r.payload.get("response")
        })
    return data

def generate_cluster_name(queries: list[str]) -> str:
    """Uses Groq to generate a meaningful name for a cluster of queries."""
    from dotenv import load_dotenv
    import requests
    import os
    load_dotenv()
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None
        
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        prompt = "Given these user queries, generate a short, 2-4 word topic label for this cluster. Queries:\n" + "\n".join(queries)
        data = {
            "model": "openai/gpt-oss-120b",
            "messages": [{"role": "user", "content": prompt}]
        }
        res = requests.post(url, headers=headers, json=data)
        if res.status_code != 200:
            print(f"Groq Error {res.status_code}:", res.text)
            return None
        return res.json()["choices"][0]["message"]["content"].strip().replace('"', '')
    except Exception as e:
        print("Failed to generate cluster name with Groq:", e)
        return None

def generate_clusters():
    """Runs UMAP and HDBSCAN on all trace vectors"""
    data = fetch_all_traces()
    if len(data) < 3:
        # Not enough data to cluster meaningfully
        return []
        
    vectors = np.array([d["vector"] for d in data])
    
    # 1. UMAP Dimensionality Reduction (down to 2D for visualization and clustering)
    reducer = umap.UMAP(n_components=2, random_state=42)
    embeddings_2d = reducer.fit_transform(vectors)
    
    # 2. HDBSCAN Clustering
    clusterer = HDBSCAN(min_cluster_size=2)
    labels = clusterer.fit_predict(embeddings_2d)
    
    # Combine results
    df = pd.DataFrame(data)
    df["x"] = embeddings_2d[:, 0]
    df["y"] = embeddings_2d[:, 1]
    df["cluster_label"] = labels
    
    db = SessionLocal()
    
    # Clear existing clusters/benchmarks for this run
    db.query(Benchmark).delete()
    db.query(Cluster).delete()
    db.commit()
    
    unique_labels = set(labels)
    cluster_results = []
    
    for label in unique_labels:
        cluster_df = df[df["cluster_label"] == label]
        size = int(len(cluster_df))
        is_outlier = bool(label == -1)
        
        representative_query = str(cluster_df.iloc[0]["query"]) if not cluster_df.empty else "Unknown"
        
        if is_outlier:
            name = "Outlier Traces"
        else:
            queries = cluster_df["query"].tolist()
            gemini_name = generate_cluster_name(queries)
            name = gemini_name if gemini_name else f"Topic Cluster {int(label)}"
            
        db_cluster = Cluster(
            name=name,
            representative_query=representative_query,
            is_outlier=is_outlier,
            size=size
        )
        db.add(db_cluster)
        db.commit()
        db.refresh(db_cluster)
        
        points = []
        for _, row in cluster_df.iterrows():
            trace_id = row.get("trace_id")
            if trace_id:
                # Update trace in Postgres so we know its cluster
                db.query(Trace).filter(Trace.id == trace_id).update({"cluster_id": int(db_cluster.id)})
                
            points.append({
                "query": str(row["query"]),
                "x": float(row["x"]),
                "y": float(row["y"]),
                "cluster_id": int(db_cluster.id),
                "is_outlier": is_outlier,
                "label": int(label)
            })
        db.commit()
            
        cluster_results.append({
            "id": int(db_cluster.id),
            "name": str(name),
            "representative_query": str(representative_query),
            "is_outlier": bool(is_outlier),
            "size": int(size),
            "points": points
        })
        
    db.close()
    print(cluster_results)
    return cluster_results

def build_benchmarks():
    """Automatically picks representative traces for each cluster to form a benchmark."""
    db = SessionLocal()
    clusters = db.query(Cluster).filter(Cluster.is_outlier == False).all()
    
    # Fetch all vectors from Qdrant
    data = fetch_all_traces()
    trace_vectors = {str(d["trace_id"]): np.array(d["vector"]) for d in data if d["trace_id"] is not None}
    print("DEBUG trace_vectors keys:", list(trace_vectors.keys()))
    
    benchmark_count = 0
    from scipy.spatial.distance import euclidean
    
    for cluster in clusters:
        # Get all traces belonging to this cluster
        cluster_traces = db.query(Trace).filter(Trace.cluster_id == cluster.id).all()
        
        vectors = []
        valid_traces = []
        for t in cluster_traces:
            print("DEBUG checking t.id:", str(t.id))
            if str(t.id) in trace_vectors:
                vectors.append(trace_vectors[str(t.id)])
                valid_traces.append(t)
                
        if not valid_traces:
            continue
            
        # Compute cluster centroid
        centroid = np.mean(vectors, axis=0)
        
        # Find distances from centroid to each trace
        distances = []
        for t, vec in zip(valid_traces, vectors):
            dist = euclidean(centroid, vec)
            distances.append((dist, t))
            
        # Sort by distance (closest first)
        distances.sort(key=lambda x: x[0])
        
        # Select the 2 traces closest to centroid
        representative_traces = [item[1] for item in distances[:2]]
        
        for t in representative_traces:
            b = Benchmark(cluster_id=cluster.id, trace_id=t.id)
            db.add(b)
            benchmark_count += 1
            
    db.commit()
    db.close()
    return {"status": "success", "benchmarks_created": benchmark_count}
