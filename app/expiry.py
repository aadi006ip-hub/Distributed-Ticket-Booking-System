"""Reconcile expired reservations and durable payment outcomes after HTTP failures."""
import logging,time
from app.common import db
from app.booking_logic import reconcile
from app import payment_client
logging.basicConfig(level=logging.INFO)

def tick():
    with db() as conn:
        # Local demo uses a shared PostgreSQL instance; read payment status through its table.
        # A production deployment should consume payment events / use a dedicated reconciliation API.
        rows=conn.execute("""SELECT b.id,p.status AS payment_status FROM bookings b LEFT JOIN payments p ON p.booking_id=b.id
            WHERE (b.status='PENDING_PAYMENT' AND (b.expires_at<=clock_timestamp() OR p.status IN ('SUCCEEDED','FAILED')))
            OR (b.status IN ('CANCELLED','EXPIRED') AND p.status='SUCCEEDED')
            ORDER BY b.created_at LIMIT 100""").fetchall()
    for row in rows:
        try:
            _,refund=reconcile(row['id'],row['payment_status'])
            if refund:
                payment_client.refund(row['id'])
        except Exception:
            logging.exception('Reconciliation failed for %s',row['id'])

if __name__=='__main__':
    while True:
        try:
            tick()
        except Exception:
            logging.exception('Expiry worker failed; retrying')
        time.sleep(2)
