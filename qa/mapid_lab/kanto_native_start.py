
"""Observe the installed runtime's normal title with foreground-owned Windows keys."""
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from kanto_native_opening import Opening
from kanto_reindexed_continue import physical_key, physical_space
from verify_installed_mapid_windows import show_delta
from windows_owned_job import OwnedWindowsJob, windows_for


def inject(raw):
    archive = Marshal(raw)
    rows = archive.read()
    entry, = [r for r in rows if r[1] == b"Main"]
    code = zlib.decompress(entry[2]).decode("utf-8")
    anchor = "    Game.set_up_system"
    d.need(archive.i == len(raw) and code.count(anchor) == 1, "unexpected native title entry")
    code = code.replace(anchor, anchor + '''
    begin
      load "Data/kanto_native_start.rb"
      load "Data/kanto_native_opening.rb"
      BlueMapIDKantoStartQA.install
    rescue StandardError => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_KANTO_START_PROOF"),"error.txt"),error.full_message)
      exit! 1
    end
''')
    entry[2] = RubyString(zlib.compress(code.encode()))
    return b"\x04\x08" + dump(rows)


def run(root, tmp, mesa, revision):
    branch = os.getenv("GITHUB_REF")
    projected = branch in ("refs/heads/qa/mapid-decades-9000", "refs/heads/qa/mapid-windows-phase3",
                           "refs/heads/qa/mapid-regional-travel-johto", "refs/heads/qa/mapid-regional-travel-hoenn", "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos",
                           "refs/heads/qa/mapid-five-starts-install")
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           (projected or branch == "refs/heads/qa/mapid-kanto-native-start") and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
           revision == os.getenv("GITHUB_SHA"), "native title proof is runner-only")
    root = d.own(root)
    state = d.read_state(root)["current"]
    d.need(state["revision"] == revision, "unexpected installed revision")
    folder = root / "versions" / revision
    game = folder / "runtime"
    d.verify(folder, revision, state["manifest_sha256"])
    profile = tmp / "blue-mapid-kanto-start"
    profile.mkdir()
    saves = d.all_parents(Path(os.environ["APPDATA"]) / "Blue MapID Lab" / "Windows Isolado")
    d.need(not saves.exists(), "installed runtime save identity is not fresh")
    saves.mkdir(parents=True)
    nonce = secrets.token_hex(16)
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(BLUE_MAPID_KANTO_START_PROOF=str(profile), BLUE_MAPID_KANTO_START_SAVE=str(saves),
               BLUE_MAPID_KANTO_START_NONCE=nonce, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    if branch in ("refs/heads/qa/mapid-regional-travel-johto", "refs/heads/qa/mapid-regional-travel-hoenn", "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos"):
        env["BLUE_MAPID_QA_JOHTO"] = "1"
    if branch in ("refs/heads/qa/mapid-regional-travel-hoenn", "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos"):
        env["BLUE_MAPID_QA_HOENN"] = "1"
    kalos = branch == "refs/heads/qa/mapid-regional-travel-kalos"
    unova = kalos or branch == "refs/heads/qa/mapid-regional-travel-unova"
    midpoint = unova or branch == "refs/heads/qa/mapid-regional-travel-sinnoh"
    midpoint_id, midpoint_region = (4002, "UNOVA") if unova else (3002, "SINNOH")
    if kalos:
        midpoint_id, midpoint_region = 5002, "KALOS"
        env["BLUE_MAPID_QA_KALOS"] = "1"
    if midpoint:
        env["BLUE_MAPID_QA_SINNOH"] = "1"
    if unova:
        env["BLUE_MAPID_QA_UNOVA"] = "1"
    if projected:
        env["BLUE_MAPID_QA_CHERRYHILL"] = "9077"
    script = d.plain(game / "Data/Scripts.rxdata")
    bootstrap = script.read_bytes()
    ai_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not ai_log.exists(), "QA expected no preexisting native AI log")
    hooks = [d.plain(game / "Data" / name) for name in ("kanto_native_start.rb", "kanto_native_opening.rb")]
    d.need(not any(hook.exists() for hook in hooks), "unexpected existing native test hook")
    added = []
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            src, dst = mesa / "x64" / name, d.plain(game / name)
            d.need(not dst.exists(), "would replace installed renderer: " + name)
            if d.plain(src).is_file():
                with dst.open("xb") as output:
                    added.append(dst)
                    output.write(src.read_bytes())
        d.need(any(path.name == "opengl32.dll" for path in added), "verified Mesa opengl32.dll is missing")
        for hook in hooks:
            with hook.open("xb") as output:
                added.append(hook)
                output.write(Path(__file__).with_name(hook.name).read_bytes())
        script.write_bytes(inject(bootstrap))
        def wait(file, expected, seconds, advance=False):
            deadline = time.monotonic() + seconds
            next_key = time.monotonic() + 3
            target = profile / file
            while time.monotonic() < deadline:
                error = profile / "error.txt"
                if error.is_file():
                    raise RuntimeError(error.read_text(encoding="utf-8", errors="replace"))
                if target.is_file() and target.read_text(encoding="ascii").strip() == nonce + "," + expected:
                    return
                if job.poll(0) is not None:
                    break
                windows = windows_for({pid})
                d.need(not any(w["type"] == "dialog" for w in windows), "native title error dialog")
                if advance and time.monotonic() >= next_key and any(w["type"] == "SDL game window" for w in windows):
                    physical_space(job,pid,game,saves/"File A.rxdata")
                    next_key = time.monotonic() + 1.25
                time.sleep(.15)
            cues = sorted(p.name for p in profile.glob("*.txt"))
            log = Path(output.name).read_text(encoding="utf-8", errors="replace")[-4500:]
            raise RuntimeError(f"native checkpoint absent: {file}; observed {cues}\n{log}")


        if projected:
            with (profile / "decades.log").open("xb") as output, OwnedWindowsJob() as job:
                pid = job.start(game / "Game.exe", game, {**env, "BLUE_MAPID_QA_DECADES": "1"}, output, ())
                wait("decades_title.txt", "native-new-game-menu", 75, advance=True)
                time.sleep(.55)
                physical_space(job, pid, game, saves / "File A.rxdata")
                wait("decades_region_menu.txt", "decades-0,kanto-1", 45)
                time.sleep(.55)
                physical_space(job, pid, game, saves / "File A.rxdata")
                wait("decades_success.txt", "9001,9,7,airport=9032:3>9077:19:17", 60)
                d.need(job.poll(10000) == 0 and not any(saves.glob("*.rxdata")),
                       "Decades New Game left an unexpected save or process")
                print("MAPID_QA_DECADES_NATIVE_NEW_GAME_OK map=9001 x=9 y=7 airport=9032_to_9077", flush=True)
        with (profile / "native.log").open("xb") as output, OwnedWindowsJob() as job:
            pid = job.start(game / "Game.exe", game, env, output, ())
            try:
                wait("title.txt", "native-new-game-menu", 75, advance=True)
                print("MAPID_QA_KANTO_NATIVE_TITLE_OK new_game_first=1", flush=True)
                time.sleep(.55)
                physical_space(job, pid, game, saves / "File A.rxdata")
                wait("region_menu.txt", "decades-0,kanto-1", 45)
                print("MAPID_QA_KANTO_NATIVE_REGION_MENU_OK decades=0 kanto=1", flush=True)
                time.sleep(.55)
                physical_key(job, pid, game, saves / "File A.rxdata", vk=0x28, scancode=0x50, extended=True)
                time.sleep(.45)
                physical_space(job, pid, game, saves / "File A.rxdata")
                wait("selection.txt", "integrated-region", 25)
                wait("success.txt", "MAPID_QA_KANTO_NATIVE_NEW_GAME_OK,278,25,7,0,276", 50)
                print("MAPID_QA_KANTO_BEDROOM_OK map=278 x=25 y=7 badges=0", flush=True)
                opening = Opening(job, pid, game, saves, profile, nonce,
                                  cherryhill=9077 if projected else 77)
                opening.through_starter()
                opening.through_travel()
                if midpoint:
                    field = ",".join(opening.checkpoint(f"{midpoint_region.lower()}_arrival").split()[0].split(",")[:3])
                    slot = opening.save(field)
                else:
                    slot = opening.save()
                digest = hashlib.sha256(d.plain(slot).read_bytes()).hexdigest()
                party_id = opening.checkpoint("party_identity")
            except Exception:
                job.poll(750)
                for name in ("error.txt", "native.log"):
                    log = profile / name
                    if log.is_file():
                        print(name, log.read_text(encoding="utf-8", errors="replace")[-6000:], flush=True)
                for relative in ("Data/blue-kanto-rival-error.log", "errorlog.txt"):
                    diagnostic = d.plain(game / relative)
                    if diagnostic.is_file():
                        print(relative, diagnostic.read_text(encoding="utf-8", errors="replace")[-7000:], flush=True)
                for cue in sorted(profile.glob("*.txt")):
                    line = cue.read_text(encoding="utf-8", errors="replace").strip()
                    if line.startswith(nonce + ","):
                        print(cue.stem, line.split(",", 1)[1], flush=True)
                raise
            finally:
                if job.pids():
                    job.stop()
        if midpoint:
            profile = tmp / "midpoint-continue" / "blue-mapid-kanto-start"
            profile.mkdir(parents=True)
            midpoint_env = {
                **env, "BLUE_MAPID_KANTO_CONTINUE": "1", "BLUE_MAPID_QA_MIDPOINT_CONTINUE": "1",
                "BLUE_MAPID_KANTO_START_PROOF": str(profile), "BLUE_MAPID_KANTO_PARTY_ID": party_id,
            }
            with (profile / "continue.log").open("xb") as output, OwnedWindowsJob() as job:
                pid = job.start(game / "Game.exe", game, midpoint_env, output, ())
                try:
                    wait("continue_title.txt", "File A", 75, advance=True)
                    time.sleep(.55)
                    physical_space(job, pid, game, slot)
                    wait("midpoint_continued.txt", f"File A,{midpoint_id},0,SQUIRTLE", 75)
                    d.need(hashlib.sha256(slot.read_bytes()).hexdigest() == digest,
                           "Regional Continue changed the save bytes")
                    print(f"MAPID_QA_{midpoint_region}_MIDPOINT_CONTINUE_OK map={midpoint_id} slot=File_A badges=0", flush=True)
                    opening = Opening(job, pid, game, saves, profile, nonce, cherryhill=9077)
                    opening.travel(midpoint_id, midpoint_region, "DECADES")
                    opening.travel(9077, "DECADES", "KANTO")
                    opening.checkpoint("johto_available_DECADES")
                    slot = opening.save(replace=True)
                    digest = hashlib.sha256(slot.read_bytes()).hexdigest()
                except Exception:
                    print(f"MAPID_QA_{midpoint_region}_OWNED_WINDOWS", windows_for({pid}), flush=True)
                    for name in ("save_screen_entry.txt", "save_screen.txt", "error.txt", "continue.log"):
                        diagnostic = profile / name
                        if diagnostic.is_file():
                            print(name, diagnostic.read_text(encoding="utf-8", errors="replace")[-3000:],
                                  flush=True)
                    raise
                finally:
                    if job.pids():
                        job.stop()
            profile = tmp / "regional-final-continue" / "blue-mapid-kanto-start"
            profile.mkdir(parents=True)
            env["BLUE_MAPID_KANTO_START_PROOF"] = str(profile)
        with (profile / "continue.log").open("xb") as output, OwnedWindowsJob() as job:
            pid = job.start(game / "Game.exe", game, {
                **env, "BLUE_MAPID_KANTO_CONTINUE": "1", "BLUE_MAPID_KANTO_PARTY_ID": party_id,
            }, output, ())
            try:
                wait("continue_title.txt", "File A", 75, advance=True)
                time.sleep(.55)
                physical_space(job, pid, game, slot)
                wait("continued.txt", "File A,276,18,8,0,SQUIRTLE", 75)
                if midpoint:
                    route = [276, 1002, 2000, 3002]
                    if unova:
                        route.append(4002)
                    if kalos:
                        route.append(5002)
                    history = ",".join(map(str, [*route, 9077, 276]))
                    wait("regional_history.txt", history, 5)
                    print(f"MAPID_QA_{midpoint_region}_ROUND_TRIP_CONTINUE_OK slot=File_A badges=0", flush=True)
                elif env.get("BLUE_MAPID_QA_HOENN") == "1":
                    wait("hoenn_history.txt", "276,1002,2000,9077,276", 5)
                    print("MAPID_QA_HOENN_ROUND_TRIP_CONTINUE_OK map=2000 slot=File_A badges=0", flush=True)
                d.need(job.poll(10000) == 0, "native Continue did not exit cleanly")
                d.need(hashlib.sha256(slot.read_bytes()).hexdigest() == digest, "Continue changed the save bytes")
            finally:
                if job.pids():
                    job.stop()
    finally:
        script.write_bytes(bootstrap)
        for path in added:
            deadline = time.monotonic() + 5
            while True:
                try:
                    path.unlink()
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.10)
        if ai_log.is_file():
            ai_log.unlink()
        try:
            d.verify(folder, revision, state["manifest_sha256"])
        except ValueError:
            show_delta(folder, revision, "after-kanto-opening")
            raise
    print("MAPID_QA_KANTO_ROUND_TRIP_CONTINUE_OK region=KANTO map=276 slot=File_A "
          "badges=0 starter_preserved=1 slot_bytes_preserved=1 runtime_restored=1", flush=True)


if __name__ == "__main__":
    run(*(Path(x).resolve(strict=True) for x in sys.argv[1:4]), sys.argv[4])
