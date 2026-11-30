import httpx
from app.common import PAYMENT_URL, INTERNAL_TOKEN

def call(method,path,body=None):
    with httpx.Client(timeout=5) as client:
        response=client.request(method,PAYMENT_URL+path,json=body,headers={'X-Internal-Token':INTERNAL_TOKEN})
        if response.status_code==404:
            return None
        response.raise_for_status()
        return response.json()

def charge(b,simulate_failure=False):
    return call('POST','/internal/charge',{'booking_id':str(b['id']),'amount_cents':b['amount_cents'],'idempotency_key':str(b['id']), 'simulate_failure':simulate_failure})

def lookup(bid):
    return call('GET',f'/internal/payments/{bid}')

def refund(bid):
    return call('POST',f'/internal/refund/{bid}')
