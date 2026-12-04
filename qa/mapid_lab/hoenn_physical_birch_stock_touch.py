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
    events=[]
    maps=[]
    for idx,name,archive in loads(raw):
        if not archive:
            continue
        body=zlib.decompress(archive).decode("utf-8-sig",errors="replace").replace("\r\n","\n")
        if "def passable?" in body and re.search(r"^class Game_Map\b",body,re.M):
            maps.append((idx,text(name),body))
        if "def over_trigger?" in body and re.search(r"^class Game_Event\b",body,re.M):
            events.append((idx,text(name),body))
        if "check_event_trigger_touch" in body and re.search(r"^class Game_Player\b",body,re.M):
            sections.append((idx,text(name),body))
    need(len(sections)==1,"not one Game_Player touch provider in stock Scripts")
    idx,name,body=sections[0]
    method=re.search(r"^( +)def check_event_trigger_touch(?:\(|[ \t]).*?^\1end$",body,re.M|re.S)
    go=re.search(r"^( +)def move_generic(?:\(|[ \t]).*?^\1end$",body,re.M|re.S)
    need(method is not None and go is not None,
         f"no exact touch and movement methods in provider {name}: "+str(re.findall(r"^[ \t]*def (?:[a-zA-Z_]+\.)?(\w+)",body,re.M)))
    touch,move=method.group(),go.group()
    need("check_event_trigger_touch" in move and "can_move_in_direction?" in move and "turn_generic" in move,
         "movement does not wire physical touch to directional movement")
    touched=move.index("check_event_trigger_touch")
    passability=move.index("can_move_in_direction?")
    need(passability<touched and re.search(r"^[ \t]*els(?:e|if)\b",move[passability:touched],re.M),
         "touch hook is not visible in a failed-movement branch")
    need((re.search(r"\[1,\s*2\]",touch) or re.search(r"trigger\s*==\s*1",touch)) and re.search(r"\.start\b",touch),
         "check_event_trigger_touch no longer starts Player Touch")
    need(len(events)==1,"stock overlap policy could not be pinned")
    e_id,e_name,e_code=events[0]
    over=re.search(r"^( +)def over_trigger\?\b.*?^\1end$",e_code,re.M|re.S)
    if over is None:
        over=re.search(r"^( +)def over_trigger\?(?:\s|\().*?^\1end$",e_code,re.M|re.S)
    need(over is not None,"stock overlap implementation missing")
    need(len(maps)==1,"stock native map passage rules could not be pinned")
    map_id,map_name,map_body=maps[0]
    native_pass=re.search(r"^( +)def passable\?\(.*?^\1end$",map_body,re.M|re.S)
    need(native_pass is not None,"stock map passage method missing")
    # Emit only short predicate summaries, not the scripts or art.
    relevant=lambda code,tokens:[re.sub(r"[^A-Za-z0-9_?!()&| .@-]", "", ln.split("#",1)[0]).strip()
                                 for ln in code.splitlines() if any(t in ln for t in tokens)]
    print(json.dumps(dict(stock_trigger_summary={
        "blocked_dispatch_predicates":relevant(move,("can_move_in_direction?", "check_event_trigger_touch")),
        "front_dispatch_predicates":relevant(touch,("over_trigger?", "event.start", "triggers")),
        "overlap_predicates":relevant(over.group(),("@character_name","passable?", "through", "return")),
        "native_passage_policy":relevant(native_pass.group(),("bit=", "bit =", "0x0f", "0x0F", "return false if", "return true if", "@priorities"))})))
    print(json.dumps(dict(marker="MAPID_HOENN_STOCK_BLOCKED_PHYSICAL_TOUCH_SOURCE_ONLY",
        blob=BLOB,section=idx,script=name,stock_revision=STOCK,
        movement_calls_blocked_touch=True,touch_dispatch_policy_requires_separate_review=True,
        compiled=False,runtime_or_traversal_proved=False),ensure_ascii=False))


if __name__=="__main__":
    main()
