"""Build actual Hala trainer PBS bytes in memory, never arm Iki's no-op actor."""
import argparse
from hashlib import sha1,sha256
import json
import re
import struct
from urllib.parse import quote
from urllib.request import urlopen

from alola_hala_grand_trial_contract import ACTOR,load_plan as hala_source
from alola_hala_iki_contact_fixture import build as contact_fixture
from alola_iki_stage import HERE,need
from server.ruby_marshal import loads

EXPECTED={"scope":"detached_pbs_fixture_only","map":6000,"event":1,"trainer_key":["GENTLEMAN","Hala QA Melemele",0],"event_opcodes":[0],"activate":False,"grant_rewards":False,"region_travel":False,"official_items":["ZRING"],"portrait":"KANTO_GENTLEMAN_BATTLE_FRONT_FALLBACK","party":[{"species":"MACHOP","level":15,"ability":"GUTS","item":None,"gender":"male","moves":["KARATECHOP","REVENGE","FOCUSENERGY"]},{"species":"MAKUHITA","level":15,"ability":"THICKFAT","item":None,"gender":"male","moves":["ARMTHRUST","SANDATTACK","FAKEOUT"]},{"species":"CRABRAWLER","level":16,"ability":"IRONFIST","item":"FIGHTINIUMZ","gender":"male","moves":["PURSUIT","POWERUPPUNCH","LEER"]}]}
PIN="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SOURCE={"PBS/trainer_types.txt":"0e75d392fffef2ed73fba5e256f42d0dd1c13d03","PBS/trainer_types_CTPBS.txt":"efe1085d4e5d8195bac3f3b8be1eb90ad41563ba","PBS/items_zpower.txt":"246538802c2cffd8be2630d14cb0539bce421084","PBS/moves_zpower.txt":"bf5aa4da551889a21b096d60e595be688046db25","PBS/moves.txt":"5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3","PBS/pokemon.txt":"039f1ec8e19aa0cd3328793ffeaf83a68ca9baef","PBS/items.txt":"60a775df6b53c673a63b01bf662e86c27c91504e","PBS/trainers.txt":"6a4ef92b4477c0980276710bfb02b3316c77fc9b","PBS/trainers_battle_mode.txt":"f074b22ca885b26fbdb96485be1b7623264876fd","PBS/trainers_story_mode.txt":"c571b61202e53b47e792fbec5800a31eabfe3854","PBS/abilities.txt":"7aa4fac8a5c89addef4679a2575e1181cd6e01f8","Graphics/Trainers/GENTLEMAN.png":"b2f7921723193ed2e6b8d5b6079fa4517c82d325"}
SCHEMA_PATH="Data/Scripts/010_Data/002_PBS data/015_Trainer.rb"
SCHEMA_BLOB="7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"


def blob(raw):
    return sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def fetch(repo,ref,path,expect):
    url=f"https://raw.githubusercontent.com/{repo}/{ref}/"+quote(path,safe="/")
    with urlopen(url,timeout=60) as reply:
        raw=reply.read(4_000_001)
    need(len(raw)<=4_000_000 and blob(raw)==expect,"unexpected pinned bytes: "+path)
    return raw


def sections(text):
    s={}
    active=None
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith("#"):
            continue
        m=re.fullmatch(r"\[([^\]\r\n]+)\]\s*(?:#.*)?",line)
        if m:
            active=m[1]
            need(active not in s,"duplicate repository PBS section: "+active)
            s[active]={}
        elif active is not None and "=" in line:
            key,v=line.split("=",1)
            s[active][key.strip()]=v.split("#",1)[0].strip()
    return s


def validate(plan):
    # Structural equality is explicit and fail closed; no alternate story/unlock options.
    need(plan==EXPECTED and plan["activate"] is False and plan["grant_rewards"] is False and
         plan["region_travel"] is False and all(type(v["level"]) is int for v in plan["party"]),
         "wrong source team or fixture activation requested")
    src=hala_source()
    need([(m["species"],m["level"],m["item"]) for m in plan["party"]]==[tuple(x) for x in src["team"]],
         "original Ultra Grand Trial roster mismatch")
    return plan


def plan_data():
    return validate(json.loads((HERE/"alola_hala_trainer_payload.json").read_text(encoding="utf8")))


def prepared(plan):
    p=validate(plan)
    _,fixture,info=contact_fixture()
    ev=loads(fixture).attrs["@events"]
    data=ev[p["event"]].attrs["@pages"][0].attrs
    need(info["map_id"]==p["map"] and list(ev)==[1] and data["@graphic"].attrs["@character_name"]
         ==ACTOR["name"].encode() and [c.attrs["@code"] for c in data["@list"]]==p["event_opcodes"]==[0],
         "contact fixture changed or purported activation")
    text=["# Candidate only: do not add to any installed PBS folder",
          "["+",".join(map(str,p["trainer_key"]))+"]",
          "Items = "+",".join(p["official_items"])]
    for m in p["party"]:
        text.extend([f"Pokemon = {m['species']},{m['level']}",
                     "    Moves = "+",".join(m["moves"]),
                     "    Ability = "+m["ability"],"    Gender = "+m["gender"]])
        if m["item"] is not None:
            text.append("    Item = "+m["item"])
    return ("\n".join(text)+"\n").encode("ascii")


def verify_stock(p):
    stock={path:fetch("HazyCrazy/Pokemon-Decades",PIN,path,sha) for path,sha in SOURCE.items()}
    files={key:sections(raw.decode("utf-8-sig")) for key,raw in stock.items() if key.endswith(".txt") and "/trainers" not in key}
    schema=fetch("Maruno17/pokemon-essentials","v21.1",SCHEMA_PATH,SCHEMA_BLOB).decode("utf-8-sig")
    for token in ('"Pokemon"','"Moves"','"Ability"','"Gender"','"Item"','"Items"'):
        need(token in schema,"official compiler schema does not allow "+token)
    need(p["trainer_key"][0] in files["PBS/trainer_types.txt"] and
         p["trainer_key"][0] not in files["PBS/trainer_types_CTPBS.txt"],"stock visual wrapper missing or duplicated")
    candidate=", ".join(p["trainer_key"][:2]).replace(", ",",")
    for path in ("PBS/trainers.txt","PBS/trainers_battle_mode.txt","PBS/trainers_story_mode.txt"):
        need(all(not key.strip().replace(", ",",").startswith(candidate) for key in re.findall(r"(?m)^\s*\[([^\]\r\n]+)\]",stock[path].decode("utf-8-sig"))),
             "scratch title collides with stock trainer PBS")
    pkmn,abilities,moves=(files[k] for k in ("PBS/pokemon.txt","PBS/abilities.txt","PBS/moves.txt"))
    for mon in p["party"]:
        s=pkmn[mon["species"]]
        options=set(x.strip() for x in s.get("Abilities","").split(",")+s.get("HiddenAbilities","").split(","))
        need(mon["ability"] in abilities and mon["ability"] in options and
             all(m in moves for m in mon["moves"]), "exact original ability/move absent in the pin")
    need("ZRING" in files["PBS/items_zpower.txt"] or "ZRING" in files["PBS/items.txt"],
         "stock Z ability activator absent")
    need(files["PBS/items_zpower.txt"]["FIGHTINIUMZ"]["Move"]=="ALLOUTPUMMELING" and
         "ALLOUTPUMMELING" in files["PBS/moves_zpower.txt"] and
         not any("ALLOUTPUMMELING" in m["moves"] for m in p["party"]),
         "must represent true held Z crystal, not a fourth attack")
    pic=stock["Graphics/Trainers/GENTLEMAN.png"]
    need(pic[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack_from(">II",pic,16)==(128,128),
         "stock front portrait file or dimensions differ")
    return {"stock_pin":PIN,"verified_dependencies":len(stock),"portrait_is_original_hala":False,
            "portrait_blob":blob(pic),"portrait_size":[128,128],"stock_pbs_dependencies_verified":True}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify-stock",action="store_true")
    args=cli.parse_args()
    p=plan_data()
    raw=prepared(p)
    info={"trainer_key":p["trainer_key"],"party_size":len(p["party"]),"held_z_crystal":True,
          "sha256_pbs_in_memory":sha256(raw).hexdigest(),"event_opcodes":[0],"saved_or_compiled":False,
          "portrait":"KANTO_GENTLEMAN_BATTLE_FRONT_FALLBACK","battle_active":False,"rewards":False}
    if args.verify_stock: info.update(verify_stock(p))
    print("MAPID_ALOLA_AL01AH_HALA_PBS_MEMORY_BINDING_OK",json.dumps(info,sort_keys=True))
