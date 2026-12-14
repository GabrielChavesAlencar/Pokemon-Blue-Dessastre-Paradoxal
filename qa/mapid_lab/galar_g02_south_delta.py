"""Compile a detached southern delta against the same prepared 12-map opening.

Do not touch a launcher or re-sign the older world's authorization here.
The downstream host must accept this exact post-image in a separate change.
"""
from hashlib import sha1,sha256
import json
from pathlib import Path
import os
import re
import subprocess
import sys

import galar_g02_sonia_native_pages as story
import galar_g02_rail_native_pack as railway
import galar_g02_south_land_actions as south

M=south.south.GO
IDS={"city":7002,"meetup":7038,"rolling":7039,"east":7042}
REG={"city":"motostoke","meetup":"meetup_spot","rolling":"rolling_fields","east":"east_lake_axewell"}
PEERS={7002,7039,7042}
WATCH=PEERS|{7023,7038,7099}
OPP={2:8,4:6,6:4,8:2}

def sha(raw):return sha256(raw).hexdigest()
def pack(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(ok,why):
    if not ok:raise ValueError(why)
def load_checked(base,rel,want):
    f=base/rel
    ck(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(base.resolve()),"missing signed input: "+rel)
    raw=f.read_bytes()
    ck(sha(raw)==want,"asset identity mismatch: "+rel)
    return raw

def audit_stock(dir_,witness,watch=PEERS):
    # Reuse exact stock preimage semantics and expand its watched set.
    ref=witness["stock_commit"]
    def git(*v):return subprocess.check_output(["git","-C",str(dir_),*v])
    ck(git("rev-parse","HEAD").decode().strip()==ref,"mismatched stock checkout")
    entries={}
    aids={"Data/MapInfos.rxdata","Data/map_connections.dat","Data/map_metadata.dat",
          "PBS/map_metadata.txt","PBS/map_connections.txt"}
    for rec in git("ls-tree","-rz","--full-tree",ref).split(b"\0"):
        if not rec:continue
        head,n=rec.split(b"\t",1)
        key=n.decode("utf-8")
        if key not in aids and not re.fullmatch(r"Data/Map\d+\.rxdata",key):continue
        mode,kind,pin=head.decode().split()
        ck(kind=="blob" and mode in ("100644","100755") and key not in entries,"foreign stock type")
        entries[key]=pin
    inventory=sha256()
    number=commands=0
    for path,refblob in sorted(entries.items()):
        place=dir_/path
        ck(place.is_file() and not place.is_symlink(),"missing stock map data")
        b=place.read_bytes()
        blob=sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        ck(blob==refblob,"changed exact stock entry")
        inventory.update((path+"\0"+blob+"\n").encode())
        m=re.fullmatch(r"Data/Map(\d+)\.rxdata",path)
        if m:
            number+=1
            ck(int(m[1]) not in watch,"new candidate map is present in stock data")
            for e in M.loads(b).attrs["@events"].values():
                for p in e.attrs["@pages"]:
                    for cmd in p.attrs["@list"]:
                        if cmd.attrs["@code"]!=201:continue
                        commands+=1
                        x=cmd.attrs["@parameters"]
                        ck(len(x)>=2 and not (x[0]==0 and x[1] in PEERS),"stock Action targets new candidate")
        elif path in ("Data/MapInfos.rxdata","Data/map_metadata.dat"):
            ck(not watch&set(M.loads(b)),"new candidate overlaps stock definitions")
        elif path=="Data/map_connections.dat":
            ck(all(not watch&{e[0],e[3]} for e in M.loads(b)),"stock connection already links new candidate")
        elif path.startswith("PBS/"):
            ck(not re.search(r"(?<!\d)(?:"+"|".join(map(str,sorted(watch)))+r")(?!\d)",b.decode("utf-8-sig")),"stock metadata conflicts")
    ck([number,commands,inventory.hexdigest()]==[207,1123,witness["inventory_sha256"]],"did not audit all original stock maps")
    return {"checked_map_count":number,"fixed_or_variable_commands":commands,"source_inventory_sha256":inventory.hexdigest(),
            "southern_ids_absent_in_stock":sorted(watch),"dynamic_script_transfers_claimed":False}

def stage(world,land,actions,sonia,stock,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==root and not p.is_symlink()
       for p in (world,land,actions,sonia,out)) and not out.exists(),"new hosted out directory only")
    world_proof=(world/"receipt.json").read_bytes()
    state=json.loads(world_proof)
    graw=(land/"receipt.json").read_bytes()
    g=json.loads(graw)
    ar=(actions/"receipt.json").read_bytes()
    a=json.loads(ar)
    sr=(sonia/"receipt.json").read_bytes()
    s=json.loads(sr)
    ck(state["rekey_route2_for_scratch"] and not any(state[k] for k in ("native","mounted","installer","launcher_linked")) and
       g["entire_land_corridor_reviewed"] is True and not g["active_warps"] and
       a["geometry"]==sha(graw) and a["prepared"]==6 and a["armed"] is False and
       s["source"]==a["maps"]["meetup"]["candidate"] and s["event"]==7330 and s["stock_item"]=="POKEMONBOXLINK",
       "not the reviewed detached stage")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    ck(all((registry["galar:swsh:"+REG[k]]["id"],registry["galar:swsh:"+REG[k]]["owner"],
         registry["galar:swsh:"+REG[k]]["state"])==(mid,"galar","reserved") for k,mid in IDS.items()),
         "reservation drift")
    files=state["files"]
    idxpath="Data/MapInfos.rxdata"
    rolepath="Data/Tilesets.rxdata"
    graphpath="Data/map_connections.dat"
    def read(p):return load_checked(world,p,files[p])
    idx=M.loads(read(idxpath)); role=M.loads(read(rolepath)); links=M.loads(read(graphpath))
    ck(not PEERS&set(idx) and set(WATCH-PEERS)<=set(idx) and
       all(not (WATCH&{v[0],v[3]}) for v in links),"native graph overlaps authored Action-only transfers")
    stock_audit=json.loads(read("Runtime/rail-stock-audit.json"))
    ck(stock_audit["stock_maps"]==207 and stock_audit["transfer_commands"]==1123 and
       stock_audit["stock_commit"]=="ff6091b23603b3298ad72a7584b02a51e1d01c0e","unexpected stock identity")
    # Do not claim that the earlier stock audit watched the three new IDs.
    stock_post=audit_stock(stock,stock_audit)
    before_names=set(idx); before_slots=len(role)
    seen=0
    added={};modified={};witness={}
    rt=read("Data/Map7038.rxdata")
    staged_meetup=M.loads(load_checked(sonia,"Map7038.candidate.rxdata",s["candidate"]))
    old=M.loads(rt)
    ck(staged_meetup.name==old.name=="RPG::Map" and
       {k:v for k,v in old.attrs.items() if k not in ("@events","@tileset_id")}==
       {k:v for k,v in staged_meetup.attrs.items() if k not in ("@events","@tileset_id")} and
       sorted(old.attrs["@events"])==[7305] and sorted(staged_meetup.attrs["@events"])==[7330,7331],
       "separate runner Meetup recipe no longer matches live-shaped rail candidate")
    source_slot=old.attrs["@tileset_id"]
    rs=load_checked(land/"meetup","meetup-role.rxdata",g["maps"]["meetup"]["role"])
    fresh_role=M.loads(rs)[1]
    inside_role=role[source_slot]
    ck(inside_role.attrs["@id"]==source_slot and fresh_role.attrs["@id"]==1 and
       {k:v for k,v in inside_role.attrs.items() if k!="@id"}==
       {k:v for k,v in fresh_role.attrs.items() if k!="@id"} and
       sha(read("Graphics/Tilesets/"+inside_role.attrs["@tileset_name"].decode()+".png"))==g["maps"]["meetup"]["atlas"],
       "Meetup palette, atlas or directional walk masks changed")
    modified["Data/Map7038.rxdata"]=story.mount_only_pages(rt,staged_meetup.attrs["@events"])
    ck(M.loads(modified["Data/Map7038.rxdata"]).attrs["@events"][7305]==old.attrs["@events"][7305],
       "existing rail page was not preserved")
    for name in ("city","rolling","east"):
        mid=IDS[name]
        folder,_,rolefile=south.FILES[name]
        loc=f"Data/Map{mid}.rxdata"
        ck(loc not in files and mid not in idx,"new role collides in current compiled world")
        body=M.loads(load_checked(actions,f"Map{mid}.candidate.rxdata",a["maps"][name]["candidate"]))
        slot=M.loads(load_checked(land/folder,rolefile,g["maps"][name]["role"]))[1]
        tileset=slot.attrs["@tileset_name"].decode()
        ck(tileset.startswith("QA_Galar") and not any(x and x.attrs["@tileset_name"]==tileset.encode() for x in role),
           "duplicate authored tile role")
        graphic=land/folder
        atlas=load_checked(graphic,name+"-atlas.png",g["maps"][name]["atlas"])
        art=f"Graphics/Tilesets/{tileset}.png"
        ck(art not in files and art not in added and body.attrs["@tileset_id"]==1 and slot.attrs["@id"]==1,
           "approved sprite/role identification differs")
        number=len(role)
        slot.attrs["@id"]=body.attrs["@tileset_id"]=number
        role.append(slot)
        idx[mid]=M.obj("RPG::MapInfo",name=("Galar QA "+REG[name]).encode(),parent_id=7038,
              order=max(x.attrs["@order"] for x in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        added[loc]=M.serialize(body,extra_classes=story.RULES)
        added[art]=atlas
        witness[name]={"id":mid,"slot":number,"map_sha256":sha(added[loc]),"atlas":art,"atlas_sha256":sha(atlas)}
    ck(set(idx)-before_names==PEERS and len(role)==before_slots+3,"existing index entries changed")
    modified[idxpath]=M.serialize(idx)
    modified[rolepath]=M.serialize(role)
    witness["meetup"]={"id":7038,"slot":source_slot,"map_sha256":sha(modified["Data/Map7038.rxdata"])}
    expects={(r["map"],r["id"]):[0,*r["destination"],0] for r in a["actions"].values()}
    old_rails={(railway.RAIL_IDS[src],eid):[0,railway.RAIL_IDS[dst],*railway.RAIL_CONTACTS[rev][4],
                  OPP[railway.RAIL_CONTACTS[rev][5]],0]
       for src,dst,eid,xy,stand,facing,rev in railway.RAIL_CONTACTS.values()}
    found=set()
    for rel in set(files)|set(added):
        if not rel.startswith("Data/Map") or not rel.endswith(".rxdata") or not rel[8:-7].isdigit():continue
        mid=int(rel[8:-7])
        if mid not in (IDS["meetup"],*PEERS) and rel not in files:continue
        raw=modified.get(rel) or added.get(rel) or read(rel)
        obj=M.loads(raw)
        seen+=1
        for eid,e in obj.attrs["@events"].items():
            k=(mid,eid)
            expected=expects.get(k) or old_rails.get(k)
            for page in e.attrs["@pages"]:
                cmds=page.attrs["@list"]
                for cmd in cmds:
                    if cmd.attrs["@code"]!=201:continue
                    par=cmd.attrs["@parameters"]
                    if expected is None and (par[0]!=0 or par[1] not in WATCH):continue
                    # A declared return to Wedgehurst is audited even though
                    # the shared city is not an exclusively gated destination.
                    ck(expected==par and cmd.attrs["@indent"]==1 and k not in found and
                      [c.attrs["@code"] for c in cmds]==[111,201,0,412,0],"unexpected fixed route into a guarded map")
                    found.add(k)
    wanted=set(expects)|set(old_rails)
    ck(found==wanted and seen==15,"candidate evidence gap: maps=%d missing=%r extras=%r"%
       (seen,sorted(wanted-found),sorted(found-wanted)))
    out.mkdir()
    for rel,body in {**modified,**added}.items():
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
    (out/"receipt.json").write_bytes(pack(dict(schema="galar-south-delta-v1",base_world=sha(world_proof),map_count=seen,
      guarded_fixed_transfers=len(found),original_rail_transfers_held=6,added_south_transfers=6,roles=witness,
      changed={k:{"before":files[k],"after":sha(v)} for k,v in modified.items()},added={k:sha(v) for k,v in added.items()},
      source_proofs={"land":sha(graw),"actions":sha(ar),"meetup":sha(sr)},
      rite="candidate_only",gate_armed=False,native=False,installer=False,original_connections_sha256=files[graphpath],
      stock_proof=stock_post,requires_final_boot_rekey=True)))
    print("MAPID_GALAR_G02_SOUTH_DELTA_STAGED maps=15 rail=6 southern=6 native=false armed=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
