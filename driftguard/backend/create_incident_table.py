import sqlite3

def create_incidents_table():
    conn = sqlite3.connect('driftguard.db')
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS incidents (
        id VARCHAR PRIMARY KEY,
        drift_result_id INTEGER REFERENCES drift_results(id),
        query VARCHAR NOT NULL,
        drift_score FLOAT NOT NULL,
        status VARCHAR NOT NULL DEFAULT 'OPEN',
        root_cause VARCHAR,
        confidence FLOAT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    ''')
    
    conn.commit()
    conn.close()
    print("Created incidents table successfully.")

if __name__ == '__main__':
    create_incidents_table()
