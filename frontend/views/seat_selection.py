
import streamlit as st
import requests
import uuid

from views.payment import show_payment, show_ticket
from utils.seat_layout import render_seat_layout

from api_client import (
    get_seats,
    reserve_seats,
    get_booking,
    cancel_booking
)


# =====================================
# SEAT SELECTION
# =====================================

def show_seat_selection(show):

    show_id = show["id"]
    event = st.session_state.selected_event
    token = st.session_state.token

    st.divider()

    st.header("🎟️ Select Your Seats")

    st.subheader(event["name"])

    st.caption(
        f"{event.get('venue', 'Cinema')} | "
        f"Show ID: {show_id}"
    )

    # =================================
    # INITIALIZE SESSION STATE
    # =================================

    if "selected_seats" not in st.session_state:
        st.session_state.selected_seats = []

    if "booking" not in st.session_state:
        st.session_state.booking = None

    if "reservation_key" not in st.session_state:
        st.session_state.reservation_key = str(
            uuid.uuid4()
        )

    # Display existing reservation

    if st.session_state.booking:

        display_reservation()
        return

    # =================================
    # REFRESH SEAT AVAILABILITY
    # =================================

    st.button(
        "🔄 Refresh Seat Availability",
        key="refresh_seats"
    )

    # Fetch seats from backend

    try:

        seats = get_seats(show_id)

    except requests.RequestException as e:

        st.error(f"Unable to load seats: {e}")
        return

    if not seats:

        st.warning(
            "No seats available for this show."
        )
        return

    # =================================
    # VALIDATE SELECTED SEATS
    # =================================

    seat_map = {
        seat["seat_id"]: seat
        for seat in seats
    }

    valid_selection = [
        seat_id
        for seat_id in st.session_state.selected_seats
        if seat_id in seat_map
        and seat_map[seat_id]["status"] == "AVAILABLE"
    ]

    if valid_selection != st.session_state.selected_seats:

        st.session_state.selected_seats = valid_selection

        st.session_state.reservation_key = str(
            uuid.uuid4()
        )

    # =================================
    # SEAT STATISTICS
    # =================================

    available = sum(
        s["status"] == "AVAILABLE"
        for s in seats
    )

    locked = sum(
        s["status"] == "LOCKED"
        for s in seats
    )

    booked = sum(
        s["status"] == "BOOKED"
        for s in seats
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Available", available)
    col2.metric("Reserved", locked)
    col3.metric("Booked", booked)

    st.divider()

    # =================================
    # NEW PROFESSIONAL SEAT LAYOUT
    # =================================

    selected, total_cents = render_seat_layout(
        seats,
        show_id
    )

    # =================================
    # IDEMPOTENCY KEY MANAGEMENT
    # =================================

    current_selection = (
        show_id,
        tuple(sorted(selected))
    )

    previous_selection = st.session_state.get(
        "previous_reservation_selection"
    )

    if current_selection != previous_selection:

        st.session_state.reservation_key = str(
            uuid.uuid4()
        )

        st.session_state.previous_reservation_selection = (
            current_selection
        )

    st.divider()

    # =================================
    # BOOKING ACTION
    # =================================

    if st.button(
        "Reserve Selected Seats",
        type="primary",
        disabled=not selected,
        use_container_width=True
    ):

        try:

            response = reserve_seats(
                show_id,
                selected,
                token,
                st.session_state.reservation_key
            )

            # Reservation successful

            if response.status_code == 201:

                st.session_state.booking = (
                    response.json()
                )

                st.session_state.selected_seats = []

                st.session_state.pop(
                    "previous_reservation_selection",
                    None
                )

                st.rerun()

            # Seat already reserved or booked

            elif response.status_code == 409:

                st.error(
                    "One or more seats are no longer "
                    "available. Refresh and try again."
                )

            # Unauthorized user

            elif response.status_code == 401:

                st.error(
                    "Session expired. Please logout "
                    "and login again."
                )

            else:

                st.error(response.text)

        except requests.RequestException as e:

            st.error(
                f"Booking request failed: {e}. "
                "Retry the same selection."
            )


# =====================================
# DISPLAY EXISTING RESERVATION
# =====================================

def display_reservation():

    booking = st.session_state.booking
    token = st.session_state.token
    booking_id = booking["id"]

    # =================================
    # VERIFY BOOKING STATUS
    # =================================

    try:

        response = get_booking(
            booking_id,
            token
        )

        response.raise_for_status()

        booking = response.json()

        st.session_state.booking = booking

    except requests.RequestException as e:

        st.error(
            f"Unable to verify booking: {e}"
        )
        return

    status = booking["status"]

    # =================================
    # CONFIRMED TICKET
    # =================================

    if status == "CONFIRMED":

        show_ticket(booking)
        return

    # =================================
    # RESERVATION STATUS
    # =================================

    if status == "PENDING_PAYMENT":

        st.success(
            "Seats reserved successfully!"
        )

    else:

        st.warning(
            f"Booking status: {status}"
        )

    # =================================
    # RESERVATION DETAILS
    # =================================

    st.subheader("Reservation Details")

    st.write("Booking ID:", booking_id)

    st.write("Status:", status)

    st.write(
        "Seats:",
        ", ".join(
            seat["seat_id"]
            for seat in booking["seats"]
        )
    )

    st.metric(
        "Total Amount",
        f"₹{booking['amount_cents'] / 100:,.2f}"
    )

    # =================================
    # PAYMENT PROCESSING
    # =================================

    if status == "PENDING_PAYMENT":

        st.write(
            "Reservation expires at:",
            booking.get("expires_at")
        )

        show_payment(booking)

        st.button(
            "Refresh Booking Status",
            key="refresh_booking"
        )

        # =============================
        # CANCEL RESERVATION
        # =============================

        if st.button("Cancel Reservation"):

            try:

                response = cancel_booking(
                    booking_id,
                    token
                )

                if response.status_code == 200:

                    reset_booking_state()

                    st.rerun()

                else:

                    st.error(response.text)

            except requests.RequestException as e:

                st.error(str(e))

    # =================================
    # EXPIRED OR CANCELLED BOOKING
    # =================================

    else:

        if st.button("Select New Seats"):

            reset_booking_state()

            st.rerun()


# =====================================
# RESET BOOKING SESSION STATE
# =====================================

def reset_booking_state():

    st.session_state.booking = None

    st.session_state.selected_seats = []

    st.session_state.reservation_key = str(
        uuid.uuid4()
    )

    st.session_state.pop(
        "previous_reservation_selection",
        None
    )
