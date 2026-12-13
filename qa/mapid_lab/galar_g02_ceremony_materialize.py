"""Build exact approved lobby/arena ceremony candidate and verify distinct R03 Hop data.

Does not install MapInfos, load Game.exe, enable a Taxi ride or unseal Route 3.
"""
import json,os,sys
from pathlib import Path
from hashlib import sha256
import galar_postwick_pilot as ctx
import galar_g02_sonia_native_pages as pages
import galar_g02_six_map_bundle as seams
import galar_g02_motostoke_room_layers as arts
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g02_ceremony_compose import assemble

def hop_pbs():
    paths=Path(__file__).with_name("galar_motostoke_pbs")
    rows={}
    key=None
    for line in (paths/"trainers_galar_post_ceremony_hop.txt").read_text(encoding="utf-8").splitlines():
        line=line.strip()
        if line.startswith("[") and line.endswith("]"):
            key=line[1:-1]
            ctx.check(key not in rows,"duplicate post-ceremony trainer entry")
            rows[key]=[]
        elif line.startswith("Pokemon = "):
            ctx.check(key in rows,"opponent party precedes actor")
            species,level=line.split("=",1)[1].strip().split(",")
            rows[key].append([species,int(level)])
    watch="BLUE_GALAR_MOTOSTOKE_R03_HOP,Hop"
    expected={watch+suffix:[["WOOLOO",11],["ROOKIDEE",12],[starter,14]]
              for suffix,starter in (("","SOBBLE"),(",1","GROOKEY"),(",2","SCORBUNNY"))}
    ctx.check(rows==expected,"post-ceremony Hop was conflated with earlier rival or Budew ally")
    return rows

def stage(inside,seed,proof,out):
    ctx.check(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
           not out.resolve().is_relative_to(ctx.ROOT),"require detached hosted scratch")
    expected=json.loads(proof.read_bytes())
    out.mkdir()
    staged=out/"approved"
    arts.stage(inside,seed,staged)
    result=json.loads((staged/"receipt.json").read_bytes())
    ctx.check(expected==result and result["warps"]==0 and result["events"]==0 and
              result["native"] is False and result["installer"] is False,
              "approved room proof has changed")
    pair={"motostoke_lobby":"lobby","motostoke_arena":"arena"}
    raw={key:(staged/(room+".rxdata")).read_bytes() for key,room in pair.items()}
    role={key:ctx.loads((staged/(room+"-role.rxdata")).read_bytes())[1] for key,room in pair.items()}
    pins={key:result["rooms"][room]["compiled_sha256"] for key,room in pair.items()}
    registered={x["id"] for x in json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"].values()}
    # No native game tree/candidate is touched here; installed-slot evidence
    # must be enumerated independently before a real mount later.
    body,receipt=assemble(ctx=ctx,pages=pages,probe=seams.check_cell,actor_probe=dry_visual_actor,
               raw=raw,roles=role,pins=pins,occupied=set(),reserved=registered,fixed=set(),pbs=set())
    ctx.check(sum(len(entry["events_added"]) for entry in receipt["cohort"].values())==4,
              "wrong detached ceremony events")
    for name,raw in body.items():(out/(name+".rxdata")).write_bytes(raw)
    receipt.update(hop_post_ceremony_variants=len(hop_pbs()),qa_only=True,live_source_registry_changed=False,
                   native=False,installer=False)
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_DETACHED_CEREMONY_AND_POST_CEREMONY_HOP_SOURCE_OK rooms=2 doors=2 actors=2 hop=3 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
