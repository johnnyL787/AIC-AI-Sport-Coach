# AI Sports Form Coach: Volleyball Setting

An AI form coach for volleyball setting. Upload a short clip of a set, and the app tracks your body and the ball, finds the moment the ball meets your hands, and scores your form out of 100 with a tip for each part of your body.

## Features

- Pose detection and ball tracking on every frame
- Automatic contact and release detection
- Score out of 100, one main tip, and feedback cards grouped by body part
- Original video, a landmark video (right side orange, left side blue) and a contact-frame picture
- Back set / opposite mode, where leaning back counts as good form
- Sign-in and a "My sets" history

## Form checks and scoring

| Category (points) | Check | What it looks for | Target |
| --- | --- | --- | --- |
| Ball zone (25) | Hand height at contact | Hands at or a little above the head | 0 to 0.7 torso lengths above the head |
| | Contact in front | Ball meets the hands slightly in front of the face | 0.10 to 0.50 torso lengths in front |
| Elbows (20) | Elbow bend | Elbows bent at contact, not locked | 90° to 167° |
| | Elbow height | Elbows at or above the shoulders | At or above shoulder height |
| Knees (20) | Knee bend | Knees bend before the ball arrives | 70° to 170° |
| | Lead knee forward | Lead knee is ahead of the back knee | At least 0.07 torso lengths |
| Torso (15) | Torso upright | Upper body stays tall as the ball comes in | −6° (back) to 15° (forward) |
| Follow-through (10) | Follow-through | Hands keep extending up after release | Hands keep rising |
| Feet (10) | Feet toward target | Both feet point toward where the ball is set | Alignment of at least 0.5 (1.0 = straight at the target) |

On a **back set / opposite**, the torso range flips to −15° to 2°. All ranges are in [`src/rules.py`](src/rules.py).

## Technologies

Python 3.10 to 3.12, MediaPipe (pose detection), OpenCV (video and ball tracking), NumPy, Streamlit, imageio-ffmpeg, Authlib (optional Google sign-in), SQLite and pandas.

## Running the project

```bash
git clone https://github.com/johnnyL787/AIC-AI-Sport-Coach.git
cd AIC-AI-Sport-Coach
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app/main.py
```

The app opens at http://localhost:8501. Fill in the player details, upload an `.mp4` or `.mov` clip and click **Analyze video**.

**Optional Google sign-in:** copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your OAuth client ID and secret. Without it, the app uses a simple name box.

## Filming tips

1. **Film from the side**, far enough back that your whole body fits in the shot.
2. **Show your whole body**, head to feet, with room above your head so the ball stays in the video.
3. **Keep the phone still.** Use a tripod, and don't zoom or follow the ball.
4. **Film in good, even light**, and avoid bright lamps right behind your head.
5. **Make sure you're the only one in the camera**, with one set per video (about 5 seconds).

## Team

| Name | Role |
| --- | --- |
| Johnny Li | Project lead, integration and pipeline, elbow, feet and scoring, accounts and history |
| Nilesh Behera | Pose tracking, knee and torso checks |
| Pratyush Gupta | Ball tracking |
| Praneet Tulluri | Contact frame detection, hand and ball-zone checks |
| Reyansh Kabra | Streamlit interface and feedback cards |
