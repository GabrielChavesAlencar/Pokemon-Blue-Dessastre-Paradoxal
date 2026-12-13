"""Fixture-only source checks; never starts Game.exe or mounts the game."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=spec_from_file_location("mine_source",root/"qa/mapid_lab/galar_g03_first_mine_pages.py")
m=module_from_spec(spec)
spec.loader.exec_module(m)
class Page:
    @staticmethod
    def cmd(code,indent,*args):return code,indent,args
    @staticmethod
    def action(event,x,y,name,commands,*sprite):return event,(x,y),name,commands,sprite

def check(ok,msg):
    if not ok:raise AssertionError(msg)

def run(geometry):
    raw={k:k.encode() for k in m.MAPS}
    roles={k:object() for k in m.MAPS}
    proofs={k:{"id":mid,"map_hash":sha256(raw[k]).hexdigest()} for k,mid in m.MAPS.items()}
    rows=m.compose(Page,check,lambda *_:None,lambda *_:True,raw,roles,proofs,geometry)
    check(sum(len(v) for v in rows.values())==10,"wrong authored page total")
    for token,(role,event,cap,_,_,reverse) in m.PAIR.items():
        peer,_,_,dest,direction,key=m.PAIR[reverse]
        _,at,label,pages,_=rows[role][event]
        check(at==cap and label=="GALAR_G03_"+token.upper() and key==token,
              "wrong signed source pair")
        check(pages[0][0]==111 and pages[1]==(201,1,(0,m.MAPS[peer],*dest,m.FACING[direction],0)),
              "not a guarded native Command201 to signed destination")
    return rows
actors={"route3_sonia":((28,20),(28,21),8,"BlueGalarSoniaQA"),
        "first_mine_bede":((16,3),(16,4),8,"BlueGalarBedeQA")}
run(actors)
try:
    run({**actors,"first_mine_bede":((16,6),(16,7),8,"BlueGalarBedeQA")})
except AssertionError as ex:
    check("Bede stand" in str(ex),"wrong negative fixture")
else:
    raise AssertionError("accepted invented Bede stance")
print("MAPID_GALAR_G03_NATIVE_PAGE_CONTRACT_SOURCE_ONLY_OK doors=8 actors=2 native=false")
