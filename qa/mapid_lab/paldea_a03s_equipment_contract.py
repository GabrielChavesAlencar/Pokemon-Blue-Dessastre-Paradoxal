"""QA-only feasibility for exactly one Adventure Guide; never edits a live bag."""
from dataclasses import dataclass
from hashlib import sha1
import re

PIN="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
GUIDE="ADVENTUREGUIDE"
MODE="isolated_paldea_guide_evaluation"
POSE=(8027,9,6,8,453)
MARKER="MAPID_PALDEA_A03S_GUIDE_TRANSACTION_EQUIPMENT_BLOCKED_SOURCE_OK"
PRIOR=(47528276372,145699567553,"c985c05ac9635338e76aaeb9921309bf736a3d52",15935878885,
       "755618963ea1288185d1b53dcfcfdcd6588e364709d4d0a4835a397c013ed0f4",
       "MAPID_PALDEA_A03R_MOM_CLAVELL_DESK_NATIVE_NO_WRITE_OK",(451,452,453),False,0)
BLOBS={
    "PBS/items_guide.txt":"9c85983dfd121145cc89ecd396af6b49ba8aa0a0",
    "PBS/items_chara_sel_FL.txt":"54f0dbbce9778af653170cfc71c88fd6df121106",
    "PBS/items_Gen_9_Pack.txt":"6a2f2c89b6ba2af01501f9f674d64c511f4c8f24",
    "PBS/metadata.txt":"4447cf9704b12518f12782bbb7b61b2d580fcfc8",
    "Plugins/Super Yellow Scripts/[002] Story Mode Scripts.rb":"6494329ff6c96cd841f1fd61fcf2507fa1341485",
    "Plugins/Super Yellow Scripts/[007] Fast Travel Phone Key Item.rb":"2370ddea51274a58cc51cce2695519690ede2c98",
}
BLOCKED=("verified_paldea_player_binding","authorized_before_after_hat_and_bag_frames","compiled_guide_and_bag_runtime")
ASSET_TREES={"Graphics/Characters":"b4d256e4161c52a78bc76a1befa8b89579907c91",
             "Graphics/Trainers":"7153be1bd572eac800a5eff7fb58224aace222ec"}
ASSET_RE=re.compile(r"florian|juliana|protag.*paldea|(?:trainer|player).*_sv[_-]|uniform|school.?hat|school.?bag",re.I)
CANONICAL_NAMES=("FRLG_Red","FRLG_Leaf","HGSS_Ethan","HGSS_Lyra","COLO_Wes","GSC_Kris",
                 "ORAS_Brendan","ORAS_May","PL_Lucas","PL_Dawn","BW1_Hilbert","BW1_Hilda","B2W2_Nate","B2W2_Rosa")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def object_sha(label,raw):
    return sha1(f"{label} {len(raw)}\0".encode("ascii")+raw).hexdigest()


def fields(raw,identity):
    tag=f"[{identity}]"
    need(raw.splitlines().count(tag)==1,"duplicate or missing native item")
    item=raw.split(tag+"\n",1)[1].split("\n[",1)[0]
    return {k.strip():v.strip() for line in item.splitlines() if "=" in line and not line.startswith("#")
            for k,v in [line.split("=",1)]}


def assert_authentic_tree(response,pin):
    need(response.get("sha")==pin and response.get("truncated") is False,"incomplete or wrong graphic inventory")
    rows=response["tree"]
    names=[r["path"].encode("utf-8") for r in rows]
    need(len(names)==len(set(names)) and all(b"/" not in n and b"\0" not in n for n in names),
         "invalid or duplicate graphic names")
    def rowkey(row):
        return row["path"].encode("utf-8")+(b"/" if row["type"]=="tree" else b"")
    encoded=b"".join(str(int(x["mode"])).encode("ascii")+b" "+x["path"].encode("utf-8")+b"\0"+
                     bytes.fromhex(x["sha"]) for x in sorted(rows,key=rowkey))
    need(object_sha("tree",encoded)==pin,"graphic inventory bytes differ from pinned tree")
    return [name.decode("utf-8") for name in names]


def audit(read,read_tree):
    raw={}
    for name,pin in BLOBS.items():
        blob=read(name)
        need(object_sha("blob",blob)==pin,f"unverified input: {name}")
        raw[name]=blob.decode("utf-8-sig").replace("\r\n","\n")
    guide=fields(raw["PBS/items_guide.txt"],GUIDE)
    need({key:guide[key] for key in ("Name","Pocket","Price","FieldUse","Flags")}==
         {"Name":"Adventure Guide","Pocket":"8","Price":"0","FieldUse":"Direct","Flags":"KeyItem"},
         "stock Guide semantics differ")
    wardrobe=fields(raw["PBS/items_chara_sel_FL.txt"],"PORTABLEWARDROBE")
    phone=fields(raw["PBS/items_Gen_9_Pack.txt"],"ROTOMPHONE")
    story=raw["Plugins/Super Yellow Scripts/[002] Story Mode Scripts.rb"]
    travel=raw["Plugins/Super Yellow Scripts/[007] Fast Travel Phone Key Item.rb"]
    need(wardrobe["Name"]=="Portable Wardrobe" and phone["Name"]=="Fast Travel Phone" and
         re.search(r"^\s*\$bag\.add\(:ADVENTUREGUIDE,1\)\s*$",story,re.M) is not None and
         "def pbStoryModeTrainerItemSuite" in story and "$scene.transfer_player" in travel and
         "ItemHandlers::UseInField.add(:ROTOMPHONE" in travel,"starting suite or unsafe stand-ins changed")
    meta=raw["PBS/metadata.txt"]
    need(tuple(re.findall(r"^TrainerType\s*=\s*PLAYER_TRAINER_([^\s#]+)",meta,re.M))==CANONICAL_NAMES,
         "player profiles changed; re-audit wardrobe ownership")
    names=[name for area,pin in ASSET_TREES.items() for name in assert_authentic_tree(read_tree(area,pin),pin)]
    matches=[name for name in names if ASSET_RE.search(name) and "BACKPACKER" not in name.upper() and
             not name.upper().startswith(("NPC_","PALDEAN_SV_","KITAKAMIAN_SV_"))]
    need(not matches,"new possible protagonist/accessory asset needs review")
    return {"marker":MARKER,"walkthrough_order":["mom","clavell","outfit_hat_bag_and_guide","return_downstairs",
              "front_yard_partner_presentation","mom_rotom_phone","nemona_exterior_partner_choice"],
            "guide_id":GUIDE,"guide_pocket":8,"starting_suite_may_already_grant_guide":True,
            "player_metadata_profiles":len(CANONICAL_NAMES),"graphic_names_checked":len(names),
            "blocked":BLOCKED,"paldea_outfit_supported":False,"production_unlock":False}


@dataclass(frozen=True)
class Preview:
    inventory_image: tuple
    guide_delta: int
    guide_adopted_as_equipment: bool=False
    opens_exit: bool=False
    saves_written: int=0


def preview_guide(*,mode,pose,receipt,inventory,can_fit_one,guide_id=GUIDE):
    """Immutable read model for a future QA bag clone, never live game data."""
    if (mode!=MODE or pose!=POSE or receipt!=PRIOR or guide_id!=GUIDE or
            type(can_fit_one) is not bool or type(inventory) is not tuple):
        return None
    if any(type(row) is not tuple or len(row)!=2 or type(row[0]) is not str or
           re.fullmatch(r"[A-Z][A-Z0-9_]*",row[0]) is None or type(row[1]) is not int or row[1]<=0
           for row in inventory):
        return None
    current=dict(inventory)
    if len(current)!=len(inventory) or current.get(GUIDE,0)>1:
        return None
    if current.get(GUIDE):
        return Preview(inventory,0)
    if not can_fit_one:
        return None
    return Preview(inventory+((GUIDE,1),),1)
