"""Brooklet's USUM trial splashes and reciprocal same-map Captain's Gate."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID=6045
GATE,OUTSIDE=(27,46),(27,45)
RETURN,DEN=(20,42),(20,41)
DEN_PIER=(19,41)
SPLASHES={
    6:("Cardume do segundo lago",(30,20),(30,21),"second","NPC_SM_Wishiwashi"),
    7:("Dewpider do segundo lago",(30,22),(30,21),"optional_second","NPC_SM_Wishiwashi"),
    8:("Cardume do terceiro lago",(41,35),(42,35),"third","NPC_SM_Wishiwashi"),
    9:("Dewpider do terceiro lago",(41,36),(40,36),"optional_third","NPC_SM_Wishiwashi"),
    13:("Totem de Brooklet",(16,40),(17,40),"totem","object_ARAQUANID"),
}

def mount(blob,sheet):
    m=loads(blob)
    saved=dict(m.attrs["@events"])
    w,h,layers=shape=layout(m)
    need((w,h)==(58,48) and set(saved)==set(range(1,6)) and m.attrs["@tileset_id"]==sheet.attrs["@id"],
         "Brooklet trial preceded the wrong Lana stage")
    floor=dry(m,sheet)
    outside=connected((31,21),floor-{(38,10),(36,20),GATE})
    den=connected(DEN,floor-{RETURN,(21,41)})
    need(OUTSIDE in outside and DEN_PIER in den and not outside.intersection(den) and
         GATE in floor and RETURN in floor and (21,41) in floor,"Brooklet captain's gate no longer separates the two terrain sectors")
    def water(where):
        x,y=where
        return [masks(sheet,"@terrain_tags",a[y*w+x]) for a in layers if a[y*w+x]]==[7]
    need(all(water(p) for _,xy,stand,_,_ in SPLASHES.values() for p in (xy,stand)) and water((18,41)),
         "Brooklet stage splash moved off navigable water")
    more={
      i:ev(i,"Alola V01: "+label,xy,[command(355,("BlueAlolaV01BrookletTrial."+action).encode()),command(0)],
           sprite,repeats=False)
      for i,(label,xy,_stand,action,sprite) in SPLASHES.items()
    }
    more.update({
      10:portal(10,"Alola V01: entrada do Totem de Brooklet",GATE,MID,DEN,8,
                "BlueAlolaV01BrookletTrial.into_den?"),
      11:portal(11,"Alola V01: saída do Totem de Brooklet",RETURN,MID,OUTSIDE,8,
                "BlueAlolaV01BrookletTrial.out_den?"),
      14:ev(14,"Alola V01: Lana após o Totem",(21,41),[
         command(355,b"BlueAlolaV01BrookletTrial.reward"),command(0)],"NPC_USUM_Lana"),
      12:ev(12,"Alola V01: Lapras no lago do Totem",(18,41),[
         command(355,b"BlueAlolaV01BrookletTrial.launch_den"),command(0)],through=True),
    })
    add_new(m,more)
    out=serialize(m,extra_classes=CLASSES)
    check=loads(out)
    need(check==m and layout(check)==shape and all(check.attrs["@events"][i]==v for i,v in saved.items()),
         "Brooklet trial changed earlier events or art")
    return out,{"pier-gate":path((31,21),OUTSIDE,outside),"gate-pier":path(OUTSIDE,(31,21),outside),
                "pier-third":path((31,21),(43,35),outside),"gate-third":path(OUTSIDE,(43,35),outside),
                "third-gate":path((43,35),OUTSIDE,outside),"den-pier":path(DEN,DEN_PIER,den)}
