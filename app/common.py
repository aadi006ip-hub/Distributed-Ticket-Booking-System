import os
import hmac
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
import redis
import jwt
from fastapi import Header, HTTPException, FastAPI, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://ticket:local-demo-password@localhost:5432/ticket')
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
JWT_SECRET = os.getenv('JWT_SECRET', 'local-demo-jwt-secret-change-before-deploying')
INTERNAL_TOKEN = os.getenv('INTERNAL_TOKEN', 'local-demo-internal-token-change-me')
HOLD_SECONDS = int(os.getenv('HOLD_SECONDS', '300'))
PAYMENT_URL = os.getenv('PAYMENT_URL', 'http://payment:8000')
KAFKA_BOOTSTRAP = os.getenv('KAFKA_BOOTSTRAP', 'kafka:9092')

def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)

cache = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=1, socket_connect_timeout=1)
bearer = HTTPBearer(auto_error=False)

def user_id(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    from uuid import UUID
    try:
        if credentials is None:
            raise ValueError()
        return UUID(jwt.decode(credentials.credentials, JWT_SECRET, algorithms=['HS256'], options={'require':['exp','sub']})['sub'])
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        raise HTTPException(401, 'Invalid or missing access token')

def internal(x_internal_token: str = Header(default='')):
    if not hmac.compare_digest(x_internal_token, INTERNAL_TOKEN):
        raise HTTPException(403, 'Forbidden')

def request_hash(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def emit(conn, event_type, booking_id, **payload):
    event_id = uuid4()
    conn.execute('INSERT INTO outbox_events(id,event_type,booking_id,payload) VALUES (%s,%s,%s,%s)',
                 (event_id,event_type,booking_id,Jsonb({'event_id':str(event_id),'booking_id':str(booking_id),'type':event_type,**payload})))

def invalidate(show_id):
    try:
        cache.delete(f'seats:{show_id}')
    except redis.RedisError:
        pass

def make_app(name):
    app = FastAPI(title=name)
    @app.get('/health')
    def health():
        with db() as conn:
            conn.execute('SELECT 1')
        return {'status':'ok'}
    return app
