"""Scoped authenticated Gen 9 input for the *hosted Kanto QA* A/B recipes only."""
from contextlib import contextmanager
from hashlib import sha256, sha1
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys

GEN9_SHA = "1a12e96a48f790ac082b06e119c3422b00e7a12e59d5de218a02d67331881e85"
GEN9_BYTES = 56_750_233
HELPER_COMMIT = "5628faf863739176cd5dc64218fc81d6bcfefc09"
HELPER_BLOB = "75a4079c023026b084b4ef3b6b40c2a31fe486b5"
HELPER_SHA256 = "bec62f83ea4781f6e6c969f09688b459184a81f825cca726e3a4e865fea515ab"
HELPER_BYTES = 5831
HELPER_PATH = "qa/mapid_lab/gen9_original_source_probe.py"
FILENAME = "gen9-v3.3.3-" + GEN9_SHA + ".rar"
RESTORE_CALL = "scripts/official_rules/restore.py"
FORMAT = (b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def owned(root):
    from scripts.mapid_windows.deployment import all_parents
    root = all_parents(root.resolve(strict=True))
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_OS") == "Windows" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-kanto-route-load-native" and
         os.getenv("BLUE_MAPID_KANTO_PLAYTEST_AUTHORIZED") == "1" and
         root == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),
         "verified archive adapter requires the authorized disposable Kanto runner")
    area = all_parents(root / "kqa" / "BlueMapIDLabSetupCache")
    marker = all_parents(area / ".blue-mapid-setup-owner")
    need(marker.is_file() and marker.read_bytes() == b"blue-mapid-lab-setup-cache-v1",
         "verified archive adapter requires the portable cache owner")
    return all_parents(area / "source-archives" / FILENAME)


def fingerprint(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink


def same_open_file(named, opened):
    if os.name != "nt":
        return fingerprint(named) == fingerprint(opened)
    # CPython 3.12 lstat exposes creation time as ctime, while fstat can
    # expose the NTFS change timestamp as ctime on that very same handle.
    # Cross-check creation time explicitly and keep both ctime ledgers
    # unchanged within their own APIs throughout the hash below.
    def windows_identity(info):
        created = getattr(info, "st_birthtime_ns", None)
        need(isinstance(created, int) and created > 0 and info.st_ino > 0,
             "Windows Gen 9 file identity or creation time unavailable")
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
                info.st_nlink, created)
    return windows_identity(named) == windows_identity(opened)


def authenticate(path):
    from scripts.mapid_windows.deployment import all_parents
    path = all_parents(path)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == GEN9_BYTES,
         "Gen 9 exact source size or regular ownership differs")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        need(same_open_file(before, opened),
             "Gen 9 archive changed before hashing")
        prefix = stream.read(8)
        need(any(prefix.startswith(magic) for magic in FORMAT), "Gen 9 original RAR signature absent")
        h = sha256(prefix)
        remaining = GEN9_BYTES - len(prefix)
        while remaining:
            block = stream.read(min(remaining, 1 << 20))
            need(block, "Gen 9 archive ended during authentication")
            h.update(block)
            remaining -= len(block)
        need(not stream.read(1) and fingerprint(opened) == fingerprint(os.fstat(stream.fileno())) and
             fingerprint(before) == fingerprint(all_parents(path).lstat()) and h.hexdigest() == GEN9_SHA,
             "Gen 9 archive identity or SHA-256 differs")
    return path


@contextmanager
def exact_restore_input(install, project, archive):
    """Supply the documented CLI argument once; restore the exact original callable."""
    callback = install.run
    expected = [sys.executable, RESTORE_CALL, "--game-dir", project / "game", "--apply"]
    calls = 0

    def run(command, cwd, env=None):
        nonlocal calls
        filesystem_arg = len(command) >= 2 and isinstance(command[1], (str, os.PathLike))
        restore_request = filesystem_arg and Path(command[1]).name.casefold() == "restore.py"
        if not restore_request:
            return callback(command, cwd, env)
        need(command == expected and cwd == project and calls == 0 and env and
             env.get("BLUE_GAME_DIR") == str(project / "game"),
             "unexpected or repeated exact official restore invocation")
        verified = authenticate(archive)
        calls += 1
        return callback([*command, "--gen9-rar", verified], cwd, env)

    install.run = run
    try:
        yield
        need(calls == 1, "exact official restore did not consume the authenticated archive")
    finally:
        install.run = callback


@contextmanager
def hosted_restore_input(install, project, scratch, root):
    """Bind to exactly this already verified recipe's checkout and scratch."""
    from scripts.mapid_windows.deployment import all_parents
    from scripts.official_rules import restore
    archive = owned(root)
    root = root.resolve(strict=True)
    parent = root / "kqa" / "BlueMapIDLabSetupCache"
    need(project.parent in (parent / "recipe-a", parent / "recipe-b") and project.name == "project" and
         project == all_parents(project).resolve(strict=True) == Path.cwd().resolve(strict=True) and
         scratch == all_parents(scratch).resolve(strict=True) == project.parent / "scratch" and
         all_parents(Path(install.__file__)).resolve(strict=True) == project / "scripts/install_game.py" and
         all_parents(Path(restore.__file__)).resolve(strict=True) == project / RESTORE_CALL and
         restore.GEN9_SHA256 == GEN9_SHA,
         "official Gen 9 substitution is not in the exact owned recipe")
    with exact_restore_input(install, project, archive):
        yield


def read_helper_blob(workspace, candidate):
    """Read the committed binary object; never read code from the checkout file."""
    def git(*args):
        return subprocess.run(["git","--no-replace-objects","-C",str(workspace),*args],
                              check=True, capture_output=True, timeout=20).stdout

    need(len(candidate) == 40 and all(x in "0123456789abcdef" for x in candidate) and
         git("rev-parse","--verify","HEAD").strip() == candidate.encode("ascii"),
         "checkout revision differs from the exact hosted candidate")
    entry = git("ls-tree","--full-tree",candidate,"--",HELPER_PATH).strip()
    expect = f"100644 blob {HELPER_BLOB}\t{HELPER_PATH}".encode("ascii")
    need(entry == expect, "candidate does not own the expected original Gen 9 helper blob")
    need(git("cat-file","-s",HELPER_BLOB).strip() == str(HELPER_BYTES).encode("ascii"),
         "verified Gen 9 helper Git size differs")
    raw = git("cat-file","blob",HELPER_BLOB)
    git_header = b"blob " + str(len(raw)).encode("ascii") + bytes((0,))
    need(len(raw) == HELPER_BYTES and sha256(raw).hexdigest() == HELPER_SHA256 and
         sha1(git_header + raw).hexdigest() == HELPER_BLOB,
         "reviewed Gen 9 fetch helper differs from the original Git bytes")
    return raw


def fetch_once(root):
    """Use pinned source acquisition once, without publishing or persisting cache."""
    from scripts.mapid_windows.deployment import all_parents
    target = owned(root)
    target.parent.mkdir(exist_ok=True)
    need(not os.path.lexists(target), "Gen 9 pristine shared archive path is already occupied")
    workspace = all_parents(Path(os.environ["GITHUB_WORKSPACE"])).resolve(strict=True)
    need(workspace == Path(__file__).resolve().parents[2] == Path.cwd().resolve(strict=True),
         "Gen 9 source proof is not in its exact checked-out workspace")
    raw = read_helper_blob(workspace, os.environ["GITHUB_SHA"])
    helper = "git:" + HELPER_BLOB + ":" + HELPER_PATH
    print("MAPID_KANTO_GEN9_HELPER_BLOB_OK", "git="+HELPER_BLOB, "sha256="+HELPER_SHA256, flush=True)
    # Compile the authenticated bytes, not a second filesystem import or .pyc.
    namespace = {"__name__": "kanto_pinned_gen9_source", "__file__": str(helper)}
    exec(compile(raw, str(helper), "exec"), namespace)
    need(namespace["GEN9_SHA256"] == GEN9_SHA, "fetch helper's canonical Gen 9 pin changed")
    mode, origin, size = namespace["fetch_original"](target)
    need(size == GEN9_BYTES, "Gen 9 fetch did not return the canonical byte count")
    authenticate(target)
    print("MAPID_KANTO_GEN9_HOSTED_SOURCE_OK", mode, origin, "bytes="+str(GEN9_BYTES),
          "sha256="+GEN9_SHA, "source_commit="+HELPER_COMMIT, "downloads=1", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("expected RUNNER_TEMP only")
    fetch_once(Path(sys.argv[1]))
