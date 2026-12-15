"""Stage signed ordinary-ground wild encounters on two Kitakami maps."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from paldea_open_world_encounters import assemble_map
from stage_approved_coastal_habitats import unpack_table
from stage_approved_opening_art import require

INPUT = "5502c6834c462b97ad88d51ef6d1d1ee208f0475b9e0c01973eacd6479bba486"
SEALED={
  "Data/Map8066.rxdata":"01a05f3f607d82c39dc89d09f391ebd11644471cea3eb94d81ae672927b74a2a",
  "Data/Map8069.rxdata":"7869e5720ce285cd83691e5cd271183fa5f8302305920c8c3379737ae51d5242",
  "Data/Tilesets.rxdata":"51f85f1ab546e1e4b06817ce8074143876fe8863e59c340f833e42bcdef24b33",
  "Graphics/Tilesets/PaldeaApprovedGeometry8066.png":"311e4d675deedeb9e9467e445de4d30c0fbda785990d912b0e1acaf42370785b",
  "Graphics/Tilesets/PaldeaApprovedGeometry8069.png":"311e4d675deedeb9e9467e445de4d30c0fbda785990d912b0e1acaf42370785b",
  "kitakami-mask-hunt-source.json":"797b61934e7294cfbee4d0a542dda5c20fe8efbb6e9f77f290271828bc266cc2",
}
TILES="Data/Tilesets.rxdata"
PLAN="Data/blue-paldea-habitat/KitakamiWest.json"
WISTFUL=((10,"PIKACHU"),(10,"MIGHTYENA"),(30,"RALTS"),(7,"MUNCHLAX"),(10,"PETILIL"),
         (40,"MIENFOO"),(50,"GRUBBIN"),(25,"SKWOVET"))
PARADISE=((4,"SANDSHREW",19,22),(1,"SANDSLASH",22,22),(6,"GEODUDE",19,22),(4,"NOSEPASS",19,22),
          (8,"SPOINK",19,22),(4,"MUDBRAY",19,22),(1,"ORTHWORM",19,22))
SPECS = {
    8066:("wistful_fields","48",{"dry_grass":55,"dry_road":47},
          [(w,s,18,21) for w,s in WISTFUL],[(w,s,60,63) for w,s in WISTFUL],
          "https://bulbapedia.bulbagarden.net/wiki/Wistful_Fields#Pok%C3%A9mon"),
    8069:("paradise_barrens","51",{"dry_rock":37},list(PARADISE),None,
          "https://bulbapedia.bulbagarden.net/wiki/Paradise_Barrens#Pok%C3%A9mon")
}

def pools(rows):
    return {version:{time:rows for time in ("morning","day","evening","night")}
            for version in ("scarlet","violet")}

def stage(archive,terrain_tag,out):
    require(archive.is_file() and archive.stat().st_size<=100_000 and
            sha256(archive.read_bytes()).hexdigest()==INPUT,"Unexpected Kitakami artifact")
    require(not out.exists(),"Use a fresh QA output")
    require(type(terrain_tag) is int and 1<=terrain_tag<=255,"Invalid terrain")
    raw={}
    with ZipFile(archive) as z:
        files=[i for i in z.infolist() if not i.is_dir()]
        require(len(files)==len(SEALED)+1 and {i.filename for i in files}==set(SEALED)|{"SHA256SUMS.txt"} and
                all(i.file_size<3_000_000 for i in files),"Unexpected Kitakami artifact members")
        for path,digest in SEALED.items():
            raw[path]=z.read(path)
            require(sha256(raw[path]).hexdigest()==digest,"Kitakami input changed: "+path)
    native=json.loads(raw["kitakami-mask-hunt-source.json"])
    require(not native["campaign_installed"] and native["native_boss_wins"],"Unexpected story stage")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    original=loads(raw[TILES])
    require(all(not t or terrain_tag not in unpack_table(t.attrs["@terrain_tags"]) for t in original),
            "Reserved terrain is already used by another map")
    tiles=deepcopy(original)
    slots=set()
    outputs={}
    plan={"format":1,"maps":[]}
    contract={}
    for mid,(owner,art,kinds,pre,post,url) in SPECS.items():
        require([name for name,obj in registry.items() if obj["id"]==mid]==["paldea:sv:"+owner] and
                registry["paldea:sv:"+owner]["owner"]=="paldea","Kitakami MapID owner changed")
        rel=f"Data/Map{mid}.rxdata"
        source=native["maps"][str(mid)]
        require({"added","exclude","classifications","dry_habitat_candidate_cells"}<=set(source) and
                source.get("map_sha256",SEALED[rel])==SEALED[rel],
                "Expected signed post-hunt classifications and unchanged map bytes")
        label=f"PaldeaApprovedGeometry{mid}"
        graphic=raw["Graphics/Tilesets/"+label+".png"]
        obj,(w,h),cells=read_cells(raw[rel])
        slot=obj.attrs["@tileset_id"]
        require(slot not in slots and tiles[slot].attrs["@id"]==slot and
                tiles[slot].attrs["@tileset_name"]==label.encode(),"Unexpected shared Kitakami palette")
        slots.add(slot)
        touched=[p for key in kinds for p in source["classifications"][key]]
        active={tuple(p) for p in touched}
        original_events={(v.attrs["@x"],v.attrs["@y"]) for v in obj.attrs["@events"].values()}
        reserved=set(map(tuple,source["exclude"]))|original_events
        require(all(len(source["classifications"][k])==n for k,n in kinds.items()) and
                len(touched)==len(active)==sum(kinds.values()) and
                active<=set(map(tuple,source["dry_habitat_candidate_cells"])) and
                all(abs(x-u)+abs(y-v)>=2 for x,y in active for u,v in reserved),
                "The authored encounter cells overlap a route or changed count")
        mask=["".join("W" if (x,y) in active else "." for x in range(w)) for y in range(h)]
        key=("@passages","@priorities","@terrain_tags")
        p,q,t=(unpack_table(tiles[slot].attrs[k]) for k in key)
        require(len(p)==len(q)==len(t)==386,"Kitakami native palette already extended")
        p.append(0);q.append(0);t.append(terrain_tag)
        for k,a in zip(key,(p,q,t)): tiles[slot].attrs[k]=table(a)
        output,chosen=assemble_map(raw[rel],map_id=mid,expected_sha256=SEALED[rel],
            mask=mask,reserved=reserved,dry_floor=385,wilderness=386,passages=p,priorities=q,
            terrain_tags=t,land_tag=terrain_tag,tileset_png=graphic)
        require(set(chosen)==active,"Unexpected Kitakami tiles tagged")
        outputs[rel]=output
        item={"method":"land","step_chance":14,"cells":chosen,"pools":pools(pre)}
        if post:
            item["postgame_pools"]=pools(post)
        plan["maps"].append({"map_id":mid,"shape":[w,h],"map_sha256":sha256(output).hexdigest(),
                             "reserved":sorted(reserved),"habitats":[item]})
        contract[mid]={"art_id":art,"source":url,"cells":kinds,"step_chance":14,"postgame_levels_verified":bool(post)}
    require(all(v==original[i] for i,v in enumerate(tiles) if i not in slots),"Unowned Kitakami tileset changed")
    outputs[TILES]=serialize(tiles)
    require(loads(outputs[TILES])==tiles,"Kitakami tilesets did not round-trip")
    outputs[PLAN]=(json.dumps(plan,indent=2)+"\n").encode()
    outputs["Data/blue-paldea-habitat/Runtime.rb"]=Path(__file__).with_name("paldea_habitat_runtime.rb").read_bytes()
    for key,blob in outputs.items():
        target=out/key
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(blob)
    report={"qa_stage_only":True,"note":"Partial authentic pools; no water or time-gated rows in this slice.",
            "terrain":terrain_tag,"scopes":contract,"files":{k:sha256(b).hexdigest() for k,b in outputs.items()}}
    (out/"kitakami-west-habitat-receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("PALDEA_KITAKAMI_WEST_WILD_STATIC_OK",*(f"{m}:{sum(r['cells'].values())}" for m,r in contract.items()))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path)
    ap.add_argument("tag",type=int)
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    stage(a.archive,a.tag,a.out)
