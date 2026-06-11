import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL or not DATABASE_URL.startswith("postgresql"):
    raise RuntimeError("CRITICAL STARTUP ERROR: PostgreSQL DATABASE_URL is not set or invalid. Silent SQLite fallback is disabled.")

connect_args = {
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 5
}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

# Immediate connection verification
try:
    with engine.connect() as conn:
        print("Successfully connected to PostgreSQL.")
except Exception as e:
    raise RuntimeError(f"CRITICAL STARTUP ERROR: Could not connect to PostgreSQL database. {e}")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
