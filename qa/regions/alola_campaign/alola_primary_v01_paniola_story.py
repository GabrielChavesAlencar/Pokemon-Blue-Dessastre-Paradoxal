"""Paniola's rival and the first authentic access to Mallow on the approved ranch."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

TOWN,RANCH=6003,6043
KEY="alola:usum:paniola_ranch"
ART="d071c7777abfe170fb0ff3ea530195680b57644cdb154b6ecb22e70d582875a1"
TOWN_EDGE,TOWN_STAND=(27,2),(27,3)
RANCH_EDGE,RANCH_STAND=(13,36),(13,35)
HAU,HAU_STAND=(25,35),(25,36)
MALLOW,MALLOW_STAND=(19,15),(19,16)

def source(raw,reg):
    raw=raw.replace(b"\r\n",b"\n")
    m=reg["maps"]
    need([k for k,v in m.items() if v["id"]==RANCH]==[KEY] and m[KEY]["owner"]=="alola" and
         m[KEY]["state"]=="reserved", "Paniola Ranch reservation changed")
    need(sha256(raw).hexdigest()==ART,"approved Paniola Ranch matrix changed")
    j=json.loads(raw)
    need(j["map_id"]==RANCH and j["size"]==[56,38] and not j["functional_transfers"] and
         any(a["target_map_id"]==TOWN and tuple(a["tile"])==RANCH_EDGE for a in j["visual_anchors"]),
         "wrong approved Ranch entrance")
    return j

def mount(town_blob,raw,reg,sheet,index,files):
    need(RANCH not in index and f"map{RANCH}.rxdata" not in {p.casefold() for p in files},
         "reserved Ranch not free in actual fixture")
    t=loads(town_blob)
    r=compile_map(source(raw,reg),sheet)
    old=dict(t.attrs["@events"])
    layout0=layout(t)
    need(layout0[:2]==(44,42) and set(old)=={1,2} and t.attrs["@tileset_id"]==sheet.attrs["@id"],
         "Ranch requires the proven Paniola gate predecessor")
    ft=dry(t,sheet)-{TOWN_EDGE}
    fr=dry(r,sheet)-{RANCH_EDGE}
    need({HAU,HAU_STAND,TOWN_STAND}<=ft and {MALLOW,MALLOW_STAND,RANCH_STAND}<=fr,
         "Paniola encounter actors must be on approved dry cells")
    need(connected(TOWN_STAND,ft-{HAU})==connected(TOWN_STAND,ft)-{HAU} and
         connected(RANCH_STAND,fr-{MALLOW})==connected(RANCH_STAND,fr)-{MALLOW},
         "Paniola actors closed an unrelated path")
    add_new(t,{
      3:ev(3,"Alola V01: Hau em Paniola",HAU,[command(355,b"BlueAlolaV01Paniola.meet_hau"),command(0)],
           "NPC_USUM_Hau",repeats=False),
      4:portal(4,"Alola V01: Paniola para o Rancho",TOWN_EDGE,RANCH,RANCH_STAND,8,
              "BlueAlolaV01Paniola.into_ranch?"),
    })
    add_new(r,{
      1:portal(1,"Alola V01: Rancho para Paniola",RANCH_EDGE,TOWN,TOWN_STAND,2,
              "BlueAlolaV01Paniola.into_town?"),
      2:ev(2,"Alola V01: Mallow ensina Stoutland",MALLOW,
           [command(355,b"BlueAlolaV01Paniola.mallow"),command(0)],"AlolaV01LillieKanto"),
    })
    legs={
      "to-hau":path(TOWN_STAND,HAU_STAND,ft-{HAU}),
      "to-ranch":path(HAU_STAND,TOWN_STAND,ft-{HAU}),
      "to-mallow":path(RANCH_STAND,MALLOW_STAND,fr-{MALLOW}),
      "back-ranch":path(MALLOW_STAND,RANCH_STAND,fr-{MALLOW}),
    }
    result={i:serialize(m,extra_classes=CLASSES) for i,m in ((TOWN,t),(RANCH,r))}
    need(loads(result[TOWN])==t and loads(result[RANCH])==r and layout(t)==layout0 and
         all(t.attrs["@events"][k]==v for k,v in old.items()),"Ranch altered the approved town gate")
    return result,legs
