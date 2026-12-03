
import streamlit as st
import requests

from streamlit_option_menu import option_menu

from utils.styling import load_css
from views.home import show_home
from views.movies import show_movies
from views.my_bookings import show_my_bookings

from api_client import (
    check_health,
    register_user,
    login_user
)


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="CineBook",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

load_css()


# =====================================
# INITIALIZE SESSION STATE
# =====================================

if "token" not in st.session_state:
    st.session_state.token = None

if "email" not in st.session_state:
    st.session_state.email = None


# =====================================
# SIDEBAR BRANDING
# =====================================

st.sidebar.markdown(
    '<div class="brand-name">CINEBOOK</div>',
    unsafe_allow_html=True
)

st.sidebar.caption("Ticket Booking System")


# =====================================
# BACKEND CONNECTION
# =====================================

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

    # ---------------------------------
    # LOGIN
    # ---------------------------------

    with login_tab:

        with st.form("login_form"):

            email = st.text_input("Email")

            password = st.text_input(
                "Password",
                type="password"
            )

            submit = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True
            )

        if submit:

            if not email or not password:

                st.warning("Please fill all fields")

            else:

                try:

                    response = login_user(
                        email,
                        password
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

                    st.error(
                        f"Connection error: {e}"
                    )


    # ---------------------------------
    # REGISTRATION
    # ---------------------------------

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
                "Create Account",
                type="primary",
                use_container_width=True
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

                    st.error(
                        f"Connection error: {e}"
                    )


# =====================================
# AUTHENTICATED DASHBOARD
# =====================================

else:

    # ---------------------------------
    # SIDEBAR NAVIGATION
    # ---------------------------------

    with st.sidebar:

        st.divider()

        page = option_menu(

            menu_title=None,

            options=[
                "Home",
                "Movies",
                "My Bookings"
            ],

            icons=[
                "house",
                "camera-reels",
                "ticket-perforated"
            ],

            default_index=0,

            key="cinebook_navigation",

            styles={

                "container": {
                    "padding": "0!important",
                    "background-color": "transparent"
                },

                "icon": {
                    "color": "#CBD5E1",
                    "font-size": "19px"
                },

                "nav-link": {
                    "font-size": "16px",
                    "text-align": "left",
                    "margin": "5px 0px",
                    "padding": "12px 15px",
                    "color": "#F8FAFC",
                    "border-radius": "9px",
                    "--hover-color": "#1F2937"
                },

                "nav-link-selected": {
                    "background-color": "#293345",
                    "font-weight": "600"
                }
            }
        )

        st.divider()

        st.caption("MY ACCOUNT")

        st.write(
            f"👤 {st.session_state.email}"
        )

        if st.button(
            "↪ Logout",
            use_container_width=True
        ):

            st.session_state.clear()
            st.rerun()


    # =================================
    # MAIN CONTENT AREA
    # OUTSIDE THE SIDEBAR BLOCK
    # =================================

    if page == "Home":

        show_home()

    elif page == "Movies":

        show_movies()

    elif page == "My Bookings":

        show_my_bookings()
