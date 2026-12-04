"""Detached Alola paired-event rules. No map, game API, save, IDs or file IO.

This model consumes opaque identities from a hypothetical trusted game adapter.
The fixture adapter in tests cannot be used in a loaded game or persist progress.
"""
from dataclasses import dataclass

BRIDGE = "alola:usum:mahalo_plank_bridge"
POINT = "lillie_nebby_legendary_return"
PAIR = {"SOLGALEO": "LUNALA", "LUNALA": "SOLGALEO"}
PINNED_WINDOW = "ALOLA_AL07_GLADION_LANAKILA_WON"
ELITE_FOUR = frozenset(("MOLAYNE", "OLIVIA", "ACEROLA", "KAHILI"))


class Refused(ValueError):
    pass


def need(condition, context):
    if not condition:
        raise Refused(context)


@dataclass(frozen=True)
class StoryReceipt:
    authority: object
    campaign: object
    key: str
    won: bool


@dataclass(frozen=True)
class TitleReceipt:
    authority: object
    campaign: object
    region: str
    title_number: int
    elite_four_wins: frozenset
    challenger: str
    final_won: bool


@dataclass(frozen=True)
class Visit:
    authority: object
    campaign: object
    site: str
    point: str
    generation: int


@dataclass(frozen=True)
class Target:
    species: str
    level: int
    unique_id: str


@dataclass(frozen=True)
class Storage:
    authority: object
    campaign: object
    party: tuple
    pc: tuple


@dataclass(frozen=True)
class Terminal:
    authority: object
    visit: Visit
    battle: object
    target: Target
    outcome: str


class Gate:
    def __init__(self, campaign, *, story_author, title_author, movement_author,
                 battle_author, storage_author):
        identities = (campaign, story_author, title_author, movement_author,
                      battle_author, storage_author)
        need(all(type(value) is object for value in identities) and
             len(set(identities)) == 6, "expected distinct trusted in-process owners")
        self.__campaign = campaign
        self.__story_author = story_author
        self.__title_author = title_author
        self.__movement_author = movement_author
        self.__battle_author = battle_author
        self.__storage_author = storage_author
        self.__ready = False
        self.__first_title = False
        self.__visit = None
        self.__generation = 0
        self.__choice = None
        self.__attempt = None
        self.__last_attempt_visit = 0
        self.__captured = ()

    @property
    def captures(self):
        return tuple(species for species, _object_id, _visit in self.__captured)

    def story_window(self, receipt):
        need(type(receipt) is StoryReceipt and receipt.authority is self.__story_author and
             receipt.campaign is self.__campaign and receipt.key == PINNED_WINDOW and
             receipt.won is True, "return window has no exact approved Alola AL07 proof")
        self.__ready = True

    def local_title(self, receipt):
        need(type(receipt) is TitleReceipt and receipt.authority is self.__title_author and
             receipt.campaign is self.__campaign and receipt.region == "ALOLA" and
             type(receipt.title_number) is int and receipt.title_number == 1 and
             type(receipt.elite_four_wins) is frozenset and
             receipt.elite_four_wins == ELITE_FOUR and receipt.challenger == "HAU" and
             receipt.final_won is True, "not the first earned own Alola title")
        self.__first_title = True

    def visit(self, receipt):
        need(self.__visit is None and self.__attempt is None and type(receipt) is Visit and
             receipt.authority is self.__movement_author and receipt.campaign is self.__campaign and
             receipt.site == BRIDGE and receipt.point == POINT and
             type(receipt.generation) is int and receipt.generation == self.__generation + 1,
             "wrong ownership, stale visit, other map or alternative encounter point")
        self.__visit = receipt
        self.__generation = receipt.generation

    def leave(self, receipt, authority):
        need(authority is self.__movement_author and self.__visit is not None and
             receipt is self.__visit and self.__attempt is None,
             "end the actual visit via its owner before visiting again")
        self.__visit = None

    def offers(self, receipt):
        need(self.__visit is not None and receipt is self.__visit, "offer belongs to current visit")
        if not self.__ready or self.__attempt or len(self.__captured) == 2 or (
                self.__generation == self.__last_attempt_visit):
            return ()
        if len(self.__captured) == 1:
            earliest = self.__captured[0][2]
            if self.__first_title and receipt.generation > earliest:
                return (PAIR[self.__choice],)
            return ()
        return (self.__choice,) if self.__choice is not None else tuple(PAIR)

    def choose(self, receipt, choice):
        need(self.__choice is None and self.offers(receipt) == tuple(PAIR),
             "already chosen or first offer not available")
        if choice is None:
            return  # cancellation leaves no lock or capture
        need(choice in PAIR, "unknown paired legendary")
        self.__choice = choice

    def start(self, receipt, *, actor, battle, target, before):
        need(actor is self.__battle_author and type(battle) is object and
             self.__choice is not None and type(target) is Target and
             self.offers(receipt) == (target.species,) and type(target.level) is int and
             target.level == 60 and type(target.unique_id) is str and bool(target.unique_id) and
             all(receipt_id != target.unique_id for _, receipt_id, _ in self.__captured),
             "battle or exact Lv60 event target not owned by this offer")
        known = self.__entries(before)
        need(all(mon.unique_id != target.unique_id for mon in known), "target already in storage")
        self.__attempt = (receipt,battle,target,before)
        self.__last_attempt_visit = self.__generation

    def __entries(self, snapshot):
        need(type(snapshot) is Storage and snapshot.authority is self.__storage_author and
             snapshot.campaign is self.__campaign and type(snapshot.party) is tuple and
             type(snapshot.pc) is tuple and len(snapshot.party) <= 6,
             "storage is not a player-owned verified snapshot")
        entries = snapshot.party + snapshot.pc
        need(all(type(mon) is Target and type(mon.unique_id) is str and mon.unique_id for mon in entries),
             "invalid storage inventory")
        need(len({mon.unique_id for mon in entries}) == len(entries),
             "duplicate personal identity in player storage")
        return entries

    def terminal(self, receipt, after):
        need(self.__attempt is not None and type(receipt) is Terminal and
             receipt.authority is self.__battle_author, "detached or re-used terminal proof")
        visit,battle,target,before = self.__attempt
        need(receipt.visit is visit and self.__visit is visit and receipt.battle is battle and
             receipt.target is target and receipt.outcome in ("caught","fled","lost","fainted","storage_failed"),
             "terminal evidence is not the same physical event, battle or target")
        seen = self.__entries(after)
        if receipt.outcome == "caught":
            # A success message is insufficient: one actual newly stored object
            # with the same live identity must appear in exactly one of party/PC.
            need(sum(p is target for p in seen) == 1, "no exact newly stored event capture")
            party = tuple(p for p in after.party if p is not target)
            pc = tuple(p for p in after.pc if p is not target)
        else:
            party, pc = after.party,after.pc
        need(len(party) == len(before.party) and len(pc) == len(before.pc) and
             all(a is b for a,b in zip(party,before.party)) and
             all(a is b for a,b in zip(pc,before.pc)),
             "party/PC delta was not exactly one event capture or an unchanged failure")
        if receipt.outcome == "caught":
            self.__captured += ((target.species,target.unique_id,visit.generation),)
        self.__attempt = None
