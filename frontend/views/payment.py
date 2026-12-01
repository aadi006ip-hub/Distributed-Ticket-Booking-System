from utils.ticket_generator import generate_ticket
from utils.countdown import show_countdown
import streamlit as st
import requests
import uuid

from api_client import (
    process_payment,
    get_confirmation
)


def show_payment(booking):

    st.divider()
    st.header("💳 Complete Your Payment")

    booking_id = booking["id"]
    token = st.session_state.token

    amount = booking["amount_cents"] / 100

    st.metric("Amount Payable", f"₹{amount:,.2f}")

    payment_allowed = show_countdown(
        booking.get("expires_at"),
        booking_id
    )

    payment_method = st.radio(
        "Select Payment Method",
        ["UPI", "Debit Card", "Credit Card", "Net Banking"]
    )

    st.caption(
        "Demo payment gateway — no real money will be deducted."
    )

    st.write("Selected Method:", payment_method)

    col1, col2 = st.columns(2)

    with col1:

        success = st.button(
            "Pay Successfully",
            type="primary",
            use_container_width=True,
            disabled=not payment_allowed
        )

    with col2:

        failure = st.button(
            "Simulate Failed Payment",
            use_container_width=True,
            disabled=not payment_allowed
        )

    if success or failure:

        try:

            with st.spinner("Processing payment..."):

                response = process_payment(
                    booking_id,
                    token,
                    simulate_failure=failure
                )

            if response.status_code == 200:

                updated_booking = response.json()

                st.session_state.booking = updated_booking

                st.rerun()

            elif response.status_code == 503:

                st.warning(
                    "Payment outcome is uncertain. "
                    "Retry the same booking."
                )

            elif response.status_code == 401:

                st.error(
                    "Session expired. Please login again."
                )

            else:

                st.error(response.text)

        except requests.RequestException as e:

            st.error(
                f"Payment request failed: {e}. "
                "Retry the same booking."
            )


def show_ticket(booking):

    st.divider()

    st.balloons()

    st.success("🎉 Booking Confirmed Successfully!")

    event = st.session_state.get("selected_event", {})

    seats = ", ".join(
        seat["seat_id"]
        for seat in booking["seats"]
    )

    amount = booking["amount_cents"] / 100

    with st.container(border=True):

        st.title("🎟️ CineBook Ticket")

        st.divider()

        st.subheader(
            event.get("name", "Movie Ticket")
        )

        col1, col2 = st.columns(2)

        with col1:

            st.write("**Cinema**")
            st.write(
                event.get("venue", "Cinema")
            )

            st.write("**Seats**")
            st.write(seats)

            st.write("**Show ID**")
            st.write(booking["show_id"])

        with col2:

            st.write("**Booking Status**")
            st.success("CONFIRMED")

            st.write("**Amount Paid**")
            st.write(f"₹{amount:,.2f}")

            st.write("**Customer**")
            st.write(st.session_state.email)

        st.divider()

        st.caption("Booking ID")
        st.code(booking["id"])

    # Downloadable ticket
    # Generate downloadable PDF ticket

    pdf_ticket = generate_ticket(
        booking,
        event,
        st.session_state.email
    )

    st.download_button(
        label="⬇️ Download PDF Ticket",
        data=pdf_ticket,
        file_name=f"ticket_{booking['id']}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    # Kafka notification status
    st.divider()
    st.subheader("Booking Notification")

    try:

        response = get_confirmation(
            booking["id"],
            st.session_state.token
        )

        response.raise_for_status()

        data = response.json()

        notifications = data.get("notifications", [])

        if notifications:

            for notice in notifications:

                st.success(
                    notice.get(
                        "message",
                        "Booking confirmation received."
                    )
                )

        else:

            st.info(
                "Booking confirmed. "
                "Kafka notification is pending."
            )

    except requests.RequestException as e:

        st.warning(
            f"Unable to fetch notification: {e}"
        )

    st.button("Refresh Notification Status")

    if st.button(
        "Book Another Ticket",
        type="primary"
    ):

        st.session_state.booking = None
        st.session_state.selected_seats = []

        st.session_state.reservation_key = str(
            uuid.uuid4()
        )

        st.rerun()
