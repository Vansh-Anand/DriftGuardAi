from datasets import load_dataset
from app.database.connection import SessionLocal
from app.models import models
from app.providers.factory import ProviderFactory
from app.services.drift_scoring_service import semantic_drift_score, bootstrap_drift_ci
from app.services.embedding_service import generate_embedding
import numpy as np
import umap
import hdbscan
import time

def start_validation_run(dataset: str, sample_size: int, baseline_provider: str, baseline_model: str, candidate_provider: str, candidate_model: str, background_tasks):
    db = SessionLocal()
    run = models.ValidationRun(
        dataset_name=dataset,
        baseline_provider=baseline_provider,
        baseline_model=baseline_model,
        candidate_provider=candidate_provider,
        candidate_model=candidate_model,
        sample_count=sample_size,
        status="PENDING"
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id
    db.close()
    
    background_tasks.add_task(run_dataset_validation_task, run_id)
    return {"validation_id": run_id, "status": "PENDING"}

def run_dataset_validation_task(run_id: int):
    db = SessionLocal()
    run = db.query(models.ValidationRun).filter(models.ValidationRun.id == run_id).first()
    if not run:
        db.close()
        return

    run.status = "RUNNING"
    db.commit()
    
    start_time = time.time()
    try:
        baseline_p = ProviderFactory.get(run.baseline_provider)
        candidate_p = ProviderFactory.get(run.candidate_provider)
        
        # Load dataset
        # Handle gated dataset by using a public mirror
        dataset_path = run.dataset_name
        if dataset_path == "lmsys/chatbot_arena_conversations":
            dataset_path = "agie-ai/lmsys-chatbot_arena_conversations"
            
        dataset = load_dataset(dataset_path, split="train", streaming=True)
        
        drifts = []
        embeddings = []
        
        count = 0
        for item in dataset:
            if count >= run.sample_count:
                break
                
            # Extract prompt (chatbot arena format: item['conversation_a'] or something similar)
            # lmsys/chatbot_arena_conversations schema: 'conversation_a', 'conversation_b'
            # let's extract the first user message
            try:
                conv = item.get('conversation_a', [])
                user_msg = next((msg['content'] for msg in conv if msg['role'] == 'user'), None)
                if not user_msg:
                    continue
            except Exception:
                continue
                
            prompt = user_msg
            
            # Generate responses
            baseline_resp = baseline_p.generate(prompt, run.baseline_model, "You are a helpful assistant.")
            candidate_resp = candidate_p.generate(prompt, run.candidate_model, "You are a helpful assistant.")
            
            if "Error" in baseline_resp or "Error" in candidate_resp:
                continue # Skip failed generations to not skew results
                
            # Generate embeddings and similarity
            base_emb = generate_embedding(baseline_resp)
            cand_emb = generate_embedding(candidate_resp)
            from scipy.spatial.distance import cosine
            sim = 1.0 - cosine(base_emb, cand_emb)
            
            # Drift Scoring
            score_data = semantic_drift_score(baseline_resp, candidate_resp, float(sim), run.baseline_provider, run.candidate_provider)
            drift = score_data['final_drift_score'] # no need to convert to percentage, already 0-100
            drifts.append(drift)
            
            if score_data.get("status") == "AMBIGUOUS_DRIFT":
                run.ambiguous_runs = (run.ambiguous_runs or 0) + 1
                
            if not run.judge_provider:
                run.judge_provider = score_data.get("judge_provider")
                run.judge_model = score_data.get("judge_model")
            
            # Embed candidate response for clustering
            embeddings.append(cand_emb)
            
            count += 1
            run.processed_samples = count
            if count % 5 == 0:
                db.commit()
                
        if len(drifts) == 0:
            raise Exception("No successful samples processed.")
            
        # Statistical Analysis
        ci_data = bootstrap_drift_ci(drifts)
        run.mean_drift = float(ci_data['mean'])
        run.ci_lower = float(ci_data['ci_lower'])
        run.ci_upper = float(ci_data['ci_upper'])
        run.median_drift = float(np.median(drifts))
        
        # Threshold logic: 20%
        threshold = 20.0 
        run.incident_count = sum(1 for d in drifts if d > threshold)
        
        # Clustering
        cluster_instability = 0.0
        if len(embeddings) >= 5:
            emb_array = np.array(embeddings)
            try:
                n_neighbors = min(15, len(emb_array) - 1)
                if n_neighbors < 2: n_neighbors = 2
                reducer = umap.UMAP(n_neighbors=n_neighbors, n_components=5, metric='cosine', random_state=42)
                umap_embs = reducer.fit_transform(emb_array)
                
                clusterer = hdbscan.HDBSCAN(min_cluster_size=min(5, len(emb_array)), metric='euclidean')
                labels = clusterer.fit_predict(umap_embs)
                
                unique_labels = set(labels)
                excess_list = []
                
                for label in unique_labels:
                    if label == -1: continue # noise
                    cluster_indices = [i for i, l in enumerate(labels) if l == label]
                    cluster_drifts = [drifts[i] for i in cluster_indices]
                    avg_d = sum(cluster_drifts) / len(cluster_drifts)
                    
                    vc = models.ValidationCluster(
                        validation_run_id=run.id,
                        cluster_name=f"Validation Cluster {label}",
                        cluster_size=len(cluster_indices),
                        avg_drift=avg_d,
                        threshold=threshold
                    )
                    db.add(vc)
                    
                    excess = max(0, avg_d - threshold)
                    excess_list.append(excess)
                
                if excess_list:
                    cluster_instability = sum(excess_list) / len(excess_list)
            except Exception as e:
                print(f"Clustering error: {e}")
        
        run.cluster_instability = min(100.0, cluster_instability)
        
        # Executive Score
        # Validation Score = (0.4 * Mean Drift) + (0.3 * Incident Rate) + (0.3 * Cluster Instability)
        incident_rate = (run.incident_count / len(drifts)) * 100
        val_score = (0.4 * run.mean_drift) + (0.3 * incident_rate) + (0.3 * run.cluster_instability)
        run.validation_score = min(100.0, val_score)
        
        if run.validation_score < 25: run.risk_level = "LOW"
        elif run.validation_score < 50: run.risk_level = "MEDIUM"
        elif run.validation_score < 75: run.risk_level = "HIGH"
        else: run.risk_level = "CRITICAL"
        
        run.status = "COMPLETED"
        
    except Exception as e:
        run.status = "FAILED"
        print(f"Validation run failed: {e}")
        
    run.runtime_seconds = time.time() - start_time
    db.commit()
    db.close()
