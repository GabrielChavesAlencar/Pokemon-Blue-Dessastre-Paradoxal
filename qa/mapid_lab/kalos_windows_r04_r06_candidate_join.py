"""Fail-closed room for the approved three-route Windows precompile experiment.

Run from the authenticated source verifier on its own branch and Windows Actions
scratch. Never installs, boots, compiles, publishes or updates a user copy.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess

from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from scripts.mapid_windows.deployment import all_parents, need, plain, safe_rel

BRANCH = "refs/heads/qa/mapid-windows-kalos-r04-viola-source"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
INDEX = "abed2b5d5968b21443308daf9e3d00575b5841e294bd9dea0baae5b4479ea15b"
PALETTES = "f4b662f3dbc153209cc0d9efd903ffb003c10e85e934ad99ed7a4b963218197f"
RAW = {
    "5007": "3bff12db15b26790f838e3da68d1a7411301dda142feaa409da5d24021381065",
    "5008": "5a727766949686af4f1c2973f728c9286c579ba44456b50dada4a573f81fbfa6",
    "5022": "ac7a2edc6c19887e3a16f1ebd2133959a0712c26ee0822d27e878330899749ab",
    "5099": "1036b4d4395bcec22c5a98c2f3d7188c85bdb7d1222ab712a2b328aaa76648c2",
    "5106": "72408540f221715e6fac2360877469833ef73a8be4bd0c4c74afaf8f3150f211",
    "5109": "c488d4b1985c6f2a3c2357ff3d9642ffb6e56b87e9817c259cbaac255415ccd7",
    "5110": "d1d32fb10336067a6c5ea7df3758dd2696127f55626cdc2717d5478a65dc7015",
    "5111": "aaa93f60e59ef7edaa223280e8c4c375f46718dec19443360e036120c64421de",
    "5112": "000afde66b33720536a1be302efc07c3cffbae346b1599f164086167b2fe15fc"
}
APPROVED = {
    "Data/Map5008.rxdata": "7cb908e528c1a86559d96dc332c3350fd52a513082b7623f05d5537d4f016d2a",
    "Data/Map5022.rxdata": "66b4bbc73680af943bcdd122c9faaeb8d1da53461fcb644b05ccd8a0bb4a62c1",
    "Data/Map5099.rxdata": "118f609d1f500d65b61846edeb6c910d38dd3f736886664e23d08b06b9b6de17",
    "Data/Map5109.rxdata": "d6eef4acc04bed9046f1730be70b0fd8edc764f041924ec3429b1261414a124f",
    "Data/Map5110.rxdata": "4434bd12335083cfa47e30dcd14430b790f4fc5684baefbfe9e36eee9433a611",
    "Data/Map5111.rxdata": "270817aa6dc66ea3d36162fbd7c4e88bc885c22f5dd6fa0eb7f0950311fbe6c5",
    "Data/Map5106.rxdata": "1281c9e31ff62e29a7cc3d2ded15263431771306f73785b93a297a8a0b829929",
    "Data/Map5112.rxdata": "1ffe7daf3fbabf535c7375e2f3ae72cd97f1c345df89edb64e7349f27bea7b0e",
    "Data/Tilesets.rxdata": "83f977d41e472afe268cd83f8313d97fd7b786204ce8a4f5ea70ffd87f220e12",
}
# Source: exact compressed approved PNGs, Ubuntu 48534849639/job 149111376205.
# Expanded bytes are row-major RGBA (all pixels, including alpha and unused tiles).
APPROVED_RGBA = {
    "Graphics/Tilesets/QA_Kalos_Win_R04_Approved_V2.png": ([256,16096], "5b5a674bd32c54060823de87f4ef2b40d2f68f272c7323834c680598c1627a86"),
    "Graphics/Tilesets/QA_Kalos_Win_R05_Approved_V3.png": ([256,16640], "f736d75d466a67be9cf4930de41839ffca49d3f3e24f4af18622e9e9e0710c25"),
    "Graphics/Tilesets/QA_Kalos_Win_R06_Approved_V1.png": ([256,16096], "d80c915ad4094505ea8855eb936bdaa85fa3269f548da49e0c7b48557c1f37ec"),
}
ATLAS_VERIFY = r'''from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image


def accepted(raw, size, digest):
    with Image.open(BytesIO(raw), formats=("PNG",)) as img:
        if img.size != tuple(size) or img.n_frames != 1:
            raise ValueError("Approved atlas dimensions or frame count changed")
        img.verify()
    with Image.open(BytesIO(raw), formats=("PNG",)) as img:
        rendered = img.convert("RGBA")
    if sha256(rendered.tobytes()).hexdigest() != digest:
        raise ValueError("Approved atlas RGBA digest changed")
    return rendered


def stage(root, pins):
    verified = {}
    for rel, (size, digest) in sorted(pins.items()):
        raw = (root / rel).read_bytes()
        rendered = accepted(raw, size, digest)
        lossless = BytesIO()
        rendered.save(lossless, format="PNG", compress_level=0)
        accepted(lossless.getvalue(), size, digest)
        r, g, b, a = rendered.getpixel((0, 0))
        rendered.putpixel((0, 0), (r, g, b, a ^ 1))
        corrupted = BytesIO()
        rendered.save(corrupted, format="PNG", compress_level=0)
        try:
            accepted(corrupted.getvalue(), size, digest)
        except ValueError as err:
            if str(err) != "Approved atlas RGBA digest changed":
                raise
        else:
            raise ValueError("The verifier admitted a one-pixel alpha mutation")
        verified[rel] = sha256(raw).hexdigest()
    return verified


print(json.dumps(stage(Path(sys.argv[1]), json.loads(sys.argv[2])), sort_keys=True))
'''
# This sequel activates only the structural R04 candidate; no R05/R06 door or palette is installed.
ROUTES = {5109: (31,56,"QA_Kalos_Win_R04_Approved_V2")}
RECEIVERS = [(5008,5109,4), (5099,5109,2)]
GATES = {(5008,5109): b"BlueKalosPostViola.r04_open?"}
APPROVED_RGBA = {rel:value for rel,value in APPROVED_RGBA.items() if "R04_" in rel}

def sha(raw):
    return sha256(raw).hexdigest()

def map_path(mid):
    return f"Data/Map{mid}.rxdata"

def portal(obj, dst):
    found = []
    for eid, event in obj.attrs["@events"].items():
        for page in event.attrs["@pages"]:
            for cmd in page.attrs["@list"]:
                if cmd.attrs["@code"] == 201 and cmd.attrs["@parameters"][1] == dst:
                    found.append((eid,event,page,cmd.attrs["@parameters"]))
    need(len(found)==1, f"Expected one portal to {dst}")
    eid,event,page,args = found[0]
    need(event.attrs["@id"]==eid and page.attrs["@trigger"]==1 and list(args[:2])==[0,dst] and
         args[-1]==0 and args[4] in (2,4,6,8), "Portal no longer uses its fixed touch transfer")
    return found[0]

def passable(obj, table, point):
    x,y=point
    raw=obj.attrs["@data"].data
    d,w,h,z,n=struct.unpack_from("<5i",raw)
    need((d,z,n)==(3,3,3*w*h) and len(raw)==20+2*n and 0<=x<w and 0<=y<h,
         "Portal points outside an intact map")
    tiles=[struct.unpack_from("<H",raw,20+2*(x+w*y+k*w*h))[0] for k in range(3)]
    masks=table[obj.attrs["@tileset_id"]].attrs["@passages"].data
    return any(tiles) and all(t==0 or struct.unpack_from("<H",masks,20+2*t)[0]&15==0 for t in tiles)

def stage(scratch, game, recipe, physical_overrides, head):
    temp=all_parents(Path(os.environ["RUNNER_TEMP"])).resolve(strict=True)
    workspace=all_parents(Path(os.environ["GITHUB_WORKSPACE"])).resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_SHA")==head and
         game.resolve(strict=True).is_relative_to(recipe) and
         recipe.parent.name.startswith("recipe-") and scratch==recipe.parent/"scratch",
         "Not a disposable scoped Windows recipe")
    tool=plain(temp/"kalos-route-python"/"Scripts"/"python.exe").resolve(strict=True)
    kit=all_parents(workspace/"approved-intake").resolve(strict=True)
    driver=plain(kit/"qa/mapid_lab/kalos_windows_r04_r06_candidate_intake.py")
    need(tool==temp/"kalos-route-python"/"Scripts"/"python.exe" and
         kit==workspace/"approved-intake","Unexpected runner tool or source checkout")
    argv=[str(tool),"-E","-B","-u",str(driver),str(scratch),str(recipe/"game"),
          str(recipe/"kalos-provenance"),str(recipe/".blue-work/frlg-source/Essentials FRLG")]
    env=os.environ.copy()
    for k in ("GH_TOKEN","GITHUB_TOKEN"):
        env.pop(k,None)
    # -E isolates the outer installer's PYTHONHOME. The script sets its own source imports.
    subprocess.run(argv,cwd=str(kit),env=env,check=True,timeout=180)
    payload=scratch/"windows-kalos-r04-r06-staged"
    for rel,digest in APPROVED.items():
        need(sha(plain(payload/rel).read_bytes())==digest,
             "An approved detached map or palette changed: "+rel)
    atlas_proof = subprocess.run(
        [str(tool), "-E", "-B", "-u", "-c", ATLAS_VERIFY, str(payload),
         json.dumps(APPROVED_RGBA, sort_keys=True)],
        cwd=str(kit), env=env, stdout=subprocess.PIPE, check=True, timeout=90
    )
    atlas_bytes = json.loads(atlas_proof.stdout)
    need(set(atlas_bytes)==set(APPROVED_RGBA),"Missing approved RGBA proof")
    print("MAPID_WINDOWS_KALOS_EXACT_ATLAS_RGBA_OK "+json.dumps({
        "confirmed_full_atlases": APPROVED_RGBA, "png_sha256": atlas_bytes,
        "lossless_reencode_admitted": True, "one_pixel_alpha_rejected": True,
    }, sort_keys=True), flush=True)
    table=loads(plain(payload/"Data/Tilesets.rxdata").read_bytes())
    receipt=json.loads(plain(scratch/"blue-mapid-ib04k-preflight.json").read_bytes())
    overlay=game/"Data/blue-mapid-ib04k-overlay"
    idx=physical_overrides["Data/MapInfos.rxdata"]
    pal=physical_overrides["Data/Tilesets.rxdata"]
    need(sha(idx)==INDEX and sha(pal)==PALETTES and len(loads(idx))==991 and len(loads(pal))==218,
         "Windows composed registry or palette is not the exact 991-map preimage")
    need(receipt["opening_maps"]==11 and receipt["doors"]==20 and
         set(receipt["maps"])=={map_path(i) for i in range(5000,5011)} and
         sha(plain(overlay/"config.dat").read_bytes())==receipt["config_sha256"],
         "Legacy opening fingerprint changed")
    # Compose the same layer order in the disposable game root, never in LocalAppData.
    source_map = {}
    for mid,digest in RAW.items():
        k=int(mid)
        rel=map_path(k)
        original=physical_overrides.get(rel) or plain(game/rel).read_bytes()
        own=receipt["maps"].get(rel)
        effective=plain(overlay/f"Map{k}.rxdata").read_bytes() if own else original
        need(not own or sha(original)==own["original_sha256"],"Bad base behind the legacy overlay")
        need(sha(effective)==digest,"Receiver or route changed before the join: "+mid)
        source_map[k]=loads(effective)
    need(set(source_map[5008].attrs["@events"])=={1,2,3} and
         all(not source_map[k].attrs["@events"] for k in
             (5022,5099,5106,5112,5109,5110,5111)), "Receiver ownership drift")
    palettes=loads(pal)
    selected={}; art={}
    for mid,(w,h,name) in ROUTES.items():
        obj=loads(plain(payload/map_path(mid)).read_bytes())
        shade=deepcopy(table[obj.attrs["@tileset_id"]])
        need([obj.attrs[k] for k in ("@width","@height")]==[w,h] and
             shade.attrs["@tileset_name"]==name.encode() and
             all(p is None or p.attrs["@tileset_name"]!=name.encode() for p in palettes),
             "Wrong approved route, size or reserved palette")
        slot=len(palettes)
        shade.attrs["@id"]=slot
        obj.attrs["@tileset_id"]=slot
        palettes.append(shade)
        selected[mid]=obj
        rel="Graphics/Tilesets/"+name+".png"
        need(not (game/rel).exists(),"Approved atlas directory is already owned")
        art[rel]=plain(payload/rel).read_bytes()
        need(sha(art[rel])==atlas_bytes[rel],"Atlas changed after full RGBA proof")
    preexisting=loads(pal)
    need(palettes[:218]==preexisting and len(palettes)==219 and
         [selected[i].attrs["@tileset_id"] for i in ROUTES]==[218],
         "Existing region palettes must be unchanged")
    # MapFile marshaling with the exact compiler model, never Ruby-load untrusted sources.
    import sys
    pinned=recipe/"kalos-provenance"
    sys.path[:0]=[str(pinned/"qa/kalos_fossil_windows"),str(pinned/"scripts/regions"),str(pinned)]
    import kalos_opening_bundle as bundle
    need(Path(bundle.__file__).resolve().is_relative_to(pinned),"Kalos provenance import escaped")
    repairs={}; added=[]
    for mid,dst,required_e in RECEIVERS:
        isolated=loads(plain(payload/map_path(mid)).read_bytes())
        obj=repairs.setdefault(mid,deepcopy(source_map[mid]))
        eid,event,page,args=portal(isolated,dst)
        need(required_e is None or eid==required_e,"Wrong approved recipient event number")
        ops=page.attrs["@list"]
        gate=GATES.get((mid,dst))
        need([o.attrs["@code"] for o in ops]==
             ([111,201,0,411,355,0,412,0] if gate else [201,0]) and
             (not gate or ops[0].attrs["@parameters"]==[12,gate]),"Changed approved receiver gate")
        point=(event.attrs["@x"],event.attrs["@y"])
        existing=obj.attrs["@events"]
        need(eid not in existing and all((v.attrs["@x"],v.attrs["@y"])!=point for v in existing.values()),
             "Receiver collides with a current event")
        _,reciprocal,_,the_other=portal(selected[dst],mid)
        other_point=(reciprocal.attrs["@x"],reciprocal.attrs["@y"])
        target=args[2:4]; return_point=the_other[2:4]
        for owner,tiles in ((obj,(point,return_point)),(selected[dst],(other_point,target))):
            need(sum(abs(a-b) for a,b in zip(*tiles))==1 and
                 all(passable(owner,palettes,t) for t in tiles),
                 "Receiver gate or landing is not dry and adjacent on both sides")
        existing[eid]=deepcopy(event)
        added.append({"from":mid,"to":dst,"event":eid,"guard":gate.decode() if gate else None})
    for mid,obj in repairs.items():
        before=source_map[mid]
        audit=deepcopy(obj)
        for row in added:
            if row["from"]==mid:
                del audit.attrs["@events"][row["event"]]
        need(audit==before,"Receiver terrain or saved event identity changed")
    need(set(repairs[5008].attrs["@events"])=={1,2,3,4} and
         len(added)==2,"Legacy Santalune event ownership changed")

    # Validate all bytes before writing anything, and only touch the authenticated scratch game.
    from physical_prologue_native_stage import ELM_META
    physical = {("Data/blue-mapid-elm-metadata.txt" if rel==ELM_META else rel):data
                for rel,data in physical_overrides.items()}
    need(len(physical)==len(physical_overrides) and map_path(1074) in physical,
         "Physical recipe inputs changed or lost the Elm map")
    for rel in (*physical,*art):
        safe_rel(rel)
        target=all_parents(game/rel)
        need(target.resolve().is_relative_to(game) and target.parent.is_dir(),
             "A staged file would leave the disposable recipe")
    legacy={}
    for rel,entry in receipt["maps"].items():
        old=plain(game/rel).read_bytes()
        repl=plain(overlay/Path(rel).name).read_bytes()
        need(not loads(old).attrs["@events"] and
             sha(old)==entry["original_sha256"] and sha(repl)==entry["projected_sha256"],
             "Cannot mirror legacy mount outside exact registered map preimages")
        legacy[rel]=repl
    from qa.mapid_lab.kalos_windows_r04_viola_source import stage_prerequisites
    story, story_proof = stage_prerequisites(scratch, game, pinned, legacy, palettes[:218])
    need(set(story)=={"Data/Map5001.rxdata","Data/Map5004.rxdata","Data/Map5010.rxdata"},
         "Unexpected opening actor owner")
    changes={map_path(mid):serialize(obj,bundle.EVENT_CLASSES)
             for mid,obj in {**selected,**repairs}.items()}
    need(all(loads(blob)=={**selected,**repairs}[int(Path(rel).stem[3:])] for rel,blob in changes.items()),
         "Map layers, events, or routes failed native data round-trip")
    pal_next=serialize(palettes)
    need(loads(pal_next)==palettes,"Palette failed native data round-trip")
    for label,entries in (("physical",physical),("legacy",legacy),
                          ("extension",{**story,**changes,"Data/Tilesets.rxdata":pal_next,**art})):
        for rel,data in entries.items():
            f=plain(game/rel)
            mode="wb" if f.is_file() else "xb"
            with f.open(mode) as out:
                out.write(data)
            need(plain(game/rel).read_bytes()==data,f"{label} readback mismatch: {rel}")
    need(sha(plain(game/"Data/MapInfos.rxdata").read_bytes())==INDEX and
         len(loads(plain(game/"Data/MapInfos.rxdata").read_bytes()))==991 and
         all(plain(game/rel).read_bytes()==val for rel,val in legacy.items() if rel not in changes and rel not in story) and
         all(plain(game/rel).read_bytes()==val for rel,val in physical.items() if rel!="Data/Tilesets.rxdata") and
         {int(p.stem[3:]) for p in (game/"Data").glob("Map*.rxdata") if p.stem[3:].isdecimal()}==set(loads(idx)),
         "Map index or unrelated legacy source changed by extension")
    need(all(sha(plain(game/map_path(mid)).read_bytes())==RAW[str(mid)] for mid in (5022,5106,5110,5111,5112)),
         "Later route or companion changed")
    need(sha(plain(overlay/"config.dat").read_bytes())==receipt["config_sha256"],
         "Original opening mount changed")
    print("MAPID_WINDOWS_KALOS_R04_AUTHENTIC_OPENING_SOURCE_OK "+json.dumps({
        "head":head,"map_ids":991,"routes":list(ROUTES),"append_only_palette_slots":[218],
        "legacy_unchanged_doors":20,"new_receiver_events":added,"story_prerequisites":story_proof,
        "compiled_readiness":False,"later_routes_enabled":False,
        "changed_map_hashes":{rel:sha(data) for rel,data in sorted(changes.items())},
        "candidate_palette_sha256":sha(pal_next),"source_transfers_verified":True,
        "exact_approved_atlases":len(atlas_bytes),"approved_atlas_alpha_negative":True,
        "compiled":False,"native":False,"installed":False,"published":False},sort_keys=True),flush=True)
