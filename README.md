# 🛡️ DriftGuard AI 
### The Open-Source Reliability & Observability Platform for RAG Systems

DriftGuard is an advanced AI observability platform designed to monitor, evaluate, and self-heal Retrieval-Augmented Generation (RAG) applications. It goes beyond simple prompt logging by mathematically fingerprinting AI behavior, clustering unseen topics, and automatically detecting and remediating statistical drift in production.

![DriftGuard UI](./frontend/public/vite.svg) *A modern, dark-mode command center built with React & Tailwind.*

---

## 🌟 Key Features

### 1. 🧠 Embedding Intelligence (Qdrant & SentenceTransformers)
Every user query and AI response is converted into high-dimensional vectors using `all-MiniLM-L6-v2`. These embeddings are stored in a **Qdrant Vector Database**, allowing DriftGuard to instantly recall semantically similar historical traces.

### 2. 🌌 Unsupervised Behavioral Clustering (UMAP + HDBSCAN)
Instead of relying on manual tags, DriftGuard applies **UMAP** dimensionality reduction and **HDBSCAN** clustering to your production traffic. It automatically discovers emergent behavioral segments (e.g., "Pricing Inquiries", "Authentication Issues", "Outliers") entirely unsupervised.

### 3. ⚖️ LLM-as-a-Judge Evaluation (RAGAS)
DriftGuard continuously evaluates your traces using the **RAGAS framework** against an LLM Judge (e.g., GPT-4 / Gemini). It calculates precision metrics without needing human-labeled ground truth:
- **Faithfulness:** Did the AI hallucinate?
- **Answer Relevance:** Did the AI actually answer the user's question?
- **Context Precision:** Was the retrieved context useful?

### 4. 🧬 Behavioral DNA Fingerprinting
DriftGuard takes the evaluation metrics and compiles them into a 5-dimensional signature known as "Behavioral DNA". This creates an absolute mathematical baseline for how your RAG system *should* behave.

### 5. 📉 Statistical Drift Detection
Using rolling averages and Z-Score thresholding, DriftGuard constantly monitors your Behavioral DNA. If your system's Faithfulness suddenly drops by 2 standard deviations, DriftGuard triggers a high-severity alert.

### 6. 🔍 Root Cause Attribution
When drift occurs, the Root Cause Engine analyzes metadata changes. If the model remained the same but the Prompt version changed, it attributes the degradation to "Prompt Drift" with a statistical confidence score.

### 7. 💡 AI-Assisted Remediation
DriftGuard doesn't just tell you something broke; it tells you how to fix it. The Recommendation Engine maps the Root Cause to actionable engineering prescriptions (e.g., "Rollback to Prompt v2" or "Increase Retriever Top-K parameter").

---

## 🛠️ Architecture & Tech Stack

### Frontend (Command Center)
- **Framework:** React 18 + Vite
- **Styling:** Tailwind CSS + Lucide Icons
- **Data Visualization:** Recharts (Area Charts, Radar Charts)
- **Routing:** React Router

### Backend (Data & ML Pipeline)
- **Framework:** FastAPI (Python)
- **Database (Relational):** 
  - **Development:** SQLite
  - **Production:** PostgreSQL (via SQLAlchemy & Alembic)
- **Database (Vector):** Qdrant (Stores semantic embeddings)
- **Machine Learning:** 
  - `sentence-transformers` (all-MiniLM-L6-v2)
  - `scikit-learn` (HDBSCAN)
  - `umap-learn`
- **Evaluation:** `ragas` + `langchain`

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/driftguard.git
cd driftguard
```

### 2. Start the Vector Database (Qdrant)
Ensure you have Docker installed, then spin up Qdrant:
```bash
docker run -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/qdrant_storage:/qdrant/storage:z \
    qdrant/qdrant
```

### 3. Setup the Backend (FastAPI)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup Environment Variables (.env)
echo "QDRANT_URL=http://localhost:6333" > .env
echo "DATABASE_URL=postgresql://postgres:postgres@localhost:5432/driftguard" >> .env
# For local development without PostgreSQL, use:
# echo "DATABASE_URL=sqlite:///./driftguard.db" >> .env
echo "GEMINI_API_KEY=your_api_key_here" >> .env

# Run the Demo Data Generator
python scripts/generate_demo_data.py

# Start the API Server
uvicorn app.main:app --reload --port 8000
```

### 4. Setup the Frontend (React)
```bash
cd ../frontend
npm install
npm run dev
```

The Command Center will be available at `http://localhost:5173`.

---

## 👨‍💻 Developed By
**Vansh Anand**  
An advanced demonstration of MLOps, LLMOps, and Full-Stack Engineering capabilities.
