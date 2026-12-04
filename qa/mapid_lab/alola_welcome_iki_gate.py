"""USUM post-rescue Iki handoff, independent of map allocation or game flags."""
from dataclasses import dataclass
from alola_bridge_rescue_rule import Rescue, STONE, require

IKI="alola:usum:iki_town"


@dataclass(frozen=True)
class Cue:
    authority: object
    campaign: object
    site: str
    actor: str
    action: str


@dataclass(frozen=True)
class Records:
    authority: object
    campaign: object
    player: object
    pokedex: object
    passport: object


@dataclass(frozen=True)
class Bag:
    authority: object
    campaign: object
    player: object
    entries: tuple


class ThanksAtIki:
    def __init__(self,campaign,player,rescue_scene,actors,storage,*,passport_save_owner=None):
        fields=(campaign,player,rescue_scene,actors,storage)
        require(all(type(x) is object for x in fields) and len(set(fields))==5,
                "requires separate and exact detached owners")
        self.__campaign,self.__player,self.__rescue_scene,self.__actors,self.__storage=fields
        self.__state="waiting_for_owned_return"
        self.__scene=None
        self.__festival_claimed=False
        self.__new_passport_record=None
        self.__passport_claimed=False
        self.__passport_save_owner=passport_save_owner

    @property
    def stage(self):
        return self.__state

    def __cue(self,c,actor,action):
        require(type(c) is Cue and c.authority is self.__actors and c.campaign is self.__campaign and
                c.site==IKI and c.actor==actor and c.action==action,
                "not the own USUM Iki actor action")

    def welcome(self,rescue,cue):
        self.__cue(cue,"KUKUI","welcomes_after_nebby_rescue")
        require(self.__state=="waiting_for_owned_return" and type(rescue) is Rescue,
                "ritual has already started or bridge handoff lacks source identity")
        rescue.claim_completed_iki_handoff(self.__campaign,self.__rescue_scene)
        self.__scene=rescue
        self.__state="return_recognized"

    def __records(self,record):
        require(type(record) is Records and record.authority is self.__storage and
                record.campaign is self.__campaign and record.player is self.__player and
                all(k is None or type(k) is object for k in (record.pokedex,record.passport)) and
                not (record.pokedex is not None and record.pokedex is record.passport),
                "unknown, wrong or aliased player records")

    def records(self,cue,before,after):
        self.__cue(cue,"KUKUI","pokedex_and_trainer_passport")
        require(self.__state=="return_recognized","return has not been recognized or records are already issued")
        self.__records(before)
        self.__records(after)
        require(after.pokedex is not None and after.passport is not None and
                (before.pokedex is None or after.pokedex is before.pokedex) and
                (before.passport is None or after.passport is before.passport),
                "must preserve existing Pokédex/passport and attest both original capabilities")
        if before.passport is None:
            self.__new_passport_record=after
        self.__state="records_present"

    def claim_new_passport_record(self,campaign,player,storage,save_owner,record):
        """Consume the exact newly issued record, not an existing capability."""
        require(campaign is self.__campaign and player is self.__player and
                storage is self.__storage and save_owner is not None and save_owner is self.__passport_save_owner and
                type(record) is Records and
                record is self.__new_passport_record and not self.__passport_claimed,
                "not an unconsumed new passport for the own Iki return")
        self.__passport_claimed=True

    def __inventory(self,bag):
        require(type(bag) is Bag and bag.authority is self.__storage and
                bag.campaign is self.__campaign and bag.player is self.__player and
                type(bag.entries) is tuple and
                all(type(row) is tuple and len(row)==2 and type(row[0]) is str and
                    type(row[1]) is int and row[1]>0 for row in bag.entries),
                "not an exact owned inventory")
        d=dict(bag.entries)
        require(len(d)==len(bag.entries),"ambiguous inventory")
        return d

    def loan(self,cue,rescue,before,after):
        self.__cue(cue,"HALA","borrows_this_sparkling_stone")
        require(self.__state=="records_present" and rescue is self.__scene,
                "no same-scene stone loan or missing records")
        previous=self.__inventory(before)
        newer=self.__inventory(after)
        require(previous.get(STONE,0)==1 and
                {k:v for k,v in previous.items() if k!=STONE}==newer,
                "stone not loaned exactly once or other inventory changed")
        self.__state="stone_in_hala_custody"

    def invite(self,cue):
        self.__cue(cue,"HALA","invites_to_next_story_day_festival")
        require(self.__state=="stone_in_hala_custody","invite is not yet due or already issued")
        self.__state="festival_invited"

    def claim_festival_invitation(self,campaign,player,actors):
        """Consume one invitation without enabling the actual festival."""
        require(self.__state=="festival_invited" and campaign is self.__campaign and
                player is self.__player and actors is self.__actors and not self.__festival_claimed,
                "not the owned, unclaimed Iki invitation")
        self.__festival_claimed=True
