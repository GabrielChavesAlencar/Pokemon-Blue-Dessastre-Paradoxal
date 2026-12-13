"""Mount the approved Route 7 bay and Wela trailhead after Kiawe's invitation."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_meadow_path import compile_map
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize
from hashlib import sha256
import json

ROYAL,DOME,R7,WELA=6004,6056,6016,6046
KEY="BlueAlolaV01WelaCorridor"
ART={
    R7:([44,42],"route_07","137a3e609c6f7ffa32fee81c44786dfb095dad774ae618d0744f2b787b745a94"),
    WELA:([62,62],"wela_volcano_park","60f3d6c3bcb8fd242002a733b2985cb95f9c4b076c9df8e812f3ab4eb0215c9d"),
}
KIAWE,KIAWE_FROM=(15,34),(15,35)

def source(raw,reg):
    out={}
    for mid,(size,name,sha) in ART.items():
        key="alola:usum:"+name
        rows=reg["maps"]
        need([k for k,v in rows.items() if v["id"]==mid]==[key] and
             rows[key]["owner"]=="alola" and rows[key]["state"]=="reserved","Rota 7/Wela ownership mismatch")
        buf=raw[mid].replace(b"\r\n",b"\n")
        need(sha256(buf).hexdigest()==sha,"Rota 7/Wela approved matrix changed")
        j=json.loads(buf)
        need(j["map_id"]==mid and j["size"]==size and not j["functional_transfers"],"Rota 7/Wela art invalid")
        out[mid]=j
    return out

def mount(royal_blob,dome_blob,r7_raw,wela_raw,reg,outside,inside,index,files):
    names={p.casefold() for p in files}
    need(all(k not in index and f"map{k}.rxdata" not in names for k in ART),"Rota 7 or Wela occupied")
    templates=source({R7:r7_raw,WELA:wela_raw},reg)
    royal,dome=loads(royal_blob),loads(dome_blob)
    r7,wela=compile_map(templates[R7],outside),compile_map(templates[WELA],outside)
    previous={ROYAL:dict(royal.attrs["@events"]),DOME:dict(dome.attrs["@events"])}
    need(set(previous[ROYAL])=={1,2} and set(previous[DOME])==set(range(1,6)) and
         layout(royal)[:2]==(68,43) and layout(dome)[:2]==(28,42),"not the provenance-checked Royal_demo phase")
    def port(i,n,at,mp,land,dir,key):
        return portal(i,"Alola V01: "+n,at,mp,land,dir,f"{KEY}.{key}?")
    add_new(dome,{6:ev(6,"Alola V01: Convite de Kiawe",KIAWE,[command(355,f"{KEY}.kiawe".encode()),command(0)],
                       "NPC_USUM_Kiawe")})
    add_new(royal,{3:port(3,"Royal Avenue para Rota 7",(63,1),R7,(14,40),8,"into_route7")})
    add_new(r7,{
      1:port(1,"Rota 7 para Royal Avenue",(14,41),ROYAL,(63,2),2,"out_route7"),
      2:port(2,"Rota 7 para Wela",(0,32),WELA,(32,58),8,"into_wela"),
    })
    add_new(wela,{1:port(1,"Wela para Rota 7",(32,59),R7,(1,32),6,"out_wela")})
    inside_floor=dry(dome,inside)-{(14,34),KIAWE}
    royal_floor=dry(royal,outside)-{(28,13),(63,1)}
    r7_floor=dry(r7,outside)
    wela_floor=dry(wela,outside)
    need((16,40) in connected((32,58),wela_floor) and (51,13) not in connected((32,58),wela_floor),
         "Wela trial is not on a separate approved level")
    legs={
      "kiawe":path((14,35),KIAWE_FROM,inside_floor),
      "arena-exit":path(KIAWE_FROM,(14,40),inside_floor),
      "avenue-north":path((28,14),(63,2),royal_floor),
      "route7":path((14,40),(1,32),r7_floor),
      "wela-first":path((32,58),(32,57),wela_floor),
      "wela-return":path((32,57),(32,58),wela_floor),
    }
    maps={ROYAL:royal,DOME:dome,R7:r7,WELA:wela}
    out={k:serialize(m,extra_classes=CLASSES) for k,m in maps.items()}
    need(all(loads(v)==maps[k] for k,v in out.items()) and
         all(maps[k].attrs["@events"][i]==e for k,t in previous.items() for i,e in t.items()),
         "Wela opening rewrote earlier Royal events or geometry")
    return out,legs
