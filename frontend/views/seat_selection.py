from views.payment import show_payment, show_ticket
import streamlit as st
import requests
import uuid
import re

from api_client import (
    get_seats,
    reserve_seats,
    get_booking,
    cancel_booking
)


def seat_sort_key(seat_id):

    match = re.match(r"([A-Za-z]+)(\d+)", seat_id)

    if match:
        return match.group(1), int(match.group(2))

    return seat_id, 0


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

    # Initialize state
    if "selected_seats" not in st.session_state:
        st.session_state.selected_seats = []

    if "booking" not in st.session_state:
        st.session_state.booking = None

    if "reservation_key" not in st.session_state:
        st.session_state.reservation_key = str(uuid.uuid4())

    # If user already has a reservation
    if st.session_state.booking:
        display_reservation()
        return

    # Refresh availability
    st.button(
        "🔄 Refresh Seat Availability",
        key="refresh_seats"
    )

    try:
        seats = get_seats(show_id)

    except requests.RequestException as e:
        st.error(f"Unable to load seats: {e}")
        return

    if not seats:
        st.warning("No seats available for this show.")
        return

    seat_map = {
        seat["seat_id"]: seat
        for seat in seats
    }

    # Remove selections which are no longer available
    valid_selection = [
        seat_id
        for seat_id in st.session_state.selected_seats
        if seat_id in seat_map
        and seat_map[seat_id]["status"] == "AVAILABLE"
    ]

    if valid_selection != st.session_state.selected_seats:
        st.session_state.selected_seats = valid_selection
        st.session_state.reservation_key = str(uuid.uuid4())

    # Seat statistics
    available = sum(
        s["status"] == "AVAILABLE" for s in seats
    )

    locked = sum(
        s["status"] == "LOCKED" for s in seats
    )

    booked = sum(
        s["status"] == "BOOKED" for s in seats
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Available", available)
    col2.metric("Reserved", locked)
    col3.metric("Booked", booked)

    st.divider()

    # Theatre screen
    st.markdown("""
        <div style="
            text-align: center;
            background: #64748b;
            padding: 10px;
            border-radius: 50% 50% 5px 5px;
            color: white;
            margin: 20px 30px;
        ">
            SCREEN
        </div>
    """, unsafe_allow_html=True)

    st.markdown(
        "🟢 Available &nbsp; "
        "🟠 Selected &nbsp; "
        "🔒 Reserved &nbsp; "
        "🔴 Booked"
    )

    # Group seats by theatre row
    rows = {}

    for seat in sorted(
        seats,
        key=lambda s: seat_sort_key(s["seat_id"])
    ):

        seat_id = seat["seat_id"]

        row = re.sub(r"\d+$", "", seat_id)

        rows.setdefault(row, []).append(seat)

    # Display seat buttons
    for row_name, row_seats in rows.items():

        columns = st.columns(len(row_seats) + 1)

        columns[0].markdown(f"**{row_name}**")

        for index, seat in enumerate(row_seats):

            seat_id = seat["seat_id"]
            status = seat["status"]

            is_selected = (
                seat_id in st.session_state.selected_seats
            )

            if status == "BOOKED":
                label = f"🔴 {seat_id}"

            elif status == "LOCKED":
                label = f"🔒 {seat_id}"

            elif is_selected:
                label = f"🟠 {seat_id}"

            else:
                label = f"🟢 {seat_id}"

            clicked = columns[index + 1].button(
                label,
                key=f"seat_{show_id}_{seat_id}",
                disabled=status != "AVAILABLE",
                type="primary" if is_selected else "secondary",
                use_container_width=True
            )

            if clicked:

                if is_selected:
                    st.session_state.selected_seats.remove(
                        seat_id
                    )

                elif len(
                    st.session_state.selected_seats
                ) < 8:

                    st.session_state.selected_seats.append(
                        seat_id
                    )

                else:
                    st.warning(
                        "Maximum 8 seats per booking."
                    )
                    continue

                st.session_state.reservation_key = str(
                    uuid.uuid4()
                )

                st.rerun()

    st.divider()

    # Booking summary
    selected = st.session_state.selected_seats

    total_cents = sum(
        seat_map[seat_id]["price_cents"]
        for seat_id in selected
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Booking Summary")

        st.write(
            "Selected Seats:",
            ", ".join(selected) if selected else "None"
        )

        st.write("Number of Tickets:", len(selected))

    with col2:

        st.metric(
            "Total Amount",
            f"₹{total_cents / 100:,.2f}"
        )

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

            if response.status_code == 201:

                st.session_state.booking = response.json()

                st.session_state.selected_seats = []

                st.rerun()

            elif response.status_code == 409:

                st.error(
                    "One or more seats are no longer "
                    "available. Refresh and try again."
                )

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


def display_reservation():

    booking = st.session_state.booking
    token = st.session_state.token
    booking_id = booking["id"]

    # Fetch authoritative booking status
    try:
        response = get_booking(booking_id, token)
        response.raise_for_status()

        booking = response.json()
        st.session_state.booking = booking

    except requests.RequestException as e:
        st.error(f"Unable to verify booking: {e}")
        return

    status = booking["status"]

    if status == "CONFIRMED":
        show_ticket(booking)
        return

    if status == "PENDING_PAYMENT":
        st.success("Seats reserved successfully!")

    elif status == "CONFIRMED":
        st.success("Booking confirmed!")

    else:
        st.warning(f"Booking status: {status}")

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

        if st.button("Cancel Reservation"):

            try:
                response = cancel_booking(
                    booking_id,
                    token
                )

                if response.status_code == 200:
                    st.session_state.booking = None
                    st.session_state.selected_seats = []
                    st.session_state.reservation_key = str(
                        uuid.uuid4()
                    )

                    st.rerun()

                else:
                    st.error(response.text)

            except requests.RequestException as e:
                st.error(str(e))

    else:

        if st.button("Select New Seats"):

            st.session_state.booking = None
            st.session_state.selected_seats = []
            st.session_state.reservation_key = str(uuid.uuid4())

            st.rerun()
