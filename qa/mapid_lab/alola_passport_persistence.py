"""Detached Alola save-schema contract. Never reads/writes a game or save file."""
from dataclasses import dataclass, replace
import json
import re

from alola_bridge_rescue_rule import require
from alola_welcome_iki_gate import IKI, Records, ThanksAtIki

MENU_ENTRY = "ALOLA_TRAINER_PASSPORT"
VERSIONS = ("ULTRA_SUN", "ULTRA_MOON")
KEY = re.compile(r"[0-9a-f]{32}\Z")


@dataclass(frozen=True)
class SaveOwner:
    save_key: str
    trainer_key: str
    journey_key: str
    edition: str


@dataclass(frozen=True)
class DetachedSlot:
    # Authority/player/campaign are ephemeral storage-bound references.
    # SaveOwner's opaque, independently chosen keys are stable across reopen.
    authority: object
    player: object
    campaign: object
    owner: SaveOwner
    region: str
    trainer_card: object
    pokedex: object
    passport: bytes | None = None


class PassportProjection:
    def __init__(self, authority, player, campaign, owner):
        require(all(type(x) is object for x in (authority,player,campaign)) and
                len({authority,player,campaign})==3, "distinct detached custody identities required")
        require(type(owner) is SaveOwner and type(owner.edition) is str and owner.edition in VERSIONS and
                all(type(k) is str and KEY.fullmatch(k) for k in
                    (owner.save_key,owner.trainer_key,owner.journey_key)) and
                len({owner.save_key,owner.trainer_key,owner.journey_key})==3,
                "requires exact stable save, player and Alola journey")
        self.__authority,self.__player,self.__campaign,self.__owner=authority,player,campaign,owner

    def __check(self, slot):
        require(type(slot) is DetachedSlot and slot.authority is self.__authority and
                slot.player is self.__player and slot.campaign is self.__campaign and
                type(slot.owner) is SaveOwner and slot.owner==self.__owner and slot.region=="ALOLA" and
                (slot.passport is None or type(slot.passport) is bytes),
                "wrong detached save, player, campaign, edition or active region")

    def __expected(self):
        o=self.__owner
        # Canonical detached bytes: no trainer card, bag item, achievement,
        # guessed FieldMenu offsets or personal save content.
        return json.dumps({"case":"kukui_after_owned_iki_return", "v":1, "site":IKI,
                           "edition":o.edition,"journey":o.journey_key,
                           "save":o.save_key,"trainer":o.trainer_key},
                          separators=(",",":"),sort_keys=True).encode("ascii")

    def entry(self,slot):
        """Read the proposed menu capability from the same verified slot."""
        self.__check(slot)
        if slot.passport is None:
            return None
        # Equality with our canonical form rejects extra keys, duplicate keys,
        # noncanonical wire variants, or an entry copied from a different slot.
        require(slot.passport==self.__expected(),"not the owned canonical Iki passport")
        return MENU_ENTRY

    def issue(self,slot,iki,record):
        """Return a new detached snapshot; never mutate its other records."""
        self.__check(slot)
        require(type(iki) is ThanksAtIki and type(record) is Records and
                slot.passport is None and type(slot.pokedex) is object and
                slot.pokedex is record.pokedex and slot.trainer_card is not record.passport,
                "passport already present or missing exact Pokédex and distinct passport receipt")
        issued=replace(slot,passport=self.__expected())
        iki.claim_new_passport_record(self.__campaign,self.__player,self.__authority,self.__owner,record)
        return issued
