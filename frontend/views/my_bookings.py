from utils.ticket_generator import generate_ticket
import streamlit as st
import requests

from api_client import (
    get_my_bookings,
    get_events,
    get_shows,
    cancel_booking
)


def show_my_bookings():

    st.title("🎟️ My Bookings")

    st.caption(
        "View and manage your movie tickets"
    )

    st.button("🔄 Refresh Bookings")

    token = st.session_state.token

    try:

        bookings = get_my_bookings(token)

    except requests.RequestException as e:

        st.error(f"Unable to load bookings: {e}")
        return

    if not bookings:

        st.info("You have not booked any tickets yet.")
        return

    # Booking statistics

    confirmed = sum(
        b["status"] == "CONFIRMED"
        for b in bookings
    )

    cancelled = sum(
        b["status"] == "CANCELLED"
        for b in bookings
    )

    pending = sum(
        b["status"] == "PENDING_PAYMENT"
        for b in bookings
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Bookings", len(bookings))
    col2.metric("Confirmed", confirmed)
    col3.metric("Cancelled", cancelled)
    col4.metric("Pending", pending)

    st.divider()

    # Build show-to-movie mapping

    movie_map = {}

    try:

        for event in get_events():

            for show in get_shows(event["id"]):

                movie_map[show["id"]] = {
                    "name": event["name"],
                    "venue": event.get("venue", "Cinema")
                }

    except requests.RequestException:

        st.caption("Some movie details are unavailable.")

    # Booking filter

    selected_status = st.selectbox(
        "Filter Bookings",
        [
            "All",
            "CONFIRMED",
            "PENDING_PAYMENT",
            "CANCELLED",
            "EXPIRED"
        ]
    )

    filtered_bookings = [
        booking
        for booking in bookings
        if selected_status == "All"
        or booking["status"] == selected_status
    ]

    if not filtered_bookings:

        st.info("No matching bookings found.")

    # Display booking cards

    for booking in filtered_bookings:

        booking_id = booking["id"]

        status = booking["status"]

        movie = movie_map.get(
            booking["show_id"],
            {
                "name": "Movie Ticket",
                "venue": "Cinema"
            }
        )

        seats = ", ".join(
            seat["seat_id"]
            for seat in booking["seats"]
        )

        amount = booking["amount_cents"] / 100

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(
                    f"🎬 {movie['name']}"
                )

                st.write(
                    "📍 Cinema:", movie["venue"]
                )

                st.write("Seats:", seats)

                st.write(
                    "Show ID:", booking["show_id"]
                )

            with col2:

                if status == "CONFIRMED":

                    st.success(status)

                elif status == "PENDING_PAYMENT":

                    st.warning(status)

                elif status == "CANCELLED":

                    st.error(status)

                else:

                    st.info(status)

                st.metric(
                    "Booking Amount",
                    f"₹{amount:,.2f}"
                )

            with st.expander("Booking Details"):

                st.write("Booking ID:", booking_id)

                st.write(
                    "Reservation Expiry:",
                    booking.get("expires_at")
                )

                st.write(
                    "Customer:",
                    st.session_state.email
                )

            # Download confirmed ticket
                        # Download confirmed PDF ticket

            if status == "CONFIRMED":

                pdf_ticket = generate_ticket(
                    booking,
                    movie,
                    st.session_state.email
                )

                st.download_button(
                    label="⬇️ Download PDF Ticket",
                    data=pdf_ticket,
                    file_name=f"ticket_{booking_id}.pdf",
                    mime="application/pdf",
                    key=f"download_{booking_id}"
                )

            # Cancel pending reservation

            elif status == "PENDING_PAYMENT":

                if st.button(
                    "Cancel Reservation",
                    key=f"cancel_{booking_id}"
                ):

                    try:

                        response = cancel_booking(
                            booking_id,
                            token
                        )

                        if response.status_code == 200:

                            current = (
                                st.session_state.get(
                                    "booking"
                                ) or {}
                            )

                            if current.get("id") == booking_id:

                                st.session_state.pop(
                                    "booking", None
                                )

                                st.session_state.pop(
                                    "reservation_key", None
                                )

                                st.session_state.selected_seats = []

                            st.rerun()

                        else:

                            st.error(response.text)

                    except requests.RequestException as e:

                        st.error(str(e))
