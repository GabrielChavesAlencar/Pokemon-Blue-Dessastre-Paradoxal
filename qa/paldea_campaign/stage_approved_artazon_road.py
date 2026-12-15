"""Connect the existing South 3 Canyon route to Artazon and back without new artwork."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_klawf_approach import LAND, SOURCE, ROAD
from stage_approved_opening_art import child, require
from stage_approved_provincial_approaches import shortest

CANYON, ARTAZON = 8014, 8004
ART = "exteriores/06-artazon/mapa.png"
GATES = {
    CANYON: ((60, 18), (61, 18), ARTAZON, (1, 29), 6, "Artazon via South Province Area Three"),
    ARTAZON: ((1, 29), (0, 29), CANYON, (60, 18), 4, "South Province Area Three via Artazon"),
}
TOWN_PATH = {(198, 174, 132), (210, 187, 153), (130, 127, 99), (226, 214, 178)}
RUBY = """
module PaldeaArtazonRoad
  H=PaldeaTreasureHunt
  LINKS={
    8014=>[60,18,6,"Paldea: Artazon via South Province Area Three [QA]"].freeze,
    8004=>[1,29,4,"Paldea: South Province Area Three via Artazon [QA]"].freeze,
  }.freeze

  def self.allow?(id,event)
    row=LINKS[$game_map&.map_id]
    return false unless row && [$game_player.x,$game_player.y,$game_player.direction]==row.first(3) &&
                        H::F.owner?($game_map,event,id,row.last)
    return true if H.briefed?($PokemonGlobal)
    pbMessage("Participe do anúncio da Caça ao Tesouro antes de seguir.")
    false
  end
end
"""


def samples(image, point):
    # Match the independently surveyed 8x8 interior pixel grid.
    x, y = point
    return [image.getpixel((32*x+i,32*y+j)) for i in range(2,31,4) for j in range(2,31,4)]


def road(p):
    r, g, b = p
    return p in ROAD or 170 <= r <= 219 and 23 <= r-g <= 45 and 36 <= g-b <= 55


def stage(base, archive, out):
    base, archive = (p.resolve(strict=True) for p in (base, archive))
    require(not out.exists() and not out.resolve().is_relative_to(base), "Use fresh QA output")
    base_d = json.loads(child(base, "klawf-den-receipt.json").read_bytes())
    base_g = json.loads(child(base, "gym-terrain-receipt.json").read_bytes())
    require(base_d["mapid"] == CANYON and not base_d["campaign_installed"] and
            base_g["portals"] == 0 and not base_g["campaign_installed"], "Expected signed sealed predecessors")
    approved = json.loads(child(archive, "index.json").read_bytes())["maps"]
    require(any(item["mapid"] == ARTAZON and not item["linked"] for item in base_g["maps"]), "Artazon missing")
    compiled = {}
    geometry = {}
    for mid, art, ref_grid, origin, anchor, bounds, min_hits, match, limits in [
        (CANYON, SOURCE, (68, 48), LAND, (41, 17), (38, 60, 16, 21), 34, road, (23, 29)),
        (ARTAZON, ART, (63, 64), (30, 49), (30, 49), (1, 35, 27, 52),
         38, lambda p: p in TOWN_PATH, (49, 57)),
    ]:
        stand, edge, target, land, face, label = GATES[mid]
        im, meta = crop(archive, approved, art)
        im = im.convert("RGB")
        rel = f"Data/Map{mid}.rxdata"
        before = child(base, rel).read_bytes()
        m, (w, h), tiles = read_cells(before)
        old, _, prior = read_cells(before)
        require(tuple(meta["tiles"]) == ref_grid and w >= ref_grid[0] and h >= ref_grid[1],
                "Approved road art changed")
        as_xy = lambda ev: (ev.attrs["@x"], ev.attrs["@y"])
        events = {as_xy(ev) for ev in m.attrs["@events"].values()}
        floor = {(i % w, i // w) for i, x in enumerate(tiles[:w*h]) if x == 385}
        require(edge not in events | floor and anchor in connected(floor-events, origin),
                "An existing gate or road changed")
        edge_score = sum(match(v) for v in samples(im, edge))
        require(edge_score >= (21 if mid == CANYON else 40), "The scripted edge is not a painted exit")
        bx, ex, by, ey = bounds
        dry = {(x,y) for x in range(bx,ex+1) for y in range(by,ey+1)
               if sum(match(c) for c in samples(im,(x,y))) >= min_hits}
        walk = shortest(dry|{anchor}, anchor, stand)
        require(limits[0] <= len(walk) <= limits[1] and not set(walk)&events,
                "Path is blocked or no longer fits the documented corridor")
        expansion = set(walk)-floor
        for x,y in expansion:
            q=y*w+x
            require(tiles[q] == 384 and tiles[q+w*h] == tiles[q+2*w*h] == 0,
                    "A road would overwrite a distinct layer")
            tiles[q]=385
        live = connected((floor|expansion)-events, origin)
        require(stand in live and all(x<ref_grid[0] and y<ref_grid[1] for x,y in live),
                "A town or cave sector would leak across the blocked raster seam")
        page = event_page(warp=(target,*land))
        page.attrs["@list"] = [command(*r) for r in [
             (111,0,[12,b"PaldeaArtazonRoad.allow?(@event_id,get_character(0))"]),
             (201,1,[0,target,*land,face,0]), (412,0,[]), (0,0,[])]]
        eid = actor(m.attrs["@events"], edge, ("Paldea: "+label+" [QA]").encode(), [page])
        m.attrs["@data"] = RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles)) +
                                  struct.pack(f"<{len(tiles)}H",*tiles))
        raw = serialize(m, EVENT_CLASSES)
        check,_,after = read_cells(raw)
        require(check==m and m.attrs["@encounter_list"] == old.attrs["@encounter_list"] and
                all(m.attrs["@events"][i]==ev for i,ev in old.attrs["@events"].items()) and
                {j for j,(v,z) in enumerate(zip(prior,after)) if v!=z} == {y*w+x for x,y in expansion},
                "Changed earlier events, encounters or geometry outside the intended route")
        geometry[mid] = {"event":eid,"stance":stand,"exit":edge,"landing":land,"to":target,
                         "road_steps":len(walk)-1,"collision_tiles":len(expansion),"art_sha256":meta["sha256"]}
        compiled[rel] = raw
    shutil.copytree(base,out)
    for rel,raw in compiled.items():
        (out/rel).write_bytes(raw)
    rb=child(out,"paldea-opening-starter.rb")
    rb.write_text(rb.read_text(encoding="utf-8") + "\n" + RUBY, encoding="utf-8")
    subprocess.run(["ruby", "-c", str(rb)], check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if f"Data/{p.name}" not in compiled), "An unrelated map or shared table changed")
    (out/"artazon-road-receipt.json").write_text(json.dumps({"transfers": geometry,
        "guard": "Treasure Hunt briefing, independent of Klawf and Katy",
        "reference": "https://www.youtube.com/watch?v=rkPoOZ5oYZU",
        "engine_tested": False, "campaign_installed": False}, indent=2)+"\n", encoding="utf-8")
    print("PALDEA_APPROVED_ARTAZON_ROAD_STATIC_OK",len(geometry),
          sum(r["collision_tiles"] for r in geometry.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    stage(args.base,args.archive,args.out)
