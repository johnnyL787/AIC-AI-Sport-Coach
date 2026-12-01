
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

import math

from contact_check import analyze_contact, get_point
from pose_checks import measure_pose, check_range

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


def elbow_angle(shoulder, elbow, wrist):
    """Return the joint angle in degrees; no pass/fail rule is defined yet."""
    a = (shoulder[0] - elbow[0], shoulder[1] - elbow[1])
    b = (wrist[0] - elbow[0], wrist[1] - elbow[1])
    length = math.hypot(*a) * math.hypot(*b)
    if not length:
        raise ValueError("Elbow landmarks are too close together.")
    cosine = max(-1.0, min(1.0, (a[0] * b[0] + a[1] * b[1]) / length))
    return math.degrees(math.acos(cosine))


def analyze_uploaded_video(uploaded_video, facing, use_ball_tracking=False):
    """Run teammate backends and return UI cards, annotated contact image, and notes."""
    video_id = uuid4().hex
    suffix = Path(uploaded_video.name).suffix.lower()
    output_dir = ROOT / "out"
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / f"{video_id}_landmarks.csv"
    annotated_path = output_dir / f"{video_id}_annotated.mp4"
    image_path = output_dir / f"{video_id}_contact.png"
    warnings = []

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            video_path = Path(temp_dir) / f"{video_id}{suffix}"
            video_path.write_bytes(uploaded_video.getvalue())

            # Extract body landmarks using the team's existing MediaPipe script.
            subprocess.run(
                [sys.executable, str(SRC / "pose_landmarks.py"), str(video_path)],
                cwd=ROOT,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=300,
            )
            if not csv_path.is_file():
                raise ValueError("Pose processing did not produce a landmarks CSV.")

            balls = None
            if use_ball_tracking:
                # Optional because it uses a separate YOLO model and is slower.
                try:
                    from ball_tracking import track_ball
                    payload = track_ball(str(video_path), show=False, progress=False)
                    if payload and payload.get("ball"):
                        balls = payload["ball"]
                    else:
                        warnings.append("Ball tracking found no usable data; used hand movement.")
                except Exception as error:
                    warnings.append(
                        f"Ball tracking unavailable ({type(error).__name__}); "
                        "used hand movement instead."
                    )

            # Current teammate API returns structured checks, tips, and frames.
            contact = analyze_contact(
                str(csv_path),
                video_path=str(video_path),
                balls=balls,
                image_path=str(image_path),
            )
            checks = contact["checks"]
            if not checks:
                raise ValueError("Contact analysis returned no checks.")

            passed_count = sum(bool(c["passed"]) for c in checks)
            contact_lines = []
            for check in checks:
                status = "Pass" if check["passed"] else "Needs review"
                detail = (
                    f"{check['name']}: {check['value']:.2f} "
                    f"{check['unit']} — {status}. {check['tip']}"
                )
                contact_lines.append(detail)

            hand_card = {
                "name": "Hand positioning & follow-through",
                "status": f"{passed_count}/{len(checks)} pass",
                "feedback": "\n".join(contact_lines),
            }

            # The pose backend defines knee/torso measurements, but the
            # associated min/max rules are currently unset in rules.py.
            rows = []
            import csv
            with csv_path.open(newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
            frame_num = int(contact["contact_frame"])
            contact_row = next(
                (r for r in rows if int(r["frame"]) == frame_num), None
            )
            if contact_row is None:
                raise ValueError("Contact frame is missing from the landmarks CSV.")

            knee_card = {
                "name": "Knee positioning",
                "status": "Not measured",
                "feedback": "Knee landmarks unavailable for the estimated contact frame.",
            }
            body_card = {
                "name": "Body alignment",
                "status": "Not measured",
                "feedback": "Torso landmarks unavailable for the estimated contact frame.",
            }
            try:
                left, right, left_lead, lean = measure_pose(contact_row, facing)
                knee_rule = check_range("knee_forward_torso_lengths", left, right)
                lead_rule = check_range("left_knee_lead_torso_lengths", left_lead)
                lean_rule = check_range("torso_lean_deg", lean)
                knee_card = {
                    "name": "Knee positioning",
                    "status": "Measured" if "UNSET" in (knee_rule, lead_rule) else (
                        "Pass" if knee_rule == lead_rule == "PASS" else "Needs review"
                    ),
                    "feedback": (
                        f"Left knee: {left:+.2f}; right knee: {right:+.2f} "
                        f"torso lengths forward. Left-leg lead: {left_lead:+.2f}. "
                        f"Knee rule: {knee_rule}; lead rule: {lead_rule}."
                    ),
                }
                body_card = {
                    "name": "Body alignment",
                    "status": "Measured" if lean_rule == "UNSET" else (
                        "Pass" if lean_rule == "PASS" else "Needs review"
                    ),
                    "feedback": f"Torso lean: {lean:.1f}°. Rule: {lean_rule}.",
                }
            except (TypeError, KeyError, ValueError, ZeroDivisionError) as error:
                warnings.append("Knee/body measurement unavailable at contact frame.")

            elbow_lines = []
            for side in ("left", "right"):
                shoulder = get_point(contact_row, f"{side}_shoulder")
                elbow = get_point(contact_row, f"{side}_elbow")
                wrist = get_point(contact_row, f"{side}_wrist")
                if all(p is not None for p in (shoulder, elbow, wrist)):
                    try:
                        degrees = elbow_angle(shoulder, elbow, wrist)
                        elbow_lines.append(f"{side.title()} elbow: {degrees:.1f}°")
                    except ValueError:
                        continue
            elbow_card = {
                "name": "Elbow positioning",
                "status": "Measured" if elbow_lines else "Not measured",
                "feedback": (
                    "; ".join(elbow_lines) + ". No elbow pass/fail threshold is set yet."
                    if elbow_lines else "Elbow landmarks unavailable at contact frame."
                ),
            }

            image_bytes = image_path.read_bytes() if image_path.exists() else None
            if image_bytes is None:
                warnings.append("Could not render the annotated contact frame.")

            method = contact.get("contact_method", "hands")
            method_label = (
                "Ball-boundary estimate" if method == "ball"
                else "Hand-height estimate (ball contact not confirmed)"
            )
            return {
                "cards": [hand_card, elbow_card, knee_card, body_card],
                "image": image_bytes,
                "frame": frame_num,
                "method": method_label,
                "warnings": warnings,
            }
    finally:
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

    /* Individual feedback cards - visual presentation only */

    .feedback-intro {
        color: var(--muted);
        font-size: 12px;
        line-height: 1.5;
        margin: 0 0 16px;
    }

    .feedback-card {
        background: #ffffff;
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 2px 9px rgba(23, 23, 23, 0.025);
    }

    .feedback-card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;
    }

    .feedback-card-title {
        font-size: 15px;
        font-weight: 750;
        line-height: 1.3;
        color: var(--black);
    }

    .feedback-status {
        display: inline-block;
        flex-shrink: 0;
        background: #f2f0ec;
        color: #69645d;
        border-radius: 100px;
        font-size: 11px;
        font-weight: 700;
        padding: 6px 10px;
        white-space: nowrap;
    }

    .feedback-status.is-good {
        background: #e8f6ed;
        color: #24673b;
    }

    .feedback-status.is-review {
        background: #fff0e5;
        color: #a34c1b;
    }

    .feedback-status.is-measured {
        background: #eef2fa;
        color: #486080;
    }

    .feedback-card-description {
        color: #524d47;
        font-size: 13px;
        line-height: 1.65;
    }

    .feedback-check {
        padding: 11px 0;
        border-top: 1px solid #f0ede9;
    }

    .feedback-check-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 4px;
    }

    .feedback-check-name {
        font-size: 13px;
        color: var(--black);
        font-weight: 700;
        line-height: 1.35;
    }

    .feedback-check-tip {
        color: #655d56;
        font-size: 12px;
        line-height: 1.55;
    }

    .feedback-check-value {
        color: var(--muted);
        font-size: 11px;
        margin-top: 6px;
    }

    .feedback-details {
        margin-top: 10px;
        padding-top: 11px;
        border-top: 1px solid #f0ede9;
        color: var(--muted);
        font-size: 12px;
    }

    .feedback-details summary {
        cursor: pointer;
        font-size: 12px;
        font-weight: 700;
        color: #685d54;
    }

    .feedback-details p {
        margin: 10px 0 0;
        line-height: 1.6;
        white-space: pre-line;
        overflow-wrap: anywhere;
    }

    .demo-label {
        font-size: 11px;
        color: var(--orange);
        font-weight: 750;
        letter-spacing: 0.8px;
        margin-bottom: 7px;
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
    """Render the existing backend results as readable coaching feedback."""

    st.markdown(
        '<div class="demo-label">YOUR FORM FEEDBACK</div>'
        '<div class="feedback-intro">See what looks good and where to focus '
        'your next practice. Measurements are available under details.</div>',
        unsafe_allow_html=True,
    )

    for check in checks:
        name = escape(str(check["name"]))
        status = str(check["status"])
        feedback = str(check["feedback"])

        if status == "Pass" or (
            status.endswith(" pass") and status.split("/", 1)[0].isdigit()
            and status.split("/", 1)[0] == status.split("/", 1)[-1].split(" ")[0]
        ):
            status_class = "is-good"
        elif status == "Needs review":
            status_class = "is-review"
        elif status == "Measured":
            status_class = "is-measured"
        elif status.endswith(" pass"):
            status_class = "is-review"
        else:
            status_class = ""

        # The hand card contains one backend-provided feedback line per check.
        # Split it for presentation only; do not modify the calculations or tips.
        if name == "Hand positioning &amp; follow-through":
            import re

            lines = [line.strip() for line in feedback.splitlines() if line.strip()]
            check_rows = []
            for line in lines:
                match = re.fullmatch(
                    r"(.+?): (-?\d+(?:\.\d+)?) (.+?) — (Pass|Needs review)\. (.*)",
                    line,
                )
                if not match:
                    check_rows.append(
                        '<div class="feedback-check">'
                        f'<div class="feedback-check-tip">{escape(line)}</div>'
                        '</div>'
                    )
                    continue
                label, value, unit, result, tip = match.groups()
                chip = "Good" if result == "Pass" else "Review"
                chip_class = "is-good" if result == "Pass" else "is-review"
                check_rows.append(
                    '<div class="feedback-check">'
                    '<div class="feedback-check-top">'
                    f'<span class="feedback-check-name">{escape(label)}</span>'
                    f'<span class="feedback-status {chip_class}">{chip}</span>'
                    '</div>'
                    f'<div class="feedback-check-tip">{escape(tip)}</div>'
                    '<details class="feedback-details">'
                    '<summary>View measurement</summary>'
                    f'<p>{escape(value)} {escape(unit)}</p>'
                    '</details>'
                    '</div>'
                )

            inner = "".join(check_rows) if check_rows else (
                f'<div class="feedback-card-description">{escape(feedback)}</div>'
            )
        else:
            # Show a plain-language status without claiming unconfigured
            # coaching thresholds have been validated.
            if status == "Measured":
                summary = "Measurements recorded. Technique rating is not available yet."
            elif status == "Not measured":
                summary = "This measurement could not be calculated from the video."
            elif status == "Pass":
                summary = "Looking good based on the current technique checks."
            elif status == "Needs review":
                summary = "This technique may need a closer look."
            else:
                summary = "Analysis details are available below."
            inner = (
                f'<div class="feedback-card-description">{escape(summary)}</div>'
                '<details class="feedback-details">'
                '<summary>View measurements and details</summary>'
                f'<p>{escape(feedback)}</p>'
                '</details>'
            )

        st.markdown(
            '<div class="feedback-card">'
            '<div class="feedback-card-header">'
            f'<div class="feedback-card-title">{name}</div>'
            f'<span class="feedback-status {status_class}">{escape(status)}</span>'
            '</div>'
            f'{inner}'
            '</div>',
            unsafe_allow_html=True,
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

    # Required by pose_checks.py: screen-facing direction, not set direction.
    facing = st.selectbox(
        "Player facing on screen",
        ["Right", "Left"],
        index=None,
        placeholder="Select how the player faces in the video",
    )
    use_ball_tracking = st.checkbox(
        "Try experimental ball tracking (slower)",
        value=False,
        help="Requires the YOLO model. Without it, contact uses hand movement.",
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

        # Contact image will appear directly under the uploaded video.
        contact_image_placeholder = st.empty()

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

        elif not facing:
            st.warning("Please choose the player's facing direction on screen.")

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

            for key in ("feedback_results", "feedback_request", "contact_image",
                        "contact_method", "contact_frame", "analysis_warnings"):
                st.session_state.pop(key, None)

            try:
                with st.spinner("Processing video and checking technique..."):
                    analysis = analyze_uploaded_video(
                        uploaded_video,
                        facing=facing.lower(),
                        use_ball_tracking=use_ball_tracking,
                    )

                st.session_state["feedback_results"] = analysis["cards"]
                st.session_state["contact_image"] = analysis["image"]
                st.session_state["contact_method"] = analysis["method"]
                st.session_state["contact_frame"] = analysis["frame"]
                st.session_state["analysis_warnings"] = analysis["warnings"]
                st.session_state["feedback_request"] = (
                    uploaded_video.name,
                    uploaded_video.size,
                    dominant_hand,
                    lead_leg,
                    set_type,
                    custom_set,
                    set_direction,
                    facing,
                    use_ball_tracking,
                )
            except subprocess.TimeoutExpired:
                st.error("Pose processing timed out. Try a shorter video.")
            except subprocess.CalledProcessError as error:
                st.error("Pose detection could not process this video.")
                with st.expander("Technical error details"):
                    st.code((error.stderr or "")[-3000:])
            except (OSError, ValueError, KeyError, ZeroDivisionError) as error:
                st.error(f"Video analysis could not complete: {error}")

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
        set_direction,
        facing,
        use_ball_tracking,
    )

    # Render contact image only for the inputs that were analyzed.
    with contact_image_placeholder.container():
        if st.session_state.get("feedback_request") == current_request:
            contact_image = st.session_state.get("contact_image")
            if contact_image:
                st.markdown("**Estimated contact frame**")
                st.image(contact_image, use_container_width=True)
                st.caption(
                    f"Frame {st.session_state.get('contact_frame')} · "
                    f"{st.session_state.get('contact_method', '')}"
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
            for warning in st.session_state.get("analysis_warnings", []):
                st.caption(warning)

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
