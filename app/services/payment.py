"""Internal simulated payment provider. No real money is moved."""
from uuid import UUID, uuid4
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from app.common import db, internal, make_app
app = make_app('Sandbox Payment Service')

class Charge(BaseModel):
    booking_id: UUID
    amount_cents: int = Field(gt=0)
    idempotency_key: str = Field(min_length=1,max_length=100)
    simulate_failure: bool = False

@app.post('/internal/charge',dependencies=[Depends(internal)])
def charge(body: Charge):
    with db() as conn:
        # Serialize payment creation and refund for one booking.
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(str(body.booking_id),))
        row=conn.execute('SELECT * FROM payments WHERE booking_id=%s',(body.booking_id,)).fetchone()
        if row:
            if row['amount_cents'] != body.amount_cents or row['idempotency_key'] != body.idempotency_key:
                raise HTTPException(409,'Payment key or amount mismatch')
            return row
        return conn.execute('''INSERT INTO payments(id,booking_id,amount_cents,status,idempotency_key)
            VALUES (%s,%s,%s,%s,%s) RETURNING *''',(uuid4(),body.booking_id,body.amount_cents,'FAILED' if body.simulate_failure else 'SUCCEEDED',body.idempotency_key)).fetchone()

@app.get('/internal/payments/{booking_id}',dependencies=[Depends(internal)])
def lookup(booking_id: UUID):
    with db() as conn:
        row=conn.execute('SELECT * FROM payments WHERE booking_id=%s',(booking_id,)).fetchone()
    if not row:
        raise HTTPException(404,'No payment')
    return row

@app.post('/internal/refund/{booking_id}',dependencies=[Depends(internal)])
def refund(booking_id: UUID):
    with db() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(str(booking_id),))
        row=conn.execute("UPDATE payments SET status='REFUNDED' WHERE booking_id=%s AND status='SUCCEEDED' RETURNING *",(booking_id,)).fetchone()
        if not row:
            row=conn.execute('SELECT * FROM payments WHERE booking_id=%s',(booking_id,)).fetchone()
        if not row:
            raise HTTPException(404,'No payment')
        return row
