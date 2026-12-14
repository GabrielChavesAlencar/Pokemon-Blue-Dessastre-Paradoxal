"""Bind original BW1 Route 5 callbacks on the approved private QA layout."""
import argparse
from pathlib import Path
import json

from mount_unova_independent_geometry import build, ROOT, need, loads, serialize, transfers, route
from mount_unova_r01_v5 import GAME_CLASSES
from build_johto_events import event_page
from mount_unova_route2_approved_static import apply_event, rebind_code
from mount_unova_accumula_raster_static import stage_script
from compile_sinnoh_playable_j04 import passable_point
from un01_ib02_original_art import walking, portrait, Canvas, ROLES

BASE=Path(__file__).parent
POSITIONS={
    1:("Bianca",(9,15),"BlueUnovaRoute5Bridge.lower"),
    3:("Cheren",(30,15),"BlueUnovaR5Cheren.play"),
    4:("R5Alder",(20,15),"BlueUnovaRoute5Alder.introduce"),
    5:("R5Child",(17,15),"BlueUnovaRoute5Alder.fight"),
    6:("R5Child",(18,15),"BlueUnovaRoute5Alder.fight"),
}

def payload():
    names=("un03_kanto_fennel_cut","un05_route5_bw1_contract","un05_route5_cheren_event",
           "un05_route5_alder_event","un05_route5_bridge_event")
    src=[(BASE/(n+".rb")).read_text() for n in names]
    def change(k,field,old,event):
        new=','.join(map(str,POSITIONS[event][1]))
        src[k]=rebind_code(src[k],f"{field}=[{old}].freeze",f"{field}=[{new}].freeze")
    change(2,"STAND","30,13",3)
    for field,old,event in (("ALDER_STAND","19,13",4),("FIGHT_STAND","16,13",5),
                            ("SECOND_STAND","17,13",6)):
        change(3,field,old,event)
    change(4,"LEVER","2,13",1)
    # Never loosen the collision or enable a transfer on another map.
    src[4],tail=src[4].split("\nmodule BlueUnovaBridgeAWalkable",1)
    need("Game_Map.prepend" in tail,"Unexpected upstream bridge runtime")
    old="    route=MOVES[key]\n    return false unless route && [:route_to_bridge,:bridge_to_city].include?(key)\n    at?(*route[0,3])"
    src[4]=rebind_code(src[4],old,"    false # No bridge transfer in this discrete QA build.")
    # The game initialization owns trainer data; register lazily only when
    # entering one of these isolated, allowlisted action events.
    src.append("""
module BlueUnovaApprovedR5StoryQA
  def self.action(ev)
    return false unless $game_map && $game_map.map_id==4050 &&
      $game_map.tileset_name=="UnovaApprovedGeometry4050"
    types=[BlueUnovaR5Cheren::TYPE,*BlueUnovaRoute5Alder::FOE_TYPES.values]
    types.each_with_index do |id,i|
      GameData::TrainerType.register({id:id,real_name:"Route 5 QA",gender:(i==1 ? 1 : 0),
        base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(id)
    end
    case ev
    when 1 then BlueUnovaRoute5Bridge.lower
    when 3 then BlueUnovaR5Cheren.play
    when 4 then BlueUnovaRoute5Alder.introduce
    when 5,6 then BlueUnovaRoute5Alder.fight
    else false
    end
  end
end
""")
    return "\n".join(src)

def attach(stock,work,archive):
    build("r05",stock,work,archive)
    out=work/"overlay"
    data=out/"Data"
    name=data/"Map4050.rxdata"
    world=loads(name.read_bytes())
    tiles=loads((data/"Tilesets.rxdata").read_bytes())
    def opens(x,y):
        try:
            return passable_point(world,tiles,x,y)
        except ValueError as exc:
            if str(exc)!="SINNOH_J04_BLOCKED:EVENT_TILE_BLOCKED":
                raise
            return False
    mask={(x,y) for y in range(34) for x in range(68) if opens(x,y)}
    stand={p for _,p,_ in POSITIONS.values()}
    actors={(x,y-1) for x,y in stand}
    spawn=(10,15)
    need(len(actors)==len(POSITIONS) and actors<=mask and stand<=route(mask-actors,spawn)
         and not stand&actors,"Mapped NPCs block access or are off the approved road")
    graphics=out/"Graphics/Characters"
    graphics.mkdir()
    additions={"R5Alder":("81482d","f2d7af","844e46","c59771","543738","cap"),
               "R5Child":("795552","f6d6a6","708e58","cb9e79","534540","cap")}
    need(not ROLES.keys()&additions.keys(),"Sprite template names already used")
    try:
        ROLES.update(additions)
        for eid,(role,(x,y),_) in POSITIONS.items():
            sprite=f"BlueUnovaApprovedR5{eid}"
            page=event_page(sprite=sprite,script=f"BlueUnovaApprovedR5StoryQA.action({eid})")
            page.attrs["@direction_fix"]=True
            apply_event(world,eid,(x,y-1),page,sprite)
            (graphics/(sprite+".png")).write_bytes(walking(role))
    finally:
        for role in additions:
            del ROLES[role]
    trainers=out/"Graphics/Trainers"
    trainers.mkdir()
    for actor,color in (("SARAH","c37579"),("BILLY","708e58")):
        icon=Canvas(160,160,2)
        for x,y,w,h,c in ((27,24,26,40,"534540"),(31,20,18,18,"795552"),
                          (34,30,12,12,"cb9e79"),(27,47,26,22,color)):
            icon.rect(x,y,w,h,c)
        (trainers/("UNOVA_QA_KANTO_"+actor+".png")).write_bytes(icon.png())
    (trainers/"UNOVA_QA_KANTO_ROUTE5_CHEREN.png").write_bytes(portrait("Cheren"))
    back=Canvas(160,160,2)
    for x,y,w,h,c in ((26,28,28,44,"242d43"),(30,16,20,16,"303647"),
                      (28,21,23,11,"444f66"),(35,30,12,6,"b78872"),
                      (26,35,28,19,"316185"),(34,36,12,20,"3c523f"),
                      (37,40,7,14,"5d7b56"),(29,54,23,6,"2d485f"),
                      (48,42,9,11,"ca9d83"),(53,44,5,5,"b85250")):
        back.rect(x,y,w,h,c)
    (trainers/"UNOVA_QA_KANTO_ROUTE5_CHEREN_back.png").write_bytes(back.png())
    encoded=serialize(world,GAME_CLASSES)
    need(loads(encoded)==world and set(world.attrs["@events"])==POSITIONS.keys() and
         not transfers(world),"QA actors did not round trip or registered a transfer")
    name.write_bytes(encoded)
    src=payload()
    (work/"story.rb").write_text(src)
    # Regions mechanics come from the existing campaign; this overlay does
    # not inject them over other regions or manufacture campaign progression.
    stage_script(stock/"Data/Scripts.rxdata",data/"Scripts.rxdata",
                 ((work/"raster.rb").read_text()+"\n"+src).encode())
    stamp={"mapid":4050,"compiled_events":sorted(POSITIONS),"transfers":0,
           "stand":{k:v[1] for k,v in POSITIONS.items()},"requires_existing_Regions_runtime":True,
           "game_executed":False,"campaign_changed":False}
    (work/"story-receipt.json").write_text(json.dumps(stamp,indent=2)+"\n")
    print("UNOVA_ROUTE5_APPROVED_STORY_STATIC_OK",json.dumps(stamp))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("stock","work","archive"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    attach(a.stock,a.work,a.archive)
