"""Detached USUM rescue receipts. No rendering, encounters, transfers or writes."""
from dataclasses import dataclass

SITE="alola:usum:mahalo_plank_bridge"
FOLLOWUP="alola:usum:iki_town"
STONE="SPARKLINGSTONE"
BATTLE_KEY="alola:usum:plank_bridge:rescue_spearow"
HAU_KEY="alola:usum:route_01:first_hau"


class Refused(ValueError):
    pass


def require(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Prerequisite:
    campaign: object
    issuer: object
    ruleset: str
    key: str
    terminal: str


@dataclass(frozen=True)
class Witness:
    owner: object
    campaign: object
    scene: str
    kind: str
    actor: str


@dataclass(frozen=True)
class Member:
    ref: object
    hp: int
    totalhp: int


@dataclass(frozen=True)
class Spearow:
    name: str
    level: int
    ability: str
    moves: tuple
    held_item: object
    shiny: bool
    gender: str


@dataclass(frozen=True)
class BattleEnd:
    issuer: object
    battle: object
    foe: Spearow
    kind: str
    engine_decision: str
    defeated: bool


class Rescue:
    def __init__(self,campaign,opening_owner,scene_owner,battle_owner,inventory_owner):
        self.__campaign=campaign
        owners=(campaign,opening_owner,scene_owner,battle_owner,inventory_owner)
        require(all(type(x) is object for x in owners) and len(set(owners))==5,
                "requires distinct scratch authority tokens")
        self.__opening,self.__scene,self.__battle,self.__inventory=owners[1:]
        self.__state="opening"
        self.__fight=None
        self.__iki_claimed=False

    @property
    def stage(self):
        return self.__state

    @property
    def bridge_state(self):
        return "collapsed" if self.__state in ("collapse","rescued","stone_received","iki_handoff") else "unstable"

    def opening(self,w):
        require(self.__state=="opening" and type(w) is Prerequisite and
                w.issuer is self.__opening and w.campaign is self.__campaign and
                w.ruleset in ("ULTRA_SUN","ULTRA_MOON") and w.key==HAU_KEY and
                w.terminal in ("win","loss"),"USUM first Hau completion missing")
        self.__state="approach"

    def __check(self,w,kind,actor,site=SITE):
        require(type(w) is Witness and w.owner is self.__scene and w.campaign is self.__campaign and
                w.scene==site and w.kind==kind and w.actor==actor,"different scene, actor or owned signal")

    def assist(self,w,before,after):
        self.__check(w,"heal_before_spearow","LILLIE")
        require(self.__state=="approach" and type(before) is tuple and type(after) is tuple and
                0<len(before)==len(after)<=6 and
                all(type(a) is Member and type(b) is Member and a.ref is b.ref and
                    type(a.hp) is int and type(a.totalhp) is int and
                    type(b.hp) is int and type(b.totalhp) is int and
                    0<=a.hp<=a.totalhp and 0<a.totalhp==b.totalhp==b.hp for a,b in zip(before,after)) and
                len({id(member.ref) for member in before})==len(before),
                "Lillie must heal the actual same party once before battle")
        self.__state="prehealed"

    def ambush(self,w,*,battle,issuer,key,foe):
        self.__check(w,"spearow_at_threshold","SPEAROW")
        require(self.__state=="prehealed" and issuer is self.__battle and type(battle) is object and
                key==BATTLE_KEY and type(foe) is Spearow and type(foe.level) is int and foe.level==4 and
                (foe.name,foe.ability,foe.moves,foe.held_item)==
                ("SPEAROW","KEENEYE",("LEER","PURSUIT"),None) and foe.shiny is False and
                foe.gender in ("male","female"),"not the one owned original Lv4 bird")
        self.__fight=(battle,foe)
        self.__state="fight"

    def battle_end(self,w):
        require(self.__state=="fight" and type(w) is BattleEnd and w.issuer is self.__battle and
                self.__fight[0] is w.battle and self.__fight[1] is w.foe,"unowned or repeated battle result")
        require(w.kind in ("won","lost","fled","caught","unknown") and
                w.engine_decision in ("win","loss","run","capture","unresolved") and
                type(w.defeated) is bool,"unrecognised detached outcome")
        # This is not a claim that capture or running is possible/impossible.
        # Negative/unverified paths never issue an approval or reset the stage.
        if w.kind=="won" and w.engine_decision=="win" and w.defeated is True:
            self.__state="beaten"
        else:
            self.__state="unresolved_outcome"
        self.__fight=None

    def sequence(self,w):
        ordered={
            "beaten":("first_bridge_shake","BRIDGE","shake_1"),
            "shake_1":("second_bridge_shake","BRIDGE","shake_2"),
            "shake_2":("third_bridge_shake","BRIDGE","shake_3"),
            "shake_3":("shield_nebby","PLAYER","shielded"),
            "shielded":("break_bridge","NEBBY","collapse"),
            "collapse":("rescue_player_and_nebby","TAPU_KOKO","rescued"),
        }
        require(self.__state in ordered,"no active ordered rescue action")
        signal,actor,next_stage=ordered[self.__state]
        self.__check(w,signal,actor)
        self.__state=next_stage

    def sparkling_stone(self,w,*,issuer,before,after):
        self.__check(w,"hand_off_sparkling_stone","LILLIE")
        require(self.__state=="rescued" and issuer is self.__inventory and
                type(before) is dict and type(after) is dict and
                all(type(k) is str and type(v) is int and v>0
                    for k,v in (*before.items(),*after.items())),
                "not a recognised inventory insertion after the rescue")
        require(before.get(STONE,0)==0 and after=={**before,STONE:1},
                "stone not newly received exactly once, or other inventory changed")
        self.__state="stone_received"

    def followup(self,w):
        self.__check(w,"lillie_recounts_rescue_to_hala","LILLIE",FOLLOWUP)
        require(self.__state=="stone_received","needs actual rescue and item delivery before Iki handoff")
        self.__state="iki_handoff"

    def claim_completed_iki_handoff(self,campaign,scene_owner):
        """Consume only this completed detached rescue for the next source rule."""
        require(self.__state=="iki_handoff" and campaign is self.__campaign and
                scene_owner is self.__scene and not self.__iki_claimed,
                "not the owned, completed, unclaimed return to Iki")
        self.__iki_claimed=True
