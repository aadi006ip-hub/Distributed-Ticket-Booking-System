from uuid import UUID
import httpx
from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel, Field
from app.common import db, make_app, user_id
from app.booking_logic import reserve, reconcile
from app.domain import canonical_seats
from app import payment_client

app=make_app('Booking and Inventory Command Service')
class Reservation(BaseModel):
    show_id:int=Field(gt=0)
    seat_ids:list[str]=Field(min_length=1,max_length=8)
class PaymentRequest(BaseModel):
    simulate_failure:bool=False

def owned(bid,uid):
    with db() as conn:
        b=conn.execute('SELECT * FROM bookings WHERE id=%s AND user_id=%s',(bid,uid)).fetchone()
        if not b:
            raise HTTPException(404,'Booking not found')
        return b

def view(b):
    with db() as conn:
        items=conn.execute('SELECT seat_id,price_cents FROM booking_items WHERE booking_id=%s ORDER BY seat_id',(b['id'],)).fetchall()
    return {k:b[k] for k in ('id','show_id','status','amount_cents','expires_at')} | {'seats':items}

@app.post('/bookings',status_code=201)
def create(body:Reservation,uid:UUID=Depends(user_id),idempotency_key:str=Header(min_length=1,max_length=100)):
    try:
        seats=canonical_seats(body.seat_ids)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    return view(reserve(uid,body.show_id,seats,idempotency_key))

@app.get('/bookings/{bid}')
def get(bid:UUID,uid:UUID=Depends(user_id)):
    owned(bid,uid)
    b,_=reconcile(bid)
    return view(b)

@app.post('/bookings/{bid}/pay')
def pay(bid:UUID,body:PaymentRequest,uid:UUID=Depends(user_id)):
    owned(bid,uid)
    b,_=reconcile(bid)
    try:
        # If already expired, only reconcile an existing charge; never create a new one.
        payment=payment_client.charge(b,body.simulate_failure) if b['status']=='PENDING_PAYMENT' else payment_client.lookup(bid)
        if payment:
            b,needs_refund=reconcile(bid,payment['status'])
            if needs_refund:
                payment=payment_client.refund(bid)
        return view(b) | {'payment_status':payment['status'] if payment else None}
    except httpx.HTTPError:
        raise HTTPException(503,'Payment outcome uncertain; retry the same booking. Reconciliation runs in background.')

@app.post('/bookings/{bid}/cancel')
def cancel(bid:UUID,uid:UUID=Depends(user_id)):
    owned(bid,uid)
    b,_=reconcile(bid,cancel=True)
    if b['status']=='CONFIRMED':
        raise HTTPException(409,'Confirmed bookings cannot be cancelled in this demo')
    return view(b)

@app.get('/bookings/{bid}/confirmation')
def confirmation(bid:UUID,uid:UUID=Depends(user_id)):
    b=owned(bid,uid)
    with db() as conn:
        notices=conn.execute('SELECT message,created_at FROM notifications WHERE booking_id=%s',(bid,)).fetchall()
    return {'booking':view(b),'notifications':notices}

@app.get("/bookings")
def list_bookings(uid: UUID = Depends(user_id)):

    with db() as conn:

        bookings = conn.execute(
            """
            SELECT *
            FROM bookings
            WHERE user_id = %s
            ORDER BY expires_at DESC
            """,
            (uid,)
        ).fetchall()

    return [view(booking) for booking in bookings]