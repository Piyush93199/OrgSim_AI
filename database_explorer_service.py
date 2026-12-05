"""Safe read-only database browsing; no arbitrary SQL input."""
from contextlib import contextmanager
from psycopg2 import sql
from psycopg2.extras import RealDictCursor
from database import get_connection

SOURCES = {"Main": get_connection}

@contextmanager
def connect(source):
    if source not in SOURCES:
        raise ValueError("Unknown connection")
    connection = SOURCES[source]()
    try:
        connection.set_session(readonly=True, autocommit=True)
        with connection.cursor() as cur:
            cur.execute("SELECT current_database()")
            if cur.fetchone()[0] != "orgsim":
                raise RuntimeError("Expected Main database orgsim")
        yield connection
    finally:
        connection.close()

def metadata(source):
    with connect(source) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT current_database() AS database, current_user AS username, inet_server_addr()::text AS host, inet_server_port() AS port, version() AS version")
            return dict(cur.fetchone())

def tables(source):
    with connect(source) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT table_schema, table_name FROM information_schema.tables
                WHERE table_type='BASE TABLE' AND table_schema NOT IN ('pg_catalog','information_schema')
                AND has_table_privilege(format('%I.%I',table_schema,table_name),'SELECT')
                ORDER BY table_schema,table_name""")
            return [dict(row) for row in cur.fetchall()]

def _checked_table(source, schema, table):
    if (schema, table) not in {(r['table_schema'],r['table_name']) for r in tables(source)}:
        raise ValueError("Table not available for browsing")

def columns(source, schema, table):
    _checked_table(source,schema,table)
    with connect(source) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT column_name,data_type,is_nullable FROM information_schema.columns
                WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position""",(schema,table))
            return [dict(row) for row in cur.fetchall()]

def keys(source,schema,table):
    _checked_table(source,schema,table)
    with connect(source) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT tc.constraint_type, kcu.column_name, ccu.table_schema AS foreign_schema,
              ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
              FROM information_schema.table_constraints tc
              JOIN information_schema.key_column_usage kcu ON tc.constraint_name=kcu.constraint_name
                 AND tc.table_schema=kcu.table_schema
              LEFT JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name=tc.constraint_name
                 AND ccu.constraint_schema=tc.table_schema
              WHERE tc.table_schema=%s AND tc.table_name=%s
                AND tc.constraint_type IN ('PRIMARY KEY','FOREIGN KEY')
              ORDER BY tc.constraint_type,kcu.ordinal_position""",(schema,table))
            return [dict(row) for row in cur.fetchall()]

def browse(source,schema,table,page=1,page_size=25,search_column=None,search_text=None):
    _checked_table(source,schema,table)
    fields={r['column_name'] for r in columns(source,schema,table)}
    if search_column and search_column not in fields:
        raise ValueError("Invalid filter column")
    page=max(1,int(page)); page_size=min(100,max(1,int(page_size)))
    relation=sql.Identifier(schema,table)
    where=sql.SQL('')
    params=[]
    if search_column and search_text:
        where=sql.SQL(' WHERE CAST({} AS TEXT) ILIKE %s').format(sql.Identifier(search_column))
        params=['%'+str(search_text).replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%']
        where=sql.SQL(' WHERE CAST({} AS TEXT) ILIKE %s ESCAPE \'\\\'').format(sql.Identifier(search_column))
    with connect(source) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql.SQL('SELECT COUNT(*) AS total FROM {}').format(relation)+where,params)
            total=cur.fetchone()['total']
            query=sql.SQL('SELECT * FROM {}').format(relation)+where+sql.SQL(' LIMIT %s OFFSET %s')
            cur.execute(query,params+[page_size,(page-1)*page_size])
            return total,[dict(r) for r in cur.fetchall()]
