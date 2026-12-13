"""Checks Galar's own story gifts and reusable TMs without altering stock PBS."""
from pathlib import Path
import re,sys
from galar_g02_route2_gameplay_reference import source,check

KEYS={"BLUE_GALAR_ENDORSEMENT","BLUE_GALAR_WISHINGSTAR","BLUE_GALAR_DYNAMAXBAND"}
MACHINES={"BLUE_GALAR_TM_PAYBACK":"PAYBACK","BLUE_GALAR_TM_PSYCHOCUT":"PSYCHOCUT"}

def parse(text):
    sections={}
    for original in text.splitlines():
        line=original.split("#",1)[0].strip()
        if not line:continue
        if line.startswith("[") and line.endswith("]"):
            key=line[1:-1]
            check(bool(re.fullmatch("[A-Z][A-Z0-9_]*",key)) and key not in sections,"invalid or duplicate Galar PBS key")
            card={};sections[key]=card
        else:
            name,value=(x.strip() for x in line.split("=",1))
            check(name not in card and bool(value),"missing or duplicate item property")
            card[name]=value
    return sections

def main(base):
    existing=source(base,"items.txt")
    moves=source(base,"moves.txt")
    p=Path(__file__).parent/"galar_route02_pbs/items_galar_route02.txt"
    own=parse(p.read_text(encoding="utf-8"))
    check(set(own)==KEYS|set(MACHINES) and set(own).isdisjoint(existing),"could replace another region's item")
    for k,v in own.items():
        check(v["Price"]=="0","unsolicited purchase entry")
        if k in KEYS:
            check(v["Pocket"]=="8" and v["Flags"]=="KeyItem" and "FieldUse" not in v and "Move" not in v,
                  "story key must not silently enable a mechanic")
        else:
            check(v["Pocket"]=="9" and v["FieldUse"]=="TM" and v["Move"]==MACHINES[k] and v["Move"] in moves,
                  "original reusable TM cannot be a consumable TR or teach a different move")
    check("Move = CHARGEBEAM" in existing["TM57"] and "Move = ROCKPOLISH" in existing["TM69"] and
          "FieldUse = TR" in existing["TM66"] and "Move = PAYBACK" in existing["TM66"],
          "baseline TM ownership changed")
    print("MAPID_GALAR_G02_R02_NAMESPACED_ITEM_SOURCE_OK story_keys=3 reusable_tms=2 replaced_stock=0 mounted=false")

if __name__=="__main__":
    main(Path(sys.argv[1]))
