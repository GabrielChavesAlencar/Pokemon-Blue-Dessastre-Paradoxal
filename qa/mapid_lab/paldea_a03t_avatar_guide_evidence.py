"""Read-only base assets and compiled Guide corroboration; no use/grant/import."""
from binascii import crc32
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from server.ruby_marshal import RubyObject,loads,text
from paldea_a03s_equipment_contract import GUIDE,object_sha,need

ITEMS_PATH="Data/items.dat"
ITEMS_GIT_BLOB="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"
ITEMS_SIZE=284663
GRAPHICS={
    "trainer_PLAYER_TRAINER_FRLG_Red.png":("09886c53a60a0c95eae9c866ed4fcb16b29548d0",5150),
    "FRLG_boy_run.png":("ac7777ce4ffbe793e47776d094440cc1be932a0f",4930),
    "trainer_PLAYER_TRAINER_FRLG_Leaf.png":("250f0e679c2eacdb59d48615184f2e0566cce5e7",6290),
}
MARKER="MAPID_PALDEA_A03T_COMPILED_GUIDE_AND_ART_PROPOSAL_ONLY_OK"


def decode_guide(raw):
    need(len(raw)==ITEMS_SIZE and object_sha("blob",raw)==ITEMS_GIT_BLOB,
         "not the exact shipped Decades compiled item table")
    table=loads(raw)
    need(isinstance(table,dict),"compiled item table has wrong Ruby Marshal root")
    entries=[row for ident,row in table.items() if text(ident)==GUIDE]
    need(len(entries)==1 and isinstance(entries[0],RubyObject) and entries[0].name=="GameData::Item",
         "wrong compiled Guide ownership")
    a=entries[0].attrs
    need(text(a.get("@id"))==GUIDE and text(a.get("@real_name"))=="Adventure Guide" and
         type(a.get("@pocket")) is int and a["@pocket"]==8 and
         type(a.get("@price")) is int and a["@price"]==0 and
         type(a.get("@field_use")) is int and a["@field_use"]==2 and
         type(a.get("@battle_use")) is int and a["@battle_use"]==0 and
         a.get("@consumable") is False and isinstance(a.get("@flags"),list) and
         any(text(f).casefold()=="keyitem" for f in a["@flags"]),
         "compiled Guide differs from approved name/effects/KeyItem constraints")
    return {"id":GUIDE,"pocket":a["@pocket"],"price":a["@price"],"field_use":a["@field_use"],
            "battle_use":a["@battle_use"],"key_item":True,"consumable":False,"scope":"stock_decades_not_installed_mapid",
            "inventory_changed":False,"native_bag_tested":False,"guide_granted":False}


def png_grid(raw, name):
    pin,size=GRAPHICS[name]
    need(len(raw)==size and object_sha("blob",raw)==pin,"unapproved Kanto proposal image")
    need(raw.startswith(b"\x89PNG\r\n\x1a\n") and raw[12:16]==b"IHDR","invalid PNG header")
    rows=[]
    pos=8
    while pos<len(raw):
        need(pos+12<=len(raw),"truncated PNG header")
        n,kind=struct.unpack_from(">I4s",raw,pos)
        end=pos+12+n
        need(end<=len(raw),"truncated PNG payload")
        expected=struct.unpack_from(">I",raw,end-4)[0]
        need(crc32(raw[pos+4:end-4])==expected,"invalid pinned PNG checksum")
        rows.append(kind)
        pos=end
    w,h=struct.unpack_from(">II",raw,16)
    need(rows[0]==b"IHDR" and rows[-1]==b"IEND" and b"IDAT" in rows and w%4==0 and h%4==0,
         "PNG is not a full 4x4 RPG Maker motion grid")
    return {"file":name,"blob":pin,"pixels":[w,h],"frame_grid":[4,4],"frame_cell":[w//4,h//4]}


def review(read):
    guide=decode_guide(read(ITEMS_PATH))
    images={n:png_grid(read("Graphics/Characters/"+n),n) for n in GRAPHICS}
    return {"marker":MARKER,"guide":guide,"known_kanto_references":images,
            "external_protagonist_art_reuse_verified":False,"before_after_equipment_pair_verified":False,
            "art_only":True,"automatic_substitution":False,"owns_paldea":False,
            "payload_imported":False,"doors_unlocked":False}
