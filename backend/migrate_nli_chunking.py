import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "driftguard.db")

def migrate():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    columns_to_add = [
        ("drift_results", "chunk_count", "INTEGER DEFAULT 1"),
        ("drift_results", "max_contradiction", "FLOAT"),
        ("drift_results", "mean_contradiction", "FLOAT"),
        ("drift_results", "is_truncated", "BOOLEAN DEFAULT 0"),
        ("experiments", "chunk_count", "INTEGER DEFAULT 1"),
        ("experiments", "max_contradiction", "FLOAT"),
        ("experiments", "mean_contradiction", "FLOAT"),
        ("experiments", "is_truncated", "BOOLEAN DEFAULT 0"),
    ]

    for table, col_name, col_type in columns_to_add:
        try:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")
            print(f"Added {col_name} to {table}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e).lower():
                print(f"Column {col_name} already exists in {table}")
            else:
                print(f"Error adding {col_name} to {table}: {e}")

    conn.commit()
    conn.close()
    print("Migration complete!")

if __name__ == "__main__":
    migrate()
