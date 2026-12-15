"""Add ordinary walking encounters to the selected signed Kitakami dry prairie only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import loads, serialize, table
from paldea_open_world_encounters import assemble_map
from stage_approved_opening_art import child, require
from stage_approved_savanna_habitat import decode, EDITIONS, DAYPARTS
from survey_apple_reveler_habitat import CONFIG, digest, survey

TILES="Data/Tilesets.rxdata"
REL="Data/blue-paldea-habitat"
FIELDS=("@passages","@priorities","@terrain_tags")
# Ordinary retail Land Prairie entries. Fixed, orchard-only, groups as groups,
# water, forest, crater and rocky pools are not approximated by this patch.
# Each tuple: species, pre min/max, post min/max, day/dusk weights, eligible edition.
ROWS={
  8065:(
    ("BELLSPROUT",11,15,55,59,350,350,None),
    ("SENTRET",11,15,55,60,450,100,None),
    ("SPINARAK",11,15,55,60,300,300,None),
    ("PICHU",11,15,55,60,250,250,None),
    ("POOCHYENA",11,15,55,59,500,500,None),
    ("STARLY",11,15,55,60,400,0,None),
    ("SEWADDLE",11,15,55,59,400,400,None),
    ("FOMANTIS",11,15,55,60,400,400,None),
    ("VOLBEAT",11,15,55,60,0,50,"scarlet"),
    ("VOLBEAT",11,15,55,60,0,300,"violet"),
    ("ILLUMISE",11,15,55,60,0,300,"scarlet"),
    ("ILLUMISE",11,15,55,60,0,50,"violet"),
  ),
  8074:(
    ("SENTRET",13,17,57,61,450,100,None),
    ("HOOTHOOT",13,17,57,61,70,400,None),
    ("SPINARAK",13,16,57,60,300,300,None),
    ("AIPOM",13,16,57,60,300,300,"violet"),
    ("HERACROSS",13,17,57,61,100,100,None),
    ("SWINUB",13,17,57,61,100,400,None),
    ("SEEDOT",13,17,57,61,400,400,None),
    ("RALTS",13,16,57,60,150,150,None),
    ("STARLY",13,17,57,61,400,0,None),
    ("KRICKETOT",13,17,57,61,400,400,None),
    ("KRICKETUNE",13,17,57,61,80,80,None),
    ("PACHIRISU",13,17,57,61,300,300,None),
    ("PETILIL",13,16,57,60,100,100,None),
    ("ROCKRUFF",13,17,57,61,150,150,None),
    ("FOMANTIS",13,16,57,60,400,400,None),
    ("SKWOVET",13,16,57,60,250,250,None),
  ),
}
SOURCES={
  8065:("https://bulbapedia.bulbagarden.net/wiki/Apple_Hills#Pok%C3%A9mon","https://pokeidb.com/location/apple-hills"),
  8074:("https://bulbapedia.bulbagarden.net/wiki/Reveler%27s_Road#Pok%C3%A9mon","https://pokeidb.com/location/revelers-road"),
}
# Seal in a separate review after native SHA and survey are independently observed.
PINS={
    8065: {"native":"eb04cacf0ea8cc322d67ff39718dc4732f2de8a5079c7869bdb4f33077238f8b","tiles":"51f85f1ab546e1e4b06817ce8074143876fe8863e59c340f833e42bcdef24b33","geometry":"311e4d675deedeb9e9467e445de4d30c0fbda785990d912b0e1acaf42370785b","receipts":{"kitakami-final-sign-source.json":"b973c0fd9ed9c27ac77a2312b28dc54c6199ae06379a7cc97a332fee0c3f01ba","kitakami-main-ending-source.json":"cf98cc1737f664d18ac41a23c8a3c97b33801464ccee958209b911a6315cf2c8","kitakami-mask-hunt-source.json":"60aa52218130243d2e409d2a6ac5358aafff84dc1fbad2c502a990af401a07bd","kitakami-signs-source.json":"97ab9a26ad95205a6a0ea349223dc2c7d6eb0dd1c4705049e59fdd144ad1ad9c"},"cells":[[3,25],[4,25],[5,25],[6,25],[7,23],[7,24],[7,25],[8,23],[9,21],[9,22],[9,23],[16,15],[16,16],[16,17],[16,18],[16,19],[16,20],[17,15],[17,18],[20,13],[20,14],[25,19],[25,20],[25,21],[25,22],[25,23],[32,22],[35,20],[18,15],[18,18],[19,15],[19,18],[20,15],[20,18],[21,18],[22,18],[23,18],[23,19],[24,19],[13,20],[29,25],[30,24],[40,18]]},
    8074: {"native":"800121e5e14cb4d5ed583e8ea5b5b31d992ffee564af021395ba0de037d83eff","tiles":"51f85f1ab546e1e4b06817ce8074143876fe8863e59c340f833e42bcdef24b33","geometry":"311e4d675deedeb9e9467e445de4d30c0fbda785990d912b0e1acaf42370785b","receipts":{"kitakami-final-sign-source.json":"b973c0fd9ed9c27ac77a2312b28dc54c6199ae06379a7cc97a332fee0c3f01ba","kitakami-main-ending-source.json":"cf98cc1737f664d18ac41a23c8a3c97b33801464ccee958209b911a6315cf2c8","kitakami-mask-hunt-source.json":"60aa52218130243d2e409d2a6ac5358aafff84dc1fbad2c502a990af401a07bd","kitakami-signs-source.json":"97ab9a26ad95205a6a0ea349223dc2c7d6eb0dd1c4705049e59fdd144ad1ad9c"},"cells":[[19,35],[20,35],[14,37],[15,36],[16,35],[16,36],[25,33]]},
}

def table_for(mid,post):
    def one(ed,when):
        idx=0 if when in ("morning","day") else 1
        rows=[(n,(dl,nl)[idx],pl if post else lo,ph if post else hi)
              for n,lo,hi,pl,ph,dl,nl,v in ROWS[mid] if (v is None or v==ed) and (dl,nl)[idx]]
        require(len({x[0] for x in rows})==len(rows) and all(w%10==0 for _,w,*_ in rows),
                "Retail pool weights are not exactly representable")
        return [(w//10,n,lo,hi) for n,w,lo,hi in rows]
    return {ed:{when:one(ed,when) for when in DAYPARTS} for ed in EDITIONS}

def stage(base,archive,contract,out):
    inputs=[p.resolve(strict=True) for p in (base,archive,contract)]
    base,archive,contract=inputs
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in inputs),"Fresh isolated output required")
    runtime=child(contract,"paldea_habitat_runtime.rb").read_bytes()
    require(digest(runtime)=="dbcb067f209974a1b28ecfa11d41df9dbd9c75b00940ddbb294681520e2b674c"
          and b"@postgame.call == true" in runtime,"Unexpected shared habitat runtime")
    original=child(base,TILES).read_bytes()
    common=loads(original)
    edits=deepcopy(common)
    provider=Path(__file__).parent/"paldea_apple_reveler_habitat.rb"
    outputs={f"{REL}/Runtime.rb":runtime,f"{REL}/KitakamiWayHome.rb":provider.read_bytes()}
    receipts={}
    slots=set()
    manifest={"format":1,"maps":[]}
    require(all(t is None or 241 not in decode(t.attrs["@terrain_tags"]) for t in common),"Shared tag collision")
    for mid,pin in sorted(PINS.items()):
        evidence=survey(base,archive,mid)
        require(evidence["native_sha"]==pin["native"] and evidence["palette_sha"]==pin["tiles"]
              and evidence["geometry_sha"]==pin["geometry"] and evidence["receipt_pins"]==pin["receipts"],
              "Signed Kitakami native preimage changed")
        certified={(x,y) for kind in ("grass","tall_grass","prairie_road") for x,y in evidence["classifications"].get(kind,[])}
        chosen={tuple(p) for p in pin["cells"]}
        require(chosen and chosen==certified,"Habitat at unqualified prairie position")
        require({tuple(p) for p in evidence["actors"]+evidence["stances"]}.isdisjoint(chosen),"Actor or stance entered habitat")
        route=f"Data/Map{mid}.rxdata"
        graphics=f"Graphics/Tilesets/PaldeaApprovedGeometry{mid}.png"
        raw=child(base,route).read_bytes()
        png=child(base,graphics).read_bytes()
        model,(w,h),grid=read_cells(raw)
        slot=model.attrs["@tileset_id"]
        require(evidence["slot"]==slot and slot not in slots and 0<=slot<len(common),"Unexpected local palette owner")
        own=edits[slot]
        require(own.attrs["@id"]==slot and own.attrs["@tileset_name"]==f"PaldeaApprovedGeometry{mid}".encode(),
                "Unexpected palette geometry")
        p,q,t=(decode(own.attrs[k]) for k in FIELDS)
        require(len(p)==len(q)==len(t)==386 and (p[385],q[385],t[385])==(0,0,0),"Changed neutral dry tile")
        for attr,values in zip(FIELDS,(p+[0],q+[0],t+[241])):
            own.attrs[attr]=table(values)
        preserved={(i%w,i//w) for i,v in enumerate(grid[:w*h]) if v==385}-chosen
        mask=["".join("W" if (x,y) in chosen else "." for x in range(w)) for y in range(h)]
        baked,seen=assemble_map(raw,map_id=mid,expected_sha256=pin["native"],mask=mask,reserved=preserved,
            dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[241],land_tag=241,tileset_png=png)
        actual,dims,new=read_cells(baked)
        require(dims==(w,h) and set(seen)==chosen and
                all(v==actual.attrs[k] for k,v in model.attrs.items() if k!="@data")
                and {i for i,(a,b) in enumerate(zip(grid,new)) if a!=b}=={y*w+x for x,y in chosen},
                "Existing geometry, event script, signboard or transfer was rewritten")
        slots.add(slot)
        market={"map_id":mid,"shape":[w,h],"map_sha256":digest(baked),"reserved":sorted(preserved),
          "habitats":[{"method":"land","step_chance":17,"cells":seen,"pools":table_for(mid,False),
                       "postgame_pools":table_for(mid,True)}]}
        manifest["maps"].append(market)
        outputs.update({route:baked,"preimage/"+route:raw,"preimage/"+graphics:png})
        receipts[mid]={**evidence,"slot":slot,"active":seen,"native_neutral_cells":len(preserved),"baked":digest(baked),
                       "source":SOURCES[mid],"retail_scope":"ordinary dry Land Prairie subset, not all local spawns"}
        print("PALDEA_KITAKAMI_PRAIRIE_COMPILED",mid,len(chosen),len(certified),len(preserved),slot)
    require(slots and [i for i,(a,b) in enumerate(zip(common,edits)) if a!=b]==sorted(slots),"Unexpected sibling/root change")
    table_bytes=serialize(edits)
    require(loads(table_bytes)==edits and len(edits)==len(common),"Palette size changed")
    # Assert immutable preservation of the prior two encounter route preimages and this branch's nearby town/Indigo.
    protected={n:digest(child(base,f"Data/Map{n}.rxdata").read_bytes()) for n in (8063,8066,8069,8073,8075,8083)}
    require(protected[8066]=="01a05f3f607d82c39dc89d09f391ebd11644471cea3eb94d81ae672927b74a2a" and
            protected[8069]=="7869e5720ce285cd83691e5cd271183fa5f8302305920c8c3379737ae51d5242",
            "An already authored Wistful/Paradise map no longer has its exact preimage")
    outputs.update({TILES:table_bytes,"preimage/"+TILES:original,
       f"{REL}/KitakamiPrairie8065_8074.json":(json.dumps(manifest,indent=2)+"\n").encode(),
       "kitakami-apple-reveler-habitat-source.json":(json.dumps({"maps":receipts,"protected_maps":protected,
           "table_length":len(edits),"new_passable_cells":0,"expected_postgame_provider":
           "PaldeaKitakamiSigns::G.base_ending?($PokemonGlobal) == true",
           "engine_tested":False,"campaign_installed":False},indent=2)+"\n").encode()})
    for path,data in outputs.items():
        target=out/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","contract","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.contract,a.out)
