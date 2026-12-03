import os

def connect():
    import psycopg
    return psycopg.connect(os.environ.get('DATABASE_URL','postgresql://vehicle:vehicle_local@localhost:5432/vehicles'))

def record(job,track,kind,color,direction):
    with connect() as conn:
        conn.execute('INSERT INTO events (job_id,tracking_id,vehicle_type,colour,direction) VALUES (%s,%s,%s,%s,%s) ON CONFLICT (job_id,tracking_id) DO NOTHING',(job,track,kind,color,direction))

def analytics():
    from psycopg.rows import dict_row
    with connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        result={}
        for key,field in [('types','vehicle_type'),('colours','colour'),('history',"date_trunc('hour', timestamp)")]:
            cur.execute(f'SELECT {field} AS name, count(*) AS value FROM events GROUP BY 1 ORDER BY 1'); result[key]=cur.fetchall()
        cur.execute('SELECT count(*) AS total FROM events'); result.update(cur.fetchone())
        cur.execute('SELECT * FROM events ORDER BY timestamp DESC LIMIT 100'); result['recent']=cur.fetchall(); return result
