"""Run against a fresh Docker Compose database: python scripts/smoke_test.py."""
import json,os,time,uuid,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
BASE=os.getenv('BASE_URL','http://localhost:8080')

def req(path,body=None,token=None,key=None):
    headers={'Content-Type':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    if key: headers['Idempotency-Key']=key
    request=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    try:
        with urllib.request.urlopen(request,timeout=15) as response:
            return response.status,json.load(response)
    except urllib.error.HTTPError as e:
        return e.code,json.loads(e.read())

def register():
    status,data=req('/auth/register',{'email':f'{uuid.uuid4()}@example.com','password':'DemoPass123!'})
    assert status==201,(status,data)
    return data['access_token']

def reserve(token,seats,key=None):
    return req('/bookings',{'show_id':1,'seat_ids':seats},token,key or str(uuid.uuid4()))

if __name__=='__main__':
    for i in range(60):
        try:
            if req('/events')[0]==200: break
        except Exception: pass
        time.sleep(2)
    a,b=register(),register()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda token:reserve(token,['A1']),[a,b]))
    assert sorted(x[0] for x in results)==[201,409],results
    winner=0 if results[0][0]==201 else 1
    token=[a,b][winner]; bid=results[winner][1]['id']
    status,first=req(f'/bookings/{bid}/pay',{},token)
    assert status==200 and first['status']=='CONFIRMED',first
    status,second=req(f'/bookings/{bid}/pay',{},token)
    assert status==200 and second['payment_status']=='SUCCEEDED',second
    assert req(f'/bookings/{bid}',token=[b,a][winner])[0]==404
    status,failed=reserve(a,['A2','A1'])
    assert status==409,failed
    key=str(uuid.uuid4())
    status,hold=reserve(a,['A2'],key); assert status==201,hold
    assert reserve(a,['A2'],key)[1]['id']==hold['id']
    status,failed=req(f"/bookings/{hold['id']}/pay",{'simulate_failure':True},a)
    assert status==200 and failed['status']=='CANCELLED',failed
    status,new=reserve(b,['A2']); assert status==201,new
    req(f"/bookings/{new['id']}/cancel",{},b)
    for _ in range(60):
        status,notice=req(f'/bookings/{bid}/confirmation',token=token)
        if status==200 and notice['notifications']: break
        time.sleep(2)
    else: raise AssertionError('No Kafka notification after 120 seconds')
    assert len(notice['notifications'])==1
    print('PASS: concurrency, atomic multi-seat rollback, idempotency, ownership, failure release, Kafka notification')
