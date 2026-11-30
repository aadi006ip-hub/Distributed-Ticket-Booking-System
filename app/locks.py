from contextlib import contextmanager
from uuid import uuid4
import redis
from fastapi import HTTPException
from app.common import cache

RELEASE = "if redis.call('GET',KEYS[1]) == ARGV[1] then return redis.call('DEL',KEYS[1]) else return 0 end"

@contextmanager
def seat_locks(show_id, seat_ids):
    """Best-effort short coordination lease. SQL is the correctness boundary."""
    token = str(uuid4())
    acquired = []
    try:
        for seat in sorted(seat_ids):
            key = f'lock:{show_id}:{seat}'
            try:
                ok = cache.set(key, token, nx=True, ex=15)
            except redis.RedisError:
                break  # database still validates every reservation atomically
            if not ok:
                raise HTTPException(409, 'Seat is being reserved; retry or select another seat')
            acquired.append(key)
        yield
    finally:
        for key in acquired:
            try:
                cache.eval(RELEASE, 1, key, token)
            except redis.RedisError:
                pass
