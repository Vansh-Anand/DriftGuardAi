import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from sqlalchemy import text
from app.database.connection import engine

def migrate():
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE experiments ADD COLUMN source_trace_id VARCHAR(255) DEFAULT NULL;"))
            conn.commit()
            print("Successfully added source_trace_id column.")
        except Exception as e:
            print(f"Migration failed (maybe already exists?): {e}")

if __name__ == "__main__":
    migrate()
