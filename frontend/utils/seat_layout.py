
import streamlit as st
import re


SEAT_CATEGORIES = {
    "A": "Silver",
    "B": "Gold",
    "C": "Platinum",
    "D": "Premium"
}


def seat_sort_key(seat):

    seat_id = str(seat["seat_id"])

    match = re.match(
        r"([A-Za-z]+)(\d+)$",
        seat_id
    )

    if match:
        return (
            match.group(1),
            int(match.group(2))
        )

    return (seat_id, 0)


def render_seat_layout(seats, show_id):

    if "selected_seats" not in st.session_state:
        st.session_state.selected_seats = []

    # Cinema screen

    st.markdown("""
<div class="cinema-screen"></div>
<div class="screen-label">ALL EYES THIS WAY</div>
""", unsafe_allow_html=True)

    # Seat status legend

    st.markdown("""
🟩 Available · 🟦 Selected · 🟥 Booked · 🟨 Locked
""")

    st.divider()

    # Group seats by row

    rows = {}

    for seat in sorted(seats, key=seat_sort_key):

        seat_id = seat["seat_id"]

        row = re.sub(r"\d+$", "", seat_id)

        rows.setdefault(row, []).append(seat)

    # Remove unavailable seats from selection

    available_ids = {
        seat["seat_id"]
        for seat in seats
        if seat["status"] == "AVAILABLE"
    }

    st.session_state.selected_seats = [
        seat_id
        for seat_id in st.session_state.selected_seats
        if seat_id in available_ids
    ]

    # Display seat categories

    for row, row_seats in rows.items():

        category = SEAT_CATEGORIES.get(
            row, "Standard"
        )

        prices = [
            seat["price_cents"] / 100
            for seat in row_seats
        ]

        if min(prices) == max(prices):
            price_label = f"₹{min(prices):.2f}"
        else:
            price_label = (
                f"₹{min(prices):.2f}"
                f" - ₹{max(prices):.2f}"
            )

        st.markdown(
            f"**{category} — {price_label}**"
        )

        # Ten seats per visual row

        for start in range(0, len(row_seats), 10):

            columns = st.columns(10)

            for column, seat in zip(
                columns,
                row_seats[start:start + 10]
            ):

                seat_id = seat["seat_id"]
                status = seat["status"]

                is_selected = (
                    seat_id in
                    st.session_state.selected_seats
                )

                if status == "BOOKED":
                    icon = "🟥"

                elif status == "LOCKED":
                    icon = "🟨"

                elif is_selected:
                    icon = "🟦"

                else:
                    icon = "🟩"

                with column:

                    clicked = st.button(
                        f"{icon} {seat_id}",
                        key=f"seat_{show_id}_{seat_id}",
                        disabled=status != "AVAILABLE",
                        use_container_width=True
                    )

                    if clicked:

                        selected = (
                            st.session_state.selected_seats
                        )

                        if seat_id in selected:

                            selected.remove(seat_id)
                            st.rerun()

                        elif len(selected) < 8:

                            selected.append(seat_id)
                            st.rerun()

                        else:

                            st.warning(
                                "Maximum 8 seats allowed"
                            )

        st.divider()

    # Calculate total using backend prices

    selected = st.session_state.selected_seats

    total_cents = sum(
        seat["price_cents"]
        for seat in seats
        if seat["seat_id"] in selected
    )

    col1, col2 = st.columns(2)

    col1.metric("Selected Seats", len(selected))

    col2.metric(
        "Total Amount",
        f"₹{total_cents / 100:.2f}"
    )

    if selected:

        st.success(
            "Selected Seats: " + ", ".join(selected)
        )

        if st.button(
            "Clear Selection",
            key=f"clear_seats_{show_id}"
        ):

            st.session_state.selected_seats = []
            st.rerun()

    return selected, total_cents
