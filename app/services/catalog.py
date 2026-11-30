import json
import redis
from fastapi import HTTPException
from app.common import db, cache, make_app
app = make_app('Event and Seat Query Service')

@app.get('/events')
def events():
    with db() as conn:
        return conn.execute('SELECT * FROM events ORDER BY id').fetchall()

@app.get('/events/{event_id}/shows')
def shows(event_id: int):
    with db() as conn:
        return conn.execute('SELECT * FROM shows WHERE event_id=%s ORDER BY starts_at',(event_id,)).fetchall()

@app.get('/shows/{show_id}/seats')
def seats(show_id: int):
    key=f'seats:{show_id}'
    try:
        value=cache.get(key)
        if value is not None:
            return json.loads(value)
    except redis.RedisError:
        pass
    with db() as conn:
        if not conn.execute('SELECT 1 FROM shows WHERE id=%s',(show_id,)).fetchone():
            raise HTTPException(404,'Show not found')
        rows=conn.execute("""SELECT seat_id,price_cents,CASE WHEN status='LOCKED' AND hold_until<=now()
            THEN 'AVAILABLE' ELSE status END AS status FROM show_seats WHERE show_id=%s ORDER BY seat_id""",(show_id,)).fetchall()
    try:
        cache.set(key,json.dumps(rows),ex=2)
    except redis.RedisError:
        pass
    return rows
