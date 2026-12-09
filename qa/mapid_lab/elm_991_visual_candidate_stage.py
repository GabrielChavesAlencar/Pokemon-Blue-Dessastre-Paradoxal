import ast
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import textwrap

from PIL import Image
import johto_jv01_elm_composed_floor as f
import johto_jv10_elm_workstation as e

# Reuse the exact checked clipboard body, not another retint or a redefinition
# of the JV38 asset. This branch never executes the other job.
def clipboard_fn():
    path=Path(".github/workflows/johto-jv38-elm-research-desk-detail.yml")
    body=path.read_text().split("<<'PY'\n",1)[1].rsplit("\n          PY\n",1)[0]
    tree=ast.parse(textwrap.dedent(body))
    fn,=[p for p in tree.body if isinstance(p,ast.FunctionDef) and p.name=="clipboard"]
    e.need(len(fn.args.args)==1,"clipboard method shape changed")
    env={"e":e}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),"exec"),env)
    return env["clipboard"]

def footprints(*groups):
    occupied=set()
    for group in groups:
        xy={(x,y) for x,y,_ in group}
        e.need(len(xy)==len(group) and not xy&occupied,"cosmetic proposals overlap even across layers")
        occupied|=xy
    return occupied

def fail(fn, message):
    try:
        fn()
    except ValueError as err:
        e.need(message in str(err),"wrong negative-test failure")
        return
    raise ValueError("negative case was accepted")

def main(tmp,root,out):
    e.need(root.resolve(strict=True)==root and
           root==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)/".blue-work/kanto-mapid-reindexed-182" and
           tmp.parent==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),
           "invalid isolated source path")
    e.need(root.is_dir() and not root.is_symlink() and not out.exists() and out.parent==tmp,
           "invalid isolated candidate mount")
    joined=json.loads((tmp/"physical-prologue-joined-report.json").read_bytes())
    wanted={
        "Data/Map1074.rxdata":"842631070cf2de3abb260f37b1213494d497239beb0c90f305966e99a33f3fe4",
        "Data/Tilesets.rxdata":"f4b662f3dbc153209cc0d9efd903ffb003c10e85e934ad99ed7a4b963218197f",
        "Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png":"39fef3a3c34a7027fe2e46f9e0cf9282a8d48338cc3bb4491bbac37f888a24d4",
    }
    files={name:(root/name).read_bytes() for name in (*wanted,"Data/MapInfos.rxdata")}
    before_identity={k:e.digest(v) for k,v in files.items()}
    for name, digest in wanted.items():
        e.need(before_identity[name]==joined["proposal_sha256"][name]==digest,f"991 preimage differs: {name}")
    art=files["Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png"]
    room=e.loads(files["Data/Map1074.rxdata"])
    base_palettes=e.loads(files["Data/Tilesets.rxdata"])
    map_index=e.loads(files["Data/MapInfos.rxdata"])
    tid=room.attrs["@tileset_id"]
    expected=217
    e.need(tid==expected==joined["added_tileset_id"] and len(map_index)==991 and
           set(map_index)&{1002,1074}=={1002,1074} and joined["event_inventory"]["1074"]==5,
           "not the previously verified 991-map Elm source")
    matching=[i for i,p in enumerate(base_palettes) if p is not None and
              e.text(p.attrs.get("@tileset_name",b""))=="BLUE_JOHTO_ELM_INSIDE"]
    e.need(matching==[tid] and tid==len(base_palettes)-1,"shared palette or export slot changed")
    sig=e.signatures(base_palettes[tid])
    shape,cells=e.table_values(room.attrs["@data"].data,3)
    original=tuple(cells)
    _,pre_composed=e.table_values(e.blueprint(tuple(t[0] for t in sig))[0],3)
    w,h,d=shape
    e.need(shape==(20,16,3) and len(room.attrs["@events"])==5,"unexpected room/event count")
    protected=set((*e.APPROACH,*e.BALLS,e.ELM,e.DOOR,e.FROM_TOWN))
    protected.update((v.attrs["@x"],v.attrs["@y"]) for v in room.attrs["@events"].values())

    p_floor=tuple((x,y,0) for x,y in sorted(f.PLAN))
    p_equip=tuple((x,y,2) for x,y in sorted(e.PLANNED))
    p_clip=((3,9,2),)
    union=footprints(p_floor,p_equip,p_clip)
    e.need(len(union)==17 and len(protected)==12 and not union&protected,"wrong scope for combined proposal")
    fail(lambda:footprints(p_floor,p_equip,((p_floor[0][0],p_floor[0][1],2),)),
         "cosmetic proposals overlap even across layers")
    fail(lambda:footprints(p_floor,p_equip,p_clip,p_clip),"cosmetic proposals overlap even across layers")
    pos=lambda x,y,z:x+w*(y+h*z)
    candidate=list(original)
    e.need(sig[f.FROM_SLOT]==sig[f.TO_SLOT]==(0,0,0),"floor is not the exact dry equivalent")
    for x,y,z in p_floor:
        i=pos(x,y,z)
        e.need(original[i]==f.FROM_SLOT and all(not original[pos(x,y,k)] for k in (1,2)),"unexpected floor stack")
        candidate[i]=f.TO_SLOT

    atlas=Image.open(BytesIO(art)).convert("RGBA")
    def chip(sheet,t):
        row,col=divmod(t-384,8)
        return sheet.crop((col*32,row*32,(col+1)*32,(row+1)*32))
    chips=[];flags=[]
    for x,y,z in (*p_equip,*p_clip):
        i=pos(x,y,z)
        old=original[i]
        if (x,y,z) in p_clip:
            e.need(old==pre_composed[i]==e.tile(264,1),"clipboard preimage collision")
            new=clipboard_fn()(chip(atlas,old)).tobytes()
        else:
            kind,t=e.PLANNED[(x,y)]
            e.need(old==pre_composed[i]==t,"equipment preimage collision")
            new,num=e.alter(chip(atlas,old).tobytes(),kind,(x,y))
            e.need(num>=100,"loss of original diagnostics visibility")
        chips.append([new[j:j+128] for j in range(0,len(new),128)])
        flags.append(sig[old])
    # One extension at the exact assigned index: do not independently append
    # the prior candidates and accidentally overwrite or shift their tile IDs.
    next_pal=deepcopy(base_palettes)
    next_art,first=e.extend_tileset(next_pal,tid,"BLUE_JOHTO_ELM_INSIDE",art,chips,flags)
    next_pal[tid]=next_pal.pop()
    next_pal[tid].attrs["@id"]=tid
    next_pal[tid].attrs["@name"]=base_palettes[tid].attrs["@name"]
    for j,cell in enumerate((*p_equip,*p_clip)):
        candidate[pos(*cell)]=first+j
    restored=e.loads(e.serialize(next_pal))
    new_sig=e.signatures(restored[tid])
    e.need(len(restored)==len(base_palettes) and restored[tid].attrs["@id"]==expected and
           all(a==b for j,(a,b) in enumerate(zip(restored,base_palettes,strict=True)) if j!=tid)
           and new_sig[:len(sig)]==sig and new_sig[first:first+len(flags)]==tuple(flags),
           "original rows or assigned export slot moved")
    updated=deepcopy(room)
    updated.attrs["@data"].data=struct.pack("<5I",3,*shape,len(candidate))+struct.pack(f"<{len(candidate)}H",*candidate)
    map_bytes=e.serialize(updated,e.EVENT_CLASSES)
    final=e.loads(map_bytes)
    s2,c2=e.table_values(final.attrs["@data"].data,3)
    e.need(s2==shape and set(pos(*p) for p in (*p_floor,*p_equip,*p_clip))==
           {i for i,(a,b) in enumerate(zip(original,c2,strict=True)) if a!=b}
           and all(sig[a]==new_sig[b] for a,b in zip(original,c2,strict=True))
           and all(v==final.attrs[k] for k,v in room.attrs.items() if k!="@data"),
           "different event, starter, door, tileset index, material behavior, or layout scope")
    e.need({k:e.digest(v) for k,v in files.items()}==before_identity,"the exporter payload changed in place")
    art2=Image.open(BytesIO(next_art)).convert("RGBA")
    e.need(art2.crop((0,0,atlas.width,atlas.height)).tobytes()==atlas.tobytes(),"existing atlas pixels modified")
    def render(sheet,grid):
        image=Image.new("RGBA",(16*32,8*32))
        for y in range(3,11):
            for x in range(2,18):
                for z in range(3):
                    t=grid[pos(x,y,z)]
                    if t:
                        e.need(t>=384,"unexpected autotile in before/after crop")
                        image.alpha_composite(chip(sheet,t),((x-2)*32,(y-3)*32))
        return image
    a,b=render(atlas,original),render(art2,c2)
    diff=[i for i,(x,y) in enumerate(zip(a.getdata(),b.getdata(),strict=True)) if x!=y]
    e.need({(i%a.width//32+2,i//a.width//32+3) for i in diff}==union and
           a.getchannel("A").tobytes()==b.getchannel("A").tobytes(),
           "one visual change is hidden, shape changed, or candidate leaked")
    comparison_image=Image.new("RGBA",(a.width*2,a.height))
    comparison_image.paste(a)
    comparison_image.paste(b,(a.width,0))
    png=BytesIO()
    comparison_image.save(png,format="PNG")
    e.need(e.digest(png.getvalue())=="f6f1144a90a0ca3f9deb94f1ddb9f4444ff0d88e877b19743b5ccec0990d2fb7",
           "Elm preview differs from green visual proof")
    e.need(all(e.digest((root/name).read_bytes())==digest for name,digest in before_identity.items()),
           "mounted source bytes changed")
    e.need(e.digest(map_bytes)=="235410785153968e7d6ee7264ab29ca0d6c42fac7621dfe099f4b431f0679a30",
           "Elm visual map candidate differs from the green proof")
    palette_bytes=e.serialize(next_pal)
    payload={"Data/Map1074.rxdata":map_bytes,"Data/Tilesets.rxdata":palette_bytes,
             "Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png":next_art}
    out.mkdir()
    for rel,raw in payload.items():
        target=out/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as file:
            file.write(raw)
        e.need(target.read_bytes()==raw,"candidate readback differs")
    print("MAPID_JOHTO_ELM_VISUAL_TRIPLE_BUILT_OK "+json.dumps(
        {rel:e.digest(data) for rel,data in payload.items()},sort_keys=True))

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]),Path(sys.argv[3]))
