"""Open approved Konikoni city and Olivia's jewellery with a checked sidewalk approach."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R9,KK,SHOP=6018,6005,6100
MOD="BlueAlolaV01KonikoniShop"
MAP_ID_KEY="alola:usum:olivia_jewellery"
VISUAL_CITY="755476dedf56beecfaa37cdbb9a8244f6fc3ffb883cedf779202d198b0250dfb"
VISUAL_SHOP="1352004d6d1a93d5c18983f4361908772b4016860b9b9c4b51423e0b9aa437d9"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
GUIDE,STAND=(26,42),(27,42)
SPRITE="NPC 28"
PROBO,GUEST=(11,6),(11,7)

def source(city,shop,reg):
    region=reg["maps"]
    o={}
    for mid,key,data,sha in [(KK,"alola:usum:konikoni_city",city,VISUAL_CITY),(SHOP,MAP_ID_KEY,shop,VISUAL_SHOP)]:
        b=data.replace(b"\r\n",b"\n")
        need([k for k,v in region.items() if v["id"]==mid]==[key] and region[key]["owner"]=="alola" and
             region[key]["state"]=="reserved" and str(mid) not in reg["quarantine"] and sha256(b).hexdigest()==sha,
             "Konikoni or jewellery source and owner mismatch")
        j=json.loads(b)
        need(not j["functional_transfers"],"unexpected functional transfers in visual reference")
        if mid==SHOP:
            need(j["number"]==12 and j["map_id"] is None and len(j["sectors"])==1 and
                 j["sectors"][0]["size"]==[22,15] and j["sectors"][0]["atlas_sha256"]==ATLAS,
                 "unexpected jewellery interior")
            j=j["sectors"][0]
        else:
            need(j["map_id"]==KK and j["size"]==[68,69],"wrong Konikoni matrix")
        o[mid]=j
    return o

def mount(route,city_src,shop_src,reg,outside,inside,index,files):
    seen={p.casefold() for p in files}
    need(all(i not in index and f"map{i}.rxdata" not in seen for i in (KK,SHOP)),"Konikoni or store MapID occupied")
    s=source(city_src,shop_src,reg)
    r9=loads(route)
    g=layout(r9)
    old=dict(r9.attrs["@events"])
    need(g[:2]==(36,28) and set(old)=={1,2},"Konikoni needs the authenticated Route 9 phase")
    k,room=compile_map(s[KK],outside),compile_map(s[SHOP],inside)
    def gate(i,label,at,target,land,dir,key):
        return portal(i,"Alola V01: "+label,at,target,land,dir,f"{MOD}.{key}?")
    clerk=gate(2,"Atendimento da joalheria de Olivia",GUIDE,SHOP,(11,13),8,"into_shop")
    graphic=clerk.attrs["@pages"][0].attrs["@graphic"]
    graphic.attrs["@character_name"]=SPRITE.encode()
    graphic.attrs["@opacity"]=255
    add_new(r9,{3:gate(3,"Rota 9 para Konikoni",(4,10),KK,(32,67),8,"into_city")})
    add_new(k,{1:gate(1,"Konikoni para Rota 9",(32,68),R9,(5,10),6,"into_nine"),2:clerk})
    add_new(room,{
      1:gate(1,"Joalheria para Konikoni",(11,14),KK,STAND,6,"out_shop"),
      2:ev(2,"Alola V01: Probopass com a carta",PROBO,
           [command(355,f"{MOD}.note".encode()),command(0)],"Followers/PROBOPASS"),
    })
    floors={
      R9:dry(r9,outside)-{(4,10),(33,3)},
      KK:dry(k,outside)-{GUIDE},
      SHOP:dry(room,inside)-{PROBO},
    }
    need((22,43) not in floors[KK] and STAND in connected((32,67),floors[KK]),
         "the approved shop frontage needs a different physical access check")
    walks={
      "r9-city":path((34,3),(5,10),floors[R9]),
      "konikoni-shop":path((32,67),STAND,floors[KK]),
      "shop-probopass":path((11,13),GUEST,floors[SHOP]),
      "shop-return":path(GUEST,(11,13),floors[SHOP]),
      "konikoni-return":path(STAND,(32,67),floors[KK]),
    }
    objs={R9:r9,KK:k,SHOP:room}
    out={i:serialize(v,extra_classes=CLASSES) for i,v in objs.items()}
    need(all(loads(b)==objs[i] for i,b in out.items()) and layout(r9)==g and
         all(r9.attrs["@events"][i]==e for i,e in old.items()),"Konikoni changed earlier Route 9 or approved art")
    return out,walks
