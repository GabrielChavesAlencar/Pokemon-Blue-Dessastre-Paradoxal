"""Rebase R01/R02/R03 approved art into the isolated 991-map compiler input."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil

from scripts.regions.stage import serialize
from server.ruby_marshal import loads

IDS=range(5000,5011)
ROUTES={5003,5005,5007}
PAL="Data/Tilesets.rxdata"
CFG="Data/blue-mapid-klr04-config.dat"
OV="Data/blue-mapid-ib04k-overlay/"
R2="Graphics/Tilesets/QA_Kalos_Win_Outside.png"
REF="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/mapid-kalos-approved-opening-991.yml@refs/heads/qa/mapid-android-integrated-parity"


def sh(blob):
    return sha256(blob).hexdigest()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def local(root,rel):
    p=root/rel
    need(p.resolve(strict=True)==p and p.is_file(),"unowned file: "+rel)
    return p.read_bytes()


def mapname(mid):
    return f"Map{mid}.rxdata"


def verify_projection(canonical,other,key="@tileset_id"):
    expected=deepcopy(canonical)
    actual=deepcopy(other)
    expected.attrs.pop(key)
    actual.attrs.pop(key)
    need(actual==expected,"source projection differs outside palette remap")


def apply(mounted,tmp):
    """No compiler execution. Pre-seal opt-in; no production path or unbound IDs."""
    from qa.mapid_lab.kalos_r01_approved import apply as r01
    from qa.mapid_lab.kalos_r02_authored_kanto import apply_approved as r02, EVENT_CLASSES
    from qa.mapid_lab.kalos_r03_approved import apply as r03, audit_event, get
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_WORKFLOW_REF")==REF and
         mounted==mounted.resolve(strict=True) and tmp==tmp.resolve(strict=True) and
         tmp.parent==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
         tmp.name.startswith("android-kanto-stage-"),"not the named disposable opening-seal job")
    original=tmp/"blue-mapid-ib04k-doors"
    receipt=json.loads(local(tmp,"blue-mapid-ib04k-preflight.json"))
    need(receipt["marker"]=="MAPID_INTEGRATED_IB04K_20_DOORS_MATCH_990_MAP_COMPOSITION" and
         receipt["doors"]==20 and receipt["opening_maps"]==11,"not the verified original framework")
    maps={mid:loads(local(original,"Data/"+mapname(mid))) for mid in IDS}
    pristine=loads(local(original,PAL))
    latest=loads(local(mounted,PAL))
    index=local(mounted,"Data/MapInfos.rxdata")
    need(len(loads(index))==991 and all(i in loads(index) for i in IDS),"wrong integrated map inventory")
    initial={mid:local(mounted,OV+mapname(mid)) for mid in IDS}
    cfg=local(original,CFG)
    need(sh(cfg)==receipt["config_sha256"] and local(mounted,OV+"config.dat")==cfg,"original door config differs")
    for mid,obj in maps.items():
        before=loads(initial[mid])
        official=receipt["maps"]["Data/"+mapname(mid)]
        need(sh(initial[mid])==official["projected_sha256"],"overlay no longer matches authenticated setup")
        src_id=obj.attrs["@tileset_id"];new_id=before.attrs["@tileset_id"]
        need(new_id==official["palette_id"],"original integrated palette role differs")
        verify_projection(obj,before)
        a,d=deepcopy(pristine[src_id]),deepcopy(latest[new_id])
        a.attrs["@id"]=new_id
        need(a==d,"palette role is not the mounted copy of the source")
    # All three accepted variants are checked in one transient opening. The
    # source-derived palettes are not exported nor swapped into shared data.
    r3dir=tmp/"mapid-kalos-r03-approved-complete"
    r3dir.mkdir()
    area=r3dir/"real-kalos-opening"
    shutil.copytree(original,area)
    def ledger(folder):
        return {p.relative_to(folder).as_posix():sh(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
    h=ledger(area)
    r02(area,{"files":{rel:{"sha256":digest} for rel,digest in h.items()}},r3dir/"r02-approved-proof",standalone=True)
    r03(area,ledger(area))
    r1dir=tmp/"mapid-kalos-r01-approved-complete"
    r1dir.mkdir()
    final=area.rename(r1dir/"real-kalos-opening")
    r01(final,ledger(final))
    result=loads(local(final,PAL))
    need(result[:len(pristine)]==pristine and len(result)==len(pristine)+3,"unexpected standalone palette changes")
    additions=deepcopy(result[len(pristine):])
    slots={}
    for i,entry in enumerate(additions):
        old=entry.attrs["@id"]
        new=len(latest)+i
        need(old==len(pristine)+i,"palette ordinals collide")
        entry.attrs["@id"]=new
        slots[old]=new
    targets={}
    before_maps={mid:local(mounted,"Data/"+mapname(mid)) for mid in IDS}
    unchanged=[]
    for mid in IDS:
        proposed=loads(local(final,"Data/"+mapname(mid)))
        oldslot=proposed.attrs["@tileset_id"]
        if mid in ROUTES:
            need(oldslot in slots,"approved route missed its own palette")
            proposed.attrs["@tileset_id"]=slots[oldslot]
        else:
            need(oldslot==maps[mid].attrs["@tileset_id"],"neighbor used the wrong role")
            proposed.attrs["@tileset_id"]=loads(initial[mid]).attrs["@tileset_id"]
        data=serialize(proposed,EVENT_CLASSES)
        need(loads(data)==proposed,"integrated overlay failed Marshal readback")
        if proposed==loads(initial[mid]):
            unchanged.append(mid)
        else:
            targets[OV+mapname(mid)]=data
    need(set(IDS)-set(unchanged)=={5002,5003,5004,5005,5006,5007,5008},"unexpected overlay mutation scope")
    targets[OV+"config.dat"]=local(final,CFG)
    cfg=loads(targets[OV+"config.dat"])
    doors={(get(row,"source"),get(row,"destination")):row for row in get(cfg,"doors")}
    need(len(doors)==20 and len(get(cfg,"journey"))==21,"changed opening itinerary")
    for (mid,_),row in doors.items():
        rel=OV+mapname(mid)
        obj=loads(targets.get(rel,initial[mid]))
        audit_event(row,obj)
    graft=serialize([*latest,*additions])
    need(loads(graft)==[*latest,*additions],"palette appending did not roundtrip")
    targets[PAL]=graft
    new_art=[]
    for entry in additions:
        name=entry.attrs["@tileset_name"].decode("ascii")
        asset=f"Graphics/Tilesets/{name}.png"
        if asset==R2:
            need(local(mounted,asset)==local(final,asset),"approved R02 reused atlas differs")
        else:
            need(not (mounted/asset).exists() and not (mounted/asset).is_symlink(),"owned route atlas name already exists")
            targets[asset]=local(final,asset)
            new_art.append(asset)
    need(len(new_art)==2,"route-local file inventory differs")
    need(all((mounted/rel).parent.resolve(strict=True)==(mounted/rel).parent for rel in targets),
         "override would escape disposable root")
    for rel,data in targets.items():
        with (mounted/rel).with_suffix(".approved-opening-pending").open("xb") as f:f.write(data)
    for rel,data in targets.items():
        target=mounted/rel
        target.with_suffix(".approved-opening-pending").replace(target)
        need(local(mounted,rel)==data,"mounted file changed")
    need(local(mounted,"Data/MapInfos.rxdata")==index and
         all(local(mounted,"Data/"+mapname(mid))==body for mid,body in before_maps.items()),
         "sealed original map inventory or primary bytes changed")
    return {"compile_assets":sorted(targets),"new_atlases":sorted(new_art),"existing_routes":sorted(ROUTES),
            "rebased_palette_slots":sorted(slots.values()),"preserved_overlay_maps":unchanged,"reciprocal_commands":20}
