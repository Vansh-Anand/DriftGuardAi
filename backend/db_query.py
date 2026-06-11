import sqlite3; conn = sqlite3.connect('driftguard.db'); cur = conn.cursor(); cur.execute('SELECT id, status, drift_score FROM incidents ORDER BY created_at DESC LIMIT 1'); print(cur.fetchone())
