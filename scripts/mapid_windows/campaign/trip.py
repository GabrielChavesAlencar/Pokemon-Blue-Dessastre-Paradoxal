"""Exercise actual Kitakami actor callbacks and check walks between their stances."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.mapid_windows.audit_regional_candidate import walk
from scripts.mapid_windows.celadon_windows import check, loads, sha

HERE = Path(__file__).resolve().parent
IDS = (8031,8064,8063,8065,8075,8073,8074,8076,8078,8066,8069,8080)


def verify(work):
    root = work / "dot-windows-campaign-witness-20261215/candidate"
    data = root / "Data"
    maps = {mid:loads((data / f"Map{mid}.rxdata").read_bytes()).attrs for mid in IDS}
    tiles = loads((data / "Tilesets.rxdata").read_bytes())
    story = (data / "MapIDSchoolTrip.rb").read_text(encoding="utf8")
    check(story == (HERE / "runtime/MapIDSchoolTrip.rb").read_text(encoding="utf8"), "Runtime drift")
    check(sha((work / "runtime/x64-msvcrt-ruby310.dll").read_bytes()) ==
          sha((root / "x64-msvcrt-ruby310.dll").read_bytes()), "Different engine")
    for sprite in ("Trainers/PALDEA_QA_CARMINE","Characters/trainer_PALDEA_QA_CARMINE",
                   "Trainers/PALDEA_QA_KIERAN","Characters/PaldeaQAKieran",
                   "Pokemon/Front/OGERPON","Pokemon/Front/OGERPON_1",
                   "Pokemon/Front/OGERPON_2","Pokemon/Front/OGERPON_3"):
        check((root / "Graphics" / (sprite+".png")).is_file(), sprite)
    records = set()
    for name in ("species","items","moves","abilities","types"):
        records.update(loads((data / (name+".dat")).read_bytes()))
    symbols = set(re.findall(r"(?<!:):([A-Z][A-Z_0-9]+)\b", story))
    missing = {x for x in symbols - records if not x.startswith("PALDEA_")}
    check(not missing - {"CLUSTER","ITEM","RETURNED","TRAINER","TYPE"}, str(missing))
    rows = []
    targets = {}
    for mid,m in maps.items():
        for eid,event in m["@events"].items():
            if mid == 8031 and eid != 14:
                continue
            a = event.attrs
            page, = a["@pages"]
            commands = [k.attrs for k in page.attrs["@list"]]
            call, = [k["@parameters"][-1].decode() for k in commands if k["@code"] in (355,111)]
            match = re.fullmatch(r"(Paldea\w+)\.(\w+\??)\(@event_id,\s*get_character\(0\)(?:, ?:(\w+))?\)",call)
            check(match is not None, call)
            module, method, arg = match.groups()
            arg = ":" + arg if arg else "nil"
            dest = [k["@parameters"][1:4] for k in commands if k["@code"] == 201]
            if dest:
                targets[mid,eid], = dest
            warp = str(dest[0]) if dest else "nil"
            label = json.dumps(a["@name"].decode(), ensure_ascii=False)
            rows.append(f'[{mid},{eid}]=>[{label},{a["@x"]},{a["@y"]},{module},:{method},{arg},{warp}]')
    fixture = (HERE / "test_trip.rb").read_text(encoding="utf8")
    program = fixture.replace("# INSERT_STORY",story).replace("# INSERT_EVENTS","EVENTS={\n"+",\n".join(rows)+"\n}")
    with TemporaryDirectory(dir=work) as tmp:
        harness = Path(tmp) / "trip.rb"
        harness.write_bytes(program.encode())
        result = subprocess.run([sys.executable,"-B",str(work/"ruby.py"),str(harness)],
                                capture_output=True,encoding="utf8",errors="replace")
    check(result.returncode == 0, result.stdout[-320:] + result.stderr[:1000])
    profile = 0
    steps = 0
    at = (8031,18,13)
    visited = {}
    for line in result.stdout.splitlines():
        if line.startswith("KITAKAMI_CHAIN_OK "):
            expected = ("before","after")[profile]
            check(line == f"KITAKAMI_CHAIN_OK {expected} 125 58 17", line)
            check(at == (8031,18,13) and steps == 4270, "Unexpected return route")
            print(line, "walk", steps)
            steps = 0
            profile += 1
        if not line.startswith("STEP "):
            continue
        mid,eid,x,y,travel = map(int,line.split()[1:])
        goal = (mid,x,y)
        check(mid == at[0], "Unconnected staging point")
        if (at,goal) not in visited:
            visited[at,goal] = walk({mid:maps[mid]},tiles,at,goal,False)
        distance = visited[at,goal]
        check(distance is not None, f"Blocked route {at} -> {goal} for event {eid}")
        steps += distance
        at = tuple(targets.get((mid,eid),goal)) if travel else goal
    check(profile == 2, "Missing profile")


if __name__ == "__main__":
    verify(Path(os.environ["MAPID_WORK"]).resolve(strict=True))
