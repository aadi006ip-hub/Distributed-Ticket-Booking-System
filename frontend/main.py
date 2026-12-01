from views.movies import show_movies
from views.my_bookings import show_my_bookings
import streamlit as st
import requests

from api_client import (
    check_health,
    register_user,
    login_user,
    get_events
)

# Page configuration
st.set_page_config(
    page_title="CineBook",
    page_icon="🎬",
    layout="wide"
)

# Initialize session state
if "token" not in st.session_state:
    st.session_state.token = None

if "email" not in st.session_state:
    st.session_state.email = None


# Sidebar
st.sidebar.title("🎬 CineBook")

st.sidebar.caption(
    "Distributed Ticket Booking System"
)

# Backend connection
try:
    check_health()
    st.sidebar.success("Backend Connected")

except requests.RequestException:
    st.sidebar.error("Backend Offline")


# =====================================
# LOGIN AND REGISTRATION
# =====================================

if st.session_state.token is None:

    st.title("🎬 Welcome to CineBook")
    st.subheader("Your movie booking platform")

    login_tab, register_tab = st.tabs(
        ["Login", "Register"]
    )

    # LOGIN
    with login_tab:

        with st.form("login_form"):

            email = st.text_input("Email")

            password = st.text_input(
                "Password",
                type="password"
            )

            submit = st.form_submit_button("Login")

        if submit:

            if not email or not password:
                st.warning("Please fill all fields")

            else:
                try:
                    response = login_user(
                        email, password
                    )

                    if response.status_code == 200:

                        data = response.json()

                        st.session_state.token = (
                            data["access_token"]
                        )

                        st.session_state.email = email

                        st.rerun()

                    elif response.status_code == 401:
                        st.error(
                            "Invalid email or password"
                        )

                    else:
                        st.error(response.text)

                except requests.RequestException as e:
                    st.error(f"Connection error: {e}")


    # REGISTRATION
    with register_tab:

        with st.form("register_form"):

            reg_email = st.text_input(
                "Email address"
            )

            reg_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register = st.form_submit_button(
                "Create Account"
            )

        if register:

            if not reg_email or "@" not in reg_email:
                st.warning("Enter a valid email")

            elif len(reg_password) < 8:
                st.warning(
                    "Password must contain at least "
                    "8 characters"
                )

            elif reg_password != confirm_password:
                st.error("Passwords do not match")

            else:

                try:
                    response = register_user(
                        reg_email,
                        reg_password
                    )

                    if response.status_code == 201:

                        st.success(
                            "Registration successful! "
                            "Please login."
                        )

                    elif response.status_code == 409:

                        st.error(
                            "Email already registered"
                        )

                    else:
                        st.error(response.text)

                except requests.RequestException as e:
                    st.error(f"Connection error: {e}")


# =====================================
# AUTHENTICATED DASHBOARD
# =====================================

else:

    st.sidebar.divider()

    st.sidebar.write(
        f"👤 {st.session_state.email}"
    )

    page = st.sidebar.radio(
        "Navigation",
        ["Home", "Movies", "My Bookings"]
    )

    if st.sidebar.button("Logout"):

        st.session_state.clear()

        st.rerun()

    # HOME PAGE
    if page == "Home":

        st.title("🎬 Welcome to CineBook")

        st.success(
            f"Logged in as {st.session_state.email}"
        )

        st.subheader("Book your favourite movies")

        col1, col2, col3 = st.columns(3)

        col1.metric("Seat Hold", "5 Minutes")
        col2.metric("Payment", "Simulation")
        col3.metric("Booking", "Online")

        st.divider()

        st.header("Our Features")

        st.markdown("""
        - Browse available movies
        - Select movie shows
        - Reserve your favourite seats
        - Prevent double booking
        - Get booking confirmation
        """)


    # MOVIES PAGE
    elif page == "Movies":
        show_movies()


    # MY BOOKINGS PAGE
    elif page == "My Bookings":
        show_my_bookings()