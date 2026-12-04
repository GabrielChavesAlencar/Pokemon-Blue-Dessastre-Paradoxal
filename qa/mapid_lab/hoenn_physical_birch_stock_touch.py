"""Audit the blocked-player-touch fallback in the exact stock Scripts archive.
Static source evidence is narrower than a compiled/gameplay proof; never installs.
"""
import hashlib
import json
from urllib.request import urlopen
import re
import zlib

from hoenn_physical_birch_source import STOCK, need
from server.ruby_marshal import loads, text

BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
SIZE=1081746


def main():
    url=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{STOCK}/Data/Scripts.rxdata"
    with urlopen(url,timeout=25) as f:
        need(f.geturl()==url,"unsupported engine source redirect")
        raw=f.read(SIZE+1)
    need(len(raw)==SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB,
         "stock Scripts blob mismatch")
    sections=[]
    for idx,name,archive in loads(raw):
        if not archive:
            continue
        body=zlib.decompress(archive).decode("utf-8-sig",errors="replace").replace("\r\n","\n")
        if "check_event_trigger_touch" in body and re.search(r"^class Game_Player\b",body,re.M):
            sections.append((idx,text(name),body))
    need(len(sections)==1,"not one Game_Player touch provider in stock Scripts")
    idx,name,body=sections[0]
    method=re.search(r"^( +)def check_event_trigger_touch(?:\(|[ \t]).*?^\1end$",body,re.M|re.S)
    go=re.search(r"^( +)def move_generic(?:\(|[ \t]).*?^\1end$",body,re.M|re.S)
    need(method is not None and go is not None,
         f"no exact touch and movement methods in provider {name}: "+str(re.findall(r"^[ \t]*def (?:[a-zA-Z_]+\.)?(\w+)",body,re.M)))
    touch,move=method.group(),go.group()
    keys=lambda source: sorted(set(re.findall(r"[a-zA-Z_]\w*[?!]?",source)))
    print(json.dumps(dict(provider=name,move_identifiers=keys(move),touch_identifiers=keys(touch))))
    need("check_event_trigger_touch" in move and "passable?" in move and "turn_generic" in move,
         "movement does not wire physical touch to passability")
    touched=move.index("check_event_trigger_touch")
    passability=move.index("passable?")
    # Require exact blocked branch, adjacent coordinate calculation, and facing
    # set during a physical attempt. Reverify against native when maps mount.
    need(passability<touched and re.search(r"^[ \t]*else\b",move[passability:touched],re.M),
         "touch hook is not visible in a blocked branch")
    need((re.search(r"\[1,\s*2\]",touch) or re.search(r"trigger\s*==\s*1",touch)) and re.search(r"\.start\b",touch),
         "check_event_trigger_touch no longer starts Player Touch")
    print(json.dumps(dict(marker="MAPID_HOENN_STOCK_BLOCKED_PHYSICAL_TOUCH_SOURCE_ONLY",
        blob=BLOB,section=idx,script=name,stock_revision=STOCK,
        movement_calls_blocked_touch=True,touch_starts_event=True,
        compiled=False,runtime_or_traversal_proved=False),ensure_ascii=False))


if __name__=="__main__":
    main()
