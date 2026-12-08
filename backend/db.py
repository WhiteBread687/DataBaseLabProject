import os
from flask import g
import pymysql

def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(host=os.getenv('DB_HOST','127.0.0.1'), port=int(os.getenv('DB_PORT','3306')), user=os.environ['DB_USER'], password=os.getenv('DB_PASSWORD',''), database=os.getenv('DB_NAME','student_task_manager'), charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor, autocommit=True)
    return g.db

def query(sql, params=(), one=False):
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone() if one else cursor.fetchall()

def execute(sql, params=()):
    with get_db().cursor() as cursor:
        return cursor.execute(sql, params)

def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()
