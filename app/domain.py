"""Pure domain helpers, independent of infrastructure."""

def canonical_seats(seats):
    if not 1 <= len(seats) <= 8 or len(set(seats)) != len(seats):
        raise ValueError('Select 1–8 distinct seats')
    return sorted(seats)

def payment_action(booking_status, payment_status, reservation_valid):
    if payment_status == 'REFUNDED':
        return 'NOOP'
    if booking_status == 'CONFIRMED':
        return 'NOOP'
    if payment_status == 'FAILED':
        return 'CANCEL' if booking_status == 'PENDING_PAYMENT' else 'NOOP'
    if payment_status == 'SUCCEEDED':
        return 'CONFIRM' if booking_status == 'PENDING_PAYMENT' and reservation_valid else 'REFUND'
    raise ValueError('Unknown payment status')
