from uuid import uuid4
from fastapi import HTTPException
from app.common import db, emit, HOLD_SECONDS, request_hash, invalidate
from app.domain import payment_action
from app.locks import seat_locks


def reserve(uid, show_id, seats, key):
    fingerprint=request_hash({'show_id':show_id,'seats':seats})
    with db() as conn:
        previous=conn.execute('SELECT * FROM bookings WHERE user_id=%s AND request_key=%s',(uid,key)).fetchone()
    if previous:
        if previous['request_hash'] != fingerprint:
            raise HTTPException(409,'Idempotency key already used for another request')
        return previous
    with seat_locks(show_id,seats):
        with db() as conn:
            conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(str(uid)+':'+key,))
            previous=conn.execute('SELECT * FROM bookings WHERE user_id=%s AND request_key=%s',(uid,key)).fetchone()
            if previous:
                if previous['request_hash'] != fingerprint:
                    raise HTTPException(409,'Idempotency key already used for another request')
                return previous
            if not conn.execute('SELECT 1 FROM shows WHERE id=%s AND starts_at>now()',(show_id,)).fetchone():
                raise HTTPException(404,'Upcoming show not found')
            bid=uuid4()
            conn.execute("""INSERT INTO bookings(id,user_id,show_id,status,expires_at,request_key,request_hash)
                VALUES (%s,%s,%s,'PENDING_PAYMENT',clock_timestamp()+make_interval(secs=>%s),%s,%s)""",(bid,uid,show_id,HOLD_SECONDS,key,fingerprint))
            total=0
            # All seats are updated in deterministic order in one transaction.
            for seat in seats:
                row=conn.execute("""UPDATE show_seats SET status='LOCKED',booking_id=%s,
                    hold_until=(SELECT expires_at FROM bookings WHERE id=%s)
                    WHERE show_id=%s AND seat_id=%s AND (status='AVAILABLE' OR
                    (status='LOCKED' AND hold_until<=clock_timestamp())) RETURNING price_cents""",(bid,bid,show_id,seat)).fetchone()
                if not row:
                    raise HTTPException(409,f'Seat {seat} unavailable; no seats reserved')
                total+=row['price_cents']
                conn.execute('INSERT INTO booking_items VALUES (%s,%s,%s,%s)',(bid,show_id,seat,row['price_cents']))
            result=conn.execute('UPDATE bookings SET amount_cents=%s WHERE id=%s RETURNING *',(total,bid)).fetchone()
            emit(conn,'booking.created',bid,show_id=show_id,seat_ids=seats)
    invalidate(show_id)
    return result


def release(conn, booking, status):
    bid=booking['id']
    conn.execute("UPDATE show_seats SET status='AVAILABLE',booking_id=NULL,hold_until=NULL WHERE booking_id=%s AND status='LOCKED'",(bid,))
    conn.execute('UPDATE bookings SET status=%s WHERE id=%s',(status,bid))
    emit(conn,'booking.'+status.lower(),bid,show_id=booking['show_id'])


def reconcile(bid, payment_status=None, cancel=False):
    """One serialized booking transition; return whether a late charge needs refund."""
    refund=False
    with db() as conn:
        b=conn.execute('SELECT * FROM bookings WHERE id=%s FOR UPDATE',(bid,)).fetchone()
        if not b:
            raise HTTPException(404,'Booking not found')
        if b['status']=='PENDING_PAYMENT':
            # Lock currently owned seats before checking the database clock.
            owned=conn.execute("SELECT seat_id FROM show_seats WHERE booking_id=%s AND status='LOCKED' ORDER BY seat_id FOR UPDATE",(bid,)).fetchall()
            expected=conn.execute('SELECT count(*) AS n FROM booking_items WHERE booking_id=%s',(bid,)).fetchone()['n']
            valid=conn.execute('SELECT expires_at>clock_timestamp() AS valid FROM bookings WHERE id=%s',(bid,)).fetchone()['valid'] and len(owned)==expected and expected>0
            if not valid or cancel:
                release(conn,b,'CANCELLED' if cancel else 'EXPIRED')
                b['status']='CANCELLED' if cancel else 'EXPIRED'
        else:
            valid=False
        action=payment_action(b['status'],payment_status,valid) if payment_status else 'NOOP'
        if action=='CONFIRM':
            conn.execute("UPDATE show_seats SET status='BOOKED',hold_until=NULL WHERE booking_id=%s AND status='LOCKED'",(bid,))
            conn.execute("UPDATE bookings SET status='CONFIRMED' WHERE id=%s",(bid,))
            emit(conn,'booking.confirmed',bid,user_id=str(b['user_id']),show_id=b['show_id'])
        elif action=='CANCEL':
            release(conn,b,'CANCELLED')
        elif action=='REFUND':
            refund=True
        result=conn.execute('SELECT * FROM bookings WHERE id=%s',(bid,)).fetchone()
    invalidate(b['show_id'])
    return result,refund
