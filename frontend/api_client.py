import requests

BASE_URL = "http://localhost:8080"


# Backend connection
def check_health():
    response = requests.get(
        f"{BASE_URL}/events",
        timeout=5
    )
    response.raise_for_status()
    return True


# User registration
def register_user(email, password):
    response = requests.post(
        f"{BASE_URL}/auth/register",
        json={
            "email": email,
            "password": password
        },
        timeout=10
    )

    return response


# User login
def login_user(email, password):
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={
            "email": email,
            "password": password
        },
        timeout=10
    )

    return response


# Fetch available movies
def get_events():
    response = requests.get(
        f"{BASE_URL}/events",
        timeout=5
    )
    response.raise_for_status()
    return response.json()


# Fetch movie shows
def get_shows(event_id):
    response = requests.get(
        f"{BASE_URL}/events/{event_id}/shows",
        timeout=5
    )
    response.raise_for_status()
    return response.json()


# Fetch available seats
def get_seats(show_id):
    response = requests.get(
        f"{BASE_URL}/shows/{show_id}/seats",
        timeout=5
    )
    response.raise_for_status()
    return response.json()

# Reserve selected seats
def reserve_seats(show_id, seat_ids, token, request_id):

    response = requests.post(
        f"{BASE_URL}/bookings",

        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": request_id
        },

        json={
            "show_id": show_id,
            "seat_ids": seat_ids
        },

        timeout=15
    )

    return response


# Get booking details
def get_booking(booking_id, token):

    response = requests.get(
        f"{BASE_URL}/bookings/{booking_id}",

        headers={
            "Authorization": f"Bearer {token}"
        },

        timeout=10
    )

    return response


# Cancel reservation
def cancel_booking(booking_id, token):

    response = requests.post(
        f"{BASE_URL}/bookings/{booking_id}/cancel",

        headers={
            "Authorization": f"Bearer {token}"
        },

        timeout=10
    )

    return response

# Process payment
def process_payment(booking_id, token, simulate_failure=False):

    response = requests.post(
        f"{BASE_URL}/bookings/{booking_id}/pay",

        headers={
            "Authorization": f"Bearer {token}"
        },

        json={
            "simulate_failure": simulate_failure
        },

        timeout=20
    )

    return response


# Fetch booking confirmation
def get_confirmation(booking_id, token):

    response = requests.get(
        f"{BASE_URL}/bookings/{booking_id}/confirmation",

        headers={
            "Authorization": f"Bearer {token}"
        },

        timeout=10
    )

    return response

# Fetch logged-in user's booking history

def get_my_bookings(token):

    response = requests.get(
        f"{BASE_URL}/bookings",

        headers={
            "Authorization": f"Bearer {token}"
        },

        timeout=10
    )

    response.raise_for_status()

    return response.json()