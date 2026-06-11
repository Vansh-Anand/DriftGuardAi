import sqlite3

def upgrade():
    conn = sqlite3.connect('driftguard.db')
    cursor = conn.cursor()
    
    tables = ['drift_results', 'experiments', 'incidents']
    columns = [
        ('training_mode', 'VARCHAR'),
        ('real_sample_count', 'INTEGER'),
        ('model_version', 'VARCHAR')
    ]
    
    for table in tables:
        for col_name, col_type in columns:
            try:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")
                print(f"Added {col_name} to {table}")
            except sqlite3.OperationalError as e:
                # Column might already exist
                print(f"Skipping {col_name} for {table}: {e}")
                
    conn.commit()
    conn.close()

if __name__ == "__main__":
    upgrade()
