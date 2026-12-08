"""Normalize the first Champion Assessment interview and a witnessed mock refusal."""
from dataclasses import dataclass
from enum import Enum


GYMS = {
    "CORTONDO": ("KATY", "BUG"),
    "ARTAZON": ("BRASSIUS", "GRASS"),
    "CASCARRAFA": ("KOFU", "WATER"),
    "LEVINCIA": ("IONO", "ELECTRIC"),
    "MEDALI": ("LARRY", "NORMAL"),
    "MONTENEVERA": ("RYME", "GHOST"),
    "ALFORNADA": ("TULIP", "PSYCHIC"),
    "GLASEADO": ("GRUSHA", "ICE"),
}
SCHOOLS = {"SCARLET": "NARANJA", "VIOLET": "UVA"}
CATEGORIES = {"SPRIGATITO": "GRASS_CAT", "FUECOCO": "FIRE_CROC", "QUAXLY": "DUCKLING"}
GOALS = frozenset(("GET_STRONGER", "BATTLE_NEMONA", "FIND_TREASURE"))
TRANSPORT = frozenset(("WALK", "RIDE", "FLYING_TAXI"))
BEGIN = ("league_representative", "seat_with_rika", "rika_checks_gym_badges")
FORMAL_END = ("rika_passes_interview", "rika_points_to_next_room_for_elite_test")
MOCK_END = ("rika_closes_mock_interview", "league_representative_declines_admission")
FORMAL = ("transport", "academy", "visit_purpose", "champion_goal", "difficult_gym",
          "gym_leader", "gym_type", "starter_category", "champion_goal_again", "likes_pokemon")
MOCK = ("transport", "starter_type", "champion_motivation", "school_popularity", "league_comment")


@dataclass(frozen=True)
class Response:
    topic: str
    value: str


class Decision(Enum):
    READY_FOR_ELITE_TEST = "observed_formal_pass_before_battle"
    OBSERVED_MOCK_REFUSAL = "observed_mock_refusal_with_six"
    UNVERIFIED = "no_matching_observed_trace"


def compare(edition, badges, first_partner, start, responses, end):
    """Accept evidence, not jump to gameplay or derive unseen failure/retry outcomes."""
    if (type(edition) is not str or edition not in SCHOOLS or type(badges) is not frozenset
            or not badges <= GYMS.keys() or type(start) is not tuple or start != BEGIN
            or type(responses) is not tuple or not all(
                type(line) is Response and type(line.value) is str and line.value for line in responses)
            or type(end) is not tuple):
        return Decision.UNVERIFIED
    topics = tuple(line.topic for line in responses)
    if edition == "VIOLET" and len(badges) == 6 and topics == MOCK and end == MOCK_END:
        return Decision.OBSERVED_MOCK_REFUSAL
    if badges != GYMS.keys() or topics != FORMAL or end != FORMAL_END:
        return Decision.UNVERIFIED
    transport, academy, purpose, goal, gym, leader, element, partner, again, like = (
        line.value for line in responses)
    if (transport in TRANSPORT and academy == SCHOOLS[edition] and purpose == "BECOME_CHAMPION"
            and goal in GOALS and again == goal and GYMS.get(gym) == (leader, element)
            and type(first_partner) is str and partner == CATEGORIES.get(first_partner) and like == "YES"):
        return Decision.READY_FOR_ELITE_TEST
    return Decision.UNVERIFIED
