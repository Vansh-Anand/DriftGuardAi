import os
import json
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.orm import sessionmaker

def safe_json_load(data):
    if not data:
        return None
    if isinstance(data, (dict, list)):
        return data
    try:
        return json.loads(data)
    except:
        return [data]

def migrate():
    # Setup engines
    sqlite_url = "sqlite:///./driftguard.db"
    pg_url = "postgresql+psycopg2://postgres:vansh15@localhost:5432/driftguard"
    
    sqlite_engine = create_engine(sqlite_url)
    pg_engine = create_engine(pg_url)
    
    sqlite_meta = MetaData()
    sqlite_meta.reflect(bind=sqlite_engine)
    
    pg_meta = MetaData()
    pg_meta.reflect(bind=pg_engine)
    
    # Tables to migrate in dependency order
    tables = [
        "system_settings",
        "clusters",
        "traces",
        "benchmarks",
        "evaluations",
        "drift_reports",
        "behavioral_dnas",
        "root_causes",
        "recommendations",
        "drift_results",
        "cluster_drift",
        "incidents",
        "experiments",
        "validation_runs",
        "validation_clusters",
        "migration_audit_log"
    ]
    
    with sqlite_engine.connect() as sq_conn, pg_engine.connect() as pg_conn:
        for table_name in tables:
            print(f"Migrating {table_name}...")
            
            # Delete existing in pg to be safe (if running multiple times)
            pg_table = pg_meta.tables.get(table_name)
            if pg_table is None:
                print(f"Table {table_name} not found in Postgres. Skipping.")
                continue
                
            sq_table = sqlite_meta.tables.get(table_name)
            if sq_table is None:
                print(f"Table {table_name} not found in SQLite. Skipping.")
                continue
            
            # Fetch data
            result = sq_conn.execute(sq_table.select())
            rows = result.fetchall()
            
            if not rows:
                print(f"  No data to migrate for {table_name}.")
                continue
            
            # Get columns to identify JSON fields
            json_cols = []
            if table_name in ["drift_results", "incidents", "experiments"]:
                json_cols = ["evidence"]
                
            insert_data = []
            for row in rows:
                row_dict = dict(row._mapping)
                for col in json_cols:
                    if row_dict.get(col) is not None:
                        row_dict[col] = safe_json_load(row_dict[col])
                insert_data.append(row_dict)
                
            # Insert into pg
            with pg_conn.begin():
                pg_conn.execute(pg_table.delete())
                pg_conn.execute(pg_table.insert(), insert_data)
                print(f"  Inserted {len(insert_data)} rows into {table_name}.")
                
            # Update sequences for integer primary keys
            # Get the primary key column
            pk_col = list(pg_table.primary_key.columns)[0]
            if pk_col.type.python_type is int:
                seq_name = f"{table_name}_{pk_col.name}_seq"
                try:
                    with pg_conn.begin():
                        pg_conn.execute(text(f"SELECT setval('{seq_name}', COALESCE((SELECT MAX({pk_col.name})+1 FROM {table_name}), 1), false)"))
                except Exception as e:
                    print(f"  Warning: Could not update sequence {seq_name}: {e}")

if __name__ == "__main__":
    migrate()
