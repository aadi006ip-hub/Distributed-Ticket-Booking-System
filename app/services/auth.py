from datetime import datetime, timedelta, timezone
import hashlib, hmac, secrets
from uuid import uuid4
import jwt
from fastapi import HTTPException
from pydantic import BaseModel, Field
from psycopg.errors import UniqueViolation
from app.common import db, make_app, JWT_SECRET

app = make_app('Authentication Service')
class Credentials(BaseModel):
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=8,max_length=128)

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384,r=8,p=1).hex()
    return f'{salt}:{digest}'

def token(uid):
    return {'access_token':jwt.encode({'sub':str(uid),'exp':datetime.now(timezone.utc)+timedelta(hours=1)},JWT_SECRET,algorithm='HS256'),'token_type':'bearer'}

@app.post('/auth/register', status_code=201)
def register(body: Credentials):
    uid = uuid4()
    try:
        with db() as conn:
            conn.execute('INSERT INTO users VALUES (%s,%s,%s)',(uid,body.email.strip().lower(),password_hash(body.password)))
    except UniqueViolation:
        raise HTTPException(409,'Email already registered')
    return token(uid)

@app.post('/auth/login')
def login(body: Credentials):
    with db() as conn:
        row = conn.execute('SELECT * FROM users WHERE email=%s',(body.email.strip().lower(),)).fetchone()
    if not row or not hmac.compare_digest(row['password_hash'],password_hash(body.password,row['password_hash'].split(':')[0])):
        raise HTTPException(401,'Invalid credentials')
    return token(row['id'])
