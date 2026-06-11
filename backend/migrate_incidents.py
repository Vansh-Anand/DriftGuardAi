import sqlite3

def migrate():
    conn = sqlite3.connect("driftguard.db")
    cursor = conn.cursor()
    
    # Check if columns exist first
    cursor.execute("PRAGMA table_info(incidents)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "mean_drift" not in columns:
        cursor.execute("ALTER TABLE incidents ADD COLUMN mean_drift REAL")
    if "ci_lower" not in columns:
        cursor.execute("ALTER TABLE incidents ADD COLUMN ci_lower REAL")
    if "ci_upper" not in columns:
        cursor.execute("ALTER TABLE incidents ADD COLUMN ci_upper REAL")
    if "sample_count" not in columns:
        cursor.execute("ALTER TABLE incidents ADD COLUMN sample_count INTEGER")
        
    conn.commit()
    conn.close()
    print("Migration successful")

if __name__ == "__main__":
    migrate()
