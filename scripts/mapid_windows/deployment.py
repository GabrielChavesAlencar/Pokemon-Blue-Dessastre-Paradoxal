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
SAVE_SUFFIX = re.compile(r"\.(?:sav|rvdata2?)(?:\.(?:bak|backup|old|tmp|[0-9]+))*\Z", re.I)
RXDATA_SUFFIX = re.compile(r"\.rxdata(?:\.(?:bak|backup|old|tmp|[0-9]+))*\Z", re.I)
SAVE_STEM = re.compile(r"\A(?:game|save|file(?:\d|[ _.-]|\Z)|auto(?:\d|[ _.-]|\Z))", re.I)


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


def is_save_data(parts):
    """Reject common save formats and save-like RGSS files, including backups.

    RGSS uses rxdata for both game data and saves: permit ordinary rxdata
    only beneath Data, and reject known save names even there. This is a
    filename guard, not a detector for content deliberately renamed as data.
    """
    name = parts[-1]
    if SAVE_SUFFIX.search(name):
        return True
    match = RXDATA_SUFFIX.search(name)
    return bool(match and (parts[0].casefold() != "data" or
                           SAVE_STEM.match(name[:match.start()])))


def inventory(runtime):
    need(all_parents(runtime).is_dir(),"missing prepared runtime")
    result = {}
    folded = set()
    def fail_walk(error):
        raise error
    for folder, dirs, files in os.walk(runtime, followlinks=False, onerror=fail_walk):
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
                need(path.is_file() and not is_save_data(parts),
                     "unowned save or special file: "+rel)
                result[rel]={"size":path.stat().st_size,"sha256":digest(path)}
    return result


def manifest_for(folder, rev):
    rev=version(rev)
    files=inventory(folder/"runtime")
    need({"Game.exe","Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Scripts.rxdata"}<=files.keys(),
         "essential runtime files missing")
    return {"schema":OWNER,"revision":rev,"files":files}


def verify(folder, rev, expected):
    version(rev)
    need(type(expected) is str and SHA.fullmatch(expected),"expected recipe manifest pin missing")
    need(all_parents(folder).is_dir() and set(p.name for p in folder.iterdir())=={"runtime","manifest.json"},
         "unexpected package content")
    manifest_path=plain(folder/"manifest.json")
    need(manifest_path.is_file(),"invalid manifest file")
    raw=manifest_path.read_bytes()
    need(sha256(raw).hexdigest()==expected,"recipe manifest pin differs")
    need(raw==wire(manifest_for(folder,rev)),"runtime files differ from the verified recipe manifest")


def read_state(root):
    path=plain(root/"state.json")
    if not path.exists():
        return None
    need(path.is_file(),"invalid deployment state file")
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
    path=plain(root/"transaction.lock")
    try:
        path.mkdir()
    except FileExistsError as exc:
        raise ValueError("another installer owns this isolated root") from exc
    try:
        yield
    finally:
        path.rmdir()


def publish_locked(root, rev, pin, incoming, interrupt=lambda point: None):
    """Publish a verified incoming folder while the caller owns the lock."""
    current={"revision":rev,"manifest_sha256":pin}
    state=read_state(root)
    destination=root/"versions"/rev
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


def publish(root, rev, pin, interrupt=lambda point: None):
    rev=version(rev)
    root=own(root)
    with lock(root):
        return publish_locked(root, rev, pin, root/"incoming"/rev, interrupt)


def rollback(root):
    root=own(root)
    with lock(root):
        state=read_state(root)
        need(state is not None and state["previous"] is not None,"no verified revision to restore")
        prev=state["previous"]
        verify(root/"versions"/prev["revision"],prev["revision"],prev["manifest_sha256"])
        atomic(root/"state.json",wire({"schema":OWNER,"current":prev,"previous":state["current"]}))
        return prev["revision"]

