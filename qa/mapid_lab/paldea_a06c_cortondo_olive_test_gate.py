"""Read-only Cortondo Olive Roll evidence comparison, not game logic."""
from enum import Enum


SCENE = "base_story_cortondo_first_olive_roll"
TRACE = (
    ("gym_test_registered", "cortondo_gym_reception"),
    ("start_offered", "north_field_staff"),
    ("start_accepted", "player_at_field"),
    ("olive_rolled", "oversized_olive_ball"),
    ("entered_goal", "oversized_olive_ball"),
    ("field_staff_declared_clear", "north_field_staff"),
    ("result_acknowledged", "cortondo_gym_reception"),
)
# The existence/use of battle shortcuts is witnessed, not their exact sequence.
OPTIONAL = ("trainer_shortcuts_used", "olive_roll_course")


class Evidence(Enum):
    UNKNOWN = "unmatched_observations"
    IN_PROGRESS = "ordered_prefix_only"
    GOAL = "olive_object_in_goal_no_clear_yet"
    FIELD_CONFIRMED = "field_staff_confirmed_clear"
    REPORTED = "result_acknowledged_at_reception"


def compare(scene, observations):
    if scene != SCENE or not isinstance(observations, tuple):
        return Evidence.UNKNOWN
    trace = observations
    # A normalized shortcut observation belongs within the running trial.
    if trace[4:5] == (OPTIONAL,):
        trace = trace[:4] + trace[5:]
    n = len(trace)
    if n > len(TRACE) or trace != TRACE[:n]:
        return Evidence.UNKNOWN
    if n < 5:
        return Evidence.IN_PROGRESS
    return (Evidence.GOAL, Evidence.FIELD_CONFIRMED, Evidence.REPORTED)[n - 5]
