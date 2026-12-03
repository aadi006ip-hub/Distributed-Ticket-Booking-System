
import streamlit as st
import requests

from api_client import get_events


def show_home():

    # Hero Banner

    st.markdown(
        """
<div class="hero-banner">
<div class="hero-title">Your Movie.<br>Your Seat.</div>
<div class="hero-subtitle">
Discover movies, reserve your favourite seats and
experience seamless booking with CineBook.
</div>
</div>
""",
        unsafe_allow_html=True
    )

    st.caption(
        "Select Movies from the sidebar "
        "to start booking your tickets."
    )

    # Statistics

    try:
        events = get_events()
        movie_count = len(events)

    except requests.RequestException:
        movie_count = "Unavailable"

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Available Movies", movie_count)
    col2.metric("Seat Hold", "5 Min")
    col3.metric("Payment", "Demo")
    col4.metric("Booking", "Online")

    st.divider()

    # Platform Features

    st.header("Why CineBook?")

    features = [
        (
            "🎟️",
            "Easy Booking",
            "Browse movies, choose shows and reserve "
            "your favourite seats."
        ),
        (
            "🔒",
            "Secure Reservations",
            "Distributed locking and transactional "
            "seat reservation prevent double booking."
        ),
        (
            "⚡",
            "Fast Processing",
            "Redis and asynchronous event processing."
        ),
        (
            "💳",
            "Payment Simulation",
            "Idempotent payment processing "
            "with failure handling."
        ),
        (
            "📄",
            "Digital Tickets",
            "Download confirmed tickets as "
            "PDF files with QR codes."
        ),
        (
            "🔔",
            "Booking Notifications",
            "Event-driven confirmation processing "
            "using Apache Kafka."
        )
    ]

    for start in range(0, len(features), 3):

        columns = st.columns(3)

        for column, feature in zip(
            columns,
            features[start:start + 3]
        ):

            icon, title, description = feature

            with column:

                st.markdown(
                    f"""
<div class="feature-card">
<div style="font-size:30px">{icon}</div>
<h3>{title}</h3>
<p>{description}</p>
</div>
""",
                    unsafe_allow_html=True
                )

        st.write("")

    st.divider()

    # Technology Stack

    st.header("Powered By")

    st.markdown(
        "`Python` · `FastAPI` · `Streamlit` · "
        "`PostgreSQL` · `Redis` · `Apache Kafka` · "
        "`Docker` · `NGINX`"
    )

    # Footer

    st.markdown(
        """
<div class="cinebook-footer">
CineBook | Distributed Ticket Booking System
<br>
A System Design and Backend Engineering Project
</div>
""",
        unsafe_allow_html=True
    )
