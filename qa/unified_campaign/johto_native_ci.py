"""Source-built native Johto smoke, GitHub-hosted Windows runner only."""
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
import subprocess
import sys
import tempfile
import zlib

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_route32_gatehouse as gatehouse
from qa.unified_campaign import johto_route32_coast as coast
from qa.unified_campaign import johto_union_cave_trial as union
from server.ruby_marshal import loads, text

ROOT = preview.PROJECT
PROBE = "Data/blue-johto-native-check.rb"
CONFIG = "Data/blue-johto-native-config.txt"
RESULT = "Data/blue-johto-native-result.txt"
ERROR = "Data/blue-johto-native-error.txt"
AUTOSAVE_PLUGIN = "Plugins/Auto Multi Save/Auto Multi Save.rb"
AUTOSAVE_SHA256 = "623dcdf5cc1498cf22bdd41a17c3bd51f12ea9eb3215d107794db65321171d44"
FALKNER_STAGE = "Data/blue-johto-falkner-proof-stage.txt"
FALKNER_MODULES = {
    "Data/blue-johto-falkner-pilot-source.rb":("scripts/regions/JohtoPilot.rb",
      "994b6a1bf02896475e638452523d7f4ca0a873576bd1423723a779c244a2cfda"),
    "Data/blue-johto-falkner-violet-source.rb":("scripts/regions/JohtoViolet.rb",
      "d62186ee4a1bf99546b2fb61a510da7103425ff154abb45c7a990cf698e6a6f8"),
}
COMPILED = "Data/blue-johto-native-compiled.txt"
RECEIPT = "blue-johto-opening-windows-receipt.json"
MESA = "blue-johto-mesa"
PROFILE = "profile"
REQUIRE = opening.require
# Installer downloads public Jan/Gen9 prerequisites via the existing pinned
# restore.py. No third-party CI action needs write tokens or private bundles.


def only_ci():
    e = os.environ
    REQUIRE(os.name=="nt" and e.get("GITHUB_ACTIONS")=="true" and
            e.get("RUNNER_ENVIRONMENT")=="github-hosted" and
            e.get("RUNNER_OS")=="Windows" and e.get("RUNNER_ARCH")=="X64" and
            bool(e.get("RUNNER_TEMP")) and bool(e.get("GITHUB_WORKSPACE")) and
            ROOT==Path(e["GITHUB_WORKSPACE"]).resolve(),
            "Execução nativa exige runner Windows x64 hospedado pelo GitHub; nenhum PC local.")
    return source.safe_cache(Path(e["RUNNER_TEMP"]))


def run_git(game, *args):
    return subprocess.check_output(["git","-C",str(game),*args],
                                   text=True,timeout=35,stdin=subprocess.DEVNULL).strip()


def verify_engine(game):
    REQUIRE(run_git(game,"rev-parse","HEAD")==preview.BASE_REV,"Commit público Decades inesperado.")
    tree=run_git(game,"rev-parse",f"{preview.BASE_REV}:Game.exe")
    digest=run_git(game,"hash-object","Game.exe")
    REQUIRE(re.fullmatch(r"[a-f0-9]{40}",tree) and digest==tree,
            "Game.exe não corresponde ao commit Decades fixado.")
    for file in ("Game.ini","mkxp.json","Data/Scripts.rxdata",overlay.SYSTEM,
                 overlay.INFOS,overlay.TILES,"PBS/pokemon.txt"):
        REQUIRE(bool(overlay.read(game,file)),"Base incompleta: "+file)
    return tree


def digest_files(root):
    out={}
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:]=[n for n in dirs if n!=".git"]
        p=Path(directory)
        for entry in [p/n for n in dirs+files]:
            info=entry.lstat()
            REQUIRE(not stat.S_ISLNK(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400,
                    "A base oficial ou cópia contém link indireto.")
        for n in files:
            f=p/n
            with f.open("rb") as stream:
                out[f.relative_to(root).as_posix()]=hashlib.file_digest(stream,"sha256").hexdigest()
    return out


def atomic(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".johto-smoke-",delete=False) as f:
        tmp=Path(f.name); f.write(raw)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def patch_main(main, *, compile_only, token, gatehouse_only=False, coast_only=False, union_only=False):
    REQUIRE(sum((gatehouse_only,coast_only,union_only)) <= 1 and re.fullmatch(r"[a-f0-9]{24}",token) is not None,
            "Token ou modo de CI inválido.")
    main=main.replace("\r\n","\n")
    anchors=("    PluginManager.runPlugins\n","    Compiler.main\n","    Game.set_up_system\n")
    REQUIRE(all(main.count(mark)==1 for mark in anchors) and [main.index(mark) for mark in anchors]==
            sorted(main.index(mark) for mark in anchors) and PROBE not in main,
            "Main de Essentials não corresponde à receita nativa revisada.")
    plugins, compiler, setup = anchors
    errors='''    Object.send(:define_method, :pbPrintException) do |error|
      report = [error.class, error.message, *Array(error.backtrace).first(14)].join("\\n")
      File.binwrite("'''+ERROR+'''", report)
      warn report
      exit! 1
    end
'''
    main=main.replace(plugins,("    $DEBUG = true\n" if compile_only else "")+errors+plugins+f'''
    load "{PROBE}"
    JohtoOpeningNativeCheck.isolate_save_directory
''')
    if compile_only:
        return main.replace(compiler, f'''    begin
      Compiler.main
    rescue SystemExit => finished
      # Official Blue verification intentionally terminates at Compiler.main.
      # Only accept that path after its fresh proof and successful status.
      proof = "Data/blue-official-validation.txt"
      raise unless finished.success? && File.file?(proof)
      report = File.binread(proof, 64000)
      unless report.lines.any? {{ |line| line.strip == "RESULT=PASS" }}
        detail = report.lines.find {{ |line| line.start_with?("RESULT=") }}
        raise "Johto QA: verificação oficial não passou: #{{detail.to_s.strip}}"
      end
      raise "Johto QA: verificador oficial não concluiu" if File.file?("Data/blue-verify-request.txt")
    end
    raise "Johto QA: conexões não compiladas" unless File.file?("Data/map_connections.dat")
    File.binwrite("{COMPILED}", "{token}")
    exit
''')
    if gatehouse_only:
        boot=f'load "{gatehouse.HARNESS}"\n      JohtoRoute32GatehouseNativeCheck.run("{CONFIG}", "{RESULT}")'
    elif union_only:
        boot=f'load "{union.HARNESS}"\n      JohtoUnionCaveTrialCheck.run("{CONFIG}", "{RESULT}")'
    elif coast_only:
        boot=f'load "{coast.HARNESS}"\n      JohtoRoute32CoastCheck.run("{CONFIG}", "{RESULT}")'
    else:
        boot=f'JohtoOpeningNativeCheck.run("{CONFIG}", "{RESULT}")'
    return main.replace(compiler,"").replace(setup,setup+f'''
    begin
      {boot}
    rescue Exception => error
      pbPrintException(error)
    end
    exit
''')


def patch_runtime(raw, *, compile_only, token, gatehouse_only=False, coast_only=False, union_only=False):
    from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
    rows=Marshal(raw).read()
    main=[r for r in rows if isinstance(r,list) and len(r)>=3 and r[1]==b"Main"]
    REQUIRE(len(main)==1,"Main RMXP ausente ou duplicado.")
    body=zlib.decompress(main[0][2]).decode("utf-8")
    main[0][2]=RubyString(zlib.compress(patch_main(body,compile_only=compile_only,token=token,gatehouse_only=gatehouse_only,coast_only=coast_only,union_only=union_only).encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def run_engine(game, profile, token, *, compile_only, timeout, gatehouse_only=False, coast_only=False, union_only=False):
    scripts=game/"Data/Scripts.rxdata"
    original=overlay.read(game,"Data/Scripts.rxdata")
    patch=patch_runtime(original,compile_only=compile_only,token=token,gatehouse_only=gatehouse_only,coast_only=coast_only,union_only=union_only)
    profile=source.safe_cache(profile)
    app=profile/"appdata"; local=profile/"localappdata"
    app.mkdir(exist_ok=True); local.mkdir(exist_ok=True)
    env={k:v for k,v in os.environ.items() if "TOKEN" not in k.upper() and "SECRET" not in k.upper()}
    env.update(APPDATA=str(app), LOCALAPPDATA=str(local), USERPROFILE=str(profile),
               BLUE_JOHTO_QA_PROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    phase="compile" if compile_only else "smoke"
    log=profile/f"{phase}.log"
    atomic(scripts,patch)
    try:
        with log.open("xb") as output:
            result=subprocess.run([str(game/"Game.exe"),*(["debug"] if compile_only else [])],
                         cwd=game,env=env,check=False,timeout=timeout,stdout=output,
                         stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        if result.returncode:
            raise ValueError(f"Game.exe falhou em {phase} ({result.returncode}). "+diagnostic(game,log))
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"Game.exe excedeu {timeout}s em {phase}. "+diagnostic(game,log)) from error
    finally:
        atomic(scripts,original)


def diagnostic(game, log):
    marker=overlay.read(game,FALKNER_STAGE,optional=True,limit=128)
    gate=("\nFALKNER_STAGE="+marker.decode("ascii",errors="replace")) if marker else ""
    for file in (game/ERROR,game/"errorlog.txt",log):
        if file.is_file() and not file.is_symlink():
            with file.open("rb") as f:
                f.seek(max(0,file.stat().st_size-3200))
                msg=f.read().decode("utf-8",errors="replace").strip()
                if msg:
                    return gate+"\n"+msg
    return gate


def jsonc(raw):
    # mkxp's generated file can contain line comments and trailing commas.
    string_or_comment = r'"(?:[^"\\]|\\.)*"|//[^\r\n]*'
    raw = re.sub(string_or_comment,lambda m:"" if m[0].startswith("//") else m[0],raw)
    stripped = re.sub(r'"(?:[^"\\]|\\.)*"|,(?=\s*[}\]])',
                      lambda m:"" if m[0]=="," else m[0],raw)
    values=json.loads(stripped)
    REQUIRE(isinstance(values,dict),"mkxp.json não é um objeto.")
    return values


def configure(graphics, game, profile, token):
    mkxp=game/"mkxp.json"
    values=jsonc(overlay.read(game,"mkxp.json").decode("utf-8-sig"))
    REQUIRE(not any("save" in k.casefold() or "userdata" in k.casefold() for k in values),
            "mkxp tem caminho próprio de save; smoke recusado.")
    values.update(dataPathApp="BlueJohtoOpeningQA-"+token, dataPathOrg="BlueStoryQA",
                  windowTitle="Blue New Bark Windows QA")
    atomic(mkxp,(json.dumps(values,indent=2)+"\n").encode("utf-8"))
    selected={}
    for p in graphics.rglob("*.dll"):
        if p.parent.name.lower()!="x64":
            continue
        data=overlay.read(graphics,p.relative_to(graphics).as_posix(),limit=200_000_000)
        REQUIRE(p.name.casefold() not in selected and data.startswith(b"MZ"),"Driver CI inválido.")
        selected[p.name.casefold()]=(p.name,data)
    REQUIRE("opengl32.dll" in selected,"Mesa x64 pinada não contém opengl32.dll.")
    for name,data in selected.values():
        dest=game/name
        if dest.exists():
            REQUIRE(overlay.read(game,name)==data,"Driver colide com DLL oficial: "+name)
        else:
            with dest.open("xb") as f:
                f.write(data)
    (profile/"saves").mkdir()


def compiled_connections(game, payload, scenario):
    raw=overlay.read(game,"Data/map_connections.dat")
    rows=loads(raw)
    candidates={int(m[1]) for path in payload if (m:=overlay.FILE.fullmatch(Path(path).name))}
    REQUIRE(isinstance(rows,list) and all(isinstance(r,list) and len(r)==6 for r in rows),
            "Engine não produziu conexões no formato nativo.")
    seen=[r for r in rows if r[0] in candidates or r[3] in candidates]
    REQUIRE(len(seen)==42 and all(r[0] in candidates and r[3] in candidates for r in seen),
            "As 42 conexões devem ser internas: 41 da fonte e a candidata de Violet.")
    ensure_no_route32_bypass(seen,scenario["route32"])
    confirm_route30_connections(seen, scenario["r30"])
    rid,vid=(scenario["violet"][n][0] for n in ("route_border","violet_border"))
    crossing=[(r[0],text(r[1]),r[2],r[3],text(r[4]),r[5]) for r in seen
              if {r[0],r[3]}=={rid,vid}]
    REQUIRE(crossing==[(vid,"E",6,rid,"W",0)],"A conexão candidata Rota 31/Violet não compilou corretamente.")
    return hashlib.sha256(raw).hexdigest()

def ensure_no_route32_bypass(connections,plan):
    gate=plan["gate"]
    pair={gate["source"],gate["destination"]}
    REQUIRE(not any({r[0],r[3]}==pair for r in connections),
            "A conexão compilada direta Violet–R32 contorna a insígnia.")

def confirm_route30_connections(rows, markers):
    a, b, _, c, _ = markers
    required={a[0],b[0],c[0]}
    points=[(r[0],text(r[1]),r[2],r[3],text(r[4]),r[5]) for r in rows
            if r[0] in required and r[3] in required]
    REQUIRE(len(points)==2 and set(points)=={
        (a[0],"N",21,b[0],"S",0), (c[0],"S",22,b[0],"N",0)},
        "As duas bordas compiladas Cherrygrove–R30–R31 divergem da fonte.")


def validate_runtime_proof(proof, scenario, token):
    native=proof.get("doors",[])
    planned=scenario.get("doors",[])
    REQUIRE(proof.get("token")==token and proof.get("boot")==scenario["spawn"] and
            isinstance(native,list) and len(native)==len(planned)==6
            and proof.get("round_trip") is True and proof.get("saved_and_reloaded") is True
            and proof.get("isolated_save") is True
            and proof.get("saved_at")==[planned[2]["destination"],*planned[2]["arrival"]],
            "O Game.exe não registrou Novo Jogo, seis portas e save/abertura.")
    validate_transfers(native, planned)
    route, want = proof.get("r29",{}), scenario["r29"]
    REQUIRE(route.get("spawn")==want["spawn"] and route.get("finish")==want["spawn"]
            and route.get("city")==want["city"] and len(want["doors"])==2
            and len(route.get("doors",[]))==2 and len(route.get("walks",[]))==2,
            "Game.exe não registrou os dois lados e os dois marcos secos da Rota 29.")
    validate_transfers(route["doors"], want["doors"])
    outbound, inbound = want["doors"]
    legs = [(want["spawn"][1:], outbound["threshold"], route["doors"][0]["steps"]),
            (outbound["arrival"], want["city"][1:], route["walks"][0]),
            (want["city"][1:], inbound["threshold"], route["doors"][1]["steps"]),
            (inbound["arrival"], want["spawn"][1:], route["walks"][1])]
    route_steps_valid(legs)
    c_entrance, r30_south, r30_north, r31_south, r31_waypoint = scenario["r30"]
    extension=proof.get("r30",{})
    REQUIRE(extension.get("borders")==[
        [*c_entrance,8,*r30_south], [*r30_north,8,*r31_south],
        [*r31_south,2,*r30_north], [*r30_south,2,*c_entrance]]
        and extension.get("reached")==r31_waypoint and extension.get("returned")==want["city"]
        and len(extension.get("walks",[]))==6, "Game.exe não comprovou as quatro passagens PBS ou o marco R31.")
    stations=[want["city"],c_entrance,r30_south,r30_north,r31_south,r31_waypoint]
    pairs=[(stations[i],stations[i+1]) for i in (0,2,4)]
    pairs += [(b,a) for a,b in reversed(pairs)]
    REQUIRE(all(a[0]==b[0] for a,b in pairs),"Percurso seco mudou de mapa sem borda.")
    route_steps_valid([(a[1:],b[1:],n) for (a,b),n in zip(pairs,extension["walks"],strict=True)])
    steps=sum(n for _,_,n in legs)+sum(extension["walks"])+len(extension["borders"])
    gate= scenario["route32"]["gate"]
    ret= scenario["route32"]["return"]
    steps+=validate_violet(proof.get("violet",{}),scenario["violet"],r31_waypoint,
                           scenario["sprout"]["outside"],[ret["destination"],*ret["arrival"]])
    steps+=validate_sprout(proof.get("sprout",{}),scenario["sprout"],scenario["violet"]["tower"])
    steps+=validate_gym(proof.get("gym",{}),scenario["gym"],[gate["source"],*gate["threshold"]])
    steps+=validate_route32(proof.get("route32",{}),scenario["route32"],
                            scenario["sprout"]["outside"],scenario["gym"]["outside"])
    autos = proof.get("synthetic_autosaves")
    opening_steps = sum(d["steps"] for d in native)
    # The synthetic Player can survive the second Game.start_new; the
    # receipt must show either that exact inherited count or a fresh zero.
    # Both exact negative-border attempts must finish their stationary stock
    # bump separately, each with one observed native step callback.
    denied_bumps=len(scenario["route32"]["bypass"])
    REQUIRE(isinstance(autos,list) and len(autos)==6 and all(type(v) is int for v in autos)
            and 0 < opening_steps < 300 and autos[0] in (0,opening_steps) and
            600 <= steps < 900 and denied_bumps == autos[4] == 2 and autos[5] == 1 and
            autos[1] == steps + denied_bumps + autos[5] and
            autos[2:4] == [(autos[0]+autos[1])%300,(autos[0]+autos[1])//300] and autos[3] in (2,3),
            "Game.exe não comprovou a cadência observada dos autosaves sintéticos.")


def validate_violet(got,want,south,outside,return_r32):
    route,city,tower=(want[n] for n in ("route_border","violet_border","tower"))
    REQUIRE(got.get("borders")==[[*route,4,*city],[*city,6,*route]]
            and got.get("tower")==tower and got.get("returned")==south
            and len(got.get("walks",[]))==4 and len(got.get("doors",[]))==len(want["doors"])==6,
            "Game.exe não comprovou o corredor de ida/volta até a porta externa da Torre.")
    validate_transfers(got["doors"],want["doors"])
    starts=[south,[south[0],*want["doors"][0]["arrival"]],city,return_r32,route,
            [route[0],*want["doors"][4]["arrival"]]]
    legs=[(a[1:],b["threshold"],d["steps"]) for a,b,d in
          zip(starts,want["doors"],got["doors"],strict=True)]
    for i,marker,n in zip((1,2,3,5),(route,outside,city,south),got["walks"],strict=True):
        legs.append((want["doors"][i]["arrival"],marker[1:],n))
    route_steps_valid(legs)
    return sum(n for _,_,n in legs)+len(got["borders"])


def validate_sprout(got,want,tower):
    inside,outside=(want[n] for n in ("inside","outside"))
    REQUIRE(got.get("waypoint")==inside and got.get("returned")==outside and
            len(got.get("doors",[]))==len(want["doors"])==2,
            "Game.exe não comprovou o interior e a saída da Torre Sprout 1F.")
    enter, leave=want["doors"]
    REQUIRE([enter["source"],*enter["threshold"]]==tower and enter["destination"]==inside[0]
            and leave["source"]==inside[0] and [leave["destination"],*leave["arrival"]]==outside,
            "Portas da Torre Sprout não correspondem à soleira/room.")
    validate_transfers(got["doors"],want["doors"])
    legs=[(outside[1:],enter["threshold"],got["doors"][0]["steps"]),
          (enter["arrival"],inside[1:],got.get("walk_steps")),
          (inside[1:],leave["threshold"],got["doors"][1]["steps"])]
    route_steps_valid(legs)
    return sum(n for _,_,n in legs)


def validate_falkner_combat(combat):
    v=combat.get("version")
    REQUIRE(type(v) is int and v in (0,1),"Versão Falkner não reconhecida.")
    foes=combat.get("foes",[])
    expected=(2,4)[v]
    REQUIRE(combat.get("decision")==1 and combat.get("ko")==len(foes)==expected and
            combat.get("awarded")==1 and combat.get("refused")==2 and combat.get("runs")==1 and
            type(combat.get("choices")) is int and expected<=combat["choices"]<=20 and
            all(re.fullmatch(r"[A-Z][A-Z0-9_]{0,39}", name) and type(lv) is int and
                1<=lv<=100 for name,lv in foes),
            "Game.exe não comprovou o combate e Zephyr nativos, sem duplicar.")


def validate_gym(got,want,previous):
    outside,inside=want["outside"],want["inside"]
    REQUIRE(got.get("waypoint")==inside and got.get("returned")==outside and
            len(got.get("doors",[]))==len(want["doors"])==2 and len(got.get("walk_steps",[]))==2
            and type(got.get("profiles")) is int and got["profiles"]==2,
            "Game.exe não comprovou o ginásio de Violet e as duas equipes de Falkner.")
    enter,exit_=want["doors"]
    REQUIRE(enter["source"]==outside[0]==previous[0] and enter["destination"]==inside[0] and
            tuple(enter["threshold"])==overlay.gym.THRESHOLD and
            exit_["source"]==inside[0] and [exit_["destination"],*exit_["arrival"]]==outside,
            "Portas do ginásio não correspondem à fachada auditada.")
    validate_transfers(got["doors"],want["doors"])
    legs=[(previous[1:],outside[1:],got["walk_steps"][0]),
          (outside[1:],enter["threshold"],got["doors"][0]["steps"]),
          (enter["arrival"],inside[1:],got["walk_steps"][1]),
          (inside[1:],exit_["threshold"],got["doors"][1]["steps"])]
    route_steps_valid(legs)
    validate_falkner_combat(got.get("combat",{}))
    return sum(n for _,_,n in legs)


def validate_route32(got,want,tower_outside,gym_outside):
    gate,ret=want["gate"],want["return"]
    threshold=[gate["source"],*gate["threshold"]]
    arrive=[gate["destination"],*gate["arrival"]]
    border1,border2=want["bypass"]
    tries=got.get("bypass",[])
    REQUIRE(len(tries)==2 and all(len(r)==4 for r in tries) and
            [r[:3] for r in tries]==[border1,border2] and
            all(len(got.get(k,[]))==4 for k in ("before","after","walk")) and
            got["before"][:3]==threshold and got["after"][:3]==arrive and
            got["walk"][:3]==want["waypoint"] and got.get("return"),
            "Game.exe não comprovou dois bloqueios PBS e a passagem só depois de Zephyr.")
    validate_transfers([got["return"]],[ret])
    legs=[(tower_outside[1:],border1[1:],tries[0][3]),
          (border1[1:],border2[1:],tries[1][3]),(border2[1:],threshold[1:],got["before"][3]),
          (gym_outside[1:],threshold[1:],got["after"][3]),
          (arrive[1:],want["waypoint"][1:],got["walk"][3]),
          (want["waypoint"][1:],ret["threshold"],got["return"]["steps"])]
    route_steps_valid(legs)
    return sum(n for _,_,n in legs)


def route_steps_valid(legs):
    for a, b, steps in legs:
        distance = sum(abs(x-y) for x,y in zip(a,b,strict=True))
        REQUIRE(type(steps) is int and distance <= steps <= 500 and (steps-distance)%2==0
                and distance>0, "Game.exe registrou um percurso seco impossível.")


def validate_transfers(native, planned):
    for measured, door in zip(native, planned, strict=True):
        REQUIRE(measured.get("source")==door["source"] and measured.get("event")==door["event"] and
                measured.get("arrived")==[door["destination"],*door["arrival"]] and
                type(measured.get("steps")) is int and measured["steps"]>0,
                "Game.exe não percorreu a transferência esperada.")


def wire_row(values):
    REQUIRE(all(type(v) is int and 0 <= v <= 99999 for v in values), "Campo numérico inválido.")
    return ",".join(map(str, values))


def engine_config(scenario, token):
    route = scenario["r29"]
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}", token) and len(scenario["doors"]) == 6
            and len(route["doors"]) == 2 and len(scenario["r30"])==5,
            "Configuração do smoke inválida.")
    lines = ["JOHTO_SMOKE_CONFIG_V7", token, wire_row(scenario["spawn"]),
             wire_row(route["spawn"]), wire_row(route["city"])]
    def door_row(door):
        return wire_row([door["source"], door["event"], *door["threshold"],
                         door["destination"], *door["arrival"]])
    lines.extend(door_row(d) for d in [*scenario["doors"], *route["doors"]])
    lines.extend(wire_row(marker) for marker in scenario["r30"])
    v=scenario["violet"]
    REQUIRE(len(v["doors"])==6,"Configuração de Violet sem as seis passagens.")
    lines.extend(wire_row(v[name]) for name in ("route_border","violet_border","tower"))
    lines.extend(door_row(d) for d in v["doors"])
    tower=scenario["sprout"]
    REQUIRE(len(tower["doors"])==2,"Configuração da Torre Sprout sem volta.")
    lines.extend(wire_row(tower[name]) for name in ("outside","inside"))
    lines.extend(door_row(d) for d in tower["doors"])
    gym=scenario["gym"]
    REQUIRE(len(gym["doors"])==2,"Configuração do Ginásio sem retorno.")
    lines.extend(wire_row(gym[name]) for name in ("outside","inside"))
    lines.extend(door_row(d) for d in gym["doors"])
    passage=scenario["route32"]
    REQUIRE(len(passage["bypass"])==2,"O gate requer exatamente os dois passos de contorno auditados.")
    lines.extend(door_row(passage[k]) for k in ("gate","return"))
    lines.extend(wire_row(p) for p in [passage["waypoint"],*passage["bypass"]])
    return ("\n".join(lines) + "\n").encode("ascii")


def engine_report(raw):
    REQUIRE(isinstance(raw, bytes) and len(raw) <= 2048 and raw.endswith(b"\n"),
            "Recibo nativo ausente, truncado ou maior que o esperado.")
    lines = raw.decode("ascii").split("\n")
    REQUIRE(len(lines) == 55 and lines[0] == "JOHTO_SMOKE_RESULT_V12"
            and re.fullmatch(r"[a-f0-9]{24}", lines[1]), "Formato de recibo nativo inválido.")
    def row(line, count):
        numbers = line.split(",")
        REQUIRE(len(numbers) == count and all(re.fullmatch(r"0|[1-9][0-9]{0,4}", v) for v in numbers),
                "Linha de recibo nativo inválida.")
        return list(map(int, numbers))
    def door_record(line):
        source_id, event, target, x, y, steps = row(line, 6)
        return {"source":source_id,"event":event,"arrived":[target, x, y],"steps":steps}
    doors=[door_record(line) for line in lines[4:12]]
    values=row(lines[46],7)
    foes=lines[47].split(",")
    REQUIRE(2<=len(foes)<=4 and all(re.fullmatch(r"[A-Z][A-Z0-9_]{0,39}:[1-9][0-9]{0,2}",value)
                                    for value in foes),"Equipe de batalha não é canônica.")
    combat=dict(zip(("version","decision","choices","ko","awarded","refused","runs"),values,strict=True))
    combat["foes"]=[(r.split(":")[0],int(r.split(":")[1])) for r in foes]
    return {"token":lines[1],"boot":row(lines[2],3),"saved_at":row(lines[3],3),
            "doors":doors[:6],"round_trip":True,"saved_and_reloaded":True,"isolated_save":True,
            "r29":{"doors":doors[6:], "spawn":row(lines[12],3), "city":row(lines[13],3),
                   "finish":row(lines[14],3), "walks":row(lines[15],2)},
            "r30":{"borders":[row(line,7) for line in lines[16:20]],
                   "reached":row(lines[20],3), "returned":row(lines[21],3), "walks":row(lines[22],6)},
            "synthetic_autosaves":row(lines[23],6),
            "violet":{"doors":[door_record(l) for l in lines[24:30]],
                      "borders":[row(l,7) for l in lines[30:32]],
                      "tower":row(lines[32],3),"returned":row(lines[33],3),"walks":row(lines[34],4)},
            "sprout":{"doors":[door_record(l) for l in lines[35:37]],
                      "waypoint":row(lines[37],3),"returned":row(lines[38],3),"walk_steps":row(lines[39],1)[0]},
            "gym":{"doors":[door_record(l) for l in lines[40:42]],"waypoint":row(lines[42],3),
                   "returned":row(lines[43],3),"walk_steps":row(lines[44],2),"profiles":row(lines[45],1)[0],
                   "combat":combat},
            "route32":{"bypass":[row(l,4) for l in lines[48:50]],"before":row(lines[50],4),
                       "after":row(lines[51],4),"walk":row(lines[52],4),"return":door_record(lines[53])}}


def falkner_modules(project):
    files={}
    for dest,(path,digest) in FALKNER_MODULES.items():
        raw=overlay.read(project,path,limit=32_000)
        files[dest]=pinned_falkner_lf(raw,path,digest)
    files["Data/blue-johto-falkner-proof.rb"]=overlay.read(
        project,"qa/unified_campaign/JohtoFalknerNativeBattleCheck.rb",limit=32_000)
    REQUIRE(all(files.values()),"Runtime da prova Falkner ausente.")
    return files


def pin_autosave_plugin(raw):
    lf=raw.replace(b"\r\n",b"\n")
    REQUIRE((raw == lf or raw == lf.replace(b"\n",b"\r\n")) and
            hashlib.sha256(lf).hexdigest()==AUTOSAVE_SHA256,
            "Plugin nativo Auto Multi Save mudou; não é seguro atribuir a cadência.")
    return lf


def pinned_falkner_lf(raw,path,digest):
    # Git for Windows can turn every LF of these two tracked Ruby sources
    # into CRLF on checkout. Accept that exact reversible worktree
    # representation, then verify/copy the pinned, canonical LF bytes.
    lf=raw.replace(b"\r\n",b"\n")
    reversible=raw==lf or raw==lf.replace(b"\n",b"\r\n")
    REQUIRE(reversible and b"\r" not in lf and hashlib.sha256(lf).hexdigest()==digest,
            "Runtime Johto mudou: "+path+" (SHA-256 bruto "+hashlib.sha256(raw).hexdigest()+")")
    return lf


def run(*, gatehouse_only=False, coast_only=False, union_only=False):
    runner=only_ci()
    checkout=run_git(ROOT,"rev-parse","HEAD")
    REQUIRE(re.fullmatch(r"[a-f0-9]{40}",checkout) and
            checkout==os.environ.get("BLUE_JOHTO_CI_REVISION"),"Checkout não corresponde ao SHA solicitado.")
    REQUIRE(sum((gatehouse_only,coast_only,union_only)) <= 1,"Selecione somente um ensaio Johto.")
    output=runner/(union.RECEIPT if union_only else coast.RECEIPT if coast_only else gatehouse.RECEIPT if gatehouse_only else RECEIPT)
    REQUIRE(not output.exists() and not output.is_symlink(),"Recibo anterior já existe.")
    graphics=source.safe_cache(runner/MESA)
    REQUIRE(not (ROOT/"game").exists() and not (ROOT/"game").is_symlink()
            and not (ROOT/".blue-work").exists(),"Use checkout limpo, sem cópias ou caches anteriores.")
    from scripts import install_game
    REQUIRE(install_game.BASE_COMMIT==preview.BASE_REV and
            install_game.BASE_URL=="https://github.com/HazyCrazy/Pokemon-Decades.git",
            "Receita do Decades mudou desde a auditoria.")
    token=secrets.token_hex(12)
    with tempfile.TemporaryDirectory(prefix="blue-johto-native-",dir=runner) as tmp:
        sandbox=Path(tmp); game=sandbox/"game"; work=sandbox/".blue-work"
        target=sandbox/"native-game"; profile=sandbox/PROFILE
        profile.mkdir(); work.mkdir()
        print("JOHTO_SMOKE_PHASE: official_decades",flush=True)
        install_game.ensure_base(ROOT,game)
        exe_blob=verify_engine(game)
        print("JOHTO_SMOKE_PHASE: published_author_geometry",flush=True)
        geometry.prepare(work)
        preview.prepare_preview(sandbox)
        stage, _=opening.prepare(sandbox)
        pbs=opening.canonical_pbs(sandbox,ROOT)
        print("JOHTO_SMOKE_PHASE: official_blue_source_recipe",flush=True)
        install_game.install(ROOT,game,skip_kanto=True,install_windows_editor=False)
        REQUIRE(verify_engine(game)==exe_blob,"Restaurador alterou o motor nativo.")
        pin_autosave_plugin(overlay.read(game,AUTOSAVE_PLUGIN,limit=64_000))
        payload, old, scenario=overlay.build(game,stage,pbs)
        if gatehouse_only:
            replacements, candidate=gatehouse.mount(payload,scenario,opening.gate.tools(ROOT))
            REQUIRE(replacements.keys()=={overlay.SYSTEM,f'Data/Map{candidate["map"]:03d}.rxdata'}
                    and replacements.keys() <= payload.keys(),"Escopo da mudança de R32 divergente.")
            payload={**payload,**replacements}
        if coast_only:
            replacements,candidate=coast.mount(payload,scenario,opening.gate.tools(ROOT))
            REQUIRE(replacements.keys()=={overlay.SYSTEM} and overlay.SYSTEM in payload,
                    "Apenas System efêmero pode mudar para o ensaio de costura.")
            payload={**payload,**replacements}
        if union_only:
            replacements,candidate=union.mount(payload,scenario,opening.gate.tools(ROOT))
            wanted={overlay.SYSTEM,*[f"Data/Map{mid:03d}.rxdata" for mid in candidate["ids"]]}
            REQUIRE(replacements.keys()==wanted and wanted <= payload.keys(),
                    "Apenas as duas cópias de mapa e System efêmero podem receber a proposta.")
            payload={**payload,**replacements}
        before=digest_files(game)
        shutil.copytree(game,target,ignore=shutil.ignore_patterns(
            ".git",".blue-backups","saves","Game.rxdata","Game_*.rxdata","Save*.rxdata"))
        overlay.apply_to_copy(game,target,payload,old)
        configure(graphics,target,profile,token)
        probe = {PROBE:overlay.read(ROOT,"qa/unified_campaign/JohtoOpeningNativeCheck.rb",limit=48_000)}
        if gatehouse_only:
            probe.update({gatehouse.HARNESS:overlay.read(
                ROOT,"qa/unified_campaign/JohtoRoute32GatehouseNativeCheck.rb",limit=12_000),
                CONFIG:gatehouse.config(token,candidate)})
        elif coast_only:
            probe.update({coast.HARNESS:overlay.read(
                ROOT,"qa/unified_campaign/JohtoRoute32CoastCheck.rb",limit=12_000),
                CONFIG:coast.config(token,candidate)})
        elif union_only:
            probe.update({union.HARNESS:overlay.read(
                ROOT,"qa/unified_campaign/JohtoUnionCaveTrialCheck.rb",limit=12_000),
                CONFIG:union.config(token,candidate)})
        else:
            probe.update({**falkner_modules(ROOT),CONFIG:engine_config(scenario,token)})
        for rel, raw in probe.items():
            with (target/rel).open("xb") as f:
                f.write(raw)
        # Discard a validation report inherited from the official repository;
        # its request is preserved so the compiler runs the official checks.
        old_report = target/"Data/blue-official-validation.txt"
        if old_report.is_file():
            old_report.unlink()
        print("JOHTO_SMOKE_PHASE: compile_windows_game_exe",flush=True)
        run_engine(target,profile,token,compile_only=True,timeout=360)
        marker = overlay.read(target,COMPILED,optional=True)
        REQUIRE(marker is not None and marker.decode("ascii")==token,
                "Sem recibo inédito da compilação no Game.exe."+
                diagnostic(target,profile/"compile.log"))
        compiled=compiled_connections(target,payload,scenario)
        if coast_only:
            coast.compiled_rows(loads(overlay.read(target,"Data/map_connections.dat")),candidate["ids"])
        if union_only:
            rows=loads(overlay.read(target,"Data/map_connections.dat"))
            REQUIRE(not any(candidate["ids"][1] in (r[0],r[3]) for r in rows),
                    "Union Cave recebeu uma aresta PBS fora da proposta de quatro portas.")
        # Essentials can regenerate RMXP editor metadata. Never boot using
        # compiler-rewritten event map data instead of the audited overlay.
        for rel, raw in payload.items():
            if rel.startswith("Data/") and overlay.read(target,rel,optional=True)!=raw:
                atomic(target/rel,raw)
        if gatehouse_only:
            print("JOHTO_SMOKE_PHASE: native_route32_gatehouse_both_doors_and_main_trail",flush=True)
            run_engine(target,profile,token,compile_only=False,timeout=120,gatehouse_only=True)
            witnessed=gatehouse.proof(overlay.read(target,RESULT,limit=400),token,candidate)
            REQUIRE(digest_files(game)==before and not (ROOT/"game").exists() and
                    overlay.read(target,f'Data/Map{candidate["map"]:03d}.rxdata')==
                    payload[f'Data/Map{candidate["map"]:03d}.rxdata'] and
                    overlay.read(target,overlay.SYSTEM)==payload[overlay.SYSTEM],
                    "O teste de R32 alterou a base ou candidato de QA durante a execução.")
            receipt={
                "schema":1,"status":"WINDOWS_R32_GATEHOUSE_PROBE_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],
                "decades_commit":preview.BASE_REV,"native_executable_git_blob":exe_blob,
                "scope":"two_same_map_touch_doors_route32_main_trail_and_return",
                "compiled_connection_count":42,"compiled_connections_sha256":compiled,
                "base_qa_map_sha256":candidate["base_qa_map_sha256"],
                "candidate_qa_map_sha256":candidate["map_payload_sha256"],
                "fence_layer_delta":[19,3,1,1009,0],
                "previous_violet_return_event_preserved":candidate["original_events_preserved"]==1,
                "source_data_base_untouched":True,"disposable_system_at_route32":True,
                **witnessed,"badge_or_story_tested":False,"v12_violet_gate_not_retested":True,
                "wild_encounters_or_items_tested":False,"existing_saves_accessed":False,"saves_generated":False,
                "whiteport_or_union_cave_or_azalea_tested":False,"android_tested":False,
                "production_ids":False,"published":False,"can_install":False,
            }
            with output.open("x",encoding="utf-8") as f:
                json.dump(receipt,f,indent=2); f.write("\n")
            print(receipt["status"],flush=True)
            return
        if coast_only:
            print("JOHTO_SMOKE_PHASE: native_route32_whiteport_route33_east_cave_exterior",flush=True)
            run_engine(target,profile,token,compile_only=False,timeout=190,coast_only=True)
            witnessed=coast.proof(overlay.read(target,RESULT,limit=600),token,candidate)
            REQUIRE(digest_files(game)==before and not (ROOT/"game").exists() and
                    overlay.read(target,overlay.SYSTEM)==payload[overlay.SYSTEM] and
                    all(overlay.sha(overlay.read(target,f"Data/Map{mid:03d}.rxdata"))==digest
                        for mid,digest in zip(candidate["ids"],candidate["unchanged_map_hashes"],strict=True)),
                    "O ensaio litoral alterou a base ou mapas da prévia.")
            receipt={
                "schema":1,"status":"WINDOWS_R32_AUTHOR_COAST_MOUTH_PROBE_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],
                "decades_commit":preview.BASE_REV,"native_executable_git_blob":exe_blob,
                "scope":"route32_whiteport_route33_author_pbs_east_cave_mouth_exterior_round_trip",
                "compiled_connection_count":42,"compiled_connections_sha256":compiled,
                "three_original_qa_maps_sha256":candidate["unchanged_map_hashes"],
                "two_original_source_pbs_edges":True,"only_ephemeral_system_spawn_changed":True,
                "source_data_base_untouched":True,"new_warps_or_graphics":False,
                **witnessed,"union_cave_entry_or_interior_tested":False,"azalea_tested":False,
                "canon_or_production_route_approved":False,"story_badges_or_encounters_tested":False,
                "existing_saves_accessed":False,"saves_generated":False,"android_tested":False,
                "production_ids":False,"published":False,"can_install":False,
            }
            with output.open("x",encoding="utf-8") as f:
                json.dump(receipt,f,indent=2); f.write("\n")
            print(receipt["status"],flush=True)
            return
        if union_only:
            print("JOHTO_SMOKE_PHASE: native_union_cave_1f_proposed_pairs_round_trip",flush=True)
            run_engine(target,profile,token,compile_only=False,timeout=190,union_only=True)
            witnessed=union.proof(overlay.read(target,RESULT,limit=600),token,candidate)
            REQUIRE(digest_files(game)==before and not (ROOT/"game").exists()
                    and all(overlay.read(target,rel)==blob for rel,blob in replacements.items()),
                    "O ensaio Union Cave alterou a base ou as duas cópias auditadas.")
            receipt={
                "schema":1,"status":"WINDOWS_UNION_CAVE_1F_PROPOSED_PAIRS_PROBE_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],
                "decades_commit":preview.BASE_REV,"native_executable_git_blob":exe_blob,
                "scope":"round_trip_four_touch_events_two_proposed_mouth_pairs_union_cave_1f",
                "geometry_source_sha256":source.SHA256,"hgss_orientation_reference":union.HGSS_URL,
                "hgss_orientation_reference_git_blob":union.HGSS_BLOB,
                "donor_warp_assignments_present":False,"qa_pairing_proposal_only":True,
                "compiled_connection_count":42,"compiled_connections_sha256":compiled,
                "unchanged_r33_and_cave_tiles_sha256":candidate["ground_data_sha256"],
                "preimage_qa_maps_sha256":candidate["before_sha256"],"paired_qa_maps_sha256":candidate["after_sha256"],
                "source_data_base_untouched":True,
                **witnessed,"coast_retested":False,"basements_r33_azalea_seam_tested":False,
                "story_badges_or_encounters_tested":False,"existing_saves_accessed":False,
                "saves_generated":False,"android_tested":False,
                "production_ids":False,"published":False,"can_install":False,
            }
            with output.open("x",encoding="utf-8") as f:
                json.dump(receipt,f,indent=2); f.write("\n")
            print(receipt["status"],flush=True)
            return
        print("JOHTO_SMOKE_PHASE: native_new_bark_saved_sprout_falkner_and_route32_gate",flush=True)
        run_engine(target,profile,token,compile_only=False,timeout=420)
        proof=engine_report(overlay.read(target,RESULT))
        validate_runtime_proof(proof,scenario,token)
        REQUIRE(digest_files(game)==before and not (ROOT/"game").exists(),
                "O smoke alterou a base de origem.")
        route=proof["r29"]
        extension=proof["r30"]
        v=proof["violet"]
        tower=proof["sprout"]
        gym=proof["gym"]
        combat=gym["combat"]
        passage=proof["route32"]
        receipt={"schema":12,"status":"WINDOWS_OPENING_SMOKE_PASSED_NOT_RELEASE_APPROVED",
                 "github_commit":checkout,"decades_commit":preview.BASE_REV,
                 "github_run_id":os.environ["GITHUB_RUN_ID"],"github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],
                 "native_executable_git_blob":exe_blob,
                 "scope":"new_bark_save_sprout_falkner_zephyr_route32_north_lane_return",
                 "map_count":79,"original_qa_map_count":77,"native_warps_walked":19,"new_bark_warps_walked":6,
                 "r29_gate_preserved_not_walked":False,"r29_gate_warps_walked":2,
                 "r29_round_trip":{
                     "starts_on_r29_east_road":True,"cherrygrove_interior_reached":True,
                     "returns_to_r29_east_road":True,"r29_gate_uses_pbs":False,
                     "steps":{"east_to_gate":route["doors"][0]["steps"],"arrival_to_city":route["walks"][0],
                              "city_to_gate":route["doors"][1]["steps"],"arrival_to_east":route["walks"][1]}},
                 "r30_round_trip":{
                     "border_crossings":4,"walked_to_r31_south_waypoint":True,"returned_to_cherrygrove":True,
                     "encounters_or_story_tested":False,"steps":dict(zip(
                         ("city_to_north","r30_south_to_north","r31_south_to_waypoint",
                          "r31_waypoint_to_south","r30_north_to_south","city_north_to_interior"),
                         extension["walks"],strict=True))},
                 "violet_round_trip":{"same_map_touch_transfers":6,"native_border_crossings":2,
                                      "reached_sprout_tower_exterior":True,"entered_tower":True,
                                      "returned_to_r31_south":True,"battles_or_guards_tested":False,
                                      "walk_steps":v["walks"],"touch_approach_steps":[d["steps"] for d in v["doors"]]},
                 "sprout_tower_1f":{"original_project_blueprint":True,"native_doors_walked":2,
                                     "reached_interior_waypoint":True,"returned_to_violet":True,
                                     "interior_walk_steps":tower["walk_steps"],
                                     "upper_floors_or_battles_tested":False},
                 "violet_gym":{"real_exterior_door":[32,30],"own_blueprint":True,
                                "native_doors_walked":2,"returned_to_violet":True,
                                "falkner_sprite_and_position_verified":True,
                                "falkner_native_trainer_profiles":gym["profiles"],
                                "approach_and_interior_steps":gym["walk_steps"],
                                "falkner_native_battle":{"version":combat["version"],"decision":combat["decision"],
                                    "player_move_choices":combat["choices"],"foes_at_start":[
                                        {"species":name,"level":lv} for name,lv in combat["foes"]],
                                    "foes_ko":combat["ko"],"early_and_unready_refusals":combat["refused"],
                                    "zephyr_awards_after_battle":combat["awarded"],"duplicate_awarded":False,
                                    "native_badges_unchanged":True,"rock_smash_tool_is_separate":True,
                                    "starter_and_rival_fixture_only":True,"native_battles":combat["runs"],
                                    "loss_tested":False,"master_win_tested":combat["version"]==1}},
                 "route32":{"old_pbs_direct_row_suspended_in_qa":True,
                             "edge_steps_rejected_before_badge":len(passage["bypass"]),
                             "authored_gate_refused_before_badge":True,"gate_opened_after_same_real_award":True,
                             "north_lane_reached":passage["walk"][1:3],"north_lane_walk_steps":passage["walk"][3],
                             "authored_return_to_violet":True,"full_route_or_azalea_tested":False},
                 "compiled_connection_count":42,"source_compiled_connections_count":41,
                 "original_authored_connection_count":42,"author_row_suspended_in_qa_count":1,
                 "candidate_compiled_connections_count":1,"compiled_connections_sha256":compiled,
                 "synthetic_save_round_trip":True,
                 "synthetic_route_autosave":{"stock_cadence_steps":300,
                                             "stock_plugin_sha256":AUTOSAVE_SHA256,
                                             "opening_steps_inherited":proof["synthetic_autosaves"][0],
                                             "route_steps":proof["synthetic_autosaves"][1]-sum(proof["synthetic_autosaves"][4:6]),
                                             "observed_native_step_callbacks":proof["synthetic_autosaves"][1],
                                             "stationary_border_bump_callbacks":proof["synthetic_autosaves"][4],
                                             "zephyr_gate_landing_callbacks":proof["synthetic_autosaves"][5],
                                             "remaining_steps":proof["synthetic_autosaves"][2],
                                             "disposable_file_count":proof["synthetic_autosaves"][3],
                                             "stock_thresholds_seen":list(range(300,300*(1+proof["synthetic_autosaves"][3]),300)),
                                             "manual_slot_unchanged":True,
                                             "real_saves_accessed":False,"retained":False},
                 "base_untouched":True,"production_ids":False,
                 "android_tested":False,"published":False,"can_install":False}
        with output.open("x",encoding="utf-8") as f:
            json.dump(receipt,f,indent=2); f.write("\n")
        print(receipt["status"],flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--route32-gatehouse",action="store_true")
    modes.add_argument("--route32-coast",action="store_true")
    modes.add_argument("--union-cave-trial",action="store_true")
    args=parser.parse_args()
    try:
        run(gatehouse_only=args.route32_gatehouse,coast_only=args.route32_coast,
            union_only=args.union_cave_trial)
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as error:
        print("Johto smoke não completou pelo runner: "+str(error),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
