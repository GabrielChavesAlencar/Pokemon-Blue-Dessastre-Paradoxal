"""Compose the two authenticated Verdant surfaces into one sealed 6032 candidate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from al00_baseline import LAB, check, require


def compose(reference, frlg, *, native_payload=False):
    sys.path.insert(0, str(reference.resolve(strict=True)))
    import alola_verdant_trial_gallery as gallery
    import alola_verdant_totem_den as arena

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    check(read(LAB / "alola_lab_candidate.json"), read(LAB / "extended_registry.json"))
    require((gallery.MID, gallery.KEY) == (6032, "alola:usum:verdant_cavern"),
            "Verdant reference changed")
    tables = gallery.verified_native_tables(frlg)
    doc = read(gallery.LAYOUT)
    rows = arena.write_terrain()
    gal = gallery.compile_preview(doc, tables)
    tot = arena.receipt(rows, tables)
    require(gal["sha256"] == arena.PRECEDING_DIGEST and tot["gallery_preserved"] is True,
            "verified component mismatch")
    gc, gf, _, _ = gallery.geometry(doc)
    ac, af, _, _, _ = arena.read_geometry(rows)
    gw, gh = gallery.SIZE
    aw, ah = arena.SIZE
    edge = tuple(gallery.CAPS["totem_den"]["edge"])
    dx = edge[0] - arena.RETURN[0]
    require(edge[1] == 0 and arena.RETURN[1] == ah - 1 and
            dx > 0 and dx + aw < gw, "components cannot be aligned without cropping")
    width, height = gw, ah + gh
    wall, floor = gallery.TILES["B"], gallery.TILES["."]
    first = [wall] * (width * height)
    for y in range(ah):
        first[y*width+dx:y*width+dx+aw] = ac[y*aw:(y+1)*aw]
    for y in range(gh):
        first[(ah+y)*width:(ah+y+1)*width] = gc[y*gw:(y+1)*gw]

    join = {(edge[0],ah-1), (edge[0],ah)}
    for x, y in join:
        require(first[y*width+x] == wall, "expected both internal caps still sealed")
        first[y*width+x] = floor
    cells = first + [0] * (2 * width * height)
    dry = {(x,ah+y) for x,y in gf} | {(dx+x,y) for x,y in af} | join
    outer = {(x,y) for x in range(width) for y in range(height)
             if x in (0,width-1) or y in (0,height-1)}
    ports = {(x,ah+y) for x,y in [gallery.CAPS["route_2"]["edge"]]}
    require(all(first[y*width+x] == wall for x,y in outer | ports), "external cap opened")
    passages, priority, tags = tables
    require(all((passages[i],priority[i],tags[i]) == gallery.ROLES[i] for i in set(first)),
            "unexpected collision signature")
    require(gallery.dry_cells(width,height,cells,passages) == dry,
            "compiled collisions differ from the composed floor")

    first_x, first_y = gallery.CAPS["route_2"]["approach"]
    entry = (first_x, first_y+ah)
    gx, gy = arena.INTERACT
    totem = (gx+dx,gy)
    marks = {k:(x,y+ah) for k,(x,y) in gallery.LANDMARKS.items()}
    sequence = [entry,*[marks[k] for k in ("ilima_forecourt","den_first","den_second",
                                           "team_skull_space","den_final")],totem,entry]
    try_path = gallery.distances(entry,dry)
    require(set(try_path) == dry and all(v in try_path for v in sequence),
            "unreachable trial milestone")
    for cap in join:
        require(totem not in gallery.distances(entry,dry-{cap}), "seam has a bypass")
    legs = [gallery.distances(a,dry)[b] for a,b in zip(sequence,sequence[1:])]
    require(all(step > 0 for step in legs), "overlaid milestones")
    raw = gallery.map_bytes(width,height,cells,6)
    m = gallery.loads(raw)
    a = m.attrs
    require(m.name == "RPG::Map" and (a["@width"],a["@height"]) == (width,height) and
            a["@tileset_id"] == 6 and gallery.table_values(a["@data"])[1] == tuple(cells) and
            not a["@events"] and not a["@encounter_list"] and
            not a["@autoplay_bgm"] and not a["@autoplay_bgs"], "serialization introduced side effects")
    report = {"reference_id":6032,"size":[width,height],"palette_cells":width*height,
            "dry_cells":len(dry),"internal_seam_cells":len(join),
            "leg_lengths":legs,"itinerary_steps":sum(legs),"closed_external_ports":True,
            "sha256":sha256(raw).hexdigest(),"events":0,"map_ids_allocated":0,
            "files_written":0,"native":False,"installed":False}
    if native_payload:
        return report, cells, dry, sequence, join, gallery
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference",type=Path,required=True)
    parser.add_argument("--frlg",type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(compose(args.reference,args.frlg),sort_keys=True))
    print("ALOLA_AL01AV_VERDANT_COMPOSED_SOURCE_OK")
