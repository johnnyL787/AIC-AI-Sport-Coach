# Pose numeric limits are provisional, calibrated on the six labeled test clips.
# None means the bound has not been set yet.
POSE_RULES = {
    "knee_forward_torso_lengths": {"min": None, "max": None},
    "left_knee_lead_torso_lengths": {"min": None, "max": 0.15},
    "torso_lean_deg": {"min": None, "max": 7.0},
}

# Praneet adds the hand and ball-contact ranges here.
CONTACT_RULES = {
    "hands_above_head_torso_lengths": {"min": 0.0, "max": 0.70},
    "contact_in_front_torso_lengths": {"min": 0.10, "max": 0.50},
}

ELBOW_RULES = {
    "elbow_angle_deg": {"min": 90, "max": 167},
    "elbow_above_shoulder_torso_lengths": {"min": 0.0, "max": None},
    "follow_through_hands_up_torso_lengths": {"min": 0.0, "max": None},
}

BODY_RULES = {
    "knee_bend_deg": {"min": 70, "max": 170},
    "lead_knee_forward_torso_lengths": {"min": 0.07, "max": None},
    "torso_lean_deg": {"min": -6, "max": 15},
}

# Back set to the opposite: leaning back is good, leaning forward is not.
# Positive = forward, negative = back.
BACK_SET_TORSO_LEAN = {"min": -15, "max": 2}

# Feet: 1.0 = both feet point straight at the target, 0 = at the camera, -1 = backwards.
FEET_RULES = {
    "feet_toward_target": {"min": 0.5, "max": None},
}

KNEE_LOOKBACK_SECONDS = 0.5
LEAD_KNEE_FRAMES = 3

MIN_VISIBILITY = 0.5

ELBOW_AVERAGE_FRAMES = 1

CONTACT_BOUNDARY_ABOVE_NOSE = 0.25

CONTACT_BOX_BEHIND = 0.3
CONTACT_BOX_FRONT = 0.7
CONTACT_BOX_ABOVE = 0.8
CONTACT_BOX_BELOW = 0.2
BALL_TOUCH_DISTANCE = 0.7
BALL_RELEASE_DISTANCE = 0.5
FOLLOW_THROUGH_SECONDS = 0.3
