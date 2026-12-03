
# import streamlit as st
# import requests
# from views.seat_selection import show_seat_selection

# from api_client import get_events, get_shows


# def show_movies():

#     st.title("🍿 Now Showing")

#     st.caption(
#         "Discover movies and book your favourite seats."
#     )

#     st.divider()

#     # Search movies
#     search = st.text_input(
#         "Search Movies",
#         placeholder="Enter movie name..."
#     )

#     try:
#         events = get_events()

#         if not events:
#             st.warning("No movies available.")
#             return

#         # Filter movies
#         filtered_events = [
#             event for event in events
#             if search.lower() in event["name"].lower()
#         ]

#         if not filtered_events:
#             st.info("No matching movies found.")
#             return

#         # Display movie cards
#         for event in filtered_events:

#             with st.container(border=True):

#                 col1, col2 = st.columns([1, 3])

#                 with col1:

#                     st.markdown("""
#                     <div style="
#                         background: linear-gradient(
#                             135deg, #1a1a2e, #16213e
#                         );
#                         border-radius: 12px;
#                         padding: 45px 10px;
#                         text-align: center;
#                         color: white;
#                     ">
#                         <h1>🎬</h1>
#                         <h4>NOW SHOWING</h4>
#                     </div>
#                     """, unsafe_allow_html=True)

#                 with col2:

#                     st.subheader(event["name"])

#                     st.write(
#                         "📍 Cinema:",
#                         event.get("venue", "Cinema")
#                     )

#                     st.success("Booking Open")

#                     if st.button(
#                         "View Shows",
#                         key=f"movie_{event['id']}",
#                         disabled=bool(st.session_state.get("booking"))
#                     ):

#                         st.session_state.selected_event = event
#                         st.session_state.selected_show = None

#         # Display shows for selected movie
#         if st.session_state.get("selected_event"):

#             display_shows(
#                 st.session_state.selected_event
#             )

#     except requests.RequestException as e:

#         st.error(f"Unable to load movies: {e}")


# def display_shows(event):

#     st.divider()

#     st.header(f"🎟️ {event['name']}")

#     st.write(
#         "Cinema:",
#         event.get("venue", "Cinema")
#     )

#     st.subheader("Select Show Timing")

#     try:

#         shows = get_shows(event["id"])

#         if not shows:
#             st.warning("No shows available.")
#             return

#         for show in shows:

#             with st.container(border=True):

#                 col1, col2 = st.columns([3, 1])

#                 with col1:

#                     st.write(
#                         f"Show ID: {show['id']}"
#                     )

#                     timing = show.get(
#                         "start_time",
#                         show.get(
#                             "starts_at",
#                             show.get(
#                                 "show_time",
#                                 "See show details"
#                             )
#                         )
#                     )

#                     st.write("🕒 Timing:", timing)

#                     with st.expander("Show Details"):
#                         st.json(show)

#                 with col2:

#                     if st.button(
#                         "Book Now",
#                         key=f"show_{show['id']}",
#                         disabled=bool(st.session_state.get("booking"))
#                     ):
#                         st.session_state.selected_show = show
#                         st.session_state.selected_seats = []
#                         st.session_state.pop("reservation_key", None)

#         if st.session_state.get("selected_show"):

#             show_seat_selection(
#               st.session_state.selected_show
#         )

#     except requests.RequestException as e:

#         st.error(f"Unable to load shows: {e}")



import streamlit as st
import requests

from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape

from api_client import (
    get_events,
    get_shows
)

from views.seat_selection import show_seat_selection

from utils.movie_metadata import (
    get_movie_metadata,
    get_poster_path
)

def format_show_time(value):

    try:

        show_time = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        return show_time.astimezone(
            ZoneInfo("Asia/Kolkata")
        ).strftime(
            "%d %b %Y | %I:%M %p"
        )

    except (ValueError, AttributeError, TypeError):
        return str(value)

def show_movies():

    st.title("🎬 Now Showing")

    st.caption(
        "Discover your next cinema experience"
    )

    # Fetch movies from backend

    try:

        events = get_events()

    except requests.RequestException:

        st.error("Unable to load movies")
        return

    if not events:

        st.info("No movies available")
        return

    active_booking = bool(
        st.session_state.get("booking")
    )

    # =================================
    # SEARCH AND FILTERS
    # =================================

    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:

        search = st.text_input(
            "Search Movies",
            placeholder="Search movie name..."
        )

    with col2:

        language = st.selectbox(
            "Language",
            ["All", "English", "Hindi"]
        )

    with col3:

        genre = st.selectbox(
            "Genre",
            [
                "All",
                "Action",
                "Comedy",
                "Drama",
                "Sci-fi",
                "Thriller"
            ]
        )

    filtered_movies = []

    for event in events:

        metadata = get_movie_metadata(
            event["name"]
        )

        if search.lower() not in event["name"].lower():
            continue

        if language != "All":
            if metadata["language"] != language:
                continue

        if genre != "All":
            if metadata["genre"] != genre:
                continue

        filtered_movies.append(event)

    st.caption(
        f"{len(filtered_movies)} movies found"
    )

    st.divider()

    if active_booking:

        st.info(
            "Complete or cancel your current "
            "booking before selecting another show."
        )

    # =================================
    # MOVIE CARDS
    # =================================

    if not filtered_movies:

        st.warning("No matching movies found.")

    for start in range(0, len(filtered_movies), 3):

        columns = st.columns(3)

        for column, event in zip(
            columns,
            filtered_movies[start:start + 3]
        ):

            movie_name = event["name"]

            metadata = get_movie_metadata(
                movie_name
            )

            poster = get_poster_path(
                movie_name
            )

            with column:

                with st.container(border=True):

                    if poster:

                        st.image(
                            poster,
                            use_container_width=True
                        )

                    else:

                        safe_name = escape(movie_name)

                        st.markdown(
                            f"""
<div class="movie-placeholder">
<div style="font-size:48px">🎬</div>
<h2>{safe_name}</h2>
</div>
""",
                            unsafe_allow_html=True
                        )

                    st.subheader(movie_name)

                    st.caption(
                        f"{metadata['genre']} · "
                        f"{metadata['language']} · "
                        f"{metadata['duration']}"
                    )

                    st.write(
                        f"📍 {event['venue']}"
                    )

                    if st.button(
                        "View Shows",
                        key=f"view_shows_{event['id']}",
                        type="primary",
                        use_container_width=True,
                        disabled=active_booking
                    ):

                        st.session_state.selected_event = event

                        st.session_state.pop(
                            "selected_show", None
                        )

                        st.session_state.pop(
                            "selected_seats", None
                        )

                        st.session_state.pop(
                            "reservation_key", None
                        )

    # =================================
    # SHOW SELECTION
    # =================================

    selected_event = st.session_state.get(
        "selected_event"
    )

    if selected_event:

        st.divider()

        st.header(
            f"🎟️ {selected_event['name']}"
        )

        st.caption(
            selected_event["venue"]
        )

        try:

            shows = get_shows(
                selected_event["id"]
            )

        except requests.RequestException:

            st.error("Unable to load shows")
            shows = []

        st.subheader("Available Shows")

        if not shows:

            st.info("No shows available")

        for show in shows:

            with st.container(border=True):

                left, right = st.columns([3, 1])

                with left:

                    st.markdown(
                        f"**Show #{show['id']}**"
                    )

                    st.write(
                        format_show_time(
                            show.get("starts_at", "")
                        )
                    )

                with right:

                    if st.button(
                        "Book Now",
                        key=f"book_show_{show['id']}",
                        use_container_width=True,
                        disabled=active_booking
                    ):

                        st.session_state.selected_show = show

                        st.session_state.selected_seats = []

                        st.session_state.pop(
                            "reservation_key", None
                        )

    # =================================
    # SEAT SELECTION
    # =================================

    selected_show = st.session_state.get(
        "selected_show"
    )

    if selected_show:

        st.divider()

        show_seat_selection(
            selected_show
        )