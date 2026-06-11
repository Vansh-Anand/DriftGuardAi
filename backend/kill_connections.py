import psycopg2
conn = psycopg2.connect('postgresql://postgres:vansh15@localhost:5432/postgres')
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='driftguard' AND pid != pg_backend_pid();")
print('Connections terminated.')
