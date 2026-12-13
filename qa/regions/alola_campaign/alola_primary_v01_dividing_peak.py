"""Install the approved USUM tunnel link after Kiawe's reward and Mohn's prompt."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map, CAVES
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R7,CAVE,R8=6016,6047,6017
MODULE="BlueAlolaV01DividingPeak"
ASSETS={
    CAVE:("dividing_peak_tunnel","a789d1e4066678e540a26e27bf9e3ae05f40807e0a8c6ab3f97ec5a6715b9fcd"),
    R8:("route_08","5572f3bf53ce1c548e4593315fd071b635ab1d7bd67f70932973e187147b7c97")
}
MOHN,MOHN_STAND=(2,33),(2,32)
R7_EDGE,R7_STAND=(9,25),(8,25)
SOUTH,SOUTH_STAND=(8,31),(8,30)
NORTH,NORTH_STAND=(8,0),(8,1)
RECON,RECON_STAND=(8,16),(8,17)
SHADOW=(9,16)
R8_EDGE,R8_STAND=(50,14),(49,14)
BARRICADE=(9,28)

def source(raw,registry):
    out={}
    for mid,(name,digest) in ASSETS.items():
        k="alola:usum:"+name
        reg=registry["maps"]
        b=raw[mid].replace(b"\r\n",b"\n")
        need([q for q,v in reg.items() if v["id"]==mid]==[k] and reg[k]["owner"]=="alola" and
             reg[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"bad Dividing Peak art or ownership")
        j=json.loads(b)
        need(j["map_id"]==mid and not j["functional_transfers"],"bad Dividing Peak source metadata")
        if mid==CAVE:
            need(j["number"]==9 and len(j["sectors"])==1 and j["sectors"][0]["size"]==[17,32] and
                 j["sectors"][0]["atlas_sha256"]==CAVES,"wrong approved passage sector")
            j=j["sectors"][0]
        else:
            need(j["size"]==[52,39],"wrong approved Rota 8 size")
        out[mid]=j
    return out


def mount(r7_blob,wela_blob,tunnel_raw,r8_raw,reg,outside,caves,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ASSETS),"Dividing Peak or Rota 8 occupied")
    s=source({CAVE:tunnel_raw,R8:r8_raw},reg)
    r7,wela=loads(r7_blob),loads(wela_blob)
    old=dict(r7.attrs["@events"])
    g=layout(r7)
    need(g[:2]==(44,42) and set(old)=={1,2} and layout(wela)[:2]==(62,62),"Dividing Peak must follow Wela")
    c,r8=compile_map(s[CAVE],caves),compile_map(s[R8],outside)
    def actor(i,name,at,cmd,sprite,repeats=True):
        commands=[command(355,f"{MODULE}.{cmd}".encode()),command(0)] if cmd else [command(0)]
        return ev(i,"Alola V01: "+name,at,commands,sprite,repeats=repeats)
    def connect(i,name,at,mid,where,face,key):
        return portal(i,"Alola V01: "+name,at,mid,where,face,f"{MODULE}.{key}?")
    add_new(r7,{
      3:actor(3,"Mohn na Rota 7",MOHN,"mohn","AlolaV01KukuiKanto"),
      4:connect(4,"Rota 7 para Dividing Peak",R7_EDGE,CAVE,SOUTH_STAND,8,"into_cave"),
      5:actor(5,"Guia da passagem de Dividing Peak",BARRICADE,"guard","AlolaV01LillieKanto"),
    })
    add_new(c,{
      1:connect(1,"Dividing Peak para Rota 7",SOUTH,R7,R7_STAND,4,"into_seven"),
      2:connect(2,"Dividing Peak para Rota 8",NORTH,R8,R8_STAND,4,"into_eight"),
      3:actor(3,"Ultra Recon no túnel",RECON,"recon","AlolaV01KukuiKanto",False),
      4:actor(4,"Companhia Ultra Recon no túnel",SHADOW,None,"AlolaV01LillieKanto",False),
    })
    add_new(r8,{1:connect(1,"Rota 8 para Dividing Peak",R8_EDGE,CAVE,NORTH_STAND,2,"out_eight")})
    field=dry(r7,outside)-{MOHN,R7_EDGE,BARRICADE}
    inside=dry(c,caves)-{RECON,SHADOW}
    floor8=dry(r8,outside)-{R8_EDGE}
    upper=dry(wela,outside)-{(31,17),(28,15),(36,17),(29,14),(7,7)}
    climber=dry(wela,outside)-{(16,40),(15,42),(49,23),(32,59)}
    need({MOHN_STAND,R7_STAND}<=connected((1,32),field) and
         {RECON_STAND,NORTH_STAND}<=connected(SOUTH_STAND,inside) and
         (48,13) in connected(R8_STAND,floor8),"no approved tunnel corridor")
    steps={
      "wela-upper-return":path((29,15),(36,18),upper),
      "wela-slope-return":path((16,41),(32,58),climber),
      "r7-mohn":path((1,32),MOHN_STAND,field),
      "r7-guard":path(MOHN_STAND,(8,28),field),
      "r7-cave":path((8,28),R7_STAND,field),
      "cave-north":path(SOUTH_STAND,NORTH_STAND,inside),
      "cave-recon":path(NORTH_STAND,RECON_STAND,inside),
      "recon-north":path(RECON_STAND,NORTH_STAND,inside),
      "r8-first":path(R8_STAND,(48,13),floor8),
      "r8-return":path((48,13),R8_STAND,floor8),
    }
    out={i:serialize(m,extra_classes=CLASSES) for i,m in ((R7,r7),(CAVE,c),(R8,r8))}
    need(all(loads(out[i])==m for i,m in ((R7,r7),(CAVE,c),(R8,r8))) and
         layout(r7)==g and all(r7.attrs["@events"][i]==e for i,e in old.items()),"tunnel changed verified R7 or art")
    return out,steps
