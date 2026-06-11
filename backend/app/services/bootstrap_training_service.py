import os
import json
import numpy as np
import pandas as pd
import xgboost as xgb
from datetime import datetime, timezone
import random

MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'models_bin')
MODEL_PATH = os.path.join(MODEL_DIR, 'rca_xgboost.json')
METADATA_PATH = os.path.join(MODEL_DIR, 'rca_model_metadata.json')

LABEL_MAP_INV = {
    "MODEL_DRIFT": 0,
    "PROMPT_DRIFT": 1,
    "MULTI_FACTOR_DRIFT": 2,
    "DATA_DISTRIBUTION_SHIFT": 3
}

def get_model_metadata():
    if os.path.exists(METADATA_PATH):
        try:
            with open(METADATA_PATH, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "training_mode": "SYNTHETIC_BOOTSTRAP",
        "real_sample_count": 0,
        "model_version": "RCA-v1.0",
        "last_retrained_at": None
    }

def update_model_metadata(training_mode: str, real_sample_count: int, model_version: str):
    os.makedirs(MODEL_DIR, exist_ok=True)
    metadata = {
        "training_mode": training_mode,
        "real_sample_count": real_sample_count,
        "model_version": model_version,
        "last_retrained_at": datetime.now(timezone.utc).isoformat()
    }
    with open(METADATA_PATH, 'w') as f:
        json.dump(metadata, f, indent=4)
    return metadata

def generate_bootstrap_dataset(n_samples=200):
    np.random.seed(42)
    random.seed(42)
    
    data = []
    
    for _ in range(n_samples):
        model_changed = np.random.choice([0, 1])
        prompt_changed = np.random.choice([0, 1])
        
        # Labeling based strictly on rules
        if model_changed == 1 and prompt_changed == 0:
            label = "MODEL_DRIFT"
        elif prompt_changed == 1 and model_changed == 0:
            label = "PROMPT_DRIFT"
        elif model_changed == 1 and prompt_changed == 1:
            label = "MULTI_FACTOR_DRIFT"
        else:
            label = "DATA_DISTRIBUTION_SHIFT"
            
        model_size_delta = np.random.normal(loc=0, scale=30) if model_changed else 0.0
        prompt_length_delta = np.random.normal(loc=0, scale=100) if prompt_changed else 0.0
        days_since_change = np.random.randint(0, 30)
        cluster_id = np.random.randint(0, 10)
        
        drift_score = np.clip(np.random.normal(loc=50, scale=20), 0, 100)
        contradiction_score = np.clip(np.random.normal(loc=0.5, scale=0.2), 0, 1)
        judge_score = np.clip(np.random.normal(loc=0.5, scale=0.2), 0, 1)
        response_length_delta = np.random.normal(loc=0, scale=50)
        
        data.append({
            'model_changed': model_changed,
            'prompt_changed': prompt_changed,
            'model_size_delta': model_size_delta,
            'prompt_length_delta': prompt_length_delta,
            'days_since_change': days_since_change,
            'cluster_id': cluster_id,
            'drift_score': drift_score,
            'contradiction_score': contradiction_score,
            'judge_score': judge_score,
            'response_length_delta': response_length_delta,
            'label': LABEL_MAP_INV[label]
        })
        
    return pd.DataFrame(data)

def train_xgboost_model(df: pd.DataFrame, training_mode: str, real_sample_count: int, model_version: str):
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    X = df.drop(columns=['label'])
    y = df['label']
    
    model = xgb.XGBClassifier(
        objective='multi:softprob',
        num_class=4,
        eval_metric='mlogloss',
        seed=42,
        use_label_encoder=False
    )
    
    model.fit(X, y)
    model.save_model(MODEL_PATH)
    
    update_model_metadata(training_mode, real_sample_count, model_version)
    
    print(f"XGBoost model retrained! Mode: {training_mode}, Samples: {real_sample_count}")
    return True

def retrain_xgboost_with_real_data():
    from app.database.connection import SessionLocal
    from app.models.models import Experiment
    
    db = SessionLocal()
    try:
        experiments = db.query(Experiment).filter(
            Experiment.root_cause != None, 
            Experiment.root_cause != ""
        ).all()
        
        real_count = len(experiments)
        
        if real_count < 30:
            print(f"Not enough real samples to retrain ({real_count}/30). Using synthetic bootstrap.")
            df = generate_bootstrap_dataset(200)
            train_xgboost_model(df, "SYNTHETIC_BOOTSTRAP", real_count, "RCA-v1.0")
            return
            
        training_mode = "HYBRID" if real_count < 100 else "REAL_DATA"
        version_num = 1.1 if training_mode == "HYBRID" else 2.0
        model_version = f"RCA-v{version_num}"
        
        data = []
        for exp in experiments:
            if exp.root_cause not in LABEL_MAP_INV:
                continue
                
            model_changed = 1 if exp.baseline_model != exp.candidate_model else 0
            prompt_changed = 1 if exp.baseline_prompt != exp.candidate_prompt else 0
            
            prompt_length_delta = len(exp.candidate_prompt or "") - len(exp.baseline_prompt or "")
            response_length_delta = len(exp.candidate_response or "") - len(exp.baseline_response or "")
            
            import re
            def extract_size(name):
                match = re.search(r'(\d+)b', (name or "").lower())
                if match:
                    return float(match.group(1))
                return 0.0
            
            model_size_delta = extract_size(exp.candidate_model) - extract_size(exp.baseline_model)
            days_since_change = 0 # Default since we don't track historical update times
            
            # Use category hash to get cluster_id, same as main.py
            # Since experiment doesn't have category directly, default to 0 or use heuristic
            cluster_id = 0 
            
            data.append({
                'model_changed': model_changed,
                'prompt_changed': prompt_changed,
                'model_size_delta': model_size_delta,
                'prompt_length_delta': prompt_length_delta,
                'days_since_change': days_since_change,
                'cluster_id': cluster_id,
                'drift_score': exp.drift_score or 0.0,
                'contradiction_score': exp.contradiction_score or 0.0,
                'judge_score': exp.judge_score or 0.0,
                'response_length_delta': response_length_delta,
                'label': LABEL_MAP_INV[exp.root_cause]
            })
            
        real_df = pd.DataFrame(data)
        
        # If hybrid, append synthetic data to fill the gap up to 200 samples
        if training_mode == "HYBRID":
            synth_needed = 200 - len(real_df)
            if synth_needed > 0:
                synth_df = generate_bootstrap_dataset(synth_needed)
                df = pd.concat([real_df, synth_df], ignore_index=True)
            else:
                df = real_df
        else:
            df = real_df
            
        train_xgboost_model(df, training_mode, real_count, model_version)
        
        # Reload the global model in the engine
        import app.services.root_cause_engine as engine
        if os.path.exists(MODEL_PATH):
            engine.model.load_model(MODEL_PATH)
            import shap
            engine.explainer = shap.TreeExplainer(engine.model)
            
    finally:
        db.close()

if __name__ == "__main__":
    df = generate_bootstrap_dataset(200)
    train_xgboost_model(df, "SYNTHETIC_BOOTSTRAP", 0, "RCA-v1.0")
