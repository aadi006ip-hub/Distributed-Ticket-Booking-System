
import streamlit as st
import requests
from views.seat_selection import show_seat_selection

from api_client import get_events, get_shows


def show_movies():

    st.title("🍿 Now Showing")

    st.caption(
        "Discover movies and book your favourite seats."
    )

    st.divider()

    # Search movies
    search = st.text_input(
        "Search Movies",
        placeholder="Enter movie name..."
    )

    try:
        events = get_events()

        if not events:
            st.warning("No movies available.")
            return

        # Filter movies
        filtered_events = [
            event for event in events
            if search.lower() in event["name"].lower()
        ]

        if not filtered_events:
            st.info("No matching movies found.")
            return

        # Display movie cards
        for event in filtered_events:

            with st.container(border=True):

                col1, col2 = st.columns([1, 3])

                with col1:

                    st.markdown("""
                    <div style="
                        background: linear-gradient(
                            135deg, #1a1a2e, #16213e
                        );
                        border-radius: 12px;
                        padding: 45px 10px;
                        text-align: center;
                        color: white;
                    ">
                        <h1>🎬</h1>
                        <h4>NOW SHOWING</h4>
                    </div>
                    """, unsafe_allow_html=True)

                with col2:

                    st.subheader(event["name"])

                    st.write(
                        "📍 Cinema:",
                        event.get("venue", "Cinema")
                    )

                    st.success("Booking Open")

                    if st.button(
                        "View Shows",
                        key=f"movie_{event['id']}",
                        disabled=bool(st.session_state.get("booking"))
                    ):

                        st.session_state.selected_event = event
                        st.session_state.selected_show = None

        # Display shows for selected movie
        if st.session_state.get("selected_event"):

            display_shows(
                st.session_state.selected_event
            )

    except requests.RequestException as e:

        st.error(f"Unable to load movies: {e}")


def display_shows(event):

    st.divider()

    st.header(f"🎟️ {event['name']}")

    st.write(
        "Cinema:",
        event.get("venue", "Cinema")
    )

    st.subheader("Select Show Timing")

    try:

        shows = get_shows(event["id"])

        if not shows:
            st.warning("No shows available.")
            return

        for show in shows:

            with st.container(border=True):

                col1, col2 = st.columns([3, 1])

                with col1:

                    st.write(
                        f"Show ID: {show['id']}"
                    )

                    timing = show.get(
                        "start_time",
                        show.get(
                            "starts_at",
                            show.get(
                                "show_time",
                                "See show details"
                            )
                        )
                    )

                    st.write("🕒 Timing:", timing)

                    with st.expander("Show Details"):
                        st.json(show)

                with col2:

                    if st.button(
                        "Book Now",
                        key=f"show_{show['id']}",
                        disabled=bool(st.session_state.get("booking"))
                    ):
                        st.session_state.selected_show = show
                        st.session_state.selected_seats = []
                        st.session_state.pop("reservation_key", None)

        if st.session_state.get("selected_show"):

            show_seat_selection(
              st.session_state.selected_show
        )

    except requests.RequestException as e:

        st.error(f"Unable to load shows: {e}")
