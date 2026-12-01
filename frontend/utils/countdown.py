
from datetime import datetime, timezone
import math

import streamlit as st

from streamlit_autorefresh import st_autorefresh


def show_countdown(expires_at, booking_id):

    if not expires_at:
        st.warning("Reservation expiry unavailable.")
        return False

    try:

        expiry = datetime.fromisoformat(
            str(expires_at).replace("Z", "+00:00")
        )

        if expiry.tzinfo is None:
            st.warning("Expiry timezone unavailable.")
            return False

    except ValueError:

        st.error("Invalid reservation expiry time.")
        return False

    now = datetime.now(timezone.utc)

    remaining = max(
        0,
        math.ceil((expiry - now).total_seconds())
    )

    minutes, seconds = divmod(remaining, 60)

    st.metric(
        "Time Remaining",
        f"{minutes:02d}:{seconds:02d}"
    )

    st.progress(
        min(remaining / 300, 1.0)
    )

    if remaining == 0:

        st.error(
            "Reservation expired. Please refresh "
            "the booking status."
        )

        return False

    elif remaining <= 60:

        st.warning(
            "Less than one minute remaining!"
        )

    else:

        st.caption(
            "Your seats are temporarily reserved."
        )

    # Refresh the interface every five seconds

    st_autorefresh(
        interval=5000,
        key=f"timer_{booking_id}"
    )

    return True
