
import streamlit as st
from html import escape

import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from contact_check import (
    load_rows,
    find_contact_frame,
    get_body,
    measure,
    run_checks,
    save_contact_image,
)

# -------------------------------------------------
# PAGE SETUP
# -------------------------------------------------

st.set_page_config(
    page_title="Form Coach | Volleyball",
    page_icon="🏐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -------------------------------------------------
# PLACEHOLDER FEEDBACK
# Replace this with actual backend results later
# -------------------------------------------------

PLACEHOLDER_CHECKS = [
    {
        "name": "Hand positioning",
        "status": "Not evaluated",
        "feedback": "Feedback will appear here."
    },
    {
        "name": "Elbow positioning",
        "status": "Not evaluated",
        "feedback": "Feedback will appear here."
    },
    {
        "name": "Knee positioning",
        "status": "Not evaluated",
        "feedback": "Feedback will appear here."
    },
    {
        "name": "Body alignment",
        "status": "Not evaluated",
        "feedback": "Feedback will appear here."
    },
]


def analyze_hand_contact(uploaded_video):
    """Return a real hand-height card and contact-frame image."""

    video_id = uuid4().hex
    suffix = Path(uploaded_video.name).suffix.lower()
    output_dir = ROOT / "out"

    csv_path = output_dir / f"{video_id}_landmarks.csv"
    annotated_path = output_dir / f"{video_id}_annotated.mp4"
    image_path = output_dir / f"{video_id}_contact.png"

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            video_path = Path(temp_dir) / f"{video_id}{suffix}"
            video_path.write_bytes(uploaded_video.getvalue())

            # Generate the pose landmarks CSV.
            subprocess.run(
                [
                    sys.executable,
                    str(SRC / "pose_landmarks.py"),
                    str(video_path),
                ],
                cwd=ROOT,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=300,
            )

            # Find the estimated contact frame.
            rows = load_rows(csv_path)
            contact_row, method = find_contact_frame(rows)

            if contact_row is None:
                raise ValueError("No usable body landmarks were detected.")

            body = get_body(contact_row)
            if body is None:
                raise ValueError("Contact frame has missing landmarks.")

            # Use Praneet's calculations and rules.
            results = run_checks(measure(body))

            height, minimum, maximum, passed = results[
                "hands_above_head_torso_lengths"
            ]

            frame_number = int(contact_row["frame"])

            # Save Praneet's annotated contact image.
            save_contact_image(
                str(video_path),
                frame_number,
                body,
                results,
                str(image_path),
            )

            if not image_path.exists():
                raise ValueError("Could not generate contact image.")

            image_bytes = image_path.read_bytes()

            status = "Pass" if passed else "Needs review"
            feedback = (
                f"Hand height: {height:.2f} torso lengths above nose. "
                f"Expected range: {minimum:.2f}–{maximum:.2f}. "
                f"Estimated contact frame: {frame_number}."
            )

            card = {
                "name": "Hand positioning",
                "status": status,
                "feedback": feedback,
            }

            return card, image_bytes, method

    finally:
        # Clean up the generated analysis files.
        for path in (csv_path, annotated_path, image_path):
            path.unlink(missing_ok=True)

# -------------------------------------------------
# STYLING
# -------------------------------------------------

st.markdown("""
<style>
    :root {
        --orange: #ff630d;
        --orange-hover: #e75509;
        --black: #171717;
        --muted: #78716c;
        --bg: #faf9f6;
        --border: #e7e5e2;
    }

    .stApp,
    [data-testid="stAppViewContainer"] {
        background: var(--bg);
        color: var(--black);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1080px;
        padding: 2rem 2.5rem 4rem;
    }

    #MainMenu, footer {
        visibility: hidden;
    }

    /* Header */

    .app-nav {
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-bottom: 1px solid var(--border);
        padding-bottom: 20px;
    }

    .app-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        font-size: 16px;
        font-weight: 800;
        color: var(--black);
        letter-spacing: -0.4px;
    }

    .brand-mark {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 6px;
        background: var(--orange);
        color: white;
        font-size: 21px;
    }

    .app-chapter {
        font-size: 11px;
        letter-spacing: 1px;
        font-weight: 650;
        color: var(--muted);
    }

    /* Hero */

    .hero {
        padding: 48px 0 35px;
    }

    .eyebrow {
        font-size: 11px;
        font-weight: 750;
        letter-spacing: 1.3px;
        color: var(--orange);
        margin-bottom: 13px;
    }

    .hero-title {
        font-size: clamp(31px, 5vw, 43px);
        font-weight: 800;
        letter-spacing: -1.6px;
        color: var(--black);
        line-height: 1.2;
        margin-bottom: 12px;
    }

    .hero-description {
        font-size: 15px;
        line-height: 1.7;
        color: var(--muted);
        max-width: 650px;
    }

    /* Workspace */

    .st-key-workspace {
        background: white;
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 30px;
    }

    .section-number {
        font-size: 11px;
        font-weight: 750;
        color: var(--orange);
        letter-spacing: 1px;
        margin-bottom: 7px;
    }

    .section-title {
        font-size: 21px;
        font-weight: 750;
        letter-spacing: -0.5px;
        color: var(--black);
        margin-bottom: 6px;
    }

    .section-description {
        font-size: 13px;
        line-height: 1.6;
        color: var(--muted);
        margin-bottom: 22px;
    }

    /* Inputs */

    .st-key-workspace
    [data-testid="stWidgetLabel"] p {
        color: #38342f;
        font-size: 13px;
        font-weight: 650;
    }

    .st-key-workspace
    [data-baseweb="select"] > div {
        background: white;
        border: 1px solid #d9d6d1;
        border-radius: 6px;
        color: var(--black);
        min-height: 44px;
    }

    .st-key-workspace
    [data-baseweb="select"] span,
    .st-key-workspace
    [data-baseweb="select"] input {
        color: var(--black);
    }

    .st-key-workspace
    [data-testid="stTextInput"] input {
        background: white;
        color: var(--black);
        border: 1px solid #d9d6d1;
        border-radius: 6px;
    }

    /* File uploader */

    [data-testid="stFileUploader"] {
        background: #faf9f6;
        border: 1px dashed #d6d1ca;
        border-radius: 8px;
        padding: 12px;
    }

    [data-testid="stFileUploader"] section {
        background: transparent;
        border: none;
        padding: 22px 8px;
    }

    [data-testid="stFileUploader"] p,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] small {
        color: #44403c;
    }

    [data-testid="stFileUploader"] button {
        background: white;
        color: var(--black);
        border: 1px solid #d6d1ca;
        border-radius: 6px;
    }

    [data-testid="stFileUploader"] button:hover {
        border-color: var(--orange);
        color: var(--orange);
    }

    /* Analyze button */

    div.stButton > button[kind="primary"] {
        background: var(--orange);
        border: 1px solid var(--orange);
        color: white;
        border-radius: 6px;
        min-height: 48px;
        font-size: 14px;
        font-weight: 700;
        box-shadow: none;
    }

    div.stButton > button[kind="primary"]:hover {
        background: var(--orange-hover);
        border-color: var(--orange-hover);
        color: white;
    }

    div.stButton > button[kind="primary"] p {
        color: inherit;
    }

    /* Video */

    [data-testid="stVideo"] {
        border-radius: 7px;
        overflow: hidden;
    }

    .file-info {
        font-size: 12px;
        color: var(--muted);
        padding: 10px 0;
        overflow-wrap: anywhere;
    }

    /* Feedback placeholder */

    .feedback-box {
        background: #faf9f6;
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 22px;
        min-height: 180px;
    }

    .feedback-title {
        font-size: 14px;
        font-weight: 700;
        color: var(--black);
        margin-bottom: 10px;
    }

    .feedback-description {
        font-size: 13px;
        line-height: 1.7;
        color: var(--muted);
    }

    /* Individual feedback cards */

    .feedback-card {
        background: #ffffff;
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }

    .feedback-card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 10px;
        margin-bottom: 10px;
    }

    .feedback-card-title {
        font-size: 14px;
        font-weight: 700;
        color: var(--black);
    }

    .feedback-status {
        background: #f2f0ec;
        color: #69645d;
        border-radius: 4px;
        font-size: 10px;
        font-weight: 650;
        padding: 5px 8px;
        white-space: nowrap;
    }

    .feedback-card-description {
        color: var(--muted);
        font-size: 12px;
        line-height: 1.6;
    }

    .demo-label {
        font-size: 11px;
        color: var(--orange);
        font-weight: 700;
        margin-bottom: 13px;
    }

    /* Footer */

    .st-key-workspace hr {
        border-color: var(--border);
        margin: 28px 0;
    }

    .app-footer {
        border-top: 1px solid var(--border);
        padding-top: 20px;
        margin-top: 45px;
        display: flex;
        justify-content: space-between;
        color: var(--muted);
        font-size: 12px;
    }

    @media (max-width: 700px) {
        .block-container {
            padding: 1rem 1rem 2rem;
        }

        .st-key-workspace {
            padding: 20px;
        }

        .hero {
            padding: 35px 0 25px;
        }

        .app-chapter {
            font-size: 9px;
        }

        .app-footer {
            flex-direction: column;
            gap: 8px;
        }
    }
</style>
""", unsafe_allow_html=True) 


# -------------------------------------------------
# FEEDBACK CARD FUNCTION
# -------------------------------------------------

def display_feedback_cards(checks):
    """
    Display one feedback card per technique check.

    Later, replace the placeholder checks with
    results returned by the analysis backend.
    """

    st.markdown(
        '<div class="demo-label">'
        'DEMO RESULTS · NOT ANALYZED'
        '</div>',
        unsafe_allow_html=True
    )

    for check in checks:

        name = escape(str(check["name"]))
        status = escape(str(check["status"]))
        feedback = escape(str(check["feedback"]))

        st.markdown(
            f"""
            <div class="feedback-card">
                <div class="feedback-card-header">
                    <div class="feedback-card-title">
                        {name}
                    </div>
                    <div class="feedback-status">
                        {status}
                    </div>
                </div>

                <div class="feedback-card-description">
                    {feedback}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


# -------------------------------------------------
# HEADER
# -------------------------------------------------

st.markdown("""
<div class="app-nav">
    <div class="app-brand">
        <div class="brand-mark">F</div>
        FORM COACH
    </div>
    <div class="app-chapter">
        AI COLLECTIVE / UCSD
    </div>
</div>
""", unsafe_allow_html=True)


# -------------------------------------------------
# HERO
# -------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="eyebrow">
        VOLLEYBALL MOVEMENT ANALYSIS
    </div>
    <div class="hero-title">
        Improve your technique.
    </div>
    <div class="hero-description">
        Upload a video of your volleyball setting
        technique and provide a few details about
        your movement to prepare for form analysis.
    </div>
</div>
""", unsafe_allow_html=True)


# -------------------------------------------------
# WORKSPACE
# -------------------------------------------------

with st.container(key="workspace"):

    # ---------------------------------------------
    # PLAYER DETAILS
    # ---------------------------------------------

    st.markdown("""
    <div class="section-number">
        01 / PLAYER DETAILS
    </div>
    <div class="section-title">
        Movement information
    </div>
    <div class="section-description">
        Tell us about your stance and the type
        of volleyball set you're performing.
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="medium")

    with col1:
        dominant_hand = st.selectbox(
            "Dominant hand",
            [
                "Right-handed",
                "Left-handed",
                "Ambidextrous"
            ],
            index=None,
            placeholder="Choose an option"
        )

    with col2:
        lead_leg = st.selectbox(
            "Preferred lead leg",
            [
                "Right",
                "Left",
                "No preference",
                "Not sure"
            ],
            index=None,
            placeholder="Choose an option",
            help=(
                "Which foot do you typically position "
                "slightly forward when setting?"
            )
        )

    st.write("")

    col3, col4 = st.columns(2, gap="medium")

    with col3:
        set_type = st.selectbox(
            "Type of set",
            [
                "High / Outside",
                "Quick / Middle",
                "Back set",
                "Shoot / Fast",
                "Pipe / Back-row",
                "Other"
            ],
            index=None,
            placeholder="Choose a set type"
        )

        custom_set = ""

        if set_type == "Other":
            custom_set = st.text_input(
                "Specify set type",
                placeholder="Enter your set type",
                max_chars=80
            )

    with col4:
        set_direction = st.selectbox(
            "Setting direction",
            [
                "Left",
                "Right",
                "Straight ahead",
                "Not sure"
            ],
            index=None,
            placeholder="Choose a direction",
            help=(
                "Direction relative to the player, "
                "not the camera."
            )
        )

    st.divider()

    # ---------------------------------------------
    # VIDEO ANALYSIS
    # ---------------------------------------------

    st.markdown("""
    <div class="section-number">
        02 / VIDEO ANALYSIS
    </div>
    <div class="section-title">
        Upload your recording
    </div>
    <div class="section-description">
        Upload an MP4 or MOV video. A preview will
        appear once the file has been selected.
    </div>
    """, unsafe_allow_html=True)

    video_col, feedback_col = st.columns(
        [1.2, 1],
        gap="large"
    )

    with video_col:

        st.markdown("**Video**")

        uploaded_video = st.file_uploader(
            "Upload video",
            type=["mp4", "mov"],
            label_visibility="collapsed"
        )

        if uploaded_video is not None:

            st.video(uploaded_video)

            filename = escape(uploaded_video.name)
            size_mb = (
                uploaded_video.size / (1024 * 1024)
            )

            st.markdown(
                f'<div class="file-info">'
                f'{filename} · {size_mb:.1f} MB'
                f'</div>',
                unsafe_allow_html=True
            )

        else:

            st.caption(
                "Keep your upper body and feet "
                "visible in the recording."
            )

    with feedback_col:

        st.markdown("**Technique feedback**")

        # Reserve space for feedback cards
        feedback_placeholder = st.empty()

    st.write("")

    # ---------------------------------------------
    # ANALYZE BUTTON
    # ---------------------------------------------

    if st.button(
        "Analyze video",
        type="primary",
        use_container_width=True,
        disabled=uploaded_video is None
    ):

        if not dominant_hand:
            st.warning(
                "Please select your dominant hand."
            )

        elif not lead_leg:
            st.warning(
                "Please select your preferred lead leg."
            )

        elif not set_type:
            st.warning(
                "Please select your set type."
            )

        elif set_type == "Other" and not custom_set.strip():
            st.warning(
                "Please enter your set type."
            )

        elif not set_direction:
            st.warning(
                "Please select your setting direction."
            )

        else:

            # Save input metadata for future analysis
            analysis_request = {
                "dominant_hand": dominant_hand,
                "lead_leg": lead_leg,
                "set_type": (
                    custom_set.strip()
                    if set_type == "Other"
                    else set_type
                ),
                "set_direction": set_direction,
                "video_name": uploaded_video.name
            }

            st.session_state["analysis_request"] = (
                analysis_request
            )

            # Temporary backend output
            st.session_state["feedback_results"] = [
                check.copy()
                for check in PLACEHOLDER_CHECKS
            ]

            # Link feedback to the current inputs
            st.session_state["feedback_request"] = (
                uploaded_video.name,
                uploaded_video.size,
                dominant_hand,
                lead_leg,
                set_type,
                custom_set,
                set_direction
            )

    # ---------------------------------------------
    # DISPLAY FEEDBACK
    # ---------------------------------------------

    current_request = (
        uploaded_video.name if uploaded_video else None,
        uploaded_video.size if uploaded_video else None,
        dominant_hand,
        lead_leg,
        set_type,
        custom_set,
        set_direction
    )

    with feedback_placeholder.container():

        if (
            st.session_state.get("feedback_request")
            == current_request
            and st.session_state.get("feedback_results")
        ):

            display_feedback_cards(
                st.session_state["feedback_results"]
            )

        else:

            st.markdown("""
            <div class="feedback-box">
                <div class="feedback-title">
                    No analysis yet
                </div>
                <div class="feedback-description">
                    Upload your video and complete the
                    player details, then click
                    Analyze video to preview
                    the feedback cards.
                </div>
            </div>
            """, unsafe_allow_html=True)


# -------------------------------------------------
# FOOTER
# -------------------------------------------------

st.markdown("""
<div class="app-footer">
    <span>FORM COACH</span>
    <span>Built by UCSD AI Collective</span>
</div>
""", unsafe_allow_html=True)
