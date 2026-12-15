"""Assign tileset roles for the five reserved G04 maps in a detached source delta."""
from hashlib import sha256
import json, os, re, subprocess, sys
from pathlib import Path
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import audit_stock, load_checked

STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SPEC={7005:("hammerlocke","Hammerlocke",0),7016:("route_06","Route 6",0),
      7017:("route_07","Route 7",0),7034:("hammerlocke_vault","Hammerlocke Vault",7005),
      7055:("hammerlocke_hills","Hammerlocke Hills",0)}
INDEX,TILES="Data/MapInfos.rxdata","Data/Tilesets.rxdata"
def sha(raw):return sha256(raw).hexdigest()
def require(v,label):
    if not v:raise ValueError(label)
def doc(folder,name="receipt.json"):return json.loads((folder/name).read_bytes())
def pair(folder,stem):
    return ((folder/(stem+"-role.rxdata")).read_bytes(),(folder/(stem+"-atlas.png")).read_bytes())

def bind(index,tiles,delta,maps):
    # This operation is shared with the future combined-world composer.
    # The caller must supply an authenticated base index and tileset table.
    original_index=native.loads(index)
    original_tiles=native.loads(tiles)
    idx=original_index.copy()
    roles=original_tiles[:]
    require(not set(SPEC)&idx.keys() and set(maps)==set(SPEC),"overlapping stock or incomplete candidates")
    active={v.attrs["@tileset_name"] for v in roles if v}
    order=max([0]+[v.attrs["@order"] for v in idx.values()])
    proof={}
    for mid,(reg,label,parent) in SPEC.items():
        body,role_raw,atlas=maps[mid]
        original=native.loads(body)
        bound=native.loads(body)
        _,role=native.loads(role_raw)
        name=role.attrs["@tileset_name"].decode("ascii")
        require(re.fullmatch(r"QA_Galar[A-Za-z0-9_-]+",name) and name.encode() not in active and
                (bound.attrs["@tileset_id"],role.attrs["@id"])==(1,1),"tileset is not exclusively owned")
        stage=Path(delta); ap=stage/"Graphics"/"Tilesets"/(name+".png")
        require(not ap.exists() and atlas[:8]==b"\x89PNG\r\n\x1a\n","atlas collision or wrong image")
        dims,ids=native.table_values(original.attrs["@data"])
        masks=native.table_values(role.attrs["@passages"])[1]
        require(dims==(3,original.attrs["@width"],original.attrs["@height"],3) and
                all(0<=n<len(masks) for n in ids),"catalog role would lose a map tile")
        for actor in original.attrs["@events"].values():
            for page in actor.attrs["@pages"]:
                seq=page.attrs["@list"]
                for cmd in seq:
                    a=cmd.attrs
                    if a["@code"]!=201:continue
                    nums=a["@parameters"]
                    require(nums[0]==0 and nums[1] in SPEC and a["@indent"]==1 and
                            [x.attrs["@code"] for x in seq]==[111,201,0,412,0],
                            "an outgoing door lacks the exact pre-existing guarded in-cohort transfer")
        role.attrs["@id"]=bound.attrs["@tileset_id"]=len(roles); roles.append(role);active.add(name.encode())
        require(not parent or parent in idx,"unknown map index parent")
        order+=1
        idx[mid]=native.obj("RPG::MapInfo",name=label.encode(),parent_id=parent,order=order,
                            expanded=False,scroll_x=0,scroll_y=0)
        new=native.serialize(bound,extra_classes=pages.RULES)
        attrs=native.loads(new).attrs
        require(all(attrs[k]==v for k,v in original.attrs.items() if k!="@tileset_id"),
               "rekey changed prior event, movement or BGM")
        ap.parent.mkdir(parents=True,exist_ok=True);ap.write_bytes(atlas)
        (stage/f"Data/Map{mid}.rxdata").write_bytes(new)
        proof[str(mid)]={"source":sha(body),"bound":sha(new),"tileset_slot":len(roles)-1,
                         "role_source":sha(role_raw),"atlas":sha(atlas),"events":sorted(attrs["@events"])}
    idx_raw=native.serialize(idx);roles_raw=native.serialize(roles)
    require(native.loads(roles_raw)[:len(original_tiles)]==original_tiles and
            {k:v for k,v in native.loads(idx_raw).items() if k not in SPEC}==original_index and
            set(native.loads(idx_raw))-set(original_index)==set(SPEC),"stock catalog row changed")
    (delta/"Data/MapInfos.rxdata").write_bytes(idx_raw)
    (delta/"Data/Tilesets.rxdata").write_bytes(roles_raw)
    return proof

def stage(final,exteriors,roads,hills,vault,stock,audit,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    require(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and not out.exists() and
            not out.is_symlink(),"fresh hosted detached source only")
    proofs=doc(final)
    authority=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    require(set(proofs["final_maps"])=={str(k) for k in SPEC} and not (proofs["armed"] or proofs["native"] or proofs["installer"])
            and proofs["both_authority_pins_rebuilt"],"wrong five-map preimage")
    for mid,(role,_,_) in SPEC.items():
        r=authority["galar:swsh:"+role]
        require((r["id"],r["owner"],r["state"])==(mid,"galar","reserved"),"wrong existing MapID reservation")
    c=doc(exteriors)["boards"]["16-hammerlocke-v1"]
    r=doc(roads)["rooms"]
    h=doc(hills)
    v="16-hammerlocke-vault-tapecarias-v1"
    require(c["reserved_id"]==7005 and len(c["bands"])==1 and len(r["07-rota-07-v2"]["bands"])==1 and
            h["map"]==7055 and doc(vault)["rooms"][v]["mapid"] is None,"band split or role provenance changed")
    land=doc(final,"land-receipt.json")["bands"]["1"]
    r6=(load_checked(final,"Route6-combined-1-role.rxdata",land["role_sha256"]),
        load_checked(final,"Route6-combined-1-atlas.png",land["atlas_sha256"]))
    hh=(load_checked(hills,"role.rxdata",h["role_sha256"]),
        load_checked(hills,"QA_Galar05_HammerlockeHills.png",h["atlas_sha256"]))
    roles={7005:pair(exteriors,"hammerlocke-0"),7016:r6,7017:pair(roads,"07-rota-07-v2-band-1"),
           7034:pair(vault,v),7055:hh}
    maps={k:(load_checked(final,f"Map{k}.candidate.rxdata",proofs["final_maps"][str(k)]),*role)
          for k,role in roles.items()}
    for mid,(_,_,atlas) in maps.items():
        import io
        with Image.open(io.BytesIO(atlas)) as image:
            require(image.width==256 and 0<image.height<=16384,"unusable native source atlas")
    audit_data=json.loads(audit.read_bytes())
    require(audit_data["stock_commit"]==STOCK,"unexpected base stock provenance")
    stock_proof=audit_stock(stock,audit_data,watch=set(SPEC))
    for member in sorted((stock/"Data").glob("Map[0-9]*.rxdata")):
        m=native.loads(member.read_bytes())
        for event in m.attrs["@events"].values():
            for page in event.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    if cmd.attrs["@code"]==201:
                        args=cmd.attrs["@parameters"]
                        require(args[0]!=0 or args[1] not in SPEC,"earlier stock transfer targets a new map")
    def base(path):
        raw=subprocess.check_output(["git","-C",str(stock),"show",STOCK+":"+path])
        require((stock/path).read_bytes()==raw,"stock catalog worktree diverged")
        return raw
    i,t=base(INDEX),base(TILES)
    out.mkdir();(out/"Data").mkdir()
    rows=bind(i,t,out,maps)
    summary={"base":STOCK,"source_cohort":proofs["cohort"],"maps":rows,"stock_rows_retained":True,
             "stock_audit":stock_proof,"preimages":{INDEX:sha(i),TILES:sha(t)},"native_binding_live":False,
             "prior_source_pins_need_rekey":True,"shared_world_30_merge_required":True,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(summary,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_FIVE_MAP_CATALOG_BIND_SOURCE_OK registered=5 stock_rows_unchanged=true source_pins_held=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
