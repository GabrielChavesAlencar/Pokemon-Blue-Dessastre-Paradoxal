"""Bind Route 3's approved southern trail to Route 1A and the existing Iki path."""
from alola_primary_v01_opening import add_new, dry, layout, masks, need
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_route3_bridge import LANDING, EDGE_STAND
from alola_route01_primary import compose
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R3,R1=6012,6010
EDGE3,STAND3=(33,43),EDGE_STAND
EDGE1,STAND1=(19,2),(19,3)
IKI=(8,4)
ID3,ID1=5,105

def mount(r3bytes,r1bytes,sheet):
    r3,r1=loads(r3bytes),loads(r1bytes)
    e3,e1=r3.attrs["@events"],r1.attrs["@events"]
    prev3,prev1=dict(e3),dict(e1)
    g3,g1=layout(r3),layout(r1)
    need(g3[:2]==(43,44) and g1[:2]==(68,65) and set(e3)=={1,2,3,4} and ID1 not in e1 and 4 in e1 and
         r1.attrs["@tileset_id"]==r3.attrs["@tileset_id"]==sheet.attrs["@id"],
         "Route 1A or Route 3 event ownership changed")
    e=e1[4]
    need((e.attrs["@x"],e.attrs["@y"])==(8,3) and
         g1[2][0][EDGE1[1]*68+EDGE1[0]]==compose()[0][EDGE1[1]*68+EDGE1[0]]==514,
         "existing Iki port or approved Route 1A trail moved")
    f1=dry(r1,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in e1.values()}-{EDGE1}
    f3=dry(r3,sheet)
    for geo,(x,y) in ((g1,EDGE1),(g3,EDGE3)):
        w,_,planes=geo
        need(all(masks(sheet,"@passages",p[y*w+x])&15==0 for p in planes if p[y*w+x]),
             "southern port is not on the approved dirt trail")
    legs={
      "south":path(LANDING,STAND3,f3),
      "back-bridge":path(STAND3,LANDING,f3),
      "iki":path(STAND1,IKI,f1),
      "back-route1":path(IKI,STAND1,f1),
    }
    add_new(r3,{ID3:portal(ID3,"Alola V01: Sul da Rota 3 para Rota 1",EDGE3,R1,STAND1,2,
                          "BlueAlolaV01Route3Return.into_route1?")})
    add_new(r1,{ID1:portal(ID1,"Alola V01: Rota 1 para sul da Rota 3",EDGE1,R3,STAND3,8,
                          "BlueAlolaV01Route3Return.into_route3?")})
    out={R3:serialize(r3,extra_classes=CLASSES),R1:serialize(r1,extra_classes=CLASSES)}
    need(loads(out[R3])==r3 and loads(out[R1])==r1 and layout(r3)==g3 and layout(r1)==g1 and
         all(e3[k]==v for k,v in prev3.items()) and all(e1[k]==v for k,v in prev1.items()),
         "south connection changed terrain or an earlier event")
    return out,legs
