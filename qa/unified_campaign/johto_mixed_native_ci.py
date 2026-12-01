"""Three isolated Game.exe anchor boots in the exact attested shared Windows QA overlay."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import subprocess
import tempfile
import time
import zlib

from qa.unified_campaign import johto_native_ci as engine
from qa.unified_campaign import johto_windows_mixed_trial as mixed
from qa.unified_campaign import preflight, windows_rmxp_compile_delta as delta
from scripts.regions.hoenn_catalog import validate_manifest, verify_markers
from server.ruby_marshal import RubyObject, loads

ROOT = mixed.ROOT
REQUIRE = mixed.REQUIRE
RUN = "46575080308"
PROOF_SHA = "ea6d59c74ed3ba067165aa379ed33b3cf6f722756c5509c91c7d26d3e56dccb7"
RECEIPT = "blue-johto-windows-mixed-native-receipt.json"
DELTA = "blue-johto-windows-full-compiler-ab.json"
KALOS_AUDIT = "blue-kalos-mixed-donor-compat.json"
KALOS_STRUCTURE = "blue-kalos-mixed-688.json"
KALOS_NATIVE = "blue-kalos-mixed-native-688.json"
KALOS_WARP_IN = "Data/blue-mixed-kalos-opening.txt"
KALOS_WARP_OUT = "Data/blue-mixed-kalos-opening-result.txt"
SYNTHETIC_SAVE_REQUEST = "Data/blue-mixed-verify-synthetic-saves.txt"
SYNTHETIC_SAVE_PROOF = "Data/blue-mixed-synthetic-saves-proof.txt"
KALOS_AUDIT_SHA = "bd4350cc657b26b8870e7b85c30eeaf5f5d790b1"
PHASE = "Data/blue-mixed-native-stage.txt"
REGIONS = ("KANTO", "HOENN", "JOHTO")
COMPILED_FILES = ("Data/map_connections.dat", "Data/map_metadata.dat")
MIGRATION_SCOPE = "Data/blue-mixed-pbs-only.txt"
WARP_INPUT = "Data/blue-mixed-new-bark.txt"
WARP_RESULT = "Data/blue-mixed-new-bark-result.txt"
IMMUTABLE_SUPPORT = ("Data/CommonEvents.rxdata","Data/System.rxdata")
DENY_DIRS = {".git", ".blue-work", ".blue-backups", "backup", "backups", "profile",
             "profiles", "savedata", "save", "saves", "appdata", "localappdata"}
SAVE_NAME = re.compile(r"(?i)(?:game(?:[ _-].*)?\.(?:rxdata|rvdata2?|sav|dat|bak)|"
                       r"save(?:file|data)?[^/]*\.(?:rxdata|rvdata2?|sav|dat|bak)|"
                       r".*\.(?:sav|save)(?:\.bak)?)\Z")


def read_attestation(path, runner):
    path = preflight.checked_path(path, kind="file", maximum=32_000)
    REQUIRE(path.is_relative_to(runner) and preflight.digest(path)==PROOF_SHA,
            "Recibo não é o ensaio estrutural fixado #"+RUN+".")
    record=preflight.strict_json(path)
    REQUIRE(preflight.digest(path)==PROOF_SHA and record.get("schema")==1 and
            record.get("status")=="WINDOWS_SHARED_MIXED_STRUCTURAL_TRIAL_NOT_INSTALLABLE" and
            record.get("snapshot_maps")==600 and record.get("result_map_count")==677 and
            record.get("kanto_maps_receipt_verified")==182 and record.get("hoenn_maps_receipt_verified")==211 and
            record.get("index_before_sha256")==mixed.SHARED_INDEX_SHA and
            record.get("engine_booted") is False and record.get("reference_review_complete") is False and
            record.get("safe_to_merge") is False and record.get("can_install") is False and
            record.get("allocations")==[],
            "Recibo estrutural difere do recorte revisado.")
    return record


def assert_attestation(pinned, fresh):
    if fresh != pinned:
        differences=sorted(k for k in (fresh.keys() | pinned.keys()) if fresh.get(k)!=pinned.get(k) or
                           (k in fresh)!=(k in pinned))
        raise ValueError("Ensaio estrutural não reproduziu #"+RUN+": "+",".join(differences))


def file_inventory(root):
    """Excludes saves before opening/lstat-ing files; rejects indirect runtime paths."""
    preflight.checked_path(root,kind="directory")
    found={}
    for directory, dirs, files in os.walk(root, followlinks=False):
        base=Path(directory)
        dirs[:]=sorted(n for n in dirs if n.casefold() not in DENY_DIRS and not SAVE_NAME.fullmatch(n))
        for n in dirs:
            preflight.checked_path(base/n,kind="directory")
        for n in sorted(files):
            if n.casefold() in DENY_DIRS or SAVE_NAME.fullmatch(n):
                continue
            f=base/n
            info=f.lstat()
            REQUIRE(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
                    not getattr(info,"st_file_attributes",0)&0x400,
                    "Arquivo indireto na receita compartilhada: "+f.relative_to(root).as_posix())
            rel=f.relative_to(root).as_posix()
            REQUIRE(rel.casefold() not in found,"Receita mistura grafias de caminho.")
            found[rel.casefold()] = (rel, f)
    return {rel:p for rel,p in found.values()}


def digest_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def copy_runtime(base, target, files):
    REQUIRE(not preflight.present(target) and target.name=="mixed-native-game" and
            target.parent.name.startswith(mixed.SCRATCH_PREFIX) and base!=target,
            "O motor só pode receber cópia descartável separada.")
    REQUIRE({"Game.exe","mkxp.json","Game.ini","Data/Scripts.rxdata"}<=files.keys(),
            "Base oficial não contém todos os arquivos do motor.")
    target.mkdir()
    original={}
    for rel,p in sorted(files.items()):
        dest=target/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256()
        with p.open("rb") as inp, dest.open("xb") as out:
            while part:=inp.read(1024*1024):
                out.write(part)
                digest.update(part)
        original[rel]=digest.hexdigest()
        st=p.stat()
        os.utime(dest,ns=(st.st_atime_ns,st.st_mtime_ns))
    return original


def apply_attested(structural, target, payload, copied):
    for rel, raw in sorted(payload.items()):
        staged=mixed.READ(structural,rel,limit=64_000_000)
        REQUIRE(staged==raw,"Snapshot e payload divergem: "+rel)
        dest=target/rel
        if rel in copied:
            REQUIRE(rel in {mixed.INFOS,mixed.TILES,mixed.CONNECTIONS} and
                    digest_file(dest)==copied[rel],"Camada mista tomaria arquivo existente: "+rel)
            engine.atomic(dest,staged)
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(staged)


def map_difference(before, after):
    """Emit shape and bounded field paths only, never event/script contents."""
    try:
        before,after=loads(before),loads(after)
    except (TypeError,ValueError) as exc:
        return "inert Marshal reader rejected a map: "+type(exc).__name__
    pending=[("map",before,after)]
    paths=[]
    visits=0
    seen=set()
    while pending and len(paths)<12 and visits<100_000:
        visits+=1
        here,a,b=pending.pop()
        if isinstance(a,(RubyObject,dict,list)) and type(a) is type(b):
            pair=(id(a),id(b))
            if pair in seen: continue
            seen.add(pair)
        if type(a) is not type(b):
            paths.append(here+":"+type(a).__name__+"->"+type(b).__name__)
        elif isinstance(a,RubyObject):
            if a.name!=b.name:
                paths.append(here+":class")
            else:
                pending.append((here,a.attrs,b.attrs))
        elif isinstance(a,dict):
            if a.keys()!=b.keys():
                paths.append(here+":keys("+str(len(a))+"->"+str(len(b))+")")
            for key in sorted(a.keys() & b.keys(),key=str,reverse=True):
                safe=str(key)
                if not re.fullmatch(r"@?[A-Za-z_0-9-]{1,40}",safe): safe="key"
                pending.append((here+"."+safe,a[key],b[key]))
        elif isinstance(a,list):
            if len(a)!=len(b): paths.append(here+":size("+str(len(a))+"->"+str(len(b))+")")
            pending.extend((here+"["+str(i)+"]",a[i],b[i])
                           for i in range(min(len(a),len(b))-1,-1,-1))
        elif a!=b:
            paths.append(here+":"+type(a).__name__)
    if pending and visits>=100_000: paths.append("comparison budget reached")
    return ",".join(paths) or "same values in inert reader; encoding/aliasing requires review"


def log_compiler_changes(before_root, target, payload, original_maps, copied):
    changed=[]
    for mid in sorted(original_maps):
        rel=preflight.map_path(mid)
        if digest_file(target/rel)!=original_maps[mid]:
            changed.append(("original",rel,None))
    for rel,raw in sorted(payload.items()):
        if mixed.native_overlay.FILE.fullmatch(Path(rel).name) and digest_file(target/rel)!=mixed.sha(raw):
            changed.append(("johto",rel,raw))
    print("MIXED_NATIVE_MAP_REWRITES: originals="+str(sum(kind=="original" for kind,_,_ in changed))+
          " johto="+str(sum(kind=="johto" for kind,_,_ in changed)),flush=True)
    for kind,rel,raw in sorted(changed,key=lambda row: (row[0]!="johto",row[1]))[:20]:
        if raw is None: raw=mixed.READ(before_root,rel,limit=64_000_000)
        new=mixed.READ(target,rel,limit=64_000_000)
        print(f"MIXED_NATIVE_MAP_REWRITE: {kind} {rel} {mixed.sha(raw)} -> {mixed.sha(new)} {map_difference(raw,new)}",
              flush=True)
    for rel in ("Data/CommonEvents.rxdata","Data/System.rxdata",mixed.INFOS,mixed.TILES):
        old=mixed.sha(payload[rel]) if rel in payload else copied.get(rel)
        if old and digest_file(target/rel)!=old:
            print(f"MIXED_NATIVE_SUPPORT_REWRITE: {rel}",flush=True)


def same_geometry(structural, target, original_maps, payload, copied):
    all_ids=set(original_maps)
    all_ids.update(int(m[1]) for rel in payload if (m:=mixed.native_overlay.FILE.fullmatch(Path(rel).name)))
    for rel, raw in payload.items():
        REQUIRE(mixed.READ(target,rel,limit=64_000_000)==raw,
                "A cópia nativa diverge do payload estrutural: "+rel)
    infos,paths,index=preflight.checked_inventory(target)
    REQUIRE(set(infos)==set(paths)==all_ids and
            index==preflight.digest(structural/mixed.INFOS),"MapInfos nativo mudou antes do boot.")
    REQUIRE({mid:preflight.digest(paths[mid]) for mid in original_maps}==original_maps,
            "Mapa nativo mudou antes ou durante o Game.exe.")
    for rel in IMMUTABLE_SUPPORT:
        REQUIRE(rel in copied and digest_file(target/rel)==copied[rel],
                "Arquivo de eventos/sistema mudou durante a prova PBS: "+rel)



def anchor_rows(game, target, kanto, hoenn, johto):
    k=preflight.strict_json(game/preflight.KANTO_RECEIPT)
    h=preflight.strict_json(game/mixed.HOENN_PROOF)
    km=k["maps"]["7"]
    hoenn_catalog=validate_manifest(h)
    hm=hoenn_catalog[8]
    verify_markers(lambda rel:mixed.READ(game,rel),h)
    REQUIRE(mixed.READ(game,"Data/blue-kanto-start.txt").strip()==
            f"BLUE_KANTO_START_V1,KANTO,{km},25,7".encode("ascii") and
            km in kanto and hm in hoenn and johto in mixed.CANDIDATES and
            johto not in kanto|hoenn, "Os quartos não pertencem aos recibos esperados.")
    rows=[]
    for region,mid,x,y in (("KANTO",km,25,7),("HOENN",hm,25,6),("JOHTO",johto,6,7)):
        world=loads(mixed.READ(target,preflight.map_path(mid)))
        REQUIRE(isinstance(world,RubyObject) and world.name=="RPG::Map","Quarto não é um mapa RMXP.")
        w,h,t=(world.attrs[k] for k in ("@width","@height","@tileset_id"))
        REQUIRE(all(type(n) is int and 0<n<=9999 for n in (w,h,t)) and 0<=x<w and 0<=y<h,
                "Coordenadas do quarto estão fora do mapa.")
        rows.append((region,mid,x,y,w,h,t))
    return rows


def ascii_config(rows, token):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token) and tuple(r[0] for r in rows) in (REGIONS,REGIONS+("KALOS",)),
            "Configuração nativa não contém as regiões esperadas.")
    lines=["BLUE_MIXED_BOOT_CONFIG_V1",token]
    lines.extend(r[0]+","+engine.wire_row(r[1:]) for r in rows)
    return ("\n".join(lines)+"\n").encode("ascii")


def validate_report(raw, rows, token):
    expected=ascii_config(rows,token).replace(b"BLUE_MIXED_BOOT_CONFIG_V1",b"BLUE_MIXED_BOOT_PROOF_V1",1)
    REQUIRE(raw==expected,"Game.exe não comprovou os três quartos nativos com o token atual.")


def pbs_only_ruby(token):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token),"Nonce inválido na compilação PBS QA.")
    # Patch the pinned native legacy body, leaving all plugin wrappers intact.
    # This only exists in the disposable executable copy and cannot mask any
    # other writes, which the separate byte equality gate still checks.
    return f'''    raise "Mixed QA: unexpected legacy migration call" unless _mustcompile == true
    File.open("{MIGRATION_SCOPE}", File::WRONLY | File::CREAT | File::EXCL) do |receipt|
      receipt.binmode
      receipt.write("{token}")
    end
    return nil
'''


def patch_runtime(raw, *, compile_only, token, full_legacy=False):
    REQUIRE(not full_legacy or compile_only,"A/B aceita migração completa somente na compilação.")
    # Reuse the compile guard already exercised in the isolated Johto smoke.
    from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
    rows=Marshal(raw).read()
    section=[r for r in rows if isinstance(r,list) and len(r)>=3 and r[1]==b"Main"]
    REQUIRE(len(section)==1,"Main RMXP ausente ou duplicado.")
    original=zlib.decompress(section[0][2]).decode("utf-8")
    body=engine.patch_main(original,compile_only=compile_only,token=token)
    REQUIRE("MixedWorldNativeCheck" not in body and body.count("JohtoOpeningNativeCheck.")==
            (1 if compile_only else 2),"Contrato de hook nativo mudou.")
    body=body.replace("JohtoOpeningNativeCheck.","MixedWorldNativeCheck.")
    phases = {"PluginManager.runPlugins": "load_plugins"}
    if compile_only:
        phases["Compiler.main"] = "compile_full" if full_legacy else "compile_pbs"
    else:
        phases["Game.set_up_system"] = "set_up_system"
    for call, phase in phases.items():
        body = re.sub(rf"^( +){re.escape(call)}\n",
                      rf'\1File.binwrite("{PHASE}", "{phase}")\n\1{call}\n',
                      body, flags=re.MULTILINE)
    if compile_only and not full_legacy:
        sections=[r for r in rows if isinstance(r,list) and len(r)>=3 and r[1]==b"Compiler_MapsAndEvents"]
        REQUIRE(len(sections)==1,"Seção de migração RMXP ausente ou ambígua.")
        source=zlib.decompress(sections[0][2]).decode("utf-8").replace("\r\n","\n")
        anchor="  def compile_trainer_events(_mustcompile)\n"
        REQUIRE(source.count(anchor)==1 and MIGRATION_SCOPE not in source,
                "Método nativo de migração RMXP mudou.")
        modified=source.replace(anchor,anchor+pbs_only_ruby(token))
        sections[0][2]=RubyString(zlib.compress(modified.encode("utf-8")))
    section[0][2]=RubyString(zlib.compress(body.encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def run_engine(game, profile, token, *, compile_only, full_legacy=False):
    scripts=game/"Data/Scripts.rxdata"
    original=mixed.READ(game,"Data/Scripts.rxdata")
    patched=patch_runtime(original,compile_only=compile_only,token=token,full_legacy=full_legacy)
    app,local=(profile/n for n in ("appdata","localappdata"))
    for folder in app,local:
        folder.mkdir(exist_ok=True)
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(app),LOCALAPPDATA=str(local),USERPROFILE=str(profile),
               BLUE_JOHTO_QA_PROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    label="compile" if compile_only else "smoke"
    timeout = (600 if compile_only else
               240 if any((game/p).is_file() for p in (WARP_INPUT,KALOS_WARP_IN)) else 120)
    log=profile/(label+".log")
    engine.atomic(scripts,patched)
    try:
        engine.atomic(game/PHASE, f"launch_{label}".encode("ascii"))
        started = time.monotonic()
        try:
            with log.open("xb") as stream:
                process=subprocess.run([str(game/"Game.exe"),*(["debug"] if compile_only else [])],
                    cwd=game,env=env,stdin=subprocess.DEVNULL,stdout=stream,
                    stderr=subprocess.STDOUT,timeout=timeout,check=False)
        except subprocess.TimeoutExpired as err:
            stage = mixed.READ(game,PHASE,optional=True,limit=128) or b""
            phase = stage.decode("ascii") if re.fullmatch(rb"[a-z0-9_]{1,64}", stage) else "unknown"
            elapsed = time.monotonic() - started
            raise ValueError(f"Game.exe excedeu {timeout}s em {label}/{phase} "
                             f"({elapsed:.1f}s decorridos)."+engine.diagnostic(game,log)) from err
        REQUIRE(process.returncode==0,"Game.exe saiu com erro em "+label+engine.diagnostic(game,log))
    finally:
        engine.atomic(scripts,original)


def connection_proof(target, payload):
    raw=mixed.READ(target,COMPILED_FILES[0])
    rows=loads(raw)
    REQUIRE(isinstance(rows,list) and all(isinstance(r,list) and len(r)==6 for r in rows),
            "Conexões compiladas estão no formato errado.")
    ids={int(m[1]) for rel in payload if (m:=mixed.native_overlay.FILE.fullmatch(Path(rel).name))}
    edges=[r for r in rows if r[0] in ids or r[3] in ids]
    REQUIRE(len(edges)==42 and all(r[0] in ids and r[3] in ids for r in edges),
            "As 42 conexões compiladas da prévia não são internas.")
    return mixed.sha(raw)


def boot(game, runner, pinned, exe_blob, structural, fresh, payload, hashes, kanto, hoenn, johto, *, after_layout=None):
    assert_attestation(pinned,fresh)
    profile=structural.parent/"profile"; profile.mkdir()
    target=structural.parent/"mixed-native-game"
    files=file_inventory(game)
    copied=copy_runtime(game,target,files)
    REQUIRE(digest_file(target/"Game.exe")==copied["Game.exe"],
            "Executável copiado diverge do Decades.")
    apply_attested(structural,target,payload,copied)
    same_geometry(structural,target,hashes,payload,copied)
    if after_layout:
        after_layout(target)
        same_geometry(structural,target,hashes,payload,copied)
    rows=anchor_rows(game,target,kanto,hoenn,johto)
    token=secrets.token_hex(12)
    graphics=runner/engine.MESA
    engine.configure(graphics,target,profile,token)
    for rel, raw in {
        engine.PROBE:(ROOT/"qa/unified_campaign/MixedWorldNativeCheck.rb").read_bytes(),
        engine.CONFIG:ascii_config(rows,token),
    }.items():
        with (target/rel).open("xb") as stream:
            stream.write(raw)
    # Subsequent compilation must produce fresh proof in this copy. No compiler
    # inputs, production files or saves are touched outside the scratch folder.
    for rel in (*COMPILED_FILES,"Data/blue-official-validation.txt",MIGRATION_SCOPE):
        path=target/rel
        if path.is_file():
            path.unlink()
    print("MIXED_NATIVE_PHASE: compile_shared_copy",flush=True)
    run_engine(target,profile,token,compile_only=True)
    REQUIRE(mixed.READ(target,engine.COMPILED,optional=True)==token.encode("ascii"),
            "Não há recibo inédito da compilação mista."+engine.diagnostic(target,profile/"compile.log"))
    REQUIRE(mixed.READ(target,MIGRATION_SCOPE,optional=True)==token.encode("ascii"),
            "O escopo PBS sem migração RMXP não foi confirmado.")
    conn=connection_proof(target,payload)
    meta=loads(mixed.READ(target,COMPILED_FILES[1]))
    REQUIRE(isinstance(meta,dict) and all(r[1] in meta for r in rows),
            "A compilação não produziu metadados para os três quartos.")
    log_compiler_changes(game,target,payload,hashes,copied)
    same_geometry(structural,target,hashes,payload,copied)
    print("MIXED_NATIVE_PHASE: boot_three_receipted_anchors",flush=True)
    try:
        run_engine(target,profile,token,compile_only=False)
        validate_report(mixed.READ(target,engine.RESULT,optional=True),rows,token)
    except (ValueError,OSError) as exc:
        phase=mixed.READ(target,PHASE,optional=True)
        raise ValueError(str(exc)+" Etapa nativa: "+(phase or b"none").decode("ascii",errors="replace")[:48]) from exc
    REQUIRE(not any((profile/"saves").iterdir()),"O teste misto não deve gravar saves.")
    same_geometry(structural,target,hashes,payload,copied)
    after=file_inventory(game)
    REQUIRE(copied.keys()==after.keys() and all(digest_file(after[rel])==h for rel,h in copied.items()),
            "A instalação compartilhada de origem mudou durante o smoke.")
    return {
        "schema":2,"status":"WINDOWS_MIXED_NATIVE_THREE_ANCHORS_PASSED_NOT_INSTALLABLE",
        "structural_run":RUN,"structural_receipt_sha256":PROOF_SHA,
        "github_commit":os.environ["BLUE_CENSUS_REVISION"],
        "github_run_id":os.environ["GITHUB_RUN_ID"],"github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],
        "native_executable_git_blob":exe_blob,"decades_commit":fresh["decades_commit"],
        "johto_candidate_payload_sha256":fresh["johto_candidate_payload_sha256"],
        "index_sha256":fresh["index_after_sha256"],"map_count":677,
        "unchanged_origins":{"native":600,"kanto":182,"hoenn":211},"johto_added":77,
        "compiled_johto_connections":42,"compiled_connections_sha256":conn,
        "independent_native_anchor_loads":[{"region":r[0],"anchor":n,"xy":list(r[2:4])}
          for r,n in zip(rows,("Pallet Bedroom","Littleroot Bedroom","New Bark Bedroom"),strict=True)],
        "new_games_without_save":True,"compiled_once":True,"compiled_scope":"PBS and official verification",
        "legacy_rmxp_event_migration_exercised":False,"all_maps_and_support_byte_preserved":True,"tested_cross_world_travel":False,
        "tested_title_selection":False,"android_tested":False,"native_playability_certified":False,
        "reference_review_complete":False,"published":False,"can_install":False,
        "safe_to_merge":False,"allocations":[],
    }


def compare_authored_warps(payload,target):
    def warp_facts(raw):
        source=loads(raw)
        events=mixed.mapping.attributes(source,"RPG::Map","overlay").get("@events")
        REQUIRE(isinstance(events,dict),"Eventos Johto inválidos após compilação.")
        out=[]
        for event_id,event in events.items():
            state=mixed.mapping.attributes(event,"RPG::Event","overlay")
            for page in state["@pages"]:
                page=page.attrs
                ops=page["@list"]
                for command in ops:
                    op=command.attrs
                    if op["@code"]==201:
                        args=op["@parameters"]
                        REQUIRE(len(args)==6 and all(type(n) is int for n in args)
                                and args[0]==0,"Warp Johto passou a usar referência variável.")
                        # Compiler may expand the command list (door animation) but
                        # must not silently change input trigger, tile or arrival.
                        out.append((event_id,state["@x"],state["@y"],page["@trigger"],*args[:5]))
        return sorted(out)

    total=0
    for rel,raw in sorted(payload.items()):
        if not mixed.native_overlay.FILE.fullmatch(Path(rel).name):
            continue
        before=warp_facts(raw)
        after=warp_facts(mixed.READ(target,rel,limit=64_000_000))
        REQUIRE(before==after,"Compilador completo alterou um dos warps Johto: "+rel)
        total+=len(after)
    REQUIRE(total==8,"Os oito warps de Johto não foram preservados.")
    return total


def native_new_bark_config(payload, bedroom, token):
    links={}
    for rel,raw in payload.items():
        if not (m:=mixed.native_overlay.FILE.fullmatch(Path(rel).name)):
            continue
        mid=int(m[1])
        events=loads(raw).attrs["@events"]
        for eid,event in events.items():
            ev=event.attrs
            page,=ev["@pages"]
            first,last=page.attrs["@list"]
            form,dest,x,y,direction,fade=first.attrs["@parameters"]
            REQUIRE(first.attrs["@code"]==201 and last.attrs["@code"]==0 and form==0 and
                    page.attrs["@trigger"]==1 and (mid,dest) not in links,
                    "Configuração New Bark só aceita warps de toque originais.")
            links[(mid,dest)]=(mid,eid,ev["@x"],ev["@y"],dest,x,y)
    REQUIRE(len(links)==8,"A montagem deve incluir oito warps fonte.")
    path=[bedroom]
    for _ in range(3):
        forward=[b for a,b in links if a==path[-1] and b not in path]
        REQUIRE(len(forward)==1 and (forward[0],path[-1]) in links,
                "Abertura não é o caminho reversível esperado a partir do quarto.")
        path.append(forward[0])
    journey=path+list(reversed(path[:-1]))
    rows=[links[(a,b)] for a,b in zip(journey,journey[1:])]
    return ("BLUE_MIXED_NEW_BARK_V1\n"+token+"\n"+"".join(engine.wire_row(row)+"\n" for row in rows)).encode("ascii")


def validate_new_bark_witness(receipt, expected):
    REQUIRE(receipt==expected.replace(b"BLUE_MIXED_NEW_BARK_V1",b"BLUE_MIXED_NEW_BARK_PROOF_V1",1),
            "O motor misto não confirmou as seis portas percorridas de New Bark.")


def compare_full_compiler(game, runner, structural, payload, original_hashes, exe_blob, kanto, hoenn, johto):
    """One full compile of each exact input, with all legacy migration intact."""
    inventory=file_inventory(game)
    inserted_hashes={int(m[1]):mixed.sha(raw) for rel,raw in payload.items()
                     if (m:=mixed.native_overlay.FILE.fullmatch(Path(rel).name))}
    snapshots=[]
    starts=[]
    warp_count=0
    for include_johto in (False,True):
        branch="composed" if include_johto else "baseline"
        with tempfile.TemporaryDirectory(prefix=mixed.SCRATCH_PREFIX,dir=runner) as sandbox:
            work=Path(sandbox)
            target=work/"mixed-native-game"
            profile=work/"profile"
            profile.mkdir()
            copied=copy_runtime(game,target,inventory)
            REQUIRE(delta.snapshot(target)==original_hashes,
                    "Origem A/B não corresponde aos mesmos mapas originais.")
            actual_payload=payload if include_johto else {}
            if include_johto:
                apply_attested(structural,target,actual_payload,copied)
                same_geometry(structural,target,original_hashes,actual_payload,copied)
                starts=anchor_rows(game,target,kanto,hoenn,johto)
            token=secrets.token_hex(12)
            engine.configure(runner/engine.MESA,target,profile,token)
            (target/engine.PROBE).write_bytes((ROOT/"qa/unified_campaign/MixedWorldNativeCheck.rb").read_bytes())
            for rel in (*COMPILED_FILES,"Data/blue-official-validation.txt",MIGRATION_SCOPE):
                path=target/rel
                if path.is_file(): path.unlink()
            print(f"MIXED_FULL_COMPILER_PHASE: {branch}",flush=True)
            run_engine(target,profile,token,compile_only=True,full_legacy=True)
            REQUIRE(mixed.READ(target,engine.COMPILED,optional=True)==token.encode("ascii") and
                    not preflight.present(target/MIGRATION_SCOPE),
                    "O teste A/B não confirmou a compilação integral.")
            REQUIRE(not any((profile/"saves").iterdir()),"A comparação A/B não deve gravar saves.")
            if include_johto:
                connection_proof(target,actual_payload)
                log_compiler_changes(game,target,actual_payload,original_hashes,copied)
            snapshot=delta.capture(target)
            snapshots.append(snapshot)
            if include_johto:
                warp_count=compare_authored_warps(payload,target)
                print("MIXED_FULL_COMPILER_PHASE: boot_full_compiled_three_starts",flush=True)
                with (target/engine.CONFIG).open("xb") as stream:
                    stream.write(ascii_config(starts,token))
                wire=native_new_bark_config(actual_payload,johto,token)
                for rel,raw in {WARP_INPUT:wire, "Data/blue-mixed-johto-player.rb":
                        (ROOT/"qa/unified_campaign/JohtoOpeningNativeCheck.rb").read_bytes()}.items():
                    with (target/rel).open("xb") as stream:
                        stream.write(raw)
                try:
                    run_engine(target,profile,token,compile_only=False)
                    validate_report(mixed.READ(target,engine.RESULT,optional=True),starts,token)
                    validate_new_bark_witness(mixed.READ(target,WARP_RESULT,optional=True),wire)
                except (ValueError,OSError) as exc:
                    phase=mixed.READ(target,PHASE,optional=True) or b"none"
                    raise ValueError(str(exc)+" Full-compile native stage: "+phase.decode("ascii")[:48]) from exc
                REQUIRE(delta.capture(target)==snapshot and not any((profile/"saves").iterdir()),
                        "A abertura do mundo compilado mudou mapas ou gravou um save.")
    result=delta.compare_snapshots(*snapshots,original_hashes,inserted_hashes)
    result.update(schema=3,status="WINDOWS_FULL_RMXP_COMPILER_AB_DIAGNOSTIC_NOT_INSTALLABLE",
                  full_compiler_native_starts=[r[0] for r in starts],
                  full_compiler_native_start_count=len(starts),
                  original_johto_warps_preserved_static=warp_count,
                  exercised_johto_warps_in_mixed_engine=6,
                  mixed_new_bark_warps_scope="bedroom-home-town-lab-and-return",
                  github_commit=os.environ["BLUE_CENSUS_REVISION"],
                  github_run_id=os.environ["GITHUB_RUN_ID"],
                  native_executable_git_blob=exe_blob,
                  compared_counts={"baseline":len(original_hashes),
                                   "composed":len(original_hashes)+len(inserted_hashes)})
    return result, snapshots[-1]


def audit_kalos_sources(scope, target, census, attestation):
    scope=preflight.checked_path(scope,kind="directory")
    REQUIRE(scope==ROOT/"kalos-audit-source" and engine.run_git(scope,"rev-parse","HEAD")==KALOS_AUDIT_SHA,
            "A auditoria Kalos precisa do checkout revisado e separado.")
    checker=preflight.checked_path(scope/"qa/kalos_opening/mixed_donor_compat.py",kind="file",maximum=32_000)
    argv=[sys.executable,"-B",str(checker),"--game",str(target),"--census",str(census),
          "--structural-proof",str(attestation)]
    p=subprocess.run(argv,cwd=scope,stdin=subprocess.DEVNULL,capture_output=True,timeout=180,
                     text=True,encoding="utf-8",check=False)
    REQUIRE(p.returncode==0,"Auditoria Kalos sem alterar instalação bloqueada: "+p.stderr.strip()[-1400:])
    proof=json.loads(p.stdout)
    REQUIRE(proof.get("status")=="KALOS_OPENING_MIXED_DONOR_COMPATIBILITY_ONLY" and
            proof.get("game_booted") is False and proof.get("can_install") is False and
            proof.get("allocations")==[] and proof.get("mixed_maps")==677 and
            len(proof.get("logical_maps",[]))==11 and proof.get("symbolic_ports")==20,
            "Escopo retornado pela auditoria Kalos mudou.")
    return {**proof,"kalos_checkout":KALOS_AUDIT_SHA,"mixed_checkout":os.environ["BLUE_CENSUS_REVISION"]}


def prove_kalos_layout(scope, target, census, attestation, runner):
    from qa.unified_campaign import windows_reference_scan
    from qa.unified_campaign.windows_event_script_triage import Triage
    triage=Triage()
    raw=windows_reference_scan.collect(target,inspect_commands=triage.page)
    lex=triage.report()
    REQUIRE(raw["indexed"]==raw["physical"]==677 and not lex["unread"],
            "O inventário parcial de referências não cobriu a cópia mista.")
    categories=("recognized_literal_targets","loose_decimal_leads_622_699")
    targets={*raw["typed_targets"]}
    for key in categories:
        targets.update(int(mid) for mid in lex[key])
    refs=target.parent/"mixed-partial-references.json"
    with refs.open("x",encoding="utf-8") as stream:
        json.dump({"status":"WINDOWS_QA_PARTIAL_TYPED_AND_LEXICAL_REFERENCES",
                   "review_complete":False,"source_map_count":raw["indexed"],
                   "index_sha256":raw["index_sha256"],"known_targets":sorted(targets)},stream)
    preflight.checked_path(scope/"qa/kalos_opening/mixed_opening_binding.py",kind="file",maximum=32_000)
    child=subprocess.run([sys.executable,"-B","-m","qa.kalos_opening.mixed_opening_binding",
                          "--game",str(target),
                          "--census",str(census),"--structural-proof",str(attestation),
                          "--observed-references",str(refs),"--keep-for-native"],
                         cwd=scope,stdin=subprocess.DEVNULL,capture_output=True,timeout=180,
                         text=True,encoding="utf-8",check=False)
    REQUIRE(child.returncode==0,"Montagem física Kalos de QA bloqueada: "+child.stderr.strip()[-1400:])
    proof=json.loads(child.stdout)
    REQUIRE(proof.get("status")=="WINDOWS_KALOS_11_MAP_OVERLAY_QA_ONLY" and
            proof.get("base_map_count")==677 and proof.get("result_count")==688 and
            proof.get("verified_typed_transfers")==20 and
            proof.get("original_677_map_files_preserved") is True and
            proof.get("reference_review_complete") is False and
            proof.get("can_install") is False and proof.get("allocations")==[],
            "O ensaio físico Kalos retornou outra evidência.")
    with (runner/KALOS_STRUCTURE).open("x",encoding="utf-8") as stream:
        json.dump({**proof,"kalos_checkout":KALOS_AUDIT_SHA,
                   "mixed_checkout":os.environ["BLUE_CENSUS_REVISION"]},stream,indent=2)
        stream.write("\n")
    print("MIXED_KALOS_STRUCTURE: 688_MAPS_677_ORIGINALS_20_TRANSFERS_QA_ONLY",flush=True)


def kalos_opening_wire(target,added,homes,infos,token):
    # Decode the actual bound QA maps, not a list of public/production IDs.
    names={infos[i].attrs["@name"]:i for i in added}
    base=(b"Kalos QA - Quarto",b"Kalos QA - Casa (terreo)",b"Kalos QA - Vaniville",
          b"Kalos QA - Rota 1 - Trilha de Vaniville")
    REQUIRE(set(base)<=names.keys() and names[base[0]]==homes[0],"Elo inicial Kalos não confere.")
    nodes=[names[label] for label in base]
    graph={}
    for src in sorted(added):
        world=loads(mixed.READ(target,preflight.map_path(src))).attrs
        for eid,event in world["@events"].items():
            ev=event.attrs
            page,=ev["@pages"]
            door=page.attrs["@list"][0]
            args=door.attrs["@parameters"]
            REQUIRE(door.attrs["@code"]==201 and len(args)==6 and args[0]==0 and args[1] in added
                    and page.attrs["@trigger"]==1 and (src,args[1]) not in graph,
                    "Porta não é transferência direta de Kalos.")
            graph[(src,args[1])]=(src,eid,ev["@x"],ev["@y"],*args[1:4])
    REQUIRE(len(graph)==20,"Há diferença nas portas Kalos no snapshot criado.")
    chain=nodes+list(reversed(nodes[:-1]))
    rows=[graph[(a,b)] for a,b in zip(chain,chain[1:])]
    return ("BLUE_MIXED_KALOS_OPENING_V1\n"+token+"\n"+
            "".join(engine.wire_row(row)+"\n" for row in rows)).encode("ascii")


def validated_synthetic_saves(target,profile,rows,token):
    labels=[r[0] for r in rows]
    expected=("\n".join(["BLUE_MIXED_SYNTHETIC_SAVE_PROOF_V1",token,*labels])+"\n").encode("ascii")
    REQUIRE(labels==list(REGIONS)+["KALOS"] and
            mixed.READ(target,SYNTHETIC_SAVE_PROOF,optional=True)==expected,
            "Não há prova nativa inédita de reabertura dos quatro saves sintéticos.")
    root=preflight.checked_path(profile/"saves",kind="directory")
    paths=sorted(root.iterdir())
    REQUIRE([p.name for p in paths]==sorted(f"Blue Mixed QA {key}.rxdata" for key in labels),
            "Inventário de saves escapou da pasta sintética.")
    for path in paths:
        preflight.checked_path(path,kind="file",maximum=67_108_864)


def boot_kalos_688(game,runner,structural,payload,hashes,kanto,hoenn,johto,control=None,*,focused_save=False):
    side=structural.parent/"kalos-map-inventory-only"
    side=preflight.checked_path(side,kind="directory")
    with tempfile.TemporaryDirectory(prefix=mixed.SCRATCH_PREFIX,dir=runner) as stage:
        scratch=Path(stage)
        target=scratch/"mixed-native-game"
        profile=scratch/"profile"
        profile.mkdir()
        copied=copy_runtime(game,target,file_inventory(game))
        apply_attested(structural,target,payload,copied)
        same_geometry(structural,target,hashes,payload,copied)
        three=anchor_rows(game,target,kanto,hoenn,johto)
        before=delta.snapshot(target)
        infos,paths,_=preflight.checked_inventory(side)
        REQUIRE(len(before)==677 and len(infos)==len(paths)==688 and set(before)<=paths.keys(),
                "A prova Kalos de 688 mapas não corresponde à base protegida.")
        REQUIRE({i:preflight.digest(paths[i]) for i in before}==before,
                "Snapshot de Kalos alterou um dos 677 mapas anteriores.")
        homes=[mid for mid,obj in infos.items() if mid not in before and
               obj.attrs["@name"]==b"Kalos QA - Quarto"]
        REQUIRE(len(homes)==1,"O quarto Kalos não é único no índice QA.")
        for mid in sorted(paths.keys()-before.keys()):
            rel=preflight.map_path(mid)
            with (target/rel).open("xb") as stream:
                stream.write(mixed.READ(side,rel))
        for rel in (mixed.TILES,mixed.INFOS):
            if rel==mixed.TILES:
                REQUIRE(mixed.READ(target,rel)==mixed.READ(side,rel),"Tilesets entre camadas divergem.")
            else:
                engine.atomic(target/rel,mixed.READ(side,rel))
        wanted={i:preflight.digest(p) for i,p in paths.items()}
        REQUIRE(delta.snapshot(target)==wanted,"Alias efêmero não corresponde ao snapshot auditado.")
        k=homes[0]
        room=loads(mixed.READ(target,preflight.map_path(k))).attrs
        x,y=(2,1)
        REQUIRE(0<=x<room["@width"] and 0<=y<room["@height"],"Spawn Kalos está fora do quarto.")
        rows=[*three,("KALOS",k,x,y,room["@width"],room["@height"],room["@tileset_id"])]
        metadata=b"".join(f"[{i:03d}]\nName = Kalos QA\n".encode("ascii") for i in sorted(paths.keys()-before.keys()))
        with (target/"PBS/map_metadata_kalos_mixed_qa.txt").open("xb") as stream:
            stream.write(metadata)
        token=secrets.token_hex(12)
        engine.configure(runner/engine.MESA,target,profile,token)
        for rel,raw in {engine.PROBE:(ROOT/"qa/unified_campaign/MixedWorldNativeCheck.rb").read_bytes(),
                        engine.CONFIG:ascii_config(rows,token)}.items():
            with (target/rel).open("xb") as stream:
                stream.write(raw)
        for rel in (*COMPILED_FILES,"Data/blue-official-validation.txt",MIGRATION_SCOPE):
            path=target/rel
            if path.is_file(): path.unlink()
        added=set(paths)-set(before)
        full=control is not None or focused_save
        wire=kalos_opening_wire(target,added,homes,infos,token) if full else None
        print("MIXED_KALOS_688_PHASE: "+("compile_full" if full else "compile_PBS"),flush=True)
        run_engine(target,profile,token,compile_only=True,full_legacy=full)
        REQUIRE(mixed.READ(target,engine.COMPILED,optional=True)==token.encode("ascii") and
                mixed.READ(target,MIGRATION_SCOPE,optional=True)==(None if full else token.encode("ascii")),
                "O escopo de compilação da camada Kalos não conferiu.")
        after=delta.capture(target)
        if control is not None:
            control_maps,control_support=control
            REQUIRE(set(after[0])==set(wanted) and set(control_maps)==set(before) and
                    all(after[0][i]==control_maps[i] for i in before),
                    "Compilar com Kalos alterou algum dos 677 mapas anteriores além do controle.")
            REQUIRE(all(after[1][rel]==control_support[rel] for rel in (*IMMUTABLE_SUPPORT,mixed.TILES)),
                    "Kalos mudou sistema, eventos comuns ou tilesets após compilar.")
            control_index=loads(control_support[mixed.INFOS])
            full_index=loads(after[1][mixed.INFOS])
            REQUIRE(all(full_index[i]==row for i,row in control_index.items()),
                    "MapInfos do compilador mudou mapas já instalados.")
        if full:
            REQUIRE(set(after[0])==set(wanted),"Compilar alterou o conjunto de IDs da cópia mista.")
            for rel,raw in {KALOS_WARP_IN:wire,SYNTHETIC_SAVE_REQUEST:token.encode("ascii"),
                             "Data/blue-mixed-johto-player.rb":
                             (ROOT/"qa/unified_campaign/JohtoOpeningNativeCheck.rb").read_bytes()}.items():
                with (target/rel).open("xb") as stream:
                    stream.write(raw)
        else:
            for rel in IMMUTABLE_SUPPORT:
                REQUIRE(digest_file(target/rel)==copied[rel],"Cópia 688 mudou eventos comuns ou sistema.")
            REQUIRE(after[0]==wanted,"Compilador alterou algum dos 688 mapas da prova.")
        try:
            run_engine(target,profile,token,compile_only=False)
            validate_report(mixed.READ(target,engine.RESULT,optional=True),rows,token)
            if wire:
                REQUIRE(mixed.READ(target,KALOS_WARP_OUT,optional=True)==wire.replace(
                            b"BLUE_MIXED_KALOS_OPENING_V1",b"BLUE_MIXED_KALOS_OPENING_PROOF_V1",1),
                        "Game.exe não confirmou as seis portas de Kalos após compilar.")
            if full:
                validated_synthetic_saves(target,profile,rows,token)
        except (ValueError,OSError) as exc:
            phase=mixed.READ(target,PHASE,optional=True) or b"none"
            raise ValueError(str(exc)+" Kalos native stage: "+phase.decode("ascii",errors="replace")[:52]) from exc
        REQUIRE(delta.capture(target)==after and (full or not any((profile/"saves").iterdir())),
                "A abertura conjunta mudou mapas ou registrou save.")
    with (runner/KALOS_NATIVE).open("x",encoding="utf-8") as stream:
        json.dump({"status":"WINDOWS_688_NATIVE_FOUR_STARTS_QA_ONLY",
                   "map_count":688,"regions_started":[r[0] for r in rows],
                   "compiled_scope":("full compiler including legacy map migration" if full else
                                     "PBS and official verification, no legacy map migration"),
                   "same_677_maps_as_full_control": True if control is not None else None,
                   "focused_save_without_concurrent_control":focused_save,"kalos_native_round_trip_doors":6 if full else 0,
                   "synthetic_save_slots_reopened":4 if full else 0,"live_or_legacy_saves_accessed":False,
                   "legacy_save_migration_tested":False,
                   "menu_unverified_install_block_preserved":full,
                   "permanent_allocations":[],"can_install":False,"ready":False,
                   "cross_region_travel":False,"title_selection":False,"published":False,
                   "git_checkout":os.environ["BLUE_CENSUS_REVISION"]},stream,indent=2)
        stream.write("\n")
    if full:
        print("MIXED_NATIVE_SYNTHETIC_SAVE_REOPEN: FOUR_REGIONS_QA_ONLY",flush=True)
    print("MIXED_KALOS_688_NATIVE: "+("FOUR_STARTS_SIX_KALOS_DOORS_FULL_COMPILER_QA_ONLY" if full
                                    else "FOUR_REGIONAL_STARTS_QA_ONLY"),flush=True)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--census",required=True,type=Path)
    p.add_argument("--structural-proof",required=True,type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--full-compiler-ab",action="store_true")
    mode.add_argument("--focused-save",action="store_true",
                      help="Compile the exact disposable 688-map composition once; no A/B claim.")
    p.add_argument("--kalos-audit-dir",type=Path)
    args=p.parse_args(argv)
    if args.focused_save and not args.kalos_audit_dir:
        p.error("--focused-save requires --kalos-audit-dir")
    try:
        runner=mixed.this_windows_ci()
        game=preflight.checked_path(ROOT/"game",kind="directory")
        revision=engine.run_git(ROOT,"rev-parse","HEAD")
        REQUIRE(re.fullmatch(r"[a-f0-9]{40}",revision) and revision==os.environ["BLUE_CENSUS_REVISION"],
                "O checkout não corresponde à revisão solicitada.")
        before=read_attestation(args.structural_proof,runner)
        census=preflight.checked_path(args.census,kind="file",maximum=preflight.MAX_JSON)
        REQUIRE(census.is_relative_to(runner),"Censo precisa estar no runner.")
        output=runner/RECEIPT
        REQUIRE(not preflight.present(output),"Recibo misto anterior existe.")
        exe_blob=engine.verify_engine(game)
        result=[]
        ab=[]
        kalos=[]
        def after_layout(target):
            result=audit_kalos_sources(args.kalos_audit_dir,target,census,args.structural_proof.resolve())
            output=runner/KALOS_AUDIT
            with output.open("x",encoding="utf-8") as stream:
                json.dump(result,stream,indent=2); stream.write("\n")
            print("MIXED_KALOS_DONOR_COMPATIBILITY: 11_MAPS_20_SYMBOLIC_PORTS_NO_IDS",flush=True)
            prove_kalos_layout(args.kalos_audit_dir.resolve(),target,census,args.structural_proof.resolve(),runner)
            kalos.append(result)
        def stage(structural,fresh,payload,hashes,kanto,hoenn,johto):
            if args.focused_save:
                assert_attestation(before,fresh)
                prepared=structural.parent/"mixed-native-game"
                copied=copy_runtime(game,prepared,file_inventory(game))
                apply_attested(structural,prepared,payload,copied)
                same_geometry(structural,prepared,hashes,payload,copied)
                after_layout(prepared)
                same_geometry(structural,prepared,hashes,payload,copied)
                shutil.rmtree(prepared)
                boot_kalos_688(game,runner,structural,payload,hashes,kanto,hoenn,johto,focused_save=True)
                shutil.rmtree(structural.parent/"kalos-map-inventory-only")
                return
            result.append(boot(game,runner,before,exe_blob,structural,fresh,payload,hashes,kanto,hoenn,johto,
                               after_layout=after_layout if args.kalos_audit_dir else None))
            # Release the 677-map PBS smoke copy before another full copy.
            shutil.rmtree(structural.parent/"mixed-native-game")
            control=None
            if args.full_compiler_ab:
                diff,control=compare_full_compiler(game,runner,structural,payload,hashes,exe_blob,kanto,hoenn,johto)
                ab.append(diff)
            if args.kalos_audit_dir:
                REQUIRE(control is None or ab[0]["no_extra_native_migration_impact"],
                        "Não avance a 688 se a integração de Johto mudou mapas do controle.")
                boot_kalos_688(game,runner,structural,payload,hashes,kanto,hoenn,johto,control)
                shutil.rmtree(structural.parent/"kalos-map-inventory-only")
        mixed.trial(game,runner,census,after_proof=stage)
        if args.focused_save:
            REQUIRE(len(kalos)==1 and preflight.present(runner/KALOS_NATIVE),
                    "A prova focada de save não chegou à cópia compilada.")
            return 0
        REQUIRE(len(result)==1,"A montagem não chegou ao teste nativo.")
        REQUIRE(not args.kalos_audit_dir or len(kalos)==1,"Auditoria Kalos não chegou à montagem.")
        with output.open("x",encoding="utf-8") as stream:
            json.dump(result[0],stream,indent=2); stream.write("\n")
        print(result[0]["status"],flush=True)
        if args.full_compiler_ab:
            REQUIRE(len(ab)==1,"A/B não foi concluído.")
            with (runner/DELTA).open("x",encoding="utf-8") as stream:
                json.dump(ab[0],stream,indent=2); stream.write("\n")
            print("MIXED_FULL_COMPILER_AB: "+json.dumps(ab[0],sort_keys=True),flush=True)
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as error:
        p.exit(2,"Prova mista bloqueada: "+str(error)+"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
