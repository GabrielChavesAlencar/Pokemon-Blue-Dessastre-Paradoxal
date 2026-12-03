"""Filesystem transaction for the experimental Windows installer.

Prepared inputs are already verified by a separate recipe before publication.
The installed runtime is never modified in place and saves are not an input.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import stat

OWNER = "blue-mapid-lab-deployment-v1"
VERSION = re.compile(r"[0-9a-f]{40}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
DEVICE = re.compile(r"(?:AUX|CON|NUL|PRN|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|\Z)", re.I)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def plain(path):
    need(not path.is_symlink() and not getattr(os.path, "isjunction", lambda p: False)(path),
         "redirected deployment path: " + path.name)
    if os.name=="nt" and path.exists():
        need(not os.lstat(path).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
             "Windows reparse point refused: " + path.name)
    return path


def all_parents(path):
    for p in (path, *path.parents):
        plain(p)
    return path


def version(value):
    need(type(value) is str and VERSION.fullmatch(value), "invalid runtime version")
    return value


def digest(path):
    with plain(path).open("rb") as stream:
        return sha256_stream(stream)


def sha256_stream(stream):
    h = sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf8")


def atomic(path, content):
    plain(path)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".mapid-state-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def own(root):
    # This entry point never adopts an existing directory or touches the user's
    # legacy install. The UI will resolve this exact child of LocalAppData.
    root = all_parents(Path(root).absolute())
    need(root.name == "BlueMapIDLabDeployment" and root.parent.is_dir() and
         not any(p.name.casefold().replace("-","").replace("_","").replace(" ","")=="bluestory"
                 for p in root.parents), "unexpected deployment directory")
    marker = root / ".mapid-deployment"
    if not root.exists():
        root.mkdir()
        with marker.open("xb") as stream:
            stream.write(OWNER.encode("ascii"))
    need(root.is_dir() and plain(marker).is_file() and marker.read_bytes() == OWNER.encode("ascii"),
         "existing folder does not belong to MapID Lab")
    for name in ("versions", "incoming"):
        p = plain(root / name)
        p.mkdir(exist_ok=True)
        need(p.is_dir(),"invalid deployment child")
    return root


def safe_rel(name):
    need(type(name) is str and name and "\\" not in name and
         all(p not in ("", ".", "..") and not p.endswith((".", " ")) and not DEVICE.match(p) and
             not any(ord(c)<32 or c in '<>:"|?*' for c in p) for p in name.split("/")),
         "invalid Windows runtime path")
    return PurePosixPath(name)


def inventory(runtime):
    need(plain(runtime).is_dir(),"missing prepared runtime")
    result = {}
    folded = set()
    for folder, dirs, files in os.walk(runtime, followlinks=False):
        here=Path(folder)
        for name in sorted(dirs+files):
            path=plain(here/name)
            rel=path.relative_to(runtime).as_posix()
            safe_rel(rel)
            need(rel.casefold() not in folded,"case-insensitive name collision")
            folded.add(rel.casefold())
            parts=tuple(part.casefold() for part in PurePosixPath(rel).parts)
            need(".git" not in parts,"runtime contains repository metadata: "+rel)
            if {"saves","save"}.intersection(parts):
                # Essentials includes save-menu artwork under Graphics/UI/Save.
                # Exempt only directories/artwork under Graphics, never save data.
                art=parts[0]=="graphics" and (name in dirs or
                     path.suffix.casefold() in (".png",".jpg",".jpeg",".bmp",".gif",".webp"))
                need(art,"runtime contains save data or an unexpected save directory: "+rel)
            if name in files:
                need(path.is_file() and not re.match(r"(?:Game|File |Auto ).*\.(?:rxdata|sav)(?:\.bak)?\Z",
                                                     path.name,re.I), "unowned save or special file")
                result[rel]={"size":path.stat().st_size,"sha256":digest(path)}
    return result


def manifest_for(folder, rev):
    return manifest_for_runtime(folder/"runtime",rev)


def manifest_for_runtime(runtime, rev):
    rev=version(rev)
    files=inventory(runtime)
    need({"Game.exe","Data/MapInfos.rxdata","Data/Tilesets.rxdata"}<=files.keys(),
         "essential runtime files missing")
    return {"schema":OWNER,"revision":rev,"files":files}


def verify(folder, rev, expected):
    version(rev)
    need(type(expected) is str and SHA.fullmatch(expected),"expected recipe manifest pin missing")
    need(plain(folder).is_dir() and set(p.name for p in folder.iterdir())=={"runtime","manifest.json"},
         "unexpected package content")
    raw=plain(folder/"manifest.json").read_bytes()
    need(sha256(raw).hexdigest()==expected,"recipe manifest pin differs")
    need(raw==wire(manifest_for(folder,rev)),"runtime files differ from the verified recipe manifest")


def read_state(root):
    path=plain(root/"state.json")
    if not path.exists():
        return None
    obj=json.loads(path.read_bytes())
    need(type(obj) is dict and set(obj)=={"schema","current","previous"} and obj["schema"]==OWNER,
         "unrecognized deployment state")
    for value in (obj["current"],obj["previous"]):
        if value is None and value is obj["previous"]:
            continue
        need(type(value) is dict and set(value)=={"revision","manifest_sha256"} and
             type(value["manifest_sha256"]) is str and SHA.fullmatch(value["manifest_sha256"]),
             "invalid installed revision metadata")
        version(value["revision"])
    need(obj["current"] is not None and obj["current"]!=obj["previous"],"invalid rollback pointer")
    return obj


@contextmanager
def lock(root):
    path = plain(root / "transaction.lock")
    # Keep the lock file so all processes lock the same object. A directory
    # belongs to the legacy lock scheme and cannot safely be retired here.
    need(not path.exists() or (path.is_file() and path.stat().st_size == 0),
         "legacy or invalid deployment lock")
    with path.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("could not acquire deployment lock: " + str(exc)) from exc
        # Closing the handle releases the OS lock, including on process exit.
        yield


def publish(root, rev, pin, interrupt=lambda point: None):
    root=own(root)
    with lock(root):
        return publish_locked(root,rev,pin,interrupt)


def publish_locked(root, rev, pin, interrupt=lambda point: None):
    """Publish an already prepared candidate while holding the deployment lock."""
    rev=version(rev)
    current={"revision":rev,"manifest_sha256":pin}
    state=read_state(root)
    destination=root/"versions"/rev
    incoming=root/"incoming"/rev
    if state is not None and state["current"]==current:
        verify(destination,rev,pin)
        return "unchanged"
    if plain(destination).exists():
        verify(destination,rev,pin)
    else:
        verify(incoming,rev,pin)
        interrupt("before_move")
        os.rename(incoming,destination)
        interrupt("after_move")
        verify(destination,rev,pin)
    if state is not None:
        prev=state["current"]
        verify(root/"versions"/prev["revision"],prev["revision"],prev["manifest_sha256"])
    else:
        prev=None
    interrupt("before_pointer")
    atomic(root/"state.json",wire({"schema":OWNER,"current":current,"previous":prev}))
    return "installed" if prev is None else "updated"


def rollback(root):
    root=own(root)
    with lock(root):
        state=read_state(root)
        need(state is not None and state["previous"] is not None,"no verified revision to restore")
        prev=state["previous"]
        verify(root/"versions"/prev["revision"],prev["revision"],prev["manifest_sha256"])
        atomic(root/"state.json",wire({"schema":OWNER,"current":prev,"previous":state["current"]}))
        return prev["revision"]
