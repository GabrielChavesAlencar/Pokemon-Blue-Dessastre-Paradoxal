
"""Connect the two physical approach routes to Legends trial footprints, source only."""
import argparse,json,shutil,subprocess
from pathlib import Path

from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from build_johto_events import event_page
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require
from stage_approved_legends_trail import NativeMap, LAKE_LAND, neighbors, signed

ART={
 8005:"exteriores/10-levincia/mapa.png",
 8023:"exteriores/21-paldea-east-area-3/mapa.png",
 8009:"exteriores/09-medali/mapa.png",
 8036:"exteriores/38-lago-casseroya/mapa.png",
}
TAGS={
 "levincia_to_east":"Levincia: saída norte para Província Leste 3",
 "east_to_levincia":"Província Leste 3: saída para Levincia",
 "medali_to_lake":"Medali: trilha norte para Lago Casseroya",
 "lake_to_medali":"Lago Casseroya: trilha sul para Medali",
}
PAVEMENT={(200,212,194),(117,136,132),(206,220,206),(225,232,230),(120,144,127),
          (123,150,136),(158,183,193),(106,156,175),(216,211,197),(237,228,206)}
MEDALI={(201,173,129),(226,214,178),(213,191,147),(129,126,101)}
EAST={(203,176,132),(145,125,88),(181,155,104)}
CANSURF=386

def certify(native,img,anchor,scope,guard_positions,goal,faces,palette,t=40,exclude=()):
    blocked=native.occupied | set(guard_positions) | set(exclude)
    additions=signed(img,scope,palette,t)
    options=(native.floor|additions)-blocked
    require(anchor in options,"Existing walkable anchor is absent")
    space=connected(options,anchor)
    w,h=img.width//32,img.height//32
    for p in sorted(faces,key=lambda p:(abs(p[0]-goal[0])+abs(p[1]-goal[1]),p[1],p[0])):
        if p not in additions or p in blocked:continue
        backed=connected(options-{p},anchor)
        choices=[s for s in neighbors(p) if s in backed and 0<s[0]<w-1 and 0<s[1]<h-1]
        if not choices:continue
        # Mount only the shortest, certified connection to a point on the approved road.
        start=choices[0]
        visited={start:None}
        todo=[start]
        for q in todo:
            if q==anchor:break
            for n in neighbors(q):
                if n not in visited and n in backed:visited[n]=q;todo.append(n)
        require(anchor in visited,"Missing approved road")
        road={start}
        z=anchor
        while z!=start:
            road.add(z)
            z=visited[z]
        require(not road & blocked and road<=options,"Route cannot impinge on prior events")
        native.paint(road-native.floor,385)
        require((set(native.touched)&set(exclude)).isdisjoint(road),"Road bypasses a gated court")
        return p,start,len(road)
    raise ValueError(f"No physical transfer near {goal} on Map{native.mid}; reached bounds "
                     f"{min(x for x,y in space)}..{max(x for x,y in space)}, "
                     f"{min(y for x,y in space)}..{max(y for x,y in space)}, goal cert={goal in additions}")

def edge(game,key,pair,other):
    p,s,_=pair
    dst,_,_ = other
    direction={(0,1):8,(0,-1):2,(1,0):4,(-1,0):6}[(other[2][0]-other[1][0],other[2][1]-other[1][1])]
    page=event_page(warp=(dst,*other[1]))
    source="PaldeaLegendsIngress.allow?(@event_id,get_character(0),:"+key+")"
    page.attrs["@list"]=[command(*z) for z in [
        (111,0,[12,source.encode()]),(201,1,[0,dst,*other[1],direction,0]),(412,0,[]),(0,0,[])]]
    require(page.attrs["@trigger"]==0 and p not in game.occupied,"An existing actor or interaction would be replaced")
    name=("Paldea: "+TAGS[key]+" [QA]")
    eid=actor(game.events,p,name.encode(),[page])
    return {"key":key,"mapid":game.mid,"event":eid,"name":name,"actor":p,"stand":s,
            "arrival_map":dst,"arrival":other[1],"walk_tiles":pair[2]}

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Legends route output")
    previous=json.loads(child(base,"legends-trail-story-receipt.json").read_bytes())
    require(len(previous["events"])==27 and not previous["campaign_installed"],"Missing both linked local Titan trials")
    require(child(base,"medali-larry-receipt.json").is_file(),"Need a real Medali pavement from the gym stage")
    inventory=json.loads(child(archive,"index.json").read_bytes())["maps"]
    maps={mid:NativeMap(base,mid) for mid in ART}
    im={}
    for mid,rel in ART.items():
        png,meta=crop(archive,inventory,rel)
        im[mid]=png.convert("RGB")
        require(png.width//32<=maps[mid].w and png.height//32<=maps[mid].h,"Artwork grid map owner changed")
    reserved={mid:{tuple(row[7:9]) for row in previous["events"] if row[2]==mid} for mid in maps}
    # No new shortcut into Iono's court or its marked return portal. The outer
    # boardwalk uses a different approved painting palette from the contest pitch.
    pitch={(x,y) for x in range(39,49) for y in range(38,46)}
    court=pitch | {n for p in pitch for n in neighbors(p)}
    # These physical candidates are never picked from the facade or water.
    specs={
      "levincia_to_east":(8005,(28,91),(32,0,57,65),(46,0),
            {(x,0) for x in range(44,48)},lambda *p:p in PAVEMENT,38,court),
      "east_to_levincia":(8023,(48,37),(47,24,76,45),(72,45),
            {(x,y) for x in range(69,75) for y in range(42,46)},lambda r,g,b:(r,g,b) in EAST or
            (203<=r<=213 and r-g==30 and g-b==53),40,()),
      "medali_to_lake":(8009,(29,46),(25,12,56,45),(56,13),
            {(56,y) for y in range(12,17)},lambda *p:p in MEDALI,39,()),
      "lake_to_medali":(8036,(41,50),(40,49,55,57),(44,57),
            {(x,57) for x in range(42,54)},lambda *p:p in LAKE_LAND or p==(178,160,128),40,()),
    }
    ends={}
    for key,(mid,anchor,scope,goal,faces,palette,t,exclude) in specs.items():
        g=maps[mid]
        p,s,n=certify(g,im[mid],anchor,scope,reserved[mid],goal,faces,palette,t,exclude)
        require(g.cells[s[0]+s[1]*g.w]==385 and g.cells[p[0]+p[1]*g.w]!=CANSURF,
                "Either arrival is not walking ground")
        ends[key]=(mid,s,p)
        specs[key]=(mid,(p,s,n))
    linked=[]
    for a,b in [("levincia_to_east","east_to_levincia"),("medali_to_lake","lake_to_medali")]:
        for key,target in [(a,b),(b,a)]:
            mid,pair=specs[key]
            linked.append(edge(maps[mid],key,pair,ends[target]))
    require(len(linked)==4,"Missing reciprocal transfers")
    shutil.copytree(base,out)
    for game in maps.values():game.write(out)
    routes="{\n"+",\n".join(
      f":{r['key']}=>[{r['mapid']},{r['event']},{json.dumps(r['name'],ensure_ascii=False)},{list(r['actor'])},{list(r['stand'])}]"
      for r in linked)+"\n}.freeze"
    code="""
module PaldeaLegendsIngress
  ROUTES = __ROUTES__
  def self.allow?(event_id,event,key)
    route=ROUTES[key]
    return false unless route && $game_map && $game_player && event
    mid,eid,name,actor,stance=route
    return false unless $game_map.map_id==mid && event_id==eid &&
      PaldeaTreasureHunt::F.owner?($game_map,event,eid,name) &&
      [event.x,event.y]==actor && [$game_player.x,$game_player.y]==stance
    facing={[1,0]=>6,[-1,0]=>4,[0,1]=>2,[0,-1]=>8}[[actor[0]-stance[0],actor[1]-stance[1]]]
    return false unless $game_player.direction==facing
    return true if [:east_to_levincia,:lake_to_medali].include?(key)
    PaldeaTreasureHunt.briefed?($PokemonGlobal)
  end
end
    """.replace("__ROUTES__",routes)
    rb=child(out,"paldea-opening-starter.rb")
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+code,encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}" not in {g.path for g in maps.values()}),"Unrelated region changed")
    (out/"legends-trail-ingress-receipt.json").write_text(json.dumps({
      "in_scope":linked,"native_gameplay_tested":False,"campaign_installed":False},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PALDEA_LEGENDS_INGRESS_STATIC_OK",len(linked))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    stage(**vars(p.parse_args()))
