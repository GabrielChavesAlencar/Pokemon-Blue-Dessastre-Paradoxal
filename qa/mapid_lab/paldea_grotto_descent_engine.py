"""Verify the actual pinned Decades source dispatch for dry same-map ledges, without Game.exe."""
import hashlib
import json
import re
from urllib.request import urlopen
import zlib

import paldea_cabo_poco as kanto

REV="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
SIZE=1081746
MARKER="MAPID_PALDEA_A03I_STOCK_LEDGE_CONTRACT_SOURCE_ONLY"


def stock():
    url=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{REV}/Data/Scripts.rxdata"
    with urlopen(url,timeout=25) as f:
        kanto.need(f.geturl()==url,"stock archive redirected")
        raw=f.read(SIZE+1)
    kanto.need(len(raw)==SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB,
               "wrong stock Scripts.rxdata")
    return {i:(kanto.text(label),zlib.decompress(data).decode("utf-8-sig",errors="replace").replace("\r\n","\n"))
            for i,label,data in kanto.loads(raw) if data}


def method(s,name):
    pat=r"^( +)def "+re.escape(name)+r"(?:\(|\s).*?^\1end$"
    m=re.search(pat,s,re.M|re.S)
    kanto.need(m is not None,f"stock Ruby method missing {name}")
    return m.group()


def locate(sections,klass,required):
    found=[(i,name,body) for i,(name,body) in sections.items()
           if re.search(r"^class "+klass+r"\b",body,re.M) and all("def "+x in body for x in required)]
    kanto.need(len(found)==1,f"stock source section for {klass} not exact")
    return found[0]


def compact(text):
    return re.sub(r"\s+","",text)


def verify():
    sec=stock()
    a,la,p=locate(sec,"Game_Player",("move_generic","check_event_trigger_touch"))
    b,lb,c=locate(sec,"Game_Character",("jumpForward","can_move_in_direction?"))
    d,ld,m=locate(sec,"Game_Map",("playerPassable?","passable?"))
    move=compact(method(p,"move_generic"))
    step=compact(method(c,"passable?"))
    jump=compact(method(c,"jump"))
    jump_dir=compact(method(c,"jumpForward"))
    mapfunc=compact(method(m,"playerPassable?"))
    kanto.need("ifcan_move_in_direction?(dir)" in move and "ifpbFacingTerrainTag.ledge" in move and
               "jumpForward(2)" in move,"stock player cut out ledge jump branch")
    kanto.need("self.map.passable?(x,y,d,self)" in step and
               "self.map.passable?(new_x,new_y,10-d,self)" in step,
               "stock front-edge symmetry no longer holds")
    kanto.need("passable?(i+x_plus,j+y_plus,0)" in jump and "when6thenjump(distance,0)" in jump_dir,
               "stock jump no longer lands by a two-cell x increment on plain terrain")
    kanto.need("passage&bit!=0" in mapfunc and "passage&0x0f==0x0f" in mapfunc,
               "stock tile mask code differs")
    tags=[i for i,(name,s) in sec.items() if re.search(
        r":id\s*=>\s*:Ledge\b\s*,\s*:id_number\s*=>\s*1\s*,\s*:ledge\s*=>\s*true",s)]
    kanto.need(len(tags)==1,"no unambiguous registered Ledge terrain tag 1")
    return dict(marker=MARKER,engine_revision=REV,source_blob=BLOB,engine_sections=[a,b,d,tags[0]],
                labels=[la,lb,ld],jump_distance=2,terrain_tag=1,native_executed=False)


if __name__=="__main__":
    print(json.dumps(verify(),sort_keys=True))
