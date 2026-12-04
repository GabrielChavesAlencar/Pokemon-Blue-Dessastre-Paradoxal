"""USUM festival source contract: no runtime changes, game assets or engine calls."""
from dataclasses import dataclass

from alola_bridge_rescue_rule import Member, require
from alola_welcome_iki_gate import ThanksAtIki, Cue, IKI

KEY="alola:usum:iki_town:mele_mele_festival_hau"
EXPECTED_TYPE="ALOLAN_USUM_HAU"
HISTORICAL_STORY_DAY="returned_home_and_rests_after_iki_invitation"
SCENE_WITNESS="festival_hau_battle_at_iki_ceremonial_stage"
RING="z_power_ring"  # semantic token, not a PBS-enum claim
ASSET_REVISION="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
HAU_ASSETS=(
    ("Graphics/Characters/NPC_USUM_Hau.png","2b75a16b324c7c8b71e94c412dad19d780407381",7731),
    ("Graphics/Trainers/ALOLAN_USUM_HAU.png","a0f2c19bef92e3d910dce4d18ea0640d123beb2e",2419),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    sex: str
    ability: str
    moves: tuple
    item: object=None


PICHU=Opponent("PICHU",6,"male","STATIC",("THUNDERSHOCK","CHARM","TAILWHIP"))
PARTNER={
    "ROWLET":Opponent("POPPLIO",7,"female","TORRENT",("POUND","WATERGUN","GROWL")),
    "LITTEN":Opponent("ROWLET",7,"male","OVERGROW",("TACKLE","LEAFAGE","GROWL")),
    "POPPLIO":Opponent("LITTEN",7,"male","BLAZE",("SCRATCH","EMBER","GROWL")),
}


@dataclass(frozen=True)
class EarlyChoice:
    issuer: object
    campaign: object
    player: object
    choice: str


@dataclass(frozen=True)
class Day:
    issuer: object
    campaign: object
    day_before: int
    day_now: int
    witnessed: str


@dataclass(frozen=True)
class AssetReceipt:
    issuer: object
    revision: str
    roles: tuple


@dataclass(frozen=True)
class BattleEnd:
    issuer: object
    battle: object
    decision: str
    graphical: str
    after_battle: str
    defeated: tuple


class Festival:
    def __init__(self,campaign,player,iki_owners,day_owner,starter_owner,battle_owner,asset_owner):
        ids=(campaign,player,iki_owners,day_owner,starter_owner,battle_owner,asset_owner)
        require(all(type(x) is object for x in ids) and len(set(ids))==len(ids),
                "festival needs unique scoped evidence authorities")
        self.__campaign,self.__player,self.__actors,self.__days,self.__starter,self.__battles,self.__assets=ids
        self.__state="waiting_for_festival"
        self.__fight=None
        self.__team=None

    @property
    def stage(self): return self.__state

    @property
    def player(self): return self.__player

    def __cue(self,c,actor,action):
        require(type(c) is Cue and c.authority is self.__actors and c.campaign is self.__campaign and
                c.site==IKI and c.actor==actor and c.action==action,"not the owned Iki festival scene")

    def arrive(self,welcome,day,starter,cue):
        self.__cue(cue,"KUKUI","opens_first_melemele_festival")
        require(self.__state=="waiting_for_festival" and type(welcome) is ThanksAtIki and
                type(starter) is EarlyChoice and starter.issuer is self.__starter and
                starter.campaign is self.__campaign and starter.player is self.__player and starter.choice in PARTNER and
                type(day) is Day and day.issuer is self.__days and day.campaign is self.__campaign and
                type(day.day_before) is int and type(day.day_now) is int and
                0<=day.day_before and day.day_now==day.day_before+1 and day.witnessed==HISTORICAL_STORY_DAY,
                "needs actual local invitation, original starter and next story day")
        welcome.claim_festival_invitation(self.__campaign,self.__player,self.__actors)
        self.__team=(PICHU,PARTNER[starter.choice])
        self.__state="hala_can_heal"

    def hala_heals(self,cue,before,after):
        self.__cue(cue,"HALA","heals_before_hau_festival")
        require(self.__state=="hala_can_heal" and type(before) is tuple and type(after) is tuple and
                0<len(before)==len(after)<=6 and
                all(type(a) is Member and type(b) is Member and a.ref is b.ref and
                    type(a.hp) is int and type(a.totalhp) is int and type(b.hp) is int and
                    type(b.totalhp) is int and 0<=a.hp<=a.totalhp and 0<a.totalhp==b.totalhp==b.hp
                    for a,b in zip(before,after)) and len({id(m.ref) for m in before})==len(before),
                "Hala did not heal the same player roster")
        self.__state="ready_for_exact_hau"

    def battle(self,cue,asset,*,issuer,key,battle,trainer_type,roster):
        self.__cue(cue,"HAU",SCENE_WITNESS)
        require(self.__state=="ready_for_exact_hau" and type(asset) is AssetReceipt and
                asset.issuer is self.__assets and asset.revision==ASSET_REVISION and asset.roles==HAU_ASSETS and
                issuer is self.__battles and type(battle) is object and key==KEY and trainer_type==EXPECTED_TYPE and
                type(roster) is tuple and roster==self.__team and all(type(mon) is Opponent for mon in roster),
                "exact original festival Hau, source assets and two-member roster are required")
        self.__fight=(battle,roster)
        self.__state="native_terminal_required"

    def terminal(self,result):
        require(self.__state=="native_terminal_required" and type(result) is BattleEnd and
                result.issuer is self.__battles and result.battle is self.__fight[0],
                "replayed or different battle outcome")
        roster=self.__fight[1]
        beaten=result.defeated
        actual=(type(beaten) is tuple and len(beaten)==len(roster) and
                all(x is y for x,y in zip(beaten,roster)))
        # Only the positive path is established. First-Hau loss handling does
        # not define the festival's behaviour, which needs its own evidence.
        if (result.decision,result.graphical,result.after_battle)==("win","win","win") and actual:
            self.__state="tapu_koko_approval_pending"
        else:
            self.__state="unresolved_festival_outcome"
        self.__fight=None

    def approval(self,cue):
        self.__cue(cue,"TAPU_KOKO","heard_after_festival_win")
        require(self.__state=="tapu_koko_approval_pending","celebration is not yet due")
        self.__state="may_offer_z_power_ring"

    def ring(self,cue,key,*,had,has):
        self.__cue(cue,"HALA","crafted_ring_from_borrowed_stone")
        require(self.__state=="may_offer_z_power_ring" and key==RING and had is False and has is True,
                "original absent-to-present ring proof missing or already consumed")
        self.__state="ceremony_completed"
