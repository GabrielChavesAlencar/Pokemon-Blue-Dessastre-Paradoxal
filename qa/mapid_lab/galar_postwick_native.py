"""GD06b: Windows Actions only; mount exactly one isolated map and check walk/reload."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

from galar_postwick_pilot import HERE, ROOT, obj, check, loads, serialize, stage, PNG_SHA
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_GALAR_GD06_WINDOWS_POSTWICK_LOAD_WALK_SEALED_EDGES_SAVE_OK"
BRANCH = "refs/heads/qa/mapid-pilot-galar-postwick-native"
PROBE = "galar_postwick_native.rb"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MAP = re.compile(r"Map[0-9]+\.rxdata\Z", re.IGNORECASE)
EXPECTED = {"prepare": "0,0,0,0", "save": "27,19,92,2", "reload": "12,16,18,0"}


def sha(path):
    from hashlib import file_digest
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    check(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    check(script.count(hook) == 1 and "BlueMapIDGalarPostwickNative" not in script, "unexpected proof hook")
    probe = '''    begin
      if ENV.fetch("BLUE_MAPID_GALAR_PHASE") == "prepare"
        # Sole purpose: prove the pinned Kanto base reached its normal Main
        # after compilation, before any Postwick file was ever present.
        root = File.realpath(ENV.fetch("BLUE_MAPID_GALAR_PROFILE"))
        nonce = ENV.fetch("BLUE_MAPID_GALAR_NONCE")
        raise "non-isolated compile probe" unless File.basename(root).casecmp?("blue-mapid-gd06-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map7000.rxdata")
        File.binwrite(File.join(root,"prepare.txt"),
          [nonce,"MAPID_GALAR_GD06_WINDOWS_POSTWICK_LOAD_WALK_SEALED_EDGES_SAVE_OK","prepare",7000,0,0,0,0].join(","))
      else
        load "Data/galar_postwick_native.rb"
        BlueMapIDGalarPostwickNative.run
      end
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_GALAR_PROFILE"),"error.txt"), error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(script.replace(hook, probe+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def sandbox(receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
          os.getenv("GITHUB_REF") == BRANCH and receipt.resolve().parent == runner and
          not os.path.lexists(receipt), "GD06b runs only on this hosted Windows pilot branch")
    return runner


def prepare_kanto(receipt):
    sandbox(receipt)
    work = (ROOT / ".blue-work").resolve(strict=True)
    source = (work / "frlg-source/Essentials FRLG").resolve(strict=True)
    game = (ROOT / "game").resolve(strict=True)
    dest = work / "kanto-mapid-reindexed-178"
    check(work.parent == game.parent == ROOT and source.is_relative_to(work)
          and not os.path.lexists(dest) and
          subprocess.check_output(["git", "-C", str(game), "rev-parse", "HEAD"],
                                  text=True).strip() == DONOR,
          "Kanto build requires the known isolated base and a clean pilot runner")
    stage_verified(game, source, dest, receipt)


def collect_saved_game(profile):
    saves = profile / "saves"
    slot = saves / "File A.rxdata"
    check(slot.is_file() and not slot.is_symlink() and slot.stat().st_size > 100 and
          set(saves.iterdir()) == {slot}, "test produced a missing or extra save slot")
    return sha(slot)


def run(game, kanto_receipt, mesa, receipt):
    runner = sandbox(receipt)
    game = game.resolve(strict=True)
    mesa = mesa.resolve(strict=True)
    check(game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve()
          and not (game / ".git").exists() and mesa.parent == runner
          and kanto_receipt.resolve().parent == runner, "unexpected isolated runner input")
    proved = json.loads(kanto_receipt.read_text(encoding="utf8"))
    check(proved["marker"] == KANTO_MARKER and proved["installed_in_sandbox"] == 178,
          "missing verified Kanto predecessor")
    data = game / "Data"
    scripts = data / "Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for filename in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        renderer = mesa / "x64" / filename
        if renderer.is_file():
            shutil.copy2(renderer, game / filename)
    check((game / "opengl32.dll").is_file(), "missing verified software renderer")
    profile = runner / "blue-mapid-gd06-profile"
    profile.mkdir()
    for folder in ("appdata", "local", "home", "saves"):
        (profile / folder).mkdir()
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN", "SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_MAPID_GALAR_PROFILE=str(profile),
               BLUE_MAPID_GALAR_NONCE=nonce, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")

    def execute(mode, accept_compile_retry):
        evidence = profile / (mode + ".txt")
        problem = profile / "error.txt"
        count = 2 if accept_compile_retry else 1
        for i in range(1, count+1):
            logfile = profile / f"{mode}-{i}.log"
            with logfile.open("xb") as f:
                proc = subprocess.Popen([str(game/"Game.exe")], cwd=game, env={
                    **env, "BLUE_MAPID_GALAR_PHASE": mode}, stdin=subprocess.DEVNULL, stdout=f,
                    stderr=subprocess.STDOUT)
                try:
                    rc = proc.wait(timeout=160)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    rc = "timeout"
            if problem.is_file():
                last = profile / "stage.txt"
                raise RuntimeError(f"{mode}: " + (last.read_text(errors="replace").strip() if last.is_file()
                                   else "startup") + ": " + problem.read_text(errors="replace")[-5500:])
            tail = logfile.read_text(encoding="utf-8", errors="replace")[-4500:]
            check(rc == 0, f"Game.exe {mode} attempt {i} failed ({rc}): {tail}")
            if evidence.is_file():
                check(evidence.read_text(encoding="ascii") ==
                      f"{nonce},{MARKER},{mode},7000,{EXPECTED[mode]}",
                      f"{mode} receipt was not produced by the right native process")
                return proc.pid, i
            check(i < count and not list((profile/"saves").iterdir()),
                  f"Game.exe {mode} supplied neither matching evidence nor a clean compile: {tail}")

    _, compile_attempts = execute("prepare", True)
    check((data / "PluginScripts.rxdata").is_file() and not (data / "blue-compile-request.txt").exists()
          and not list((profile / "saves").iterdir()),
          "the pinned Kanto base did not precompile cleanly without the overlay")
    print("MAPID_GALAR_KANTO_BASE_PRECOMPILED_BEFORE_OVERLAY", flush=True)
    layout = json.loads((HERE / "galar_postwick_layout.json").read_bytes())
    output = runner / "blue-postwick-overlay"
    staged = stage(game, output, layout)
    check(staged["source_palette_sha256"] == PNG_SHA and staged["walkable_static_cells"] == 564
          and staged["existing_tiles"] == 69 and staged["events"] == 0,
          "static Postwick receipt mismatch")

    old_maps = {p: sha(p) for p in data.iterdir() if MAP.fullmatch(p.name)}
    index_p = data / "MapInfos.rxdata"
    tiles_p = data / "Tilesets.rxdata"
    art_name = loads(tiles_p.read_bytes())[staged["tileset_id"]].attrs["@tileset_name"].decode("ascii")
    art_p = game / "Graphics/Tilesets" / (art_name + ".png")
    old_data = {p: sha(p) for p in (tiles_p, art_p)}
    check(old_data[art_p] == PNG_SHA and len(old_maps) == 385,
          "expected the 207 Decades and 178 Kanto maps with the real Kanto art")
    original = loads(index_p.read_bytes())
    connections_p = data / "map_connections.dat"
    prior_conn = sha(connections_p)
    connections = loads(connections_p.read_bytes())
    check(isinstance(connections, list)
          and all(isinstance(row, list) and len(row) >= 4 and 7000 not in (row[0], row[3])
                  for row in connections), "unreviewed connections table or Postwick already linked")
    out_map = data / "Map7000.rxdata"
    probe_file = data / PROBE
    check(7000 not in original and all(not os.path.lexists(p) for p in (out_map, probe_file)),
          "Map7000 or probe already exists")
    order = max(r.attrs["@order"] for r in original.values()) + 1
    entry = obj("RPG::MapInfo", name=b"Postwick", parent_id=0, order=order,
                expanded=False, scroll_x=0, scroll_y=0)
    raw = (output / "Map7000.rxdata").read_bytes()
    check(sha(output / "Map7000.rxdata") == staged["map_sha256"], "unexpected map generated")
    with out_map.open("xb") as f:
        f.write(raw)
    index_p.write_bytes(serialize({**original, 7000: entry}))
    with probe_file.open("xb") as f:
        f.write(Path(__file__).with_suffix(".rb").read_bytes())
    print("MAPID_GALAR_POSTWICK_OVERLAY_STAGED", flush=True)

    pid_save, _ = execute("save", False)
    saved = collect_saved_game(profile)
    pid_reloaded, _ = execute("reload", False)
    check(pid_save != pid_reloaded and collect_saved_game(profile) == saved,
          "reload did not preserve the original disposable save bytes")
    check((data / "PluginScripts.rxdata").is_file()
          and not (data / "blue-compile-request.txt").exists(),
          "compile did not finish cleanly")
    check(loads(index_p.read_bytes()) == {**original, 7000: entry}, "native proof rewrote map index")
    check({p for p in data.iterdir() if MAP.fullmatch(p.name)} == {*old_maps, out_map},
          "native proof changed the expected map inventory")
    check(sha(out_map) == staged["map_sha256"], "native proof rewrote authored Postwick bytes")
    changes = [p.relative_to(game).as_posix() for p, h in {**old_data, **old_maps}.items() if sha(p) != h]
    check(not changes, "files changed after precompile: " + ", ".join(changes[:15]))
    # Only check the compiled baseline; the native Postwick probe must not
    # add a connection or touch the game's configured graph at all.
    check(sha(connections_p) == prior_conn, "native route changed the compiled connections graph")
    final_conn = loads(connections_p.read_bytes())
    check(isinstance(final_conn, list)
          and all(isinstance(row, list) and len(row) >= 4 and 7000 not in (row[0], row[3])
                  for row in final_conn),
          "native compiler introduced an unexpected Postwick connection")
    staged.update(marker=MARKER, commit=os.environ["GITHUB_SHA"], native_postwick_loaded=True,
                  verified_outbound_steps=92, verified_return_steps=18, rejected_caps=2,
                  disposable_save_reloaded=True, save_bytes_unchanged=True,
                  windows_processes_distinct=True, kanto_compile_attempts=compile_attempts,
                  other_maps_unchanged=len(old_maps), old_index_records_unchanged=len(original),
                  postwick_changes_connections=False,
                  native_ui_continue_tested=False, campaign_tested=False, published=False)
    with receipt.open("x", encoding="utf8") as f:
        json.dump(staged, f, indent=2)
        f.write("\n")
    print(MARKER, "maps=1 steps=110 sealed=2 disposable_save_reload=1", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
