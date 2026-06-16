<div align="center">
  <h1>🛡️ DriftGuard AI - RAG Observability Platform</h1>
</div>

<div align="center">

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-000000?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)

</div>

A modern, full-stack AI observability platform built with FastAPI, React, Qdrant, and PostgreSQL, featuring real-time drift detection, semantic clustering, and autonomous root cause analysis.

## DriftGuard
A platform for monitoring, evaluating, and self-healing Retrieval-Augmented Generation (RAG) applications built with Python, React, and HuggingFace models.

🚀 **Live Demo:** [Add your demo link here]

A modern AI observability platform built using FastAPI, React, UMAP, HDBSCAN, and Sentence Transformers.

## ✨ Features

📊 **Behavioral DNA & Anomaly Detection**
- Mathematically fingerprint AI behavior without ground truth labels
- Time-Series Aggregation & Anomaly Detection
- Detect high severity anomalies with dynamic thresholds
- Real-time visualizations using Recharts
- Evaluates Faithfulness, Answer Relevance, and Context Precision

🔍 **Semantic Drift & Root Cause Engine**
- NLI-based LLM-as-a-Judge contradiction engine
- Deterministic and XGBoost ML decision trees for Root Cause attribution
- Configuration Drift Scoring independent of behavioral output
- High-dimensional vector semantic similarity comparison

🧩 **Clustering & Validation Lab**
- Density-Based Clustering (HDBSCAN) for unsupervised topic discovery
- Dimensionality Reduction (UMAP) for visual topic exploration
- Exponential Backoff & Retry Logic for rate-limits
- Synthetic Bootstrap Hooks for continuous model retraining
- Dynamic Thresholding & Cluster Status engine

🔐 **Secure & Robust Architecture**
- Dynamic multi-provider factory (Groq, Anthropic, OpenAI, Gemini, Ollama)
- Immutable audit log of all experiments with data quality filtering
- Soft-deletion of dev/test records protecting production metrics
- K-Nearest Neighbors (KNN) Vector Similarity Search across millions of logs

## 🛠️ Tech Stack

**Frontend**
- **React 18 & Vite** - Modern React framework with rapid build tooling
- **Tailwind CSS** - Utility-first CSS framework for styling
- **Recharts** - Data visualization for anomaly and metric dashboards
- **React Router v6** - Robust navigation and page routing

**Backend & Database**
- **FastAPI (Python)** - Asynchronous, high-performance API endpoints
- **PostgreSQL & SQLite** - Relational data persistence with SQLAlchemy ORM
- **Qdrant** - Vector Database for high-dimensional semantic embeddings
- **Sentence-Transformers** - Structural semantic embeddings

**Machine Learning & Development Tools**
- **scikit-learn & xgboost** - ML fallback Root Cause Analysis engine
- **umap-learn & hdbscan** - Non-linear dimensionality reduction and density clustering
- **Alembic** - Database migration management
- **HuggingFace** - Open-source ML models (e.g. DeBERTa NLI)

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Docker (for Qdrant vector DB)
- LLM API Keys (Gemini, OpenAI, Groq, etc.)

### Installation
Clone the repository:
```bash
git clone https://github.com/yourusername/driftguard.git
cd driftguard
```

Start the Vector Database (Qdrant):
```bash
docker run -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/qdrant_storage:/qdrant/storage:z \
    qdrant/qdrant
```

Setup Backend (FastAPI):
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Environment Configuration:
Create a `.env` file in the `backend` directory:
```env
QDRANT_URL=http://localhost:6333
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/driftguard
# For SQLite use: DATABASE_URL=sqlite:///./driftguard.db
GEMINI_API_KEY=your_gemini_api_key
```

Run the Demo Data Generator & Start Server:
```bash
python scripts/generate_demo_data.py
uvicorn app.main:app --reload --port 8000
```

Setup Frontend:
```bash
cd ../frontend
npm install
npm run dev
```
Open your browser and navigate to `http://localhost:5173`.

## 🔧 Available Scripts

**Backend:**
- `uvicorn app.main:app --reload` - Start the API server
- `alembic upgrade head` - Run DB migrations
- `python scripts/generate_demo_data.py` - Seed test data

**Frontend:**
- `npm run dev` - Start React dev server
- `npm run build` - Build for production
- `npm run preview` - Preview production build locally

## 🌟 Key Components

**DriftLab.jsx**
- Manages LLM-as-a-judge comparison interface
- Calculates semantic drift and contradiction scores
- Uncovers configuration drift discrepancies visually

**ValidationLab.jsx**
- Bulk executes dataset evaluations with intelligent rate-limit backoff
- Generates synthetic bootstrapped training data for the RCA model
- Determines overall platform risk score

**Clusters.jsx**
- Explores massive Qdrant datasets via UMAP 2D projection
- Autonomously assigns emergent topics to traces using HDBSCAN

**Built by Vansh Anand**

Transform your RAG applications with DriftGuard - Where reliability meets production observability.
