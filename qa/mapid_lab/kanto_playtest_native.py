"""Inactive GitHub-hosted Windows driver: no default dispatch or publication."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
import zlib

from qa.mapid_lab import kanto_playtest_runtime_inventory as readiness
from qa.mapid_lab.kanto_playtest_windows_stage import canonical_deployment
from qa.mapid_lab.kanto_route_load_metrics import compare, load_receipt
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-kanto-route-load-native"
BASE = "424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
ANCHOR = "    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND"
SIDE = "Data/blue-mapid-kanto-playtest-qa.rb"
SAVE = Path("Blue MapID Lab") / "Windows Isolado"
SHA = re.compile(r"[0-9a-f]{40}")
SIDE_DIR = Path(__file__).resolve().parent
PROJECT = SIDE_DIR.parents[1]


def inject(archive):
    reader = Marshal(archive)
    rows = reader.read()
    mains = [entry for entry in rows if entry[1] == b"Main"]
    d.need(len(mains) == 1 and reader.i == len(archive), "unexpected native startup archive")
    main = mains[0]
    current = zlib.decompress(main[2]).decode("utf-8")
    d.need(current.count(ANCHOR) == 1 and SIDE not in current,
           "native release provider anchor missing, duplicated, or already instrumented")
    hook = f'''
    if ENV["BLUE_MAPID_KANTO_PLAYTEST_PROOF"]
      begin
        load "{SIDE}"
        BlueMapIDKantoPlaytestQA.run
      rescue LoadError, SyntaxError, StandardError => error
        warn(error.full_message)
        exit! 1
      end
    end
'''
    main[2] = RubyString(zlib.compress(current.replace(ANCHOR, ANCHOR + hook, 1).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


def direction(value):
    return value.decode("ascii") if type(value) is bytes else value


def one_seam(rows):
    found = []
    for row in rows:
        if type(row) is not list or len(row) != 6 or {row[0],row[3]} != {348,352}:
            continue
        row = row[3:6] + row[0:3] if row[0] == 352 else list(row)
        row[1], row[4] = direction(row[1]), direction(row[4])
        found.append(row)
    d.need(len(found)==1, "expected exactly one compiled Route 10 / Lavender connection")
    row, = found
    d.need(row[1]=="S" and row[4]=="N" and all(type(x) is int and 0<=x<=1000 for x in (row[2],row[5])),
           "wrong compiled route orientation or offsets")
    return row


def exact_music(raw, native_rows=None):
    first, *rows = raw.decode("utf-8").splitlines()
    d.need(re.fullmatch(r"BLUE_KANTO_MUSIC_V1\tKANTO\t[0-9a-f]{64}",first), "bad installed music layout")
    scope, wanted = {}, {}
    for line in rows:
        cols=line.split("\t")
        if len(cols)<2 or cols[1] not in {"348","352"}:
            continue
        map_id=cols[1]
        if cols[0]=="SCOPE":
            d.need(len(cols)==4 and map_id not in scope and cols[3]=="0", "nonplayable route music scope")
            scope[map_id] = cols[2]
        if cols[0]=="MAP":
            d.need(len(cols)==5 and map_id not in wanted and
                   re.fullmatch(r"Kanto/[A-Za-z0-9 ._()'&-]+\.(?:mp3|ogg|wav)",cols[2],re.I) and
                   cols[3].isascii() and cols[3].isdigit() and cols[4].isascii() and cols[4].isdigit() and
                   1 <= int(cols[3]) <=100 and 50 <= int(cols[4])<=150, "invalid route music assets")
            wanted[map_id] = [cols[2],int(cols[3]),int(cols[4])]
    d.need(set(scope)=={"348","352"}, "both exact nonpreview music scopes required")
    # The curated Kanto override file need not own every map. In its
    # absence the only alternate witness is that compiled map's native
    # autoplay BGM, with a unique physical asset under Audio/BGM.
    native_rows = native_rows or {}
    for map_id in sorted(scope.keys()-wanted.keys()):
        row = native_rows.get(map_id)
        need_track = isinstance(row,list) and len(row)==3 and type(row[0]) is str and bool(row[0])
        d.need(need_track and type(row[1]) is int and 1<=row[1]<=100 and
               type(row[2]) is int and 50<=row[2]<=150,"no exact native autoplay BGM: "+map_id)
        wanted[map_id] = row
    return wanted


def native_music(game, mid):
    data=loads(readiness.direct(game,f"Data/Map{mid}.rxdata",limit=8_000_000))
    bgm=data.attrs.get("@bgm")
    if data.attrs.get("@autoplay_bgm") is not True or getattr(bgm,"name",None)!="RPG::AudioFile":
        return None
    fields=bgm.attrs
    value=fields.get("@name")
    if type(value) is bytes:
        value=value.decode("utf-8")
    return [value,fields.get("@volume"),fields.get("@pitch")]


def asset_for(game, name):
    r=Path(name)
    d.need(not r.is_absolute() and len(r.parts) in (1,2) and
           all(ch not in name for ch in ("\\","\x00",":")) and
           all(p not in (".","..") for p in r.parts),
           "unsafe native audio name")
    options=[r] if r.suffix else [r.with_name(r.name+ext) for ext in (".ogg",".mp3",".wav",".mid",".midi")]
    matches=[f"Audio/BGM/{p.as_posix()}" for p in options
             if d.all_parents(game/"Audio/BGM"/p).is_file()]
    d.need(len(matches)==1,"missing or ambiguous native BGM asset: "+name)
    return matches[0]


def route_signature(game):
    rels=("Game.exe","Data/Map348.rxdata","Data/Map352.rxdata","Data/Tilesets.rxdata",
          "Data/map_connections.dat","Data/blue-kanto-music.txt")
    selected = {p:d.digest(d.all_parents(game/p)) for p in rels}
    connections = loads(readiness.direct(game,"Data/map_connections.dat"))
    seam = one_seam(connections)
    music = exact_music(readiness.direct(game,"Data/blue-kanto-music.txt"),
                        {str(mid):native_music(game,mid) for mid in (348,352)})
    for track,_,_ in music.values():
        rel = asset_for(game,track)
        selected[rel] = d.digest(d.all_parents(game/rel))
    doc = {"connection":seam,"music":music,"files":selected}
    return {**doc,"geometry":sha256(d.wire(doc)).hexdigest()}


def read_mechanics(raw, nonce, revision):
    d.need(len(raw)<16000, "oversized mechanics receipt")
    doc = json.loads(raw)
    d.need(type(doc) is dict and set(doc)=={"nonce","revision","potions","flash","save_created"} and
           doc["nonce"]==nonce and doc["revision"]==revision and doc["save_created"] is False,
           "wrong mechanics receipt scope")
    potions={"field":12,"battle_active":12,"battle_bench":12,"amounts":[20,60,120]}
    d.need(doc["potions"] == potions, "incomplete native potion cases")
    flash=doc["flash"]
    flags={"native_effect","thunder_required","waterfall_preserved","moves_unchanged"}
    d.need(type(flash) is dict and set(flash)==flags|{"dark_map","radius"} and
           all(flash[k] is True for k in flags) and flash["dark_map"]==350 and
           type(flash["radius"]) is list and len(flash["radius"])==2 and
           all(type(n) is int for n in flash["radius"]) and 0<flash["radius"][0]<flash["radius"][1],
           "incomplete native Flash cases")
    return doc


@contextmanager
def instrument(game, mesa):
    src = d.all_parents(game/"Data/Scripts.rxdata")
    hook = d.all_parents(game/SIDE)
    log = d.all_parents(game/"Data/blue-radical-ai.log")
    d.need(not any(os.path.lexists(p) for p in (hook,log)), "preexisting observer or debug log")
    original = src.read_bytes()
    current = inject(original)
    added = []
    changed = False
    try:
        for relative in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            donor = d.all_parents(mesa/"x64"/relative)
            target = d.all_parents(game/relative)
            d.need(not os.path.lexists(target), "would replace installed renderer")
            if donor.is_file():
                with target.open("xb") as out:
                    added.append(target)
                    out.write(donor.read_bytes())
        d.need(any(p.name=="opengl32.dll" for p in added), "pinned renderer missing")
        with hook.open("xb") as out:
            added.append(hook)
            for name in ("kanto_route_load_probe.rb","kanto_playtest_native.rb"):
                out.write((SIDE_DIR/name).read_bytes() + b"\n")
        changed = True
        src.write_bytes(current)
        yield
    finally:
        if changed:
            src.write_bytes(original)
        for p in reversed(added):
            deadline=time.monotonic()+5
            while True:
                try:
                    p.unlink()
                    break
                except PermissionError:
                    if time.monotonic()>=deadline:
                        raise
                    time.sleep(.10)
        if log.exists():
            d.need(d.all_parents(log).is_file(), "unexpected probe log type")
            log.unlink()
        d.need(src.read_bytes()==original, "failed to restore startup archive")


def one(game, mesa, base, mode, label, revision, signature=None):
    from windows_owned_job import OwnedWindowsJob
    base.mkdir()
    private = {}
    for key, relative in (("APPDATA","roam"),("LOCALAPPDATA","local"),("USERPROFILE","home")):
        p = base/relative
        p.mkdir()
        private[key] = str(p)
    saves = Path(private["APPDATA"])/SAVE
    saves.mkdir(parents=True)
    nonce = secrets.token_hex(16)
    plan = {"nonce":nonce,"revision":revision,"mode":mode,"label":label}
    if signature is not None:
        plan.update({k:signature[k] for k in ("connection","music","geometry")})
    (base/"plan.json").write_bytes(d.wire(plan))
    env = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("PASSWORD","TOKEN","SECRET"))}
    env.update(private, BLUE_MAPID_KANTO_PLAYTEST_PROOF=str(base),
               BLUE_MAPID_KANTO_PLAYTEST_SAVES=str(saves), BLUE_MAPID_KANTO_PLAYTEST_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    log = base/"native.log"
    with instrument(game,mesa):
        with OwnedWindowsJob() as job, log.open("xb") as out:
            job.start(game/"Game.exe",game,env,out,())
            t=time.monotonic()+150
            code=None
            while code is None and time.monotonic()<t:
                code=job.poll(100)
            d.need(code is not None, "native fixture timed out")
    d.need(code==0,"native fixture failed: "+log.read_text("utf-8",errors="replace")[-2500:])
    d.need(not any(saves.iterdir()), "fixture created a save")
    if mode=="mechanics":
        raw=readiness.direct(base,"mechanics.json",limit=16000)
        return read_mechanics(raw,nonce,revision)
    raw=readiness.direct(base,"kanto-route-frames.tsv",limit=512000)
    return load_receipt(raw,label=label,revision=revision,geometry=signature["geometry"],nonce=nonce)


def run(tmp, mesa, candidate):
    d.need(os.name=="nt" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("GITHUB_ACTIONS")=="true" and
           os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REPOSITORY")==REPO and
           os.getenv("GITHUB_REF")==REF and os.getenv("BLUE_MAPID_KANTO_PLAYTEST_AUTHORIZED")=="1" and
           os.getenv("BLUE_MAPID_KANTO_ROUTE_NATIVE_AUTHORIZED")=="1" and SHA.fullmatch(candidate) and
           os.getenv("BLUE_MAPID_KANTO_RUNTIME_REVISION")==candidate and candidate!=BASE and
           tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and mesa.is_relative_to(tmp),
           "specifically authorized disposable Windows runner only")
    deploy = canonical_deployment(tmp)
    d.need(deploy.resolve(strict=True)==deploy and
           d.all_parents(deploy/".mapid-deployment").read_bytes()==d.OWNER.encode("ascii"),
           "disposable deployment marker/path differs")
    state_file = d.all_parents(deploy/"state.json")
    state_bytes = state_file.read_bytes()
    state = d.read_state(deploy)
    d.need(state and state["current"]["revision"]==candidate and state["previous"] and
           state["previous"]["revision"]==BASE, "A/B recipes are not both sealed and installed")
    for app in ("LOCALAPPDATA","APPDATA"):
        d.need(not os.path.lexists(d.all_parents(Path(os.environ[app])/SAVE)), "existing hosted save path")
    proof = d.all_parents(tmp/"blue-mapid-kanto-native-playtest")
    proof.mkdir()
    roots = [d.all_parents(deploy/"versions"/rev) for rev in (BASE,candidate)]
    pins = [state[key]["manifest_sha256"] for key in ("previous","current")]

    def fence():
        d.need(state_file.read_bytes()==state_bytes, "disposable deployment pointer changed")
        for folder,rev,pin in zip(roots,(BASE,candidate),pins,strict=True):
            d.verify(folder,rev,pin)

    fence()
    a,b = (r/"runtime" for r in roots)
    report={"mechanics":None,"cache":None,"routing":None,"failed":[],"release":False}
    try:
        hoenn_source = d.all_parents(tmp / "kqa" / "BlueMapIDLabSetupCache" / "recipe-b" / "scratch" /
                                     "blue-mapid-hr06-stage" / "source")
        cache_receipt = readiness.verify(b, PROJECT, physical=True, hoenn_source=hoenn_source)
        report["cache"]=cache_receipt
        print(d.wire(cache_receipt).decode("utf8").strip(),flush=True)
        try:
            mechanics=one(b,mesa,proof/"mechanics","mechanics","mechanics",candidate)
            report["mechanics"]=mechanics
            print(d.wire({"marker":"MAPID_KANTO_NATIVE_MECHANICS_OBSERVED","result":mechanics}).decode("utf8").strip(),
                  flush=True)
        except (OSError,ValueError,RuntimeError) as exc:
            report["failed"].append("mechanics")
            print("MAPID_KANTO_MECHANICS_FAILED",str(exc),flush=True)
        # Never continue from a damaged or incompletely restored runtime.
        fence()
        try:
            sig=route_signature(a)
            d.need(route_signature(b)==sig,"A/B map, connection, assets, or engine differ")
            timing=[one(game,mesa,proof/label,"route",label,rev,sig) for label,game,rev in
                    (("before",a,BASE),("candidate",b,candidate),("after",a,BASE))]
            report["routing"]=compare(*timing)
            print(d.wire({"marker":"MAPID_KANTO_NATIVE_ROUTE_OBSERVED","result":report["routing"]}).decode("utf8").strip(),
                  flush=True)
        except (OSError,ValueError,RuntimeError) as exc:
            report["failed"].append("routing")
            print("MAPID_KANTO_ROUTING_FAILED",str(exc),flush=True)
    finally:
        fence()
    with (proof/"report.json").open("xb") as out:
        out.write(d.wire(report))
    d.need(not report["failed"],"failed native lanes: " + ", ".join(report["failed"]))
    print("MAPID_KANTO_NATIVE_FIXTURES_OK healing=36 flash=1 seam_samples=48 stable_unchanged=1",flush=True)


if __name__ == "__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: kanto_playtest_native.py RUNNER_TEMP PINNED_MESA CANDIDATE_RECIPE_SHA")
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True),sys.argv[3])
