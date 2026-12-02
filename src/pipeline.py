import argparse
import csv
import os
import tempfile

import cv2
import imageio_ffmpeg
import mediapipe as mp

from pose_landmarks import TRACKED_JOINTS, SKELETON, make_landmarker
from ball_tracking import track_video
from contact_check import analyze_contact, load_rows, bodies_by_frame, contact_box
from elbow_check import check_elbows, check_follow_through, visible_point
from body_check import check_body
from feet_check import check_feet


WEIGHTS = {
    "ball_zone": 25,
    "elbows": 20,
    "knees": 20,
    "torso": 15,
    "follow_through": 10,
    "feet": 10,
}

CATEGORY_NAMES = {
    "ball_zone": "Ball zone",
    "elbows": "Elbows",
    "knees": "Knees",
    "torso": "Torso",
    "follow_through": "Follow-through",
    "feet": "Feet",
}


def extract_landmarks(video_path, csv_path):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Couldn't open that video. Try an .mp4 or .mov file.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    header = ["frame"]
    for name, _ in TRACKED_JOINTS:
        header += [f"{name}_x", f"{name}_y", f"{name}_vis"]

    frames = found = 0
    landmarker = make_landmarker()
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            image = mp.Image(image_format=mp.ImageFormat.SRGB,
                             data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            result = landmarker.detect_for_video(image, int(frames * 1000 / fps))
            row = [frames]
            if result.pose_landmarks:
                landmarks = result.pose_landmarks[0]
                for _, idx in TRACKED_JOINTS:
                    lm = landmarks[idx]
                    row += [int(lm.x * width), int(lm.y * height), round(lm.visibility, 3)]
                found += 1
            else:
                row += [""] * (3 * len(TRACKED_JOINTS))
            writer.writerow(row)
            frames += 1

    cap.release()
    landmarker.close()
    return frames, found


def track_ball(video_path):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    rows = track_video(cap, fps, show=False)
    cap.release()

    def number(v):
        return None if v == "" else float(v)

    return [{"frame": int(r[0]), "x": number(r[1]), "y": number(r[2]),
             "vx": number(r[3]), "vy": number(r[4]), "detected": bool(r[8])}
            for r in rows]


MAX_VIDEO_HEIGHT = 960
PHASE_COLORS = {"PRE-CONTACT": (255, 160, 60), "CONTACT": (40, 170, 255),
                "FOLLOW-THROUGH": (90, 200, 90)}


def phase_of(frame, contact, release):
    if frame < contact:
        return "PRE-CONTACT"
    if release is None or frame <= release:
        return "CONTACT"
    return "FOLLOW-THROUGH"


# Colors are BGR. MediaPipe numbers the player's left side odd and right side even.
RIGHT_COLOR = (0, 140, 255)   # orange
LEFT_COLOR = (255, 150, 30)   # blue
MIDDLE_COLOR = (255, 255, 255)
LEFT_KNEE, RIGHT_KNEE = 25, 26


def side_color(*idx):
    """Orange for the right side, blue for the left, white for face and torso."""
    if any(i <= 10 for i in idx):
        return MIDDLE_COLOR
    if all(i % 2 == 0 for i in idx):
        return RIGHT_COLOR
    if all(i % 2 == 1 for i in idx):
        return LEFT_COLOR
    return MIDDLE_COLOR


def draw_landmarks(frame, row):
    points = {}
    for name, idx in TRACKED_JOINTS:
        p = visible_point(row, name) if row else None
        if p:
            points[idx] = (int(p[0]), int(p[1]))
    for a, b in SKELETON:
        if a in points and b in points:
            cv2.line(frame, points[a], points[b], side_color(a, b), 3)
    for idx, p in points.items():
        cv2.circle(frame, p, 6, side_color(idx), -1)
    for idx, label in ((RIGHT_KNEE, "R"), (LEFT_KNEE, "L")):
        if idx in points:
            x, y = points[idx]
            cv2.putText(frame, label, (x + 10, y - 10), cv2.FONT_HERSHEY_SIMPLEX,
                        0.9, (20, 18, 11), 5, cv2.LINE_AA)
            cv2.putText(frame, label, (x + 10, y - 10), cv2.FONT_HERSHEY_SIMPLEX,
                        0.9, side_color(idx), 2, cv2.LINE_AA)


def even_size(width, height):
    scale = min(1.0, MAX_VIDEO_HEIGHT / height)
    return int(width * scale) // 2 * 2, int(height * scale) // 2 * 2


def render_videos(video_path, rows, balls, contact, release, out_dir, name):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    by_frame = {int(r["frame"]): r for r in rows}
    bodies = bodies_by_frame(rows)
    ball_at = {b["frame"]: (b["x"], b["y"]) for b in balls if b["x"] is not None}

    original_path = os.path.join(out_dir, f"{name}_original.mp4")
    landmarks_path = os.path.join(out_dir, f"{name}_landmarks.mp4")
    writers = None
    frame_num = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        height, width = frame.shape[:2]
        size = even_size(width, height)
        if writers is None:
            params = ["-preset", "veryfast", "-crf", "23", "-movflags", "+faststart"]
            writers = [imageio_ffmpeg.write_frames(path, size, fps=fps, codec="libx264",
                                                   output_params=params, macro_block_size=1)
                       for path in (original_path, landmarks_path)]
            for w in writers:
                w.send(None)

        drawn = frame.copy()
        draw_landmarks(drawn, by_frame.get(frame_num))
        if frame_num in ball_at:
            cv2.circle(drawn, tuple(int(v) for v in ball_at[frame_num]), 22, (0, 165, 255), 4)
        phase = phase_of(frame_num, contact, release)
        if phase == "CONTACT" and frame_num in bodies:
            left, top, right, bottom = map(int, contact_box(bodies[frame_num]))
            cv2.rectangle(drawn, (left, top), (right, bottom), (0, 255, 255), 2)
        label_scale = max(1.0, width / 700)
        (tw, th), _ = cv2.getTextSize(phase, cv2.FONT_HERSHEY_SIMPLEX, label_scale, 3)
        cv2.rectangle(drawn, (20, 20), (40 + tw, 40 + th), PHASE_COLORS[phase], -1)
        cv2.putText(drawn, phase, (30, 30 + th), cv2.FONT_HERSHEY_SIMPLEX,
                    label_scale, (20, 18, 11), 3)

        for writer, image in zip(writers, (frame, drawn)):
            rgb = cv2.cvtColor(cv2.resize(image, size), cv2.COLOR_BGR2RGB)
            writer.send(rgb.tobytes())
        frame_num += 1

    cap.release()
    for w in writers or []:
        w.close()
    return original_path, landmarks_path


def read_bytes(path):
    if path and os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    return None


def score(checks):
    total = possible = 0
    categories = []
    for key, weight in WEIGHTS.items():
        measured = [c for c in checks if c["category"] == key and c["passed"] is not None]
        if not measured:
            categories.append({"category": key, "name": CATEGORY_NAMES[key],
                               "points": None, "weight": weight})
            continue
        points = weight * sum(c["passed"] for c in measured) / len(measured)
        total += points
        possible += weight
        categories.append({"category": key, "name": CATEGORY_NAMES[key],
                           "points": round(points, 1), "weight": weight})
    return round(total, 1), possible, categories


def main_tip(checks, categories):
    """The tip from the body part that lost the most points."""
    lost = [(g["weight"] - g["points"], g["weight"], g["category"])
            for g in categories if g["points"] is not None and g["points"] < g["weight"]]
    if not lost:
        return "Clean set! Keep doing exactly that."
    category = max(lost)[2]
    return next(c["tip"] for c in checks if c["category"] == category and c["passed"] is False)


def analyze_video(video_path, out_dir=None, lead=None, back_set=False):
    out_dir = out_dir or tempfile.mkdtemp(prefix="coach_")
    name = os.path.splitext(os.path.basename(video_path))[0]
    csv_path = os.path.join(out_dir, f"{name}_landmarks.csv")
    image_path = os.path.join(out_dir, f"{name}_contact.png")

    frames, found = extract_landmarks(video_path, csv_path)
    if found == 0:
        raise ValueError("No player found in the video. Film from the side "
                         "with your whole body in view.")

    balls = track_ball(video_path)
    contact = analyze_contact(csv_path, video_path, balls, image_path)

    checks = []
    for c in contact["checks"]:
        checks.append({**c, "category": "ball_zone", "phase": "contact"})
    rows = load_rows(csv_path)
    checks += check_elbows(rows, contact["contact_frame"], contact["release_frame"])
    checks += check_body(rows, contact["contact_frame"], contact["video"]["fps"], lead,
                         contact["torso_frame"], back_set)
    checks.append(check_feet(rows, balls, contact["contact_frame"],
                             contact["release_frame"], contact["video"]["fps"], back_set))
    checks.append(check_follow_through(rows, contact["contact_frame"],
                                       contact["release_frame"], contact["video"]["fps"]))

    points, possible, categories = score(checks)
    original_path, landmarks_path = render_videos(
        video_path, rows, balls, contact["contact_frame"], contact["release_frame"],
        out_dir, name)
    return {
        "score": points,
        "max_score": possible,
        "percent": round(100 * points / possible) if possible else None,
        "main_tip": main_tip(checks, categories),
        "checks": checks,
        "categories": categories,
        "contact_frame": contact["contact_frame"],
        "release_frame": contact["release_frame"],
        "contact_method": contact["contact_method"],
        "contact_image": read_bytes(image_path),
        "video_original": read_bytes(original_path),
        "video_landmarks": read_bytes(landmarks_path),
        "frames": frames,
        "frames_with_player": found,
    }


def main():
    parser = argparse.ArgumentParser(description="Analyze one setting clip.")
    parser.add_argument("video")
    args = parser.parse_args()

    result = analyze_video(args.video, "out")
    print(f"Score: {result['score']} / {result['max_score']} ({result['percent']}%)")
    print(f"Main tip: {result['main_tip']}\n")
    for c in result["checks"]:
        status = {True: "PASS", False: "FAIL", None: "NOT MEASURED"}[c["passed"]]
        print(f"  {c['name']:28s} {status}")


if __name__ == "__main__":
    main()
