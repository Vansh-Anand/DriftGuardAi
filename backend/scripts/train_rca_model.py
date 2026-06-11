import numpy as np
import pandas as pd
import xgboost as xgb
import pickle
import os

def generate_synthetic_data(n_samples=5000):
    np.random.seed(42)
    
    # Generate features
    model_changed = np.random.binomial(1, 0.5, n_samples)
    prompt_changed = np.random.binomial(1, 0.5, n_samples)
    
    # model_size_delta: difference in model parameter size (e.g. 70 - 8 = 62)
    model_size_delta = np.where(model_changed, np.random.normal(30, 20, n_samples), 0)
    
    # prompt_length_delta: difference in prompt length
    prompt_length_delta = np.where(prompt_changed, np.random.normal(50, 200, n_samples), 0)
    
    cluster_id = np.random.randint(0, 10, n_samples)
    
    # Contradiction score and judge score
    contradiction_score = np.random.uniform(0, 100, n_samples)
    judge_score = np.random.uniform(0, 1, n_samples)
    
    drift_score = np.random.uniform(0, 100, n_samples)
    response_length_delta = np.random.normal(0, 100, n_samples)
    
    df = pd.DataFrame({
        'model_changed': model_changed,
        'prompt_changed': prompt_changed,
        'model_size_delta': model_size_delta,
        'prompt_length_delta': prompt_length_delta,
        'cluster_id': cluster_id,
        'drift_score': drift_score,
        'contradiction_score': contradiction_score,
        'judge_score': judge_score,
        'response_length_delta': response_length_delta
    })
    
    labels = []
    for i in range(n_samples):
        mc = df.loc[i, 'model_changed']
        pc = df.loc[i, 'prompt_changed']
        
        # Rule-based logic with noise to simulate real-world labels
        if mc and pc:
            labels.append("MULTI_FACTOR_DRIFT")
        elif mc and not pc:
            labels.append("MODEL_DRIFT")
        elif pc and not mc:
            labels.append("PROMPT_DRIFT")
        else:
            labels.append("DATA_DISTRIBUTION_SHIFT")
            
    df['root_cause'] = labels
    return df

def train_model():
    print("Generating synthetic data...")
    df = generate_synthetic_data(5000)
    
    # Encode labels
    label_map = {
        "MODEL_DRIFT": 0,
        "PROMPT_DRIFT": 1,
        "MULTI_FACTOR_DRIFT": 2,
        "DATA_DISTRIBUTION_SHIFT": 3
    }
    df['label'] = df['root_cause'].map(label_map)
    
    X = df.drop(columns=['root_cause', 'label'])
    y = df['label']
    
    print("Training XGBoost Classifier...")
    model = xgb.XGBClassifier(
        objective='multi:softprob', 
        num_class=4,
        eval_metric='mlogloss',
        use_label_encoder=False,
        random_state=42
    )
    
    model.fit(X, y)
    
    # Ensure directory exists
    os.makedirs('models_bin', exist_ok=True)
    
    # Save the model
    model_path = 'models_bin/rca_xgboost.json'
    model.save_model(model_path)
    print(f"Model saved to {model_path}")

if __name__ == "__main__":
    train_model()
