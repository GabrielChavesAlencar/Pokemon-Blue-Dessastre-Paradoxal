"""Source-only Dance Theater opponent, never emit an installable trainer."""
from hashlib import sha1
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
P="BLUE_JOHTO_DANCE_ROCKET"
CANON=("601","TRAINER_TEAM_ROCKET_GRUNT_26","TRAINERCLASS_TEAM_ROCKET","Grunt","TRTYPE_MON")
FACES={
 "rocket_field":("Graphics/Characters/NPC_HGSS_Rocket_Grunt_Man.png","3f666442390f4786f000f256fee7ebf855ecedda"),
 "kimono_field":("Graphics/Characters/NPC_HGSS_Kimono_Girl.png","f2d1865ec5bc22ffc43dd4dccd8afd640ed53374"),
 "gentleman_field":("Graphics/Characters/NPC_HGSS_Gentleman.png","4d524ef2b7ebdaed92247444e459f144516a4695"),
 "rocket_battle_portrait":("Graphics/Trainers/JOHTOIAN_HGSS_ROCKET_GRUNT_MAN.png","937ed3606571a4600eb2c93e2bb644915cee0764"),
}
TRAINERS={"trainers.txt":"6a4ef92b4477c0980276710bfb02b3316c77fc9b",
          "trainers_story_mode.txt":"c571b61202e53b47e792fbec5800a31eabfe3854",
          "trainers_battle_mode.txt":"f074b22ca885b26fbdb96485be1b7623264876fd"}
TYPES={"trainer_types.txt":"0e75d392fffef2ed73fba5e256f42d0dd1c13d03",
       "trainer_types_CTPBS.txt":"efe1085d4e5d8195bac3f3b8be1eb90ad41563ba"}
BLOCK="JOHTOIAN_HGSS_ROCKET_GRUNT_MAN"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def read(path,expected):
    raw=path.read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==expected,"unpinned source: "+path.name)
    return raw


def headers(content):
    return [tuple(part.strip() for part in key.split(",")) for key in re.findall(r"(?m)^\[([^\]\r\n]+)\]",content)]


def disjoint(types,trainers,candidate):
    need(not any(h[0]==candidate for h in types+trainers),"would shadow stock trainer class or battle identity")
    need(candidate!=BLOCK and candidate!="TEAMROCKET_M","using stock battle-mode/Rocket key for the story is disallowed")


def main(tmp):
    template=json.loads((HERE/"johto_jv26_dance_theater_trainer.json").read_text())
    draft=(HERE/"johto_jv26_dance_theater_trainer.pbs.txt").read_text()
    need(template["schema"]=="blue-johto-dance-theater-rocket-source-v1" and template["enabled"] is False and
         template["release"] is False and template["compiled_profile"] is False and
         template["map_id"] is None and template["npc_binding"] is None and
         template["dependencies"]=={
            "sprite_alias_for_blue_type":"unset","theater_map_registration":"missing","actor_position_binding":"missing",
            "trainer_pbs_type_and_roster_mount":"missing","battle_engine_execution":"not_tested","reward_markers":"not_written",
            "license_and_credits":"existing_stock_only_no_redistribution_or_new_authority"},
        "detached payload cannot enable a trainer, module, map or actors")
    need(template["proof"]=={"geometry_run":47838881590,
          "geometry_sha256":"49a2dee8d19757920bea053e04b552cbaef54f1108af59f34de229f5abd50e25",
          "mount_boundary_run":47837670336,"reward_handler_patch":"6492247e195b9e9df5f8c2c49e60491395bc032d"},
         "geometry or mount boundary proof changed")
    geom=json.loads((HERE/"johto_jv25_dance_theater_geometry.json").read_text())
    need(geom["mapid"] is None and geom["actors"]==geom["events"]==geom["transfers"]==[] and
         geom["receipt_conditions"]["reward"]=="after_rocket_win_on_either_descent",
        "no owned events exist yet on the prior exact geometry")
    code=read(tmp/"trainers.h","f39b49953d36c7c2d85b92071c89a7b3802d2481").decode()
    script=read(tmp/"rocket.s","01ca53c174039495049d0a84f3c2fb4842a80f96").decode()
    original_row=json.loads(read(tmp/"pret-trainers.json","f17aa25bfb0c04c7581cfaf3340858f7f465a369"))["trainers"][601]
    need(re.search(r"(?m)^#define\s+"+CANON[1]+r"\s+"+CANON[0]+r"\s*$",code) and
         re.search(r"(?ms)^scr_seq_T27R0501_003:.*?TrainerBattle "+CANON[1]+r", 0, 0, 0.*?CheckBattleWon",script),
        "incorrect original script/trainer cross-index")
    need((original_row["type"],original_row["class"],original_row["name"],original_row["double"],original_row["items"])==
         (CANON[4],CANON[2],"{TRNAME}"+CANON[3],0,[]) and original_row["party"]==[
         {"difficulty":30,"genderOverride":"TRPOKE_GENDER_OVERRIDE_OFF","abilityOverride":"TRPOKE_ABILITY_OVERRIDE_OFF",
          "level":12,"species":"SPECIES_KOFFING","capsule":0}],"opponent format/party differs")
    need(template["hgss"]=={"index":int(CANON[0]),"script_symbol":CANON[1],"native_class":CANON[2],
          "native_name":CANON[3],"format":CANON[4],"party":[["KOFFING",12]]},"draft must match exact indexed original party")
    plan=json.loads((HERE.parents[1]/"data/regions/johto-phase08.json").read_text())
    need({"trainer_type":P,"name":"Rocket","versions":[0]} in plan["trainer_requirements"] and
         template["planned_owner"]=={"type":P,"slug":"Rocket","version":0,"type_not_registered":True,
                                    "slug_is_lookup_only":True,"display_localization_unbound":True} and
         [s for l in draft.splitlines() if (s:=l.strip()) and not s.startswith("#")]==
         ["[BLUE_JOHTO_DANCE_ROCKET,Rocket,0]","Pokemon = KOFFING,12"],
         "planned lookup key or source fragment differs")
    trs=[h for k,v in TRAINERS.items() for h in headers(read(tmp/k,v).decode("utf-8-sig"))]
    typ=[h for k,v in TYPES.items() for h in headers(read(tmp/k,v).decode("utf-8-sig"))]
    need(typ.count((BLOCK,))==1 and {h[1] for h in trs if h[0]==BLOCK}==
         {"Jerry (1v1)","Jerry (2v2)","Jerry (3v3)"} and ("TEAMROCKET_M","Grunt","1") in trs,
         "stock variants differ; don't substitute or shadow them")
    disjoint(typ,trs,P)
    rejected=0
    for t,p,c in ((typ+[(P,)],trs,P),(typ,trs+[(P,"Rocket","0")],P),(typ,trs,BLOCK),(typ,trs,"TEAMROCKET_M")):
        try:
            disjoint(t,p,c)
        except ValueError:
            rejected+=1
        else:
            raise AssertionError("collision accepted")
    need(("KOFFING",) in headers(read(tmp/"pokemon.txt","039f1ec8e19aa0cd3328793ffeaf83a68ca9baef").decode("utf-8-sig")),
         "target stock KOFFING absent")
    need(template["existing_art"]=={k:list(row) for k,row in FACES.items()},"asset reference changed")
    nonempty={}
    for role,(path,sha) in FACES.items():
        with Image.open(BytesIO(read(tmp/Path(path).name,sha))) as img:
            img.load()
            need(img.format=="PNG" and img.mode=="RGBA","sprite ordinary RGBA PNG required")
            alpha=img.getchannel("A")
            if role.endswith("_portrait"):
                need(img.size==(160,160) and alpha.getbbox() is not None,"distinct battle portrait invalid")
            else:
                need(img.size==(256,256),"unverified walking sheet dimensions")
                frames=[alpha.crop((x,y,x+64,y+64)).getbbox() for y in range(0,256,64) for x in range(0,256,64)]
                need(len(frames)==16 and all(frames),"stock walking sheet has empty pose slots")
                nonempty[role]=len(frames)
    print(json.dumps({"marker":"JOHTO_JV26_AUTHENTIC_INERT_THEATER_ROCKET_SOURCE_OK",
        "source_trainer_index":601,"single_party":[["KOFFING",12]],"planned_lookup":[P,"Rocket",0],
        "stock_duplicate_negatives_refused":rejected,"stock_walk_frame_counts":nonempty,
        "distinct_stock_battle_portrait":True,"new_map_id":None,"sprite_bindings_written":0,
        "actors_activated":0,"warp_or_reward_markers_written":0,"compiled":False,"native":False},sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
