"""Mount the exact five approved story page formats; prove the first two live.

Uses the accepted Wedgehurst/Galar native candidate and the same isolated
profile. Only the early tutorial/balls and the Magnolia conversation/heal
are active. No claimant, battle result, gift flag or user save is forged.
"""
from contextlib import contextmanager
import importlib
import inspect
import json
import os
from pathlib import Path
import sys

import galar_g02_windows_native_magnolia as base
R=base.ROOT
MARKER="MAPID_GALAR_G02_NATIVE_ROUTE02_LEON_MAGNOLIA_PREFIX_OK"
ART=R/"approved_r02_story_pages"
REV="c511d7a58ed5ada5c8dca2eae3ec1f1cf43b053b"
FILES=R/"qa/mapid_lab"
OLD_ASSEMBLE=base.assemble
OLD_OVERLAY=base.overlay
OLD_EXTEND=base.extend_native_candidate
OLD_PATCH=base.patch_native_files
OLD_NATIVE_RESUME=base.OLD_RESUME
proof=None
z=base.z
check=base.check
sha=base.sha

def builder(root):
    # Reuse the just-authenticated compiled geometry in this process. Only
    # replace the single CLI entry seam, not the exact verified author().
    path=ART/"qa/mapid_lab/galar_g02_route02_story_pages.py"
    raw=path.read_text(encoding="utf8")
    raw=z.once(raw,'    src.stage(outside,inside,archive,out)\n    receipt=json.loads((out/"receipt.json").read_bytes())',
               '    src.stage(outside,inside,archive,out)\n    author(out)\n\ndef author(out):\n    receipt=json.loads((out/"receipt.json").read_bytes())')
    defs={"__name__":"galar_r02_verified_story_author","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),defs)
    defs["author"](root)
    doc=json.loads((root/"r02-story-pages-receipt.json").read_bytes())
    check(doc==proof and doc["runtime"] is False and doc["mounted"] is False and doc["installer"] is False,
          "authored map contacts differ from exact accepted story model")
    return doc

def extend(game,profile,changed,added,manifest):
    changed,added,manifest=OLD_EXTEND(game,profile,changed,added,manifest)
    qa=importlib.import_module("galar_g02_sonia_native_pages")
    root=profile/"g02-approved-six"
    story=builder(root)
    schema=("id","size","sha256")
    def plane(data):return {k:v for k,v in data.attrs.items() if k not in ("@tileset_id","@events")}
    names={
      "leon_tutorial":"NPC_SWSH_Leon","star":"NPC_SWSH_Leon",
      "magnolia_chat":"trainer_BLUE_GALAR_MAGNOLIA_QA","band":"trainer_BLUE_GALAR_MAGNOLIA_QA",
      "hop_outdoors":"trainer_BLUE_GALAR_HOP_QA"
    }
    # The room uses an original neutral QA sprite, not falsely identified
    # as source-original Magnolia. No rendering changes leave the runner.
    borrowed=game/"Graphics/Characters/trainer_BLUE_GALAR_SONIA_QA.png"
    added[game/"Graphics/Characters/trainer_BLUE_GALAR_MAGNOLIA_QA.png"]=added[borrowed]
    for label,tag,id_ in (("r02","route2",7012),("magnolia","magnolia",7025)):
        target=game/"Data"/f"Map{id_}.rxdata"
        original=base.loads(added[target])
        authored=base.loads((root/(tag+".story-draft.rxdata")).read_bytes())
        check(plane(original)==plane(authored),"map plane changed while binding story rows")
        old=original.attrs["@events"]
        new={}
        for key,row in story["bindings"].items():
            if row["map"]!=id_: continue
            eid=row["id"]
            event=authored.attrs["@events"][eid]
            check(eid not in old and len(event.attrs["@pages"])==1,"story Action event collision")
            page=event.attrs["@pages"][0]
            page.attrs["@graphic"].attrs["@character_name"]=names[key].encode()
            line=("c=defined?(BlueGalarG02NativeStory) && BlueGalarG02NativeStory; "
                  "c.action!(:%s,self) if c"%key).encode()
            page.attrs["@list"][0].attrs["@parameters"]=[line]
            new[eid]=event
        added[target]=qa.mount_only_pages(added[target],new)
        manifest["maps"][label]["sha256"]=sha(added[target])
    # Re-sign the complete native map/tile profile with only these additional
    # post-compiler event rows. Never use a detached catalogue's numeric role.
    mk=lambda h,fields:[[k,*[v[f] for f in fields]] for k,v in sorted(h.items())]
    seal=["galar.wedgehurst.center-route2-magnolia.v1",mk(manifest["maps"],schema),
          mk(manifest["transitions"],("depart","arrive","facing","contact")),list(sorted(manifest["actors"].items())),
          35,manifest["regional_list_digest"]]
    manifest["contract_digest"]=sha(base.packed(seal))
    keys=("catalog_digest","regional_list_digest","stock_dex_digest","file_a_digest","contract_digest")
    added[profile/"g02-manifest.sha"]=("\n".join(
       [manifest["maps"][x]["sha256"] for x in ("r01","town","lab","center","r02","magnolia")]+[manifest[k] for k in keys])+"\n").encode()
    lines=[]
    for role,row in sorted(story["bindings"].items()):
        digest=manifest["maps"]["r02" if row["map"]==7012 else "magnolia"]["sha256"]
        lines.append([role,row["id"],row["map"],*row["xy"],*row["approach"],row["direction"],digest])
    added[profile/"g02-story-caps.tsv"]=("\n".join("\t".join(map(str,x)) for x in lines)+"\n").encode()
    payload="galar:route2:story:v1\n"+"\n".join(",".join(map(str,[r[0],r[2],r[1],*r[3:]])) for r in lines)
    added[profile/"g02-story-revision.sha"]=(sha(payload.encode())+"\n").encode()
    return changed,added,manifest

@contextmanager
def patch(game,profile,staged):
    with OLD_PATCH(game,profile,staged) as env:
        f=profile/"g02-story-caps.tsv"
        seal=profile/"g02-story-revision.sha"
        yield dict(env,BLUE_GALAR_G02_STORY_MANIFEST=sha(f.read_bytes()),
                       BLUE_GALAR_G02_STORY_REVISION=seal.read_text(encoding="ascii").strip())

def assemble(path):
    raw=OLD_ASSEMBLE(path).decode("utf8")
    raw=z.once(raw,'    (@maps.keys-[:r01,:town,:lab]).each do |role|',"""
    BlueGalarG02NativeStory.descriptor(profile).each do |key,r|
      role=r[:map]==7012 ? :r02 : :magnolia
      @event_info.fetch(role)[r[:id]]=[*r[:xy],BlueGalarRoute2Story::SCENE.fetch(key)[1],BlueGalarG02NativeStory.asset(key)]
    end
    (@maps.keys-[:r01,:town,:lab]).each do |role|""")
    raw=z.once(raw,'    c,dex=BlueGalarG02NativeSonia.setup(@profile)',
       '    c,dex=BlueGalarG02NativeSonia.setup(@profile)\n    BlueGalarG02NativeStory.open(c,@profile)')
    raw=z.once(raw,'    path=g02_local_path([42,12])',
       '    g02_story_leon\n    g02_walk(8,40)\n    path=g02_local_path([42,12])')
    raw=z.once(raw,'    g02_native_action(7254,[7025,11,16],2,[7012,42,12])',
       '    g02_story_magnolia\n    g02_native_action(7254,[7025,11,16],2,[7012,42,12])')
    raw=z.once(raw,'\\\"sonia_native\\\":#{@g02_sonia_native==true},',
        '\\\"sonia_native\\\":#{@g02_sonia_native==true},\\\"story_prefix_native\\\":#{@g02_story_prefix_native==true},')
    raw=z.once(raw,'w.writes.empty? && $bag.quantity(:POKEBALL)==ball_count,',
       'w.writes.empty? && @g02_story_prefix_native && $bag.quantity(:POKEBALL)==ball_count+20,')
    story=(ART/"scripts/regions/GalarRoute2Story.rb").read_text(encoding="utf8")
    story=z.once(story,"  REVISION_PINS={}.freeze",
       '  REVISION_PINS = (ENV["BLUE_GALAR_G02_STORY_REVISION"] ? {ENV.fetch("BLUE_GALAR_G02_STORY_REVISION")=>ENV.fetch("BLUE_GALAR_G02_STORY_REVISION")} : {}).freeze')
    story=z.once(story,'      require "digest"\n',"")
    story=z.once(story,'Digest::SHA256.hexdigest("galar:route2:story:v1\\n"+rows.join("\\n"))',
       'BlueGalarG01Y.sha256("galar:route2:story:v1\\n"+rows.join("\\n"))')
    adapter=(FILES/"galar_g02_native_story_prefix.rb").read_text(encoding="utf8")
    return (raw+"\n"+story+"\n"+adapter).encode()

def overlay(source):
    x=OLD_OVERLAY(source)
    return z.once(x,'"schema":"galar-g02-native-magnolia-contacts-v1"',
       '"schema":"galar-g02-native-route02-leon-magnolia-prefix-v1","native_early_leon_lesson":"dialogue","native_leon_20_once":True,"magnolia_native_heal":True,"later_story_active":False')

def native_resume(game,profile,compile_pid,warm_pid,exe,staged):
    source=inspect.getsource(OLD_NATIVE_RESUME)
    source=z.once(source,'r["balls"]==proof["balls_before"]+5',
        'r.get("story_prefix_native") is True and r["balls"]==proof["balls_before"]+25')
    namespace=dict(vars(z))
    exec(compile(source,"galar-r02-same-stock-resume-with-authored-Leon-award","exec"),namespace)
    return namespace["y_resume"](game,profile,compile_pid,warm_pid,exe,staged)

def main(argv):
    global proof
    base.checked_repo(ART,REV)
    source=Path(os.environ["RUNNER_TEMP"])
    proof=json.loads((source/"g02-story-pages/r02-story-pages-receipt.json").read_bytes())
    native=json.loads((source/"g02-magnolia-receipt/blue-galar-g02-magnolia-proof.json").read_bytes())
    check(native.get("commit")=="8da5cd5da9a51c8d9652a7032803cb870b7eccf5" and
        native.get("native_center_hop_route2_magnolia_roundtrip") is True and
        native.get("base_restored") is True and native.get("installer") is False,"native room prerequisite failed")
    check(len(proof.get("bindings",{}))==5,"signed story intent not present")
    base.extend_native_candidate,base.patch_native_files,base.assemble,base.overlay,base.MARKER=extend,patch,assemble,overlay,MARKER
    base.OLD_RESUME=native_resume
    base.main(argv)

if __name__=="__main__":main(sys.argv[1:])
