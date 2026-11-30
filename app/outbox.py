import json,time,logging
from kafka import KafkaProducer
from app.common import db,KAFKA_BOOTSTRAP
logging.basicConfig(level=logging.INFO)

def publish_one(producer):
    with db() as conn:
        row=conn.execute('SELECT * FROM outbox_events WHERE published_at IS NULL ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED').fetchone()
        if not row:
            return False
        producer.send('ticketing.events',key=str(row['booking_id']).encode(),value=json.dumps(row['payload']).encode()).get(timeout=10)
        conn.execute('UPDATE outbox_events SET published_at=now() WHERE id=%s',(row['id'],))
        return True

if __name__=='__main__':
    while True:
        producer=None
        try:
            producer=KafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP,acks='all',retries=3,max_block_ms=10000,request_timeout_ms=10000)
            while True:
                if not publish_one(producer):
                    time.sleep(.5)
        except Exception:
            logging.exception('Outbox unavailable; retrying')
            time.sleep(3)
        finally:
            if producer:
                producer.close(timeout=2)
