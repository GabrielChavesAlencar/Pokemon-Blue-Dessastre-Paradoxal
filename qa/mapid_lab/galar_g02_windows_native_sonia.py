"""Hosted Game.exe G02 proof layered over exact accepted post-Mom R01."""
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from hashlib import sha256
from contextlib import contextmanager

import galar_g01zc_windows_route01_wild_qa as z
from galar_postwick_pilot import ROOT, check, loads, serialize, obj

MARKER="MAPID_GALAR_G02_NATIVE_SONIA_LAB_OUT_AND_BACK_OK"
SOURCE="d0286dd9b374d9c70f95d27ae750e61139ac1e99"
BRIDGE="6fb282c87899d3f9653cfbbbd5cd9822b37c0496"
STAGE="ed054d793915f62380e0fb99b0e7e889837515f6"
BRIDGE_SRC=ROOT/"approved_sonia_bridge/scripts/regions/GalarWedgehurstChapter.rb"
STAGE_DIR=ROOT/"approved_sonia_stage"
GUARD=STAGE_DIR/"scripts/regions/GalarSoniaDexSaveGuard.rb"
ASSEMBLY=ROOT/"qa/mapid_lab/galar_g02_windows_native_sonia.rb"
OLD_ASSEMBLE=z.assemble
OLD_OVERLAY=z.overlay
OLD_RESUME=z.y_resume
OLD_MAIN=z.main
ARG=None

def sha(raw):return sha256(raw).hexdigest()
def packed(data):return json.dumps(data,separators=(",",":"),ensure_ascii=False).encode()
def checked_repo(path,rev):
    p=path.resolve(strict=True)
    check(p==path.resolve() and ROOT.resolve() in p.parents and subprocess.check_output(
          ["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()==rev,"wrong pinned candidate input "+str(path))

def assemble(path):
    raw=OLD_ASSEMBLE(path).decode("utf-8")
    raw=z.once(raw,'    done,scoped=scoped,nil\n    g01y_restore_step_autosave(done)',
        '    g02_sonia_before_center\n    done,scoped=scoped,nil\n    g01y_restore_step_autosave(done)')
    raw=z.once(raw,'\\"qa_native_wild_battle\\":#{@g01zc_hidden==true},',
         '\\"qa_native_wild_battle\\":#{@g01zc_hidden==true},\\"sonia_native\\":#{@g02_sonia_native==true},')

    opening="      need([town,home,station,forest].all?{|m|m.events.empty? && m.encounter_list.empty?},\n           \"unexpected cold map preimage\")\n      make_action(town,\"Postwick: porta da casa\",9,17,BlueGalarG01R::IN)\n      make_action(home,\"Casa de Postwick: saida sul\",14,13,BlueGalarG01R::OUT)\n      add_leon(station,:meeting,BlueGalarG01R::STATION)"
    raw=z.once(raw,opening,opening+'\n      BlueGalarG02NativeSonia.seed_station!(station,@profile)')
    contract=BRIDGE_SRC.read_text(encoding="utf-8")
    contract=z.once(contract,"  REVISIONS = {}.freeze",
       '  REVISIONS = (ENV["BLUE_GALAR_G02_SIGNED_SCOPE"] ? {ENV.fetch("BLUE_GALAR_G02_SIGNED_SCOPE")=>true} : {}).freeze')
    contract=z.once(contract,'      require "digest"\n      require "json"\n',"")
    contract=z.once(contract,"Digest::SHA256.hexdigest(JSON.generate(fields))",
       "BlueGalarG01Y.sha256(BlueGalarG02NativeSonia.json(fields))")
    guard=GUARD.read_text(encoding="utf-8")
    guard=z.once(guard,'require "digest"\nrequire "json"\n',"")
    guard=z.once(guard,"Digest::SHA256.hexdigest(JSON.generate(rows.map { |row| row.map(&:to_s) }))",
       "BlueGalarG01Y.sha256(BlueGalarG02NativeSonia.json(rows.map { |row| row.map(&:to_s) }))")
    guard=z.once(guard,"Digest::SHA256.hexdigest(galar.join", "BlueGalarG01Y.sha256(galar.join")
    return raw.encode()+b"\n"+contract.encode()+b"\n"+guard.encode()+b"\n"+ASSEMBLY.read_bytes()

def contact(i,xy,stand,face):
    return dict(id=i,xy=xy,approach=stand,facing=face)

def row(where,to,face,action=None):
    return dict(depart=where,arrive=to,facing=face,contact=action)

def make_manifest(r01,map1,map2,catalog,dex,slot):
    maps={"r01":dict(id=7011,size=[30,26],sha256=r01),
          "town":dict(id=7001,size=[56,47],sha256=sha(map1)),
          "lab":dict(id=7024,size=[30,18],sha256=sha(map2))}
    transit={
       "from_route1":row([17,-1],[16,46],8),
       "back_route1":row([16,47],[17,0],2),
       "to_lab":row([45,36],[14,16],8,contact(7241,[45,35],[45,36],8)),
       "from_lab":row([14,16],[45,36],2,contact(7242,[14,17],[14,16],2)),
    }
    actors={"sonia":contact(7281,[15,8],[15,9],8)}
    mk=lambda h,fields:[[k,*[v[f] for f in fields]] for k,v in sorted(h.items())]
    prefix=["galar.wedgehurst.sonia-prefix.v1",mk(maps,("id","size","sha256")),
            mk(transit,("depart","arrive","facing","contact")),list(sorted(actors.items())),
            35,dex["list_sha256"]]
    return dict(maps=maps,transitions=transit,actors=actors,contract_digest=sha(packed(prefix)),
                catalog_digest=sha(catalog),region="galar",regional_list_digest=dex["list_sha256"],
                stock_dex_digest=dex["stock_dex_digest"],file_a_digest=slot)

def construct(game,profile,staged):
    sys.path.append(str(STAGE_DIR/"qa/mapid_lab"))
    pages=importlib.import_module("galar_g02_sonia_native_pages")
    scratch=profile/"g02-source-bytes"
    art,interior,archive=ARG
    pages.stage(art,interior,archive,scratch)
    d=game/"Data"
    town=d/"Map7001.rxdata"; lab=d/"Map7024.rxdata"; roles=d/"Tilesets.rxdata"
    lab_raw=loads((scratch/"Map7024.candidate.rxdata").read_bytes())
    mounted_town=town.read_bytes()
    town_obj=loads(mounted_town)
    detached_town=loads((scratch/"opening/Data/Map7001.rxdata").read_bytes())
    compare=lambda m:{k:v for k,v in m.attrs.items() if k!="@tileset_id"}
    check(compare(town_obj)==compare(detached_town),"G02 doesn't modify other Wedgehurst bytes")
    town_raw=pages.mount_only_pages(mounted_town,pages.authored_events()[7001])
    index=d/"MapInfos.rxdata"
    rows=loads(index.read_bytes())
    catalog=loads(roles.read_bytes())
    role=loads((scratch/"laboratory/Data/Tilesets.rxdata").read_bytes())[1]
    target_name=role.attrs["@tileset_name"].decode()
    check(7024 not in rows and not lab.exists() and all(x is None or
          x.attrs.get("@tileset_name")!=role.attrs["@tileset_name"] for x in catalog),"G02 native Lab role or map collides")
    role.attrs["@id"]=len(catalog)
    lab_raw.attrs["@tileset_id"]=len(catalog)
    lab_bytes=serialize(lab_raw,extra_classes=pages.RULES)
    role_blob=serialize(catalog+[role])
    rows[7024]=obj("RPG::MapInfo",name=b"Laboratorio de Wedgehurst QA",parent_id=7001,
        order=max(m.attrs["@order"] for m in rows.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    dexstage=(Path(os.environ["RUNNER_TEMP"])/"g02-dex-for-windows")
    baseline=ROOT/"game"
    stock_rev="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
    check(subprocess.check_output(["git","-C",str(baseline),"rev-parse","HEAD"],text=True).strip()==stock_rev,
          "G02 stock read-only Git object must come from the approved Decades checkout")
    pristine=profile/"g02-immutable-stock-dex"
    pristine.mkdir()
    for rel in ("PBS/regional_dexes.txt","PBS/pokemon.txt","Data/regional_dexes.dat"):
        target=pristine/rel
        target.parent.mkdir(exist_ok=True)
        original=subprocess.check_output(["git","-C",str(baseline),"show",stock_rev+":"+rel],timeout=30)
        with target.open("xb") as f:f.write(original)
    recipe=json.loads((STAGE_DIR/"qa/mapid_lab/galar_base_dex_species.json").read_bytes())
    selected={row[2] for row in recipe["rows"]}
    installed=(game/"PBS/pokemon.txt").read_text(encoding="utf-8-sig")
    # An Essentials section header may have whitespace or a closing comment.
    # Parse precisely the bracketed key; do not infer species from move lines.
    available={s[1:-1] for row in installed.splitlines()
               if (s:=row.split("#",1)[0].strip()).startswith("[") and s.endswith("]")}
    check(selected<=available,"The actual patched PBS lost Galar species: "+repr(sorted(selected-available)))
    subprocess.run(["ruby","-e",
       'a,b=ARGV.map{|f|Marshal.load(File.binread(f))};abort("Active native Dex arrays differ from exact stock") unless a==b',
       str(pristine/"Data/regional_dexes.dat"),str(d/"regional_dexes.dat")],check=True,timeout=25)
    subprocess.run(["ruby",str(STAGE_DIR/"qa/mapid_lab/galar_g02_wedgehurst_dex_stage.rb"),
          str(pristine),str(dexstage)],check=True,timeout=45,capture_output=False,
          env=dict(os.environ,RUNNER_TEMP=dexstage.parent.resolve().as_posix()))
    dex=json.loads((dexstage/"receipt.json").read_bytes())
    check(dex["ordered_count"]==400 and dex["legacy_preserved"],"wrong staged Dex rows")
    # Calculate the expected correlation digest from the exact stock arrays.
    digest=subprocess.check_output(["ruby","-rjson","-rdigest","-e",
       'puts Digest::SHA256.hexdigest(JSON.generate(Marshal.load(File.binread(ARGV[0])).map{|a|a.map(&:to_s)}))',
       str(pristine/"Data/regional_dexes.dat")],text=True).strip()
    dex["stock_dex_digest"]=digest
    manifest=make_manifest(staged["revision"],town_raw,lab_bytes,role_blob,dex,
                            sha((profile/"saves/File A.rxdata").read_bytes()))
    atlas=game/"Graphics/Tilesets"/f"{target_name}.png"
    sprite=game/"Graphics/Characters"/f"{pages.SPRITE}.png"
    change={roles:role_blob, index:serialize(rows),
        d/"regional_dexes.dat":(dexstage/"regional_dexes.candidate.dat").read_bytes()}
    sealed=("\n".join([manifest["maps"][k]["sha256"] for k in ("r01","town","lab")]+
            [manifest[k] for k in ("catalog_digest","regional_list_digest","stock_dex_digest","file_a_digest","contract_digest")])+"\n").encode()
    add={lab:lab_bytes,profile/"g02-town-template.rxdata":town_raw,
         atlas:(scratch/"laboratory/Graphics/Tilesets"/atlas.name).read_bytes(),
         sprite:(scratch/sprite.name).read_bytes(),profile/"g02-manifest.sha":sealed}
    return change,add,manifest

@contextmanager
def patch_native_files(game,profile,staged):
    changed,added,manifest=construct(game,profile,staged)
    pre={p:p.read_bytes() for p in changed}
    written=[]
    try:
        for p,data in added.items():
            with p.open("xb") as f:f.write(data)
            written.append(p)
        for p,data in changed.items():p.write_bytes(data)
        yield dict(BLUE_GALAR_G02_MANIFEST=sha(added[profile/"g02-manifest.sha"]),
                   BLUE_GALAR_G02_SIGNED_SCOPE=manifest["contract_digest"],
                   BLUE_GALAR_Y_TILE_CATALOG=manifest["catalog_digest"])
        check(all(p.read_bytes()==b for p,b in {**changed,**added}.items()),
             "G02 native engine altered scoped stage data")
    finally:
        for p in written:p.unlink()
        for p,data in pre.items():p.write_bytes(data)

def resume(game,profile,compile_pid,warm_pid,exe,staged):
    def hosted(game,profile,mode,out,nonce,attempts,env):
        check(mode=="weald_continue","proof cannot touch a warm or another run")
        with patch_native_files(game,profile,staged) as g02:
            pid,stdout,result=exe(game,profile,mode,out,nonce,attempts,dict(env,**g02))
            check(result.get("sonia_native") is True,"G02 native Sonia and both real transfers not proven")
            return pid,stdout,result
    return OLD_RESUME(game,profile,compile_pid,warm_pid,hosted,staged)

def overlay(src):
    x=OLD_OVERLAY(src)
    return z.once(x,'"schema":"galar-g01zc-native-route01-disposable-wild-battle-v1"',
       '"schema":"galar-g02-native-sonia-lab-v1","verified_g01zc_run":49068771355,"native_lab_out_and_back":True,"sonia_dex_400":True')

def main(argv):
    global ARG
    check(len(argv)==17,"expected native inputs plus G02 predecessor")
    receipt=Path(argv.pop(-2))
    prior=json.loads(receipt.read_text(encoding="utf-8"))
    check(prior.get("commit")==SOURCE and prior.get("disposable_hidden_battle_witness") is True and
          prior.get("production_encounters_activated") is False and prior.get("base_restored") is True,
          "accepted exact native R01 receipt differs")
    checked_repo(ROOT/"approved_sonia_bridge",BRIDGE)
    checked_repo(STAGE_DIR,STAGE)
    ARG=tuple(Path(argv[i]).resolve() for i in (1,2,4))
    z.assemble=assemble;z.overlay=overlay;z.y_resume=resume;z.Y_MARKER=MARKER
    OLD_MAIN(argv)

if __name__=="__main__":main(sys.argv[1:])
