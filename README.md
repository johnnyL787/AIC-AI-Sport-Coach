# AI Sports Form Coach: Volleyball Setting

An AI form coach that watches a video of a volleyball **set** and gives coach-style feedback. You upload a short clip, and the app finds the player's body and the ball, picks out the exact moment the ball meets the hands, measures the player's form at that moment, and shows a score out of 100 with a tip for each part of the body.

Built by the AI Collective Sports Form Coach team for the Fall 2026 Project Showcase.

## The problem

Setting is one of the most technical skills in volleyball, but most players only get feedback when a coach happens to be watching. Cues like "square up" or "get under the ball" are hard to check on yourself in the middle of a rep. Our app gives that feedback to anyone with a phone camera.

## What it does

1. **Player details:** pick your dominant hand, lead leg and type of set.
2. **Upload a clip** of one standing front set (or back set), filmed from the side.
3. **Analysis:** the app runs pose detection and ball tracking on every frame, finds the contact moment and the release, and measures the form checks below.
4. **Results:**
   - A **score out of 100** and the **one main tip** to work on first
   - **Feedback cards** grouped by body part, each showing the measured value, the target range, pass or needs work, and a tip
   - The **original video** and a **landmark video** with the skeleton drawn on (the player's right side in orange, left side in blue, knees labeled R and L), the tracked ball, and the phase: pre-contact, contact or follow-through
   - A **contact-frame picture** showing the contact zone and contact point
5. **My sets:** sign in to save each analysis and look back at past sets.

### Form checks and scoring

All measurements are scaled by the player's torso length, so they work at any distance from the camera. Every target range lives in [`src/rules.py`](src/rules.py), so it is easy to tune.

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

On a **back set / opposite**, the torso range flips to −15° to 2°, because leaning back is correct there. The feet check then uses the way the player faces instead of the ball's direction.

## How it works

```
Upload ─► Pose (MediaPipe) ─► Ball tracking (OpenCV) ─► Contact + release ─► Form checks ─► Score + feedback cards
```

- **Pose detection:** MediaPipe's pretrained Pose Landmarker finds 33 body landmarks in every frame (`src/pose_landmarks.py`).
- **Ball tracking:** OpenCV finds round, ball-sized shapes in each frame, for any ball color and lighting. A motion model that includes gravity predicts where the ball should be next, so the tracker stays on the real ball even when other round objects are in view. It saves the ball's position and speed for every frame (`src/ball_tracking.py`).
- **Contact detection:** a contact zone is drawn around the forehead. Contact is the frame where the ball is lowest while it is inside that zone and at the hands. Release is the first frame after that where the ball has left the hands. If the ball isn't found, the app falls back to the moment the hands start pushing up (`src/contact_check.py`).
- **Form checks:** each check measures angles or distances at the right moment and compares them with its range in `rules.py` (`src/body_check.py`, `src/elbow_check.py`, `src/feet_check.py`, `src/contact_check.py`).
- **Pipeline:** `src/pipeline.py` runs every step above, scores each category, picks the main tip and renders the videos.
- **App:** `app/main.py` is the Streamlit interface. `app/accounts.py` handles sign-in, filming tips and the My sets page, and `src/history.py` stores sets in a local SQLite database.

Every check returns the same format, so all the pieces plug into the same cards:

```json
{"name": "...", "category": "...", "value": 0, "unit": "...", "min": 0, "max": 0, "passed": true, "tip": "..."}
```

### AI integration

The AI is computer vision. A pretrained neural network (MediaPipe Pose Landmarker) tracks the body, and our own tracker follows the ball. We did not train a model. Instead, we turned a volleyball coach's cues into measurable rules with target ranges, which keeps every piece of feedback explainable. The ranges were tuned on good-form and deliberately bad-form clips.

## Technologies

- **Python** 3.10 to 3.12
- **MediaPipe:** pose detection
- **OpenCV:** reading video, ball tracking and drawing overlays
- **NumPy:** angle and distance math
- **Streamlit:** web interface
- **imageio-ffmpeg:** H.264 output videos that play in the browser
- **Authlib:** optional Google sign-in
- **SQLite:** saved set history
- **pandas:** data handling
- **Git and GitHub:** feature branches and pull requests

## Running the project

### 1. Clone the repo and set up a virtual environment

```bash
git clone https://github.com/johnnyL787/AIC-AI-Sport-Coach.git
cd AIC-AI-Sport-Coach
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start the app

```bash
python -m streamlit run app/main.py
```

The app opens at http://localhost:8501. The pose model (`models/pose_landmarker_full.task`) is included in the repo.

### 3. Analyze a set

Fill in the player details, upload an `.mp4` or `.mov` clip and click **Analyze video**. Analysis takes about a minute.

### Optional: Google sign-in

Without any setup, the app uses a simple name box to keep your sets apart. To turn on Google sign-in, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your Google OAuth client ID and secret. **Never commit `secrets.toml`.** It is listed in `.gitignore`.

### Command line

You can also analyze a clip without the app:

```bash
python src/pipeline.py path/to/clip.mp4
```

This prints the score and each check, and saves the videos and contact picture to `out/`.

## Filming tips for best results

- Film from the **side**, far enough back that your whole body fits in the shot, with room above your head so the ball stays in view.
- Keep the phone **still**: use a tripod, and don't zoom or follow the ball.
- Use **good, even light**, and avoid bright lamps right behind your head.
- Keep **only one player** in the frame, with one set per video.

## Project structure

```
app/
  main.py            Streamlit interface: questionnaire, upload, results
  accounts.py        Sign-in, filming tips, My sets page
src/
  pipeline.py        Runs the full analysis and scoring
  pose_landmarks.py  MediaPipe pose detection
  ball_tracking.py   Ball detection and tracking
  contact_check.py   Contact and release frames, hand and ball-zone checks
  elbow_check.py     Elbow and follow-through checks
  body_check.py      Knee and torso checks
  feet_check.py      Feet-toward-target check
  pose_checks.py     Earlier knee and lean measurements
  history.py         Saved sets (SQLite)
  rules.py           All target ranges
models/
  pose_landmarker_full.task   MediaPipe pose model
.streamlit/
  config.toml                 App theme
  secrets.toml.example        Template for Google sign-in
requirements.txt
```

## Limitations

- Works best on a single player filmed from the side with a still camera.
- The ball can be lost when it is small, blurry, in the hands or in dim light. The app then estimates contact from the hands.
- From some angles MediaPipe can mix up the left and right legs. The colored skeleton makes this easy to spot.
- From a side camera, the feet check can tell whether the toes point toward the target but not small turn-outs.
- Target ranges are provisional and tuned on a small set of clips.

## Future directions

- More skills (bumping, serving, hitting) and other sports
- Live camera feedback between reps
- Progress tracking over time
- Learning the target ranges from many more coach-rated clips

## Team

| Name | Role |
| --- | --- |
| Johnny Li | Project lead, integration and pipeline, elbow, feet and scoring, accounts and history |
| Nilesh Behera | Pose tracking, knee and torso checks |
| Pratyush Gupta | Ball tracking |
| Praneet Tulluri | Contact frame detection, hand and ball-zone checks |
| Reyansh Kabra | Streamlit interface and feedback cards |

Workflow: everyone works on their own branch and opens a pull request into `main`. Videos and the `venv` folder are never committed.
