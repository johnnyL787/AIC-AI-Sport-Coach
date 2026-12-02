import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))
from history import save_set, load_sets  # noqa: E402


def google_login_ready():
    try:
        return "auth" in st.secrets
    except Exception:        
        return False


FILMING_TIPS = (
    '<ol class="tips-list">'
    '<li><b>Film from the side</b>, far enough back that your whole body fits in the shot.</li>'
    '<li><b>Show your whole body</b>, head to feet, with room above your head '
    'so the <b>ball stays in the video</b> as it comes down and leaves your hands.</li>'
    '<li><b>Keep the phone still.</b> Use a tripod or lean it on something; '
    'don\'t zoom or follow the ball.</li>'
    '<li><b>Suggestion:</b> film in good, even light and avoid bright lamps right behind your head.</li>'
    '<li><b>Make sure you\'re the only one in the camera</b>, with one set per video: start before the ball '
    'reaches you and stop after your follow-through (about 5 seconds).</li>'
    '</ol>'
)


def filming_tips_card():
    with st.container(key="tips"):
        st.markdown(
            '<div class="section-number">02 / BEFORE YOU FILM</div>'
            '<div class="section-title">How to film your set</div>'
            '<div class="section-description">The analysis can only see what\'s in the '
            'video, so set up your recording like this.</div>'
            + FILMING_TIPS,
            unsafe_allow_html=True
        )


def login_card(description):
    st.markdown(
        '<div class="section-number">01 / LOG IN</div>'
        '<div class="section-title">Who\'s setting today?</div>'
        f'<div class="section-description">{description}</div>',
        unsafe_allow_html=True
    )


def current_user():
    if google_login_ready():
        if not st.user.is_logged_in:
            with st.container(key="login"):
                login_card("Log in so every set you analyze is saved "
                           "and you can track your score over time.")
                st.button("Log in with Google", type="primary",
                          width="stretch", on_click=st.login)
            filming_tips_card()
            st.stop()
        with st.sidebar:
            st.write(f"Logged in as **{st.user.name}**")
            st.button("Log out", on_click=st.logout)
        return st.user.email

    if not st.session_state.get("player"):
        with st.container(key="login"):
            login_card("Enter your name or email so every set you analyze "
                       "is saved and you can track your score over time.")
            name = st.text_input("Name or email", placeholder="you@ucsd.edu")
            if st.button("Start", type="primary", width="stretch") and name.strip():
                st.session_state.player = name.strip()
                st.rerun()
        filming_tips_card()
        st.stop()
    with st.sidebar:
        st.write(f"Player: **{st.session_state.player}**")
        if st.button("Switch player"):
            del st.session_state.player
            st.rerun()
    return st.session_state.player


def remember_set(user, video_name, result):
    key = f"saved::{video_name}::{result.get('score')}"
    if not st.session_state.get(key):
        save_set(user, video_name, result)
        st.session_state[key] = True


def percent(s):
    if s["score"] is None or not s["max_score"]:
        return None
    return round(100 * s["score"] / s["max_score"])


def my_sets_page(user):
    sets = load_sets(user)
    if not sets:
        st.info("No sets yet. Upload a clip to start tracking.")
        return

    table = pd.DataFrame([{
        "Date": s["created_at"].replace("T", " ")[:16],
        "Video": s["video_name"],
        "Score": percent(s),
        "Main tip": s["main_tip"],
    } for s in sets])
    scores = [x for x in table["Score"] if x is not None and x == x]

    col1, col2, col3 = st.columns(3)
    col1.metric("Sets logged", len(sets))
    col2.metric("Latest score", f"{scores[-1]:.0f}" if scores else "-",
                delta=f"{scores[-1] - scores[0]:+.0f} since first set" if len(scores) > 1 else None)
    col3.metric("Best score", f"{max(scores):.0f}" if scores else "-")

    if len(scores) > 1:
        st.line_chart(table.set_index("Date")["Score"], y_label="Score (out of 100)")
    st.dataframe(table.iloc[::-1], hide_index=True, width="stretch")
