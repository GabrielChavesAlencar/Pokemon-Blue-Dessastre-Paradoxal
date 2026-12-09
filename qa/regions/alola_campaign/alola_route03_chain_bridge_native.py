"""Hosted-only AL01bn: exercise Ride Pager and scoped Tauros Charge collision."""
from collections import deque
import hashlib
import inspect
import json
import re
from urllib.request import urlopen
import os
from pathlib import Path
import subprocess
import struct
import zlib

import alola_route03_chain_windows as control
import alola_route03_north as north
import alola_seaward_approach as cave
import alola_melemele_meadow as meadow
from alola_route03_native_admission import itinerary
from alola_iki_stage import need

ROOT = Path(__file__).resolve().parents[3]
PIN = "d1a35288e2d330c39adffcd3e7ed21cd747c337b"
BRANCH = "refs/heads/qa/mapid-alola-campaign-unified"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
MARKER = "ALOLA_AL01BB_NATIVE_FORK_MEADOW_SEAWARD_ROUNDTRIP_OK"
CONTACT_MARKER = "ALOLA_AL01BC_NATIVE_RECON_CONTACT_OK"
BATTLE_MARKER = "ALOLA_AL01BD_NATIVE_RECON_FURFROU_RETRY_OK"
MEADOW_MARKER = "ALOLA_AL01BE_NATIVE_LILLIE_NEBBY_RETURN_OK"
HAU_MARKER = "ALOLA_AL01BF_NATIVE_ROUTE03_HAU_AFTER_NEBBY_OK"
KUKUI_MARKER = "ALOLA_AL01BG_NATIVE_KUKUI_SOUTH_LANE_OK"
IKI_MARKER = "ALOLA_AL01BK_NATIVE_KUKUI_BRIDGE_IKI_CHAIN_OK"
HALA_MARKER = "ALOLA_AL01BL_NATIVE_HALA_RETRY_FIGHTINIUM_OK"
RIDE_MARKER = "ALOLA_AL01BM_NATIVE_HALA_STAMP_PAGER_TAUROS_REGISTRATION_OK"
TAUROS_MARKER = "ALOLA_AL01BN_NATIVE_TAUROS_CHARGE_COLLISION_OK"
DIRS = ((6,1,0),(8,0,-1),(4,-1,0),(2,0,1))


def leg(start, finish, dry):
    frontier = deque([start])
    parents = {start: (None, None)}
    while frontier and finish not in parents:
        x,y = frontier.popleft()
        for d,dx,dy in DIRS:
            nxt = (x+dx,y+dy)
            if nxt in dry and nxt not in parents:
                parents[nxt] = ((x,y),d)
                frontier.append(nxt)
    need(finish in parents, "reviewed landmarks are disconnected")
    steps = []
    while finish != start:
        prior,d = parents[finish]
        steps.append((d,*finish))
        finish = prior
    return steps[::-1]


def routes():
    plan = north.load_plan()
    _,walls,_ = north.geometry(plan)
    anchors = plan["anchors"]
    fork, lane, merge, mouth = (tuple(anchors[k]) for k in
                               ("split","north_lane","merge","meadow_stop"))
    need(fork == (9,14) and mouth == (35,2), "AL01ba or Meadow handoff changed")
    dry = north.ground_paths() - walls
    dry -= {(x,y) for x in range(12,28) for y in range(21,24)}
    out = leg(fork,lane,dry)+leg(lane,merge,dry)+leg(merge,mouth,dry)
    need(45 <= len(out) <= 100 and len({step[1:] for step in out}) == len(out),
         "wrong length or duplicate route step")
    reverse = {2:8,4:6,6:4,8:2}
    before = [fork,*(step[1:] for step in out[:-1])]
    back = [(reverse[d],*pos) for (d,_,_),pos in reversed(list(zip(out,before)))]
    return out,back


def south_lane():
    plan=north.load_plan()
    _,walls,_=north.geometry(plan)
    anchors=[tuple(plan["anchors"][key]) for key in ("split","south_lane","merge")]
    need(anchors==[(9,14),(19,22),(32,14)],"south lane anchors changed")
    dry={p for p in north.ground_paths()-walls if not (12<=p[0]<=27 and 6<=p[1]<=8)}
    out=leg(anchors[0],anchors[1],dry)+leg(anchors[1],anchors[2],dry)
    need(35<=len(out)<=48 and len({s[1:] for s in out})==len(out),
         "southern witness lengths, geometry or locality differ")
    return out


def bytes_for(rows):
    return "".join(",".join(map(str,row))+"\n" for row in rows).encode("ascii")


def seaward_legs():
    plan = cave.read("alola_seaward_approach_layout.json")
    entrance = tuple(plan["caps"]["meadow"]["approach"])
    standing = (11,16)
    dry = {(x,y) for y,row in enumerate(plan["rows"])
           for x,symbol in enumerate(row) if symbol=="."}
    actors = {(11,15),(12,15)}
    need(entrance==(25,1) and tuple(plan["anchors"]["story_pocket"])==(11,15)
         and actors | {(12,16),standing} <= dry,"Seaward source placement changed")
    out = leg(entrance,standing,dry-actors)
    back = leg(standing,entrance,dry-actors)
    need(len(out)==len(back)==29,"historical Recon approach changed")
    return out,back


def neutral_sprite(p):
    def chunk(kind,body):
        return struct.pack(">I",len(body))+kind+body+struct.pack(">I",zlib.crc32(kind+body))
    with p.open("xb") as f:
        f.write(bytes.fromhex("89504e470d0a1a0a"))
        f.write(chunk(b"IHDR",struct.pack(">IIBBBBB",32,32,8,6,0,0,0)))
        f.write(chunk(b"IDAT",zlib.compress(bytes(32*(1+32*4)))))
        f.write(chunk(b"IEND",b""))


def sha256_file(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def move_records(text):
    starts=list(re.finditer(r"(?m)^\[([^\]\n]+)\][ \t]*(?:#[^\n]*)?$",text))
    rows={}
    for i,m in enumerate(starts):
        stop=starts[i+1].start() if i+1<len(starts) else len(text)
        record_id=m[1]
        need(record_id not in rows,"duplicate PBS id "+record_id)
        rows[record_id]=text[m.end():stop]
    need(bool(rows),"expected PBS records")
    return rows


def stage_recon_moves(game):
    # Exact four reviewed Essentials records; retain all other stock records.
    url = "https://raw.githubusercontent.com/Maruno17/pokemon-essentials/v21.1/PBS/moves.txt"
    with urlopen(url,timeout=30) as response:
        canonical = response.read(3_000_001)
    digest = hashlib.sha1(f"blob {len(canonical)}\0".encode()+canonical).hexdigest()
    need(len(canonical)<=3_000_000 and digest=="0ee30413bb020096662ba68feeb1a06f1b942b2a",
         "official move data failed its recorded pin")
    canonical = canonical.decode("utf-8-sig").replace("\r\n","\n")
    path = game/"PBS/moves.txt"
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig").replace("\r\n","\n")
    if not text.endswith("\n"):
        text+="\n"
    original=move_records(text)
    restored=set()
    for move,fn in (("GROWL","LowerTargetAttack1"),("SANDATTACK","LowerTargetAccuracy1"),
                    ("BABYDOLLEYES","LowerTargetAttack1"),("HEADBUTT","FlinchTarget")):
        pattern = re.compile(r"(?ms)^\["+move+r"\][ \t]*(?:#[^\n]*)?\n.*?(?=^\[|\Z)")
        match=pattern.findall(canonical)
        need(len(match)==1 and f"FunctionCode = {fn}" in match[0],"unexpected reference move")
        if move=="SANDATTACK":
            need("Category = Status" in match[0] and "Power =" not in match[0],"wrong Sand Attack source")
        text, count=pattern.subn(lambda _: match[0],text)
        need(count==1,"move absent or duplicated in disposable PBS")
        restored.add(move)
    staged=move_records(text)
    need(list(staged)==list(original) and
         all(staged[k]==v for k,v in original.items() if k not in restored),
         "source overlay changed an unrelated record")
    path.write_bytes((b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b"")+text.encode("utf8"))
    compile_request=game/"Data/blue-compile-request.txt"
    if not compile_request.exists():
        with compile_request.open("xb") as f:
            f.write(b"AL01bd disposable PBS refresh\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chain_builder(historical,game,root):
    from alola_outskirts_walk_native import route_and_steps
    import alola_route03_route01_south_source as bridge
    import alola_iki_stage as town
    from server.ruby_marshal import loads
    donor=(ROOT/"pinned-kanto/.blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    layout_ref=ROOT/"alola-layout-reference/qa/mapid_lab"
    r3ref=root/"qa/mapid_lab"
    maps,steps=bridge.prepare(layout_ref,r3ref,ROOT/"qa/mapid_lab/extended_registry.json")
    need(set(maps)=={6012,6010} and {k:len(v) for k,v in steps.items()}=={6012:16,6010:9},
         "south bridge source handoff changed")
    for mid,leg in steps.items():
        start=bridge.MERGE if mid==6012 else bridge.R1_STAND
        opposite={2:8,4:6,6:4,8:2}
        before=[start,*(point[1:] for point in leg[:-1])]
        back=[(opposite[d],*p) for (d,_,_),p in reversed(list(zip(leg,before)))]
        for label,rows in (("forward",leg),("return",back)):
            with (game/"Data"/f"alola-south-{mid}-{label}.csv").open("xb") as f:
                f.write(bytes_for(rows))

    def admit(g):
        source,report=historical(g)
        route01,_=route_and_steps(g,donor)
        data=g/"Data"
        index=loads((data/"MapInfos.rxdata").read_bytes())
        need(not ({6010,6000,6011,6028,6030}&set(index)),"adjacent map already belongs to base")
        doc=bridge.read(r3ref,"alola_iki_layout.json")
        layers,walls=town.cells(doc)
        need(doc["key"]=="alola:usum:iki_town" and doc["id"]==6000 and
             (14,26) in walls and (14,0) in walls and doc["ceremonial_platform"]==[14,9],
             "Iki source identity changed")
        slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
        sheet=loads((data/"Tilesets.rxdata").read_bytes())[slot]
        art=sheet.attrs["@tileset_name"].decode("ascii")
        town.audit_slots(sheet,(g/"Graphics/Tilesets"/(art+".png")).read_bytes(),layers,walls,doc)
        result={**source,6010:route01,6000:bridge.school.map_bytes(doc,layers,slot)}
        need(all(loads(result[mid]).attrs["@events"]=={} for mid in (6010,6000)),
             "southern maps cannot carry story events on disk")
        report.update(source_maps=sorted(result),native_slots={**report["native_slots"],6010:slot,6000:slot})
        return result,report
    return admit


def isolated_run(admit):
    # Adapt just the admitted map list and process deadline of the SHA-pinned
    # historical host. Keep its byte checks and exact native receipts in force.
    run_src=inspect.getsource(control.run)
    edits=(
        ("{6000,6001,6012,6036,6037,6038}", "{6000,6001,6010,6011,6012,6028,6030,6036,6037,6038}"),
        ("{6012,6036,6037} and staged", "{6012,6036,6037,6010,6000} and staged"),
        ('("Seaward Cave",6037)):', '("Seaward Cave",6037),("Route 1",6010),("Iki Town",6000)):'),
        ('timeout=210 if phase=="route" else 160','timeout=330 if phase=="route" else 160')
    )
    for before,after in edits:
        need(run_src.count(before)==1,"historical host anchor changed: "+before)
        run_src=run_src.replace(before,after)
    g=dict(vars(control),admit=admit)
    exec(compile(run_src,"<pinned AL01bk native host>","exec"),g)
    return g["run"]


def stage_ride_pager(game):
    path=game/"PBS/items.txt"
    raw=path.read_bytes()
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    if not text.endswith("\n"):
        text+="\n"
    original=move_records(text)
    key="ALOLA_USUM_RIDE_PAGER"
    need(key not in original and "RIDEPAGER" not in original and "RIDE_PAGER" not in original,
         "Ride Pager candidate would replace another item")
    added=("[ALOLA_USUM_RIDE_PAGER]\n"
           "Name = Ride Pager\nNamePlural = Ride Pagers\nPocket = 8\n"
           "Price = 0\nFlags = KeyItem\n"
           "Description = Um aparelho para chamar Pokémon registrados na Poké Montaria.\n")
    updated=text+added
    check=move_records(updated)
    need(list(check)==list(original)+[key] and all(check[k]==v for k,v in original.items()),
         "standalone Ride Pager changed a stock item")
    path.write_bytes((b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b"")+
                     updated.encode("utf8"))
    return sha256_file(path)


def main():
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_REF")==BRANCH,
         "hosted AL01bb only")
    scratch = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    pinned = ROOT/"pinned-route03"
    need(subprocess.check_output(["git","-C",str(pinned),"rev-parse","HEAD"],
                                 text=True).strip()==PIN,"historic source pin changed")
    observer = pinned/"qa/mapid_lab/alola_route03_chain_windows.rb"
    need(Path(control.__file__).resolve()==observer.with_suffix(".py").resolve(),
         "historic native builder was loaded from another tree")
    game = ROOT/"pinned-kanto/.blue-work/kanto-mapid-reindexed-178"
    data = game/"Data"
    out,back = routes()
    cave_out,cave_back = seaward_legs()
    south=south_lane()
    meadow_steps = len(json.loads(itinerary()))
    need(2*len(out)+meadow_steps+2+len(cave_out)+len(cave_back)+4+len(south)<300,"this no-save probe would reach autosave")
    handoff = scratch/"blue-alola-al01bb"
    handoff.mkdir()
    walks = (("out",out),("back",back),("cave-out",cave_out),("cave-back",cave_back),("south",south))
    for key,rows in walks:
        with (data/f"blue-alola-fork-{key}.csv").open("xb") as f:
            f.write(bytes_for(rows))
    witness = Path(__file__).with_name("alola_seaward_recon_contact_native.rb")
    with (data/witness.name).open("xb") as f:
        f.write(witness.read_bytes())
    neutral_sprite(game/"Graphics/Characters/AlolaNeutralReconQA.png")
    battle = Path(__file__).with_name("alola_seaward_recon_battle_native.rb")
    with (data/battle.name).open("xb") as f:
        f.write(battle.read_bytes())
    reunion = Path(__file__).with_name("alola_meadow_nebby_return_native.rb")
    with (data/reunion.name).open("xb") as f:
        f.write(reunion.read_bytes())
    plan=meadow.load_plan()
    _,walls,_=meadow.geometry(plan)
    need(plan["anchors"]["seaward_approach"]==[1,16] and
         not (walls & {(1,16),(1,17),(2,17)}) and (0,16) in walls,
         "Meadow reunion is not on the reviewed dry contact tiles")
    hau = Path(__file__).with_name("alola_route03_hau_native.rb")
    with (data/hau.name).open("xb") as f:
        f.write(hau.read_bytes())
    route=north.load_plan()
    _,walls,_=north.geometry(route)
    need(not (walls & {(35,1),(34,1)}) and (35,0) in walls,
         "Route 3 Hau encounter/adjoining collision changed")
    for name,size,digest in (
        ("NPC_USUM_Hau.png",7731,"2b75a16b324c7c8b71e94c412dad19d780407381"),
        ("ALOLAN_USUM_HAU.png",2419,"a0f2c19bef92e3d910dce4d18ea0640d123beb2e"),
    ):
        art=game/"Graphics"/("Characters" if name.startswith("NPC") else "Trainers")/name
        raw=art.read_bytes()
        got=hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()
        need(len(raw)==size and got==digest,"Hau stock sprite differs")
    kukui = Path(__file__).with_name("alola_route03_kukui_native.rb")
    with (data/kukui.name).open("xb") as f:
        f.write(kukui.read_bytes())
    need((36,1) not in walls,"Kukui's proposed stand is not dry")
    hala_art=game/"Graphics/Characters/NPC_FRLG_Gentleman.png"
    avatar=hala_art.read_bytes()
    need(hashlib.sha1(f"blob {len(avatar)}\0".encode("ascii")+avatar).hexdigest()==
         "589032fc7fe0f664b5bd376162591afb16b71795","Hala Kanto fallback changed")
    for name in ("alola_route03_route01_south_native.rb","alola_route03_kukui_iki_chain_native.rb",
                 "alola_hala_iki_trial_native.rb","alola_hala_reward_set_native.rb","alola_tauros_charge_native.rb"):
        with (data/name).open("xb") as f:
            f.write(Path(__file__).with_name(name).read_bytes())
    env_run=chain_builder(control.admit,game,pinned)
    items_sha=stage_ride_pager(game)
    moves_sha = stage_recon_moves(game)

    original = observer.read_text(encoding="utf8")
    def once(source, before, after):
        need(source.count(before)==1,"historic observer changed at "+before)
        return source.replace(before,after,1)

    # Adapt only the initial QA spawn and extend the audited native walk around
    # the unchanged four-action witness. All transfer/event checks stay active.
    ruby = once(original, "$game_player.moveto(35,2)", "$game_player.moveto(9,14)")
    ruby = once(ruby, "      settle([6012,35,2])", """      settle([6012,9,14])
      fork_leg("out")
      settle([6012,35,2])""")
    ruby = once(ruby, '          "Route 2 or bridge cap no longer closed")\n      end',
                '''          "Route 2 or bridge cap no longer closed")
      end
      walk(2,[6012,35,2])
      fork_leg("back")
      settle([6012,9,14])
      AlolaRoute03MeadowNative.need(@fork_count==''' +str(2*len(out))+''',"wrong native movement count")
      File.binwrite("Data/blue-alola-fork-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),"'''+MARKER+'''",@fork_count,6012,9,14].join(","))''')
    ruby = once(ruby, "    def between_meadow(x,y)", '''    def fork_leg(label)
      @fork_count ||= 0
      File.readlines("Data/blue-alola-fork-#{label}.csv",chomp:true).each do |row|
        fields=row.split(",").map { |n| Integer(n,10) }
        dir,x,y=fields
        dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(dir)
        mid,cx,cy=position
        AlolaRoute03MeadowNative.need(fields.length==3 && mid==6012 &&
          [cx+dx,cy+dy]==[x,y],"fork itinerary is not local")
        walk(dir,[6012,x,y])
        @fork_count+=1
      end
    end

    def between_meadow(x,y)''')
    derived = handoff/"alola_route03_chain_windows.rb"
    derived.write_text(ruby + '\nrequire_relative "alola_seaward_recon_contact_native"\nrequire_relative "alola_seaward_recon_battle_native"\nrequire_relative "alola_meadow_nebby_return_native"\nrequire_relative "alola_route03_hau_native"\nrequire_relative "alola_route03_kukui_native"\nrequire_relative "alola_route03_route01_south_native"\nrequire_relative "alola_route03_kukui_iki_chain_native"\nrequire_relative "alola_hala_iki_trial_native"\nrequire_relative "alola_hala_reward_set_native"\nrequire_relative "alola_tauros_charge_native"\n',encoding="utf8")
    subprocess.run(["ruby","-c",str(derived)],check=True)
    receipts = scratch/"blue-alola-route03-native.json"
    need(not receipts.exists(), "stale AL01bb receipt")
    control.ROOT,control.BRANCH,control.__file__ = ROOT,BRANCH,str(derived.with_suffix(".py"))
    run=isolated_run(env_run)
    try:
        run(game,scratch/"blue-alola-route03-kanto.json",scratch/"blue-alola-route03-mesa",receipts)
    except (ValueError,RuntimeError):
        trace=data/"blue-alola-route03-hau.trace"
        for log in (trace,data/"blue-alola-hala-trial.trace"):
            if log.is_file():
                print(log.read_text(encoding="utf8",errors="replace")[-8000:],flush=True)
        raise
    evidence = json.loads(receipts.read_text(encoding="utf8"))
    base = (data/"blue-alola-route03-pass.txt").read_text(encoding="ascii").split(",")
    exact = [base[0],MARKER,str(2*len(out)),"6012","9","14"]
    actual = (data/"blue-alola-fork-pass.txt").read_text(encoding="ascii").split(",")
    need(len(base)==7 and actual==exact and evidence["test_action_transfers"]==4 and
         evidence["save_files"]==0 and evidence["prior_map_files_byte_identical"]==385 and
         evidence["integrated"] is False and
         all((data/f"blue-alola-fork-{key}.csv").read_bytes()==bytes_for(rows)
             for key,rows in walks), "fork return proof incomplete")
    contact = (data/"blue-alola-recon-contact-pass.txt").read_text(encoding="ascii").split(",")
    need(contact==[base[0],CONTACT_MARKER,"Dulse","Zossie","Soliera","Phyco","58","4","2","0"],
         "wrong native contact receipt")
    duel=(data/"blue-alola-recon-battle-pass.txt").read_text(encoding="ascii").split(",")
    need(duel==[base[0],BATTLE_MARKER,"Dulse","2","1","Soliera","2","1","2","0"],
         "wrong native Recon duel receipt")
    # Game.exe may reserialize scratch PBS while compiling. Verify the exact
    # native move fields in Ruby; keep both file hashes for provenance.
    post_compile_moves_sha=sha256_file(game/"PBS/moves.txt")
    reunion_path=data/"blue-alola-meadow-nebby-pass.txt"
    reunion_proof=reunion_path.read_text(encoding="ascii").split(",")
    need(reunion_proof==[base[0],MEADOW_MARKER,"2","1","2","2","2","6012","9","14","0"],
         "signed native Meadow witness differs")
    hau=(data/"blue-alola-route03-hau-pass.txt").read_text(encoding="ascii").split(",")
    need(hau==[base[0],HAU_MARKER,"ROWLET","POPPLIO","LITTEN","ROWLET",
               "2","1","2","2","6012","9","14","0"],"wrong native Route 3 Hau proof")
    kukui=(data/"blue-alola-route03-kukui-pass.txt").read_text(encoding="ascii").split(",")
    need(kukui==[base[0],KUKUI_MARKER,"2","1","2","2",str(len(south)),"6012","32","14","0"],
         "Kukui prompt or southern lane was not witnessed in Game.exe")
    iki=(data/"blue-alola-route03-iki-chain-pass.txt").read_text(encoding="ascii").split(",")
    need(iki==[base[0],IKI_MARKER,"4","82","4","2","1","6012","32","14","0"],
         "Kukui-to-Iki same-session route was not verified")
    hala=(data/"blue-alola-hala-trial-pass.txt").read_text(encoding="ascii").split(",")
    need(hala==[base[0],HALA_MARKER,"2","1","1","3","1","6000","14","9","0"],
         "native Hala decision or unique Fightinium reward missing")
    rewards=(data/"blue-alola-hala-rewards-pass.txt").read_text(encoding="ascii").split(",")
    need(rewards==[base[0],RIDE_MARKER,"1","1","1","1","3","0","0","6000","14","9"],
         "stamp, Ride Pager or Tauros registration was not witnessed")
    tauros=(data/"blue-alola-tauros-charge-pass.txt").read_text(encoding="ascii").split(",")
    need(tauros==[base[0],TAUROS_MARKER,"1","1","1","1","2","3","2","6000","14","9","0"],
         "native Pager and scoped charge collision proof missing")
    evidence.update(marker=TAUROS_MARKER,prior_ride_marker=RIDE_MARKER,
                    tauros_mount_actions=1,tauros_dismount_actions=1,tauros_rocks_cleared_in_qa=1,
                    tauros_motion_steps=2,tauros_sprite_rendered=False,tauros_charge_ui=False,
                    prior_hala_marker=HALA_MARKER,
                    hala_unique_stamp=1,hala_native_ride_pager=1,hala_tauros_registration=1,
                    fixture_items_pbs_sha_before_compile=items_sha,
                    fixture_items_pbs_sha_after_compile=sha256_file(game/"PBS/items.txt"),
                    tauros_mounted_in_qa=True,tauros_mounted_at_end=False,tauros_collision_tested=True,prior_iki_marker=IKI_MARKER,
                    hala_actual_duels=2,hala_defeat_then_win=True,hala_compiled_fightinium_granted=1,
                    hala_denied_contacts=3,hala_verdant_is_fixture=True,hala_was_installed=False,
                    tauros_charge_enabled_in_campaign=False,prior_kukui_marker=KUKUI_MARKER,
                    kukui_iki_same_session=True,kukui_iki_additional_steps=82,
                    kukui_iki_additional_native_actions=4,kukui_iki_caps=4,
                    kukui_iki_ticket_refusals=2,kukui_iki_auto_save_suspended=True,
                    total_native_walk_steps=2*len(out)+meadow_steps+2+len(cave_out)+len(cave_back)+4+len(south)+84,
                    prior_hau_marker=HAU_MARKER,
                    kukui_invites=2,kukui_refusals=5,south_lane_steps=len(south),
                    south_lane_final=[6012,32,14],route01_return_live=False,
                    prior_reunion_marker=MEADOW_MARKER,
                    route03_hau_native_cases=2,route03_hau_third_roster_source_only=True,
                    route03_hau_wins=2,route03_hau_refusals=5,kukui_prompt=True,kukui_is_fixture=True,
                    prior_duel_marker=BATTLE_MARKER,
                    prior_contact_marker=CONTACT_MARKER,
                    meadow_session_handoffs=2,meadow_premature_denials=1,
                    meadow_forged_denials=2,meadow_repeat_denials=2,
                    meadow_facing_denials=2,iki_return_live=False,iki_platform_native=True,
                    prior_fork_marker=MARKER,recon_walk_steps=58,
                    recon_native_actor_actions=4,recon_facing_controls=2,
                    recon_moves_pbs_sha_before_compile=moves_sha,
                    recon_moves_pbs_sha_after_compile=post_compile_moves_sha,
                    recon_battles=4,recon_wins=2,recon_losses=2,duplicate_challenges_refused=2,recon_story_receipts=0,recon_slot=6037,fork=[6012,9,14],fork_steps=len(out)*2,
                    meadow_move_steps=meadow_steps,prerequisite_battle_replayed=False,
                    lillie_nebby_event=True,lillie_nebby_is_fixture=True,installed=False,source_pin=PIN,
                    observer_sha256=hashlib.sha256(derived.read_bytes()).hexdigest())
    receipts.write_text(json.dumps(evidence,sort_keys=True)+"\n",encoding="utf8")
    print(receipts.read_text(encoding="utf8"),flush=True)
    print(TAUROS_MARKER,flush=True)


if __name__=="__main__":
    main()
