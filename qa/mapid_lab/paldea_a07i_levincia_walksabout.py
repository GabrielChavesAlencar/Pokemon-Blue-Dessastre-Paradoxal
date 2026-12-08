"""Compare transcript observations for A07i; never control a map or battle."""
from dataclasses import dataclass
from enum import Enum


SCENE = "base_story_levincia_iono_gym_test"


@dataclass(frozen=True)
class Observation:
    beat: str
    detail: str


CLEAN_TRACE = (
    Observation("gym_test_registration", "levincia_reception"),
    Observation("live_stream_started", "iono_outside_gym"),
    Observation("clavell_confirmed", "street_parasol"),
    Observation("fan_battle_won", "after_first_find"),
    Observation("clavell_confirmed", "pokemon_center_counter"),
    Observation("fan_battle_won", "after_second_find"),
    Observation("clavell_confirmed", "boat_next_to_court"),
    Observation("gym_test_pass_shown", "walksabout"),
    Observation("gym_test_pass_reported", "levincia_reception"),
)
# One directly recorded, deliberate miss at the first feed. No general rule
# about additional fights, failure resets or maximum attempts is encoded.
FIRST_FEED_MISS = Observation("wrong_target_selected", "first_feed_other_person")


class Evidence(Enum):
    INCOMPLETE = "ordered_prefix_only"
    FIRST_FEED_MISS = "first_feed_miss_observed_no_find_credit"
    PASSED = "test_pass_observed_no_report"
    REPORTED = "test_pass_reported_no_leader_battle"
    OUT_OF_SCOPE = "unsupported_trace"


def compare(scene, observations):
    if scene != SCENE or not isinstance(observations, tuple):
        return Evidence.OUT_OF_SCOPE
    steps = observations
    if len(steps) > 2 and steps[2] == FIRST_FEED_MISS:
        if steps[:2] != CLEAN_TRACE[:2]:
            return Evidence.OUT_OF_SCOPE
        if len(steps) == 3:
            return Evidence.FIRST_FEED_MISS
        steps = steps[:2] + steps[3:]
    n = len(steps)
    if n > len(CLEAN_TRACE) or steps != CLEAN_TRACE[:n]:
        return Evidence.OUT_OF_SCOPE
    if n == len(CLEAN_TRACE):
        return Evidence.REPORTED
    if n == len(CLEAN_TRACE) - 1:
        return Evidence.PASSED
    return Evidence.INCOMPLETE
