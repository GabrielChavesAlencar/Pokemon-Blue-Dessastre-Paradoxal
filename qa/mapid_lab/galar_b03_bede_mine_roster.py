"""Isolated, deterministic source witness for the first Bede trainer; no game mutation."""
from dataclasses import dataclass
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import zlib

BASE = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
PINS = {
  "species": [
    "PBS/pokemon.txt",
    "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef"
  ],
  "moves": [
    "PBS/moves.txt",
    "5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3"
  ],
  "types": [
    "PBS/trainer_types.txt",
    "0e75d392fffef2ed73fba5e256f42d0dd1c13d03"
  ],
  "trainers": [
    "PBS/trainers.txt",
    "6a4ef92b4477c0980276710bfb02b3316c77fc9b"
  ]
}
MAP = 7026
EVENT = 1  # Disposable map-local visual event only; not a production binding.
TYPE = "BLUE_QA_GALAR_BEDE_MINE"
ACTOR = "Bede"
PORTRAIT_URL = "https://play.pokemonshowdown.com/sprites/trainers/bede.png"
CREDIT = "Ordinary Bede battle front © Brumirage, credited and unchanged."
AUTHOR_SOURCE = "https://www.smogon.com/forums/threads/brumi-workshop-commission-open-returning-to-temporary-layoff.3660693/"

@dataclass(frozen=True)
class Member:
    species: str
    level: int
    gender: str
    moves: tuple

TEAM = (
    Member("SOLOSIS", 13, "male", ("ENDEAVOR", "CONFUSION")),
    Member("GOTHITA", 15, "female", ("PSYBEAM", "TICKLE", "POUND")),
    Member("HATENNA", 16, "female", ("CONFUSION", "ROUND", "DISARMINGVOICE")),
)
# Key display identity/mechanics; only a future restored motor readback can accept them.
# Decades raw PBS does not satisfy this baseline and must not be silently used for the fight.
CANON = {
    "ENDEAVOR": ("Endeavor","NORMAL",None,5,None,"LowerTargetHPToUserHP"),
    "CONFUSION": ("Confusion","PSYCHIC",50,25,10,"ConfuseTarget"),
    "PSYBEAM": ("Psybeam","PSYCHIC",65,20,10,"ConfuseTarget"),
    "TICKLE": ("Tickle","NORMAL",None,20,None,"LowerTargetAtkDef1"),
    "POUND": ("Pound","NORMAL",40,35,None,"None"),
    "ROUND": ("Round","NORMAL",60,15,None,"UsedAfterAllyRoundWithDoublePower"),
    "DISARMINGVOICE": ("Disarming Voice","FAIRY",40,15,None,"None"),
}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sections(data, keys):
    seen = {}
    current = None
    for line in data.decode("utf-8-sig").splitlines():
        match = re.fullmatch(r"\s*\[([^]]+)\]\s*", line)
        if match:
            current = match[1]
            if current in keys:
                need(current not in seen, f"duplicate source section: {current}")
                seen[current] = {}
        elif current in keys and "=" in line and not line.lstrip().startswith("#"):
            left,right = map(str.strip, line.split("=",1))
            need(left not in seen[current], f"duplicate field: {current}:{left}")
            seen[current][left] = right
    need(set(seen) == set(keys), "one or more exact sections are absent")
    return seen

def normalized_move(row):
    def number(key):
        val = row.get(key)
        return int(val) if val not in (None,"0","1") or (val == "1" and key != "Power") else None
    return (row.get("Name"),row.get("Type"),number("Power"),number("TotalPP"),
            number("EffectChance"),row.get("FunctionCode","None"))

def raw_differences(rows):
    need(set(rows) == set(CANON), "move catalog should list exactly seven keys")
    return sorted(move for move, expected in CANON.items() if normalized_move(rows[move]) != expected)

def png_info(raw):
    need(45 <= len(raw) <= 100_000 and raw.startswith(b"\x89PNG\r\n\x1a\n"), "not the expected PNG image")
    i=8
    chunks=[]
    while i<len(raw):
        need(i+12<=len(raw),"incomplete PNG chunk")
        n, typ = struct.unpack_from(">I4s",raw,i)
        last=i+12+n
        need(last<=len(raw) and zlib.crc32(raw[i+4:last-4]) == struct.unpack_from(">I",raw,last-4)[0],
             "PNG bytes are malformed/incomplete")
        data=raw[i+8:last-4]
        chunks.append((typ,data))
        i=last
        if typ == b"IEND":
            break
    names=[c[0] for c in chunks]
    need(i==len(raw) and names[0]==b"IHDR" and len(chunks[0][1])==13 and names.count(b"IHDR")==1
         and names[-1]==b"IEND" and chunks[-1][1]==b"" and b"IDAT" in names,"not a complete portrait PNG")
    w,h,_,kind,*_ = struct.unpack(">IIBBBBB",chunks[0][1])
    need(16<=w<=256 and 16<=h<=256 and (kind in (4,6) or b"tRNS" in names),
         "portrait must be a bounded transparent component, no picture sheet or editing")
    return w,h,sha256(raw).hexdigest()

def fixtures(team=TEAM):
    need(team == TEAM,"not the sourced first Mine team, exact order required")
    need([p.species for p in team]==["SOLOSIS","GOTHITA","HATENNA"] and sorted({m for p in team for m in p.moves}) == sorted(CANON),
         "party or move-key coverage differs")
    # A separate trainer type only inside the fixture, never register it in production.
    # Money zero is a hard sandbox boundary, not an assertion about Sword/Shield rewards.
    types=f"[{TYPE}]\nName = Pokémon Trainer\nGender = Male\nBaseMoney = 0\n"
    rows = [f"[{TYPE},{ACTOR}]"]
    for p in team:
        rows.extend((f"Pokemon = {p.species},{p.level}",f"    Gender = {p.gender}",f"    Moves = {','.join(p.moves)}"))
    return (types, "\n".join(rows)+"\n", CREDIT+"\n"+AUTHOR_SOURCE+"\n"+PORTRAIT_URL+"\n")

def audit(inputs):
    loaded={}
    for name,(path,expected) in PINS.items():
        raw=(inputs/(name+".txt")).read_bytes()
        digest=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        need(digest == expected, f"raw Decades {path} Git blob differs")
        loaded[name]=raw
    species=sections(loaded["species"],{p.species for p in TEAM})
    need(all(x["Types"]=="PSYCHIC" for x in species.values())
         and species["HATENNA"]["GenderRatio"]=="AlwaysFemale","party identity differs")
    need(not re.search(rb"(?im)^\s*\[(?:[^\r\n\]]*,)?(?:Bede|BLUE_QA_GALAR_BEDE_MINE)(?:,|\])",
                       loaded["types"]+b"\n"+loaded["trainers"]),
         "trainer or type fixture collides with Decades")
    moves=sections(loaded["moves"],CANON)
    differences=raw_differences(moves)
    need(set(("POUND","ROUND","CONFUSION","PSYBEAM","DISARMINGVOICE"))<=set(differences),
         "raw move profiles unexpectedly differ from the pinned audit; inspect before changing the proof")
    w,h,digest=png_info((inputs/"portrait.png").read_bytes())
    with TemporaryDirectory(prefix="bede-roster-proof-") as out:
        for filename,s in zip(("trainer_types.txt","trainers.txt","ART_CREDIT.txt"),fixtures()):
            (Path(out)/filename).write_text(s,encoding="utf8",newline="\n")
    return {"map":MAP,"visual_event_not_live":EVENT,"actor":ACTOR,
            "party":[[p.species,p.level] for p in TEAM],"moves":len(CANON),"raw_differences":differences,
            "portrait_width":w,"portrait_height":h,"portrait_sha256":digest,
            "battle_executed":False,"gates_opened":0,"story_receipts":0,"saves":0}

if __name__ == "__main__":
    import sys
    print("MAPID_GALAR_B03_BEDE_MINEROSTER_SOURCE_OK "+json.dumps(audit(Path(sys.argv[1])),sort_keys=True))
