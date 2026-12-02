"""
Feet check: do both feet point toward where the ball is set?

Each foot's direction is the line from heel to toe. The target direction is
which way the ball travels sideways after it leaves the hands. If the ball
wasn't tracked, we use the way the player is facing instead.

The value is how well the WORSE foot lines up with the target:
1.0 = pointing straight at the target, 0 = pointing at the camera,
-1.0 = pointing the opposite way.
"""

import math

from rules import FEET_RULES, LEAD_KNEE_FRAMES, FOLLOW_THROUGH_SECONDS
from contact_check import bodies_by_frame, facing_direction
from elbow_check import average, visible_point


NOT_MEASURED_TIP = "Film from the side with your whole body in view, including your feet."


def target_direction(balls, bodies, contact_frame, release_frame, fps, back_set=False):
    """+1 if the target is to the right of the screen, -1 if to the left.

    On a back set the ball goes behind the player, so the feet should point the
    way the player faces, not where the ball goes.
    """
    if release_frame is not None and not back_set:
        end = release_frame + int(FOLLOW_THROUGH_SECONDS * (fps or 30)) + 1
        speeds = [b["vx"] for b in balls
                  if release_frame <= b["frame"] <= end and b.get("vx") is not None]
        moving = average(speeds)
        if moving is not None and abs(moving) > 1:
            return 1 if moving > 0 else -1, "ball"
    if contact_frame in bodies:
        return facing_direction(bodies[contact_frame]), "facing"
    return None, None


def foot_alignment(row, side, target):
    """Cosine between the foot (heel to toe) and the target direction."""
    heel = visible_point(row, f"{side}_heel")
    toe = visible_point(row, f"{side}_foot_index")
    if not heel or not toe:
        return None
    dx, dy = toe[0] - heel[0], toe[1] - heel[1]
    length = math.hypot(dx, dy)
    if length < 1:
        return None
    return dx * target / length


def check_feet(rows, balls, contact_frame, release_frame, fps=30, back_set=False):
    by_frame = {int(r["frame"]): r for r in rows}
    bodies = bodies_by_frame(rows)
    low = FEET_RULES["feet_toward_target"]["min"]
    high = FEET_RULES["feet_toward_target"]["max"]

    target, source = target_direction(balls, bodies, contact_frame, release_frame, fps, back_set)
    feet = []
    if target is not None:
        frames = range(contact_frame - LEAD_KNEE_FRAMES, contact_frame + LEAD_KNEE_FRAMES + 1)
        for side in ("left", "right"):
            feet.append(average([foot_alignment(by_frame[f], side, target)
                                 for f in frames if f in by_frame]))

    if len(feet) < 2 or None in feet:
        value, passed, tip = None, None, NOT_MEASURED_TIP
    else:
        value = min(feet)
        if (low is not None and value < low) or (high is not None and value > high):
            passed = False
            tip = "Turn both feet toward your target before the ball gets to you."
        else:
            passed = True
            tip = "Feet point at your target. Nice and square."

    return {
        "name": "Feet toward target",
        "category": "feet",
        "phase": "contact",
        "value": None if value is None else round(value, 2),
        "unit": "alignment (1 = at target)",
        "min": low,
        "max": high,
        "passed": passed,
        "tip": tip,
        "target_from": source,
    }
