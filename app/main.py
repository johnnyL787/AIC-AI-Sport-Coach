
import base64
import os
import tempfile
import traceback
from html import escape

import streamlit as st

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

    .st-key-workspace,
    .st-key-login,
    .st-key-tips {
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

    .result-video,
    .result-image {
        width: 100%;
        border-radius: 7px;
        background: black;
        display: block;
        margin-bottom: 12px;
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

    .feedback-status.pass {
        background: #e5f4e4;
        color: #2f6b2c;
    }

    .feedback-status.fail {
        background: #fbebeb;
        color: #a33a3a;
    }

    .score-number {
        font-size: 44px;
        font-weight: 800;
        letter-spacing: -1.5px;
        color: var(--black);
        line-height: 1;
    }

    .score-number small {
        font-size: 16px;
        color: var(--muted);
        font-weight: 650;
    }

    .main-tip {
        font-size: 15px;
        font-weight: 650;
        color: var(--black);
        margin: 10px 0 18px;
    }

    .check-row {
        display: flex;
        gap: 8px;
        align-items: baseline;
        font-size: 12px;
        padding: 5px 0;
        border-top: 1px solid var(--border);
    }

    .check-row:first-of-type {
        margin-top: 10px;
    }

    .check-mark {
        width: 14px;
        font-weight: 800;
        color: var(--muted);
    }

    .check-mark.pass {
        color: #2f6b2c;
    }

    .check-mark.fail {
        color: #a33a3a;
    }

    .check-name {
        color: var(--black);
        font-weight: 650;
        flex: 1;
    }

    .check-value {
        color: var(--muted);
        font-size: 11px;
        text-align: right;
    }

    .filming-tips {
        background: #faf9f6;
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 18px 22px 8px;
        margin-bottom: 24px;
    }

    .tips-list {
        margin: 0;
        padding-left: 20px;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.7;
    }

    .tips-list b {
        color: var(--black);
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

def embed_video(data):
    encoded = base64.b64encode(data).decode()
    st.markdown(
        f'<video controls playsinline preload="metadata" class="result-video" '
        f'src="data:video/mp4;base64,{encoded}"></video>',
        unsafe_allow_html=True
    )


def embed_image(data):
    encoded = base64.b64encode(data).decode()
    kind = "png" if data[:4] == b"\x89PNG" else "jpeg"
    st.markdown(
        f'<img class="result-image" src="data:image/{kind};base64,{encoded}">',
        unsafe_allow_html=True
    )


def target_text(check):
    low, high = check["min"], check["max"]
    if low is not None and high is not None:
        return f"target {low:g} to {high:g}"
    if low is not None:
        return f"target at least {low:g}"
    return f"target at most {high:g}"


def display_feedback_cards(result):
    percent = result["percent"]
    st.markdown(
        f'<div class="demo-label">SCORE · {result["score"]:g} OF '
        f'{result["max_score"]} POINTS MEASURED</div>'
        f'<div class="score-number">{percent if percent is not None else "-"}'
        f'<small> / 100</small></div>'
        f'<div class="main-tip">{escape(result["main_tip"])}</div>',
        unsafe_allow_html=True
    )

    for group in result["categories"]:
        checks = [c for c in result["checks"] if c["category"] == group["category"]]
        if group["points"] is None:
            badge, css = "Not measured", ""
            tip = checks[0]["tip"] if checks else "Coming soon."
        else:
            badge = f'{group["points"]:g} / {group["weight"]}'
            css = "pass" if group["points"] == group["weight"] else "fail"
            failed = [c for c in checks if c["passed"] is False]
            tip = (failed or checks)[0]["tip"]

        rows = ""
        for c in checks:
            mark = {True: "✓", False: "✗", None: "–"}[c["passed"]]
            mark_css = {True: "pass", False: "fail", None: ""}[c["passed"]]
            value = ("not measured" if c["value"] is None else
                     f'{c["value"]:g} {escape(c["unit"])} ({target_text(c)})')
            rows += (f'<div class="check-row"><span class="check-mark {mark_css}">{mark}</span>'
                     f'<span class="check-name">{escape(c["name"])}</span>'
                     f'<span class="check-value">{value}</span></div>')

        st.markdown(
            f'<div class="feedback-card">'
            f'<div class="feedback-card-header">'
            f'<div class="feedback-card-title">{escape(group["name"])}</div>'
            f'<div class="feedback-status {css}">{badge}</div>'
            f'</div>'
            f'<div class="feedback-card-description">{escape(tip)}</div>'
            f'{rows}'
            f'</div>',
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


from accounts import FILMING_TIPS, current_user, my_sets_page, remember_set
from pipeline import analyze_video

user = current_user()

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
                "Back set / Opposite",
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

    st.markdown(
        '<div class="filming-tips">'
        '<div class="feedback-title">How to film your set</div>'
        + FILMING_TIPS +
        '</div>',
        unsafe_allow_html=True
    )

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

        original_slot = landmarks_slot = None

        if uploaded_video is not None:

            original_slot = st.empty()
            original_slot.video(uploaded_video)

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

            landmarks_slot = st.empty()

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
        width="stretch",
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
                "video_name": uploaded_video.name
            }

            st.session_state["analysis_request"] = (
                analysis_request
            )

            suffix = os.path.splitext(uploaded_video.name)[1] or ".mp4"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(uploaded_video.getbuffer())
                video_path = tmp.name

            try:
                with st.spinner("Analyzing your set. This takes about a minute..."):
                    lead = {"Right": "right", "Left": "left"}.get(lead_leg) or {
                        "Right-handed": "right", "Left-handed": "left"}.get(dominant_hand)
                    back_set = set_type == "Back set / Opposite"
                    result = analyze_video(video_path, lead=lead, back_set=back_set)
            except ValueError as error:
                # Our own messages, already written for the player.
                st.error(str(error))
                result = None
            except FileNotFoundError as error:
                st.error(
                    "A file the analysis needs is missing. Make sure "
                    "models/pose_landmarker_full.task is in the project folder."
                )
                with st.expander("Technical error details"):
                    st.code(f"{type(error).__name__}: {error}")
                result = None
            except MemoryError:
                st.error(
                    "This video is too large to analyze. Try a shorter clip "
                    "(under 15 seconds) or a lower resolution."
                )
                result = None
            except Exception as error:
                st.error(
                    "Something went wrong while analyzing this video. Try a "
                    "shorter .mp4 or .mov clip filmed from the side with your "
                    "whole body in view."
                )
                with st.expander("Technical error details"):
                    st.code(traceback.format_exc())
                result = None
            finally:
                os.remove(video_path)

            st.session_state["feedback_results"] = result
            if result:
                remember_set(user, uploaded_video.name, result)

            # Link feedback to the current inputs
            st.session_state["feedback_request"] = (
                uploaded_video.name,
                uploaded_video.size,
                dominant_hand,
                lead_leg,
                set_type,
                custom_set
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
        custom_set
    )

    with feedback_placeholder.container():

        if (
            st.session_state.get("feedback_request")
            == current_request
            and st.session_state.get("feedback_results")
        ):

            result = st.session_state["feedback_results"]
            display_feedback_cards(result)

            if original_slot is not None and result.get("video_original"):
                with original_slot.container():
                    embed_video(result["video_original"])

            if landmarks_slot is not None:
                with landmarks_slot.container():
                    if result.get("video_landmarks"):
                        st.markdown("**With body landmarks**")
                        embed_video(result["video_landmarks"])
                    if result.get("contact_image"):
                        st.markdown("**Contact frame**")
                        embed_image(result["contact_image"])

        else:

            st.markdown("""
            <div class="feedback-box">
                <div class="feedback-title">
                    No analysis yet
                </div>
                <div class="feedback-description">
                    Upload your video and complete the
                    player details, then click
                    Analyze video to get your
                    score and coaching tips.
                </div>
            </div>
            """, unsafe_allow_html=True)


st.write("")
st.subheader("My sets")
my_sets_page(user)

# -------------------------------------------------
# FOOTER
# -------------------------------------------------

st.markdown("""
<div class="app-footer">
    <span>FORM COACH</span>
    <span>Built by UCSD AI Collective</span>
</div>
""", unsafe_allow_html=True)
