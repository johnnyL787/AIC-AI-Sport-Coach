import math

from rules import BODY_RULES, BACK_SET_TORSO_LEAN, KNEE_LOOKBACK_SECONDS, LEAD_KNEE_FRAMES
from contact_check import bodies_by_frame, facing_direction, midpoint, torso_length
from elbow_check import angle, average, visible_point


CHECK_INFO = {
    "knee_bend_deg": {
        "name": "Knee bend",
        "category": "knees",
        "phase": "pre",
        "unit": "deg",
        "pass": "Good knee bend; you're using your legs.",
        "low": "Stay a bit taller so you can push up.",
        "high": "Bend your knees before the ball arrives.",
    },
    "lead_knee_forward_torso_lengths": {
        "name": "Lead knee forward",
        "category": "knees",
        "phase": "contact",
        "unit": "torso lengths",
        "pass": "Good stance, your {lead} knee is ahead.",
        "low": "Step your {lead} foot forward so your {lead} knee is ahead of your {other}.",
        "high": "Step your {lead} foot forward so your {lead} knee is ahead of your {other}.",
    },
    "torso_lean_deg": {
        "name": "Torso upright",
        "category": "torso",
        "phase": "pre",
        "unit": "deg",
        "pass": "Torso upright as the ball comes in. Nice.",
        "low": "Don't lean back; move your feet to get under it.",
        "high": "Stay tall; you're leaning forward into the ball.",
    },
}

BACK_SET_TIPS = {
    "pass": "Nice lean back for the back set.",
    "low": "Too far back; stay a bit more upright so you keep control.",
    "high": "For a back set, lean back a little and push the ball behind you.",
}

NOT_MEASURED_TIP = "Film from the side with your whole body in view, including your feet."


def make_check(rule_name, value, missing_tip=NOT_MEASURED_TIP, limits=None, tips=None,
               **words):
    info = {k: v.format(**words) if isinstance(v, str) else v
            for k, v in CHECK_INFO[rule_name].items()}
    info.update(tips or {})
    limits = limits or BODY_RULES[rule_name]
    low = limits["min"]
    high = limits["max"]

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
        "category": info["category"],
        "phase": info["phase"],
        "value": None if value is None else round(value, 2),
        "unit": info["unit"],
        "min": low,
        "max": high,
        "passed": passed,
        "tip": tip,
    }


def knee_angle(row, side):
    points = [visible_point(row, f"{side}_{joint}") for joint in ("hip", "knee", "ankle")]
    return None if None in points else angle(*points)


def torso_lean(body):
    shoulders = midpoint(body["left_shoulder"], body["right_shoulder"])
    hips = midpoint(body["left_hip"], body["right_hip"])
    forward = (shoulders[0] - hips[0]) * facing_direction(body)
    up = hips[1] - shoulders[1]
    return math.degrees(math.atan2(forward, up))


def lead_knee_forward(by_frame, bodies, contact_frame, lead):
    other = "left" if lead == "right" else "right"
    values = []
    for f in range(contact_frame - LEAD_KNEE_FRAMES, contact_frame + LEAD_KNEE_FRAMES + 1):
        if f not in by_frame or f not in bodies:
            continue
        lead_knee = visible_point(by_frame[f], f"{lead}_knee")
        other_knee = visible_point(by_frame[f], f"{other}_knee")
        if lead_knee and other_knee:
            ahead = (lead_knee[0] - other_knee[0]) * facing_direction(bodies[f])
            values.append(ahead / torso_length(bodies[f]))
    return average(values)


def check_body(rows, contact_frame, fps=30, lead=None, torso_frame=None, back_set=False):
    by_frame = {int(r["frame"]): r for r in rows}
    bodies = bodies_by_frame(rows)

    start = contact_frame - int(KNEE_LOOKBACK_SECONDS * (fps or 30))
    sides = [lead] if lead in ("left", "right") else ["left", "right"]
    knees = [average([knee_angle(by_frame[f], side) for side in sides])
             for f in range(start, contact_frame + 1) if f in by_frame]
    knees = [k for k in knees if k is not None]
    knee_bend = min(knees) if knees else None

    if lead in ("left", "right"):
        other = "left" if lead == "right" else "right"
        lead_check = make_check("lead_knee_forward_torso_lengths",
                                lead_knee_forward(by_frame, bodies, contact_frame, lead),
                                lead=lead, other=other)
    else:
        lead_check = make_check("lead_knee_forward_torso_lengths", None,
                                "Pick your preferred lead leg to check your stance.",
                                lead="lead", other="other")

    torso_frame = contact_frame if torso_frame is None else torso_frame
    lean = torso_lean(bodies[torso_frame]) if torso_frame in bodies else None

    return [
        make_check("knee_bend_deg", knee_bend),
        lead_check,
        make_check("torso_lean_deg", lean,
                   limits=BACK_SET_TORSO_LEAN if back_set else None,
                   tips=BACK_SET_TIPS if back_set else None),
    ]
