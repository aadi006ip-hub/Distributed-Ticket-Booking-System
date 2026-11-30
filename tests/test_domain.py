import unittest
from app.domain import canonical_seats,payment_action

class DomainTests(unittest.TestCase):
    def test_seats(self):
        self.assertEqual(canonical_seats(['B2','A1']),['A1','B2'])
        for bad in ([],['A1','A1'],list('123456789')):
            with self.assertRaises(ValueError):
                canonical_seats(bad)
    def test_success(self):
        self.assertEqual(payment_action('PENDING_PAYMENT','SUCCEEDED',True),'CONFIRM')
    def test_late_payment(self):
        self.assertEqual(payment_action('EXPIRED','SUCCEEDED',False),'REFUND')
        self.assertEqual(payment_action('CANCELLED','SUCCEEDED',False),'REFUND')
        self.assertEqual(payment_action('PENDING_PAYMENT','SUCCEEDED',False),'REFUND')
    def test_repeat(self):
        self.assertEqual(payment_action('CONFIRMED','SUCCEEDED',False),'NOOP')
        self.assertEqual(payment_action('EXPIRED','REFUNDED',False),'NOOP')
    def test_failed(self):
        self.assertEqual(payment_action('PENDING_PAYMENT','FAILED',True),'CANCEL')
