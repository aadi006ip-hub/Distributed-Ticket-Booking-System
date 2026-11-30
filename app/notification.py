import json,time,logging
from kafka import KafkaConsumer
from app.common import db,KAFKA_BOOTSTRAP
logging.basicConfig(level=logging.INFO)

def handle(event):
    if event['type']!='booking.confirmed':
        return
    with db() as conn:
        row=conn.execute('INSERT INTO notifications(event_id,booking_id,message) VALUES (%s,%s,%s) ON CONFLICT(event_id) DO NOTHING RETURNING event_id',
                         (event['event_id'],event['booking_id'],'Booking confirmed (simulated notification)')).fetchone()
    if row:
        logging.info('Confirmation recorded for %s',event['booking_id'])

if __name__=='__main__':
    while True:
        consumer=None
        try:
            consumer=KafkaConsumer('ticketing.events',bootstrap_servers=KAFKA_BOOTSTRAP,group_id='notification-v1',auto_offset_reset='earliest',enable_auto_commit=False,value_deserializer=lambda v:json.loads(v.decode()))
            for msg in consumer:
                handle(msg.value)
                consumer.commit()
        except Exception:
            logging.exception('Consumer failed; retrying')
            time.sleep(3)
        finally:
            if consumer:
                consumer.close(autocommit=False)
