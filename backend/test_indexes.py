import psycopg2
conn=psycopg2.connect('postgresql://postgres:vansh15@localhost:5432/driftguard')
cur=conn.cursor()
cur.execute('SELECT indexname, indexdef FROM pg_indexes WHERE tablename=\'incidents\'')
print('Incidents:', cur.fetchall())
cur.execute('SELECT indexname, indexdef FROM pg_indexes WHERE tablename=\'traces\'')
print('Traces:', cur.fetchall())
