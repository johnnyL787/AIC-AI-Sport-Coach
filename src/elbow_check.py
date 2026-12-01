import argparse
import math

from rules import ELBOW_RULES, MIN_VISIBILITY, ELBOW_AVERAGE_FRAMES
from rules import FOLLOW_THROUGH_SECONDS
from contact_check import (load_rows, load_ball_csv, bodies_by_frame,
                           torso_length, analyze_contact)


CHECK_INFO = {
    "elbow_angle_deg": {
        "name": "Elbow bend",
        "unit": "deg",
        "pass": "Nice elbows, bent and ready to push.",
        "low": "Lift your elbows so your hands make a window.",
        "high": "Bend your elbows more to soak up the ball.",
    },
    "elbow_above_shoulder_torso_lengths": {
        "name": "Elbow height",
        "unit": "torso lengths",
        "pass": "Good, your elbows are up at shoulder height.",
        "low": "Raise your elbows to shoulder height or higher.",
        "high": "Raise your elbows to shoulder height or higher.",
    },
}

FOLLOW_INFO = {
    "name": "Follow-through",
    "unit": "torso lengths",
    "pass": "Good finish, your hands stay up above your head as the ball leaves.",
    "low": "Keep your hands up above your head as the ball leaves.",
    "high": "Keep your hands up above your head as the ball leaves.",
}

NOT_MEASURED_TIP = "Film from the side with your arms in view through the end of the set."


def angle(a, b, c):
    ab = (a[0] - b[0], a[1] - b[1])
    cb = (c[0] - b[0], c[1] - b[1])
    size = math.hypot(*ab) * math.hypot(*cb)
    if size == 0:
        return None
    dot = ab[0] * cb[0] + ab[1] * cb[1]
    return math.degrees(math.acos(max(-1.0, min(1.0, dot / size))))


def average(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def visible_point(row, name):
    x, y, vis = row.get(f"{name}_x"), row.get(f"{name}_y"), row.get(f"{name}_vis")
    if not x or not y:
        return None
    if vis not in (None, "") and float(vis) < MIN_VISIBILITY:
        return None
    return (float(x), float(y))


def arm(row, side):
    points = [visible_point(row, f"{side}_{joint}")
              for joint in ("shoulder", "elbow", "wrist")]
    return None if None in points else points


def elbow_angle(row, side):
    points = arm(row, side)
    return angle(*points) if points else None


def elbow_height(row, side, torso):
    points = arm(row, side)
    if not points or not torso:
        return None
    shoulder, elbow, _ = points
    return (shoulder[1] - elbow[1]) / torso   # smaller y = higher on screen


def make_check(rule_name, value, phase, missing_tip=NOT_MEASURED_TIP, category="elbows"):
    info = FOLLOW_INFO if rule_name == "follow_through_hands_up_torso_lengths" else CHECK_INFO[rule_name]
    low = ELBOW_RULES[rule_name]["min"]
    high = ELBOW_RULES[rule_name]["max"]

    if value is None:
        passed, tip = None, missing_tip
    elif low is not None and value < low:
        passed, tip = False, info["low"]
    elif high is not None and value > high:
        passed, tip = False, info["high"]
    else:
        passed, tip = True, info["pass"]

    return {
        "name": info["name"],
        "category": category,
        "phase": phase,
        "value": None if value is None else round(value, 2),
        "unit": info["unit"],
        "min": low,
        "max": high,
        "passed": passed,
        "tip": tip,
    }


def check_elbows(rows, contact_frame, release_frame=None):
    by_frame = {int(r["frame"]): r for r in rows}
    bodies = bodies_by_frame(rows)

    near = range(contact_frame - ELBOW_AVERAGE_FRAMES,
                 contact_frame + ELBOW_AVERAGE_FRAMES + 1)
    near_rows = [by_frame[f] for f in near if f in by_frame]
    torso = average([torso_length(bodies[f]) for f in near if f in bodies])

    left = average([elbow_angle(r, "left") for r in near_rows])
    right = average([elbow_angle(r, "right") for r in near_rows])
    bend = average([left, right])

    height = average([elbow_height(r, side, torso)
                      for r in near_rows for side in ("left", "right")])

    return [
        make_check("elbow_angle_deg", bend, "contact"),
        make_check("elbow_above_shoulder_torso_lengths", height, "contact"),
    ]


def check_follow_through(rows, contact_frame, release_frame, fps=30):
    """How far above the head the hands are as the ball leaves (torso lengths)."""
    by_frame = {int(r["frame"]): r for r in rows}
    bodies = bodies_by_frame(rows)
    start = release_frame if release_frame is not None else contact_frame + 1
    end = start + int(FOLLOW_THROUGH_SECONDS * (fps or 30))
    heights = []
    for f in range(start, end + 1):
        if f not in by_frame or f not in bodies:
            continue
        nose_y = bodies[f]["nose"][1]
        torso = torso_length(bodies[f])
        for side in ("left", "right"):
            wrist = visible_point(by_frame[f], f"{side}_wrist")
            if wrist:
                heights.append((nose_y - wrist[1]) / torso)
    value = max(heights) if heights else None
    return make_check("follow_through_hands_up_torso_lengths", value, "follow",
                      "Film through the end of the set so the follow-through is visible.",
                      category="follow_through")


def main():
    parser = argparse.ArgumentParser(description="Check the elbows at contact.")
    parser.add_argument("landmarks_csv", help="CSV from pose_landmarks.py")
    parser.add_argument("video", nargs="?", help="The video (optional)")
    parser.add_argument("--ball", help="Ball tracking CSV from ball_tracking.py")
    args = parser.parse_args()

    balls = load_ball_csv(args.ball) if args.ball else None
    contact = analyze_contact(args.landmarks_csv, args.video, balls)
    checks = check_elbows(load_rows(args.landmarks_csv),
                          contact["contact_frame"], contact["release_frame"])

    print(f"Contact frame: {contact['contact_frame']}  "
          f"Release frame: {contact['release_frame']}\n")
    for c in checks:
        status = {True: "PASS", False: "FAIL", None: "NOT MEASURED"}[c["passed"]]
        value = "-" if c["value"] is None else f"{c['value']:.1f}"
        print(f"  {c['name']:18s} {value:>7s} {c['unit']:14s} "
              f"[{c['min']} to {c['max']}]  {status}")
        if c["passed"] is not True:
            print(f"      tip: {c['tip']}")


if __name__ == "__main__":
    main()
