"""Export only pinned private compile inputs to one disposable Download workshop.

Shared storage uses mkdir, exclusive regular-file create, append-only recovery
and read-back. The lock and atomic journal live on Termux-private storage. This
does not compile, install, launch or access the stable game or save folders.
If interrupted between exclusive creation and journaling file identity, refuse
that orphan path: leave its bytes alone and prepare a fresh nonce instead.
"""
from contextlib import contextmanager
import errno
import fcntl
from hashlib import sha256
from qa.mapid_lab.android_handoff_readback_proposal import confirmed_shared_readback
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD, RECORD as PRELOAD_RECORD
import json
import os
from pathlib import Path
import re
import stat
import unicodedata

from qa.mapid_lab.android_integrated_compile_boundary import ERROR, PREFIX, RECEIPT, REQUEST, STAGE
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, MAP, OWNER, OUTPUT, SOURCE,
    asset_path, canonical_json, observe, record, require, valid_record,
    output_paths, validate_compiler_archive, validate_owner, validate_source,
)

HANDOFF = "Data/blue-mapid-android-integrated-handoff.json"
ROOT_FILES = frozenset(("Game.exe", "Game.ini", "mkxp.json"))
EXTS = {
    "Audio": frozenset(".ogg .wav .mp3 .mid .midi .wma .flac .m4a .opus".split()),
    "Data": frozenset((".rxdata", ".dat")),
    "Fonts": frozenset((".otf", ".ttf", ".ttc", ".fnt")),
    "Graphics": frozenset(".png .gif .jpg .jpeg .bmp .webp .ico".split()),
    "PBS": frozenset((".txt",)),
    "Plugins": frozenset((".rb", ".txt", ".png", ".gif", ".ogg")),
}
MAX_COUNT = 65_536
CHUNK = 1024 * 1024
DIR = os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY | os.O_NOFOLLOW
RD = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
CREATE = os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_EXCL | os.O_CREAT
APPEND = os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_APPEND
SAVE = re.compile(r"(?:sav(?:e|ed|es|edata|e[ _-]*(?:files?|games?))|quicksave|autosave|backups?)(?:[ _.-].*)?", re.I)
SAVEFILE = re.compile(r"(?:game|save|autosave|quicksave|savedata)(?:[ _-]*(?:slot|save|auto|quick|backup))?(?:[ _-]*\d+)?\.(?:rxdata|rvdata2?|dat)\Z", re.I)
NOT_INPUT = {HANDOFF, ERROR, RECEIPT, STAGE, OUTPUT}
LOCK = "lock"
JOURNAL = "state.json"


def safe_component(part, *, directory=False):
    # Inspect names only before walking: excluded subtrees/paths are not opened.
    return (part and not part.startswith(".") and not part.endswith((".", " "))
            and unicodedata.normalize("NFC", part) == part
            and not any(ord(c) < 32 or c in '\\:*?"<>|' for c in part)
            and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part, re.I)
            and not (SAVE.fullmatch(part) and (directory or not part.lower().endswith((".rb", ".png", ".ogg"))))
            and not SAVEFILE.fullmatch(part)
            and not re.search(r"\.(?:bak|backup|orig|swp)\.", part, re.I)
            and not part.lower().endswith((".sav", ".bak", ".backup", ".tmp", ".log")))


def allowed(path, required):
    parts = path.split("/")
    if path in NOT_INPUT or not all(safe_component(s, directory=i < len(parts)-1) for i, s in enumerate(parts)):
        return False
    if path == PRELOAD:
        return True
    if path in required:
        return asset_path(path) == path
    return (len(parts) >= 2 and parts[0] in EXTS and
            Path(parts[-1]).suffix.lower() in EXTS[parts[0]] and
            not (parts[0] == "Data" and parts[-1].casefold().startswith("blue-")))


from qa.mapid_lab.android_integrated_path_anchors import open_owned_directory as absolute_dir


@contextmanager
def parent(root, relative, *, create=False):
    here = os.dup(root)
    try:
        parts = relative.split("/")
        for part in parts[:-1]:
            try:
                following = os.open(part, DIR, dir_fd=here)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(part, mode=0o700, dir_fd=here)
                sync_dir(here, shared=True)
                following = os.open(part, DIR, dir_fd=here)
            os.close(here)
            here = following
        yield here, parts[-1]
    finally:
        os.close(here)


def sync_dir(fd, *, shared=False):
    try:
        os.fsync(fd)
    except OSError as exc:
        # Some emulated external filesystems have no directory fsync.
        if not shared or exc.errno not in {errno.EINVAL, errno.ENOTSUP, errno.ENOSYS}:
            raise


def identity(st):
    return [st.st_dev, st.st_ino]


def signature(st):
    return identity(st), st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def shared_shape(st, path):
    regular(st, path)
    return identity(st), st.st_nlink, st.st_size


def regular(st, path):
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "nonregular or linked compile input: " + path)


def fingerprint(here, leaf, path, *, phase="private inventory"):
    fd = os.open(leaf, RD, dir_fd=here)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        regular(before, path)
        require(before.st_size <= 256_000_000, "compile input larger than scope limit")
        digest = sha256()
        size = 0
        while raw := stream.read(CHUNK):
            size += len(raw)
            require(size <= before.st_size, "compile input grew: " + path)
            digest.update(raw)
        after = os.fstat(stream.fileno())
        named = os.stat(leaf, dir_fd=here, follow_symlinks=False)
        require(size == before.st_size and signature(before) == signature(after) == signature(named),
                "compile input changed (" + phase + "): " + path)
        return {"size": size, "sha256": digest.hexdigest()}


def spec(source, owner):
    validate_source(source)
    validate_owner(source, owner)
    pinned = dict(source["files"])
    pinned.update({SOURCE: record(canonical_json(source)), OWNER: record(canonical_json(owner)),
                   ARCHIVE: owner["compiler"], REQUEST: record(scope_bytes(owner))})
    for path, meta in owner["before_outputs"].items():
        if meta is not None:
            pinned[path] = meta
    require(ROOT_FILES <= pinned.keys(), "missing workshop launch files")
    for path in pinned:
        require(allowed(path, pinned), "unsafe pinned compile input: " + path)
    return pinned


def scope_bytes(owner):
    return (owner["nonce"] + "," + owner["scope_digest"]).encode("ascii")


def selected_files(root, source, owner, *, phase="private source inventory"):
    pinned = spec(source, owner)
    exact = set(pinned) | {ENGINE_REQUEST}
    files = {}

    def scan(here, head="", level=0):
        require(level <= 24, "compile inventory directory depth exceeded")
        for leaf in sorted(os.listdir(here)):
            path = head + leaf
            if not head and leaf not in ROOT_FILES and leaf != PRELOAD and leaf not in EXTS:
                continue
            # Exclude unowned prior output/control, hidden metadata and saves by
            # name before stat/open. Required compiled preimages are pinned only.
            if path in NOT_INPUT or (path in output_paths(owner) and path not in pinned):
                continue
            if not safe_component(leaf):
                continue
            st = os.stat(leaf, dir_fd=here, follow_symlinks=False)
            if stat.S_ISDIR(st.st_mode):
                require(path not in exact, "compile input expected file: " + path)
                if not safe_component(leaf, directory=True):
                    continue
                nested = os.open(leaf, DIR, dir_fd=here)
                try:
                    scan(nested, path + "/", level + 1)
                finally:
                    os.close(nested)
            elif stat.S_ISLNK(st.st_mode):
                raise ValueError("linked path in private compile inventory: " + path)
            elif allowed(path, exact):
                regular(st, path)
                require(len(files) < MAX_COUNT, "compile file count exceeded")
                files[path] = fingerprint(here, leaf, path, phase=phase)

    scan(root)
    require(exact <= files.keys(), "private workshop lacks required inputs")
    for path, meta in pinned.items():
        require(files[path] == meta, "private workshop differs from its attestation: " + path)
    require(PRELOAD not in files or files[PRELOAD]==PRELOAD_RECORD,"unverified private Decades preload")
    # Existing engine request is checked as owned input; empty marker is legal.
    valid_record(files[ENGINE_REQUEST], minimum=0, maximum=128)
    for path in NOT_INPUT:
        require(no_entry(root, path), "private source is not fresh: " + path)
    for path in output_paths(owner) - pinned.keys():
        require(no_entry(root, path), "unexpected source preimage: " + path)
    validate_compiler_archive(observe(root, ARCHIVE, owner["compiler"], keep=True), owner)
    return files


def no_entry(root, path):
    try:
        with parent(root, path) as (here, leaf):
            os.stat(leaf, dir_fd=here, follow_symlinks=False)
    except FileNotFoundError:
        return True
    return False


def verify_inventory(source, owner, files):
    pinned = spec(source, owner)
    require(type(files) is dict and len(files) <= MAX_COUNT, "invalid transport inventory")
    require(pinned.keys() | {ENGINE_REQUEST} <= files.keys(), "transport inventory lacks required inputs")
    spellings = {}
    for path, meta in files.items():
        require(type(path) is str and asset_path(path) == path and allowed(path, pinned.keys() | {ENGINE_REQUEST}) and
                (path not in output_paths(owner) or path in pinned), "unowned compile input")
        require(not (path.startswith("Data/") and path.count("/") == 1 and MAP.fullmatch(path[5:]))
                or path in pinned, "unattested numbered map")
        require(path not in pinned or pinned[path] == meta, "transport inventory conflicts with source attestation")
        valid_record(meta, minimum=0)
        require(path != PRELOAD or meta == PRELOAD_RECORD, "unverified Decades preload")
        parts = path.split("/")
        for i in range(1, len(parts) + 1):
            part = "/".join(parts[:i])
            kind = ("file" if i == len(parts) else "dir")
            key = part.casefold()
            require(key not in spellings or spellings[key] == (part, kind), "case or hierarchy collision")
            spellings[key] = (part, kind)


def build_transport_inventory(private_stage, expected_source, expected_owner):
    """Build once in a trusted, already verified, private recipe workspace."""
    private_stage = Path(private_stage)
    require(private_stage.name == PREFIX + expected_owner["nonce"], "wrong private workshop name")
    with absolute_dir(private_stage) as root:
        files = selected_files(root, expected_source, expected_owner)
    verify_inventory(expected_source, expected_owner, files)
    return files


def order(files):
    tail = [ENGINE_REQUEST, REQUEST, "Game.exe"]
    return sorted(files.keys() - set(tail)) + tail + [HANDOFF]


def state_write(statefd, state):
    # Temp file and os.replace are private, never on external storage.
    from secrets import token_hex
    token = ".journal-" + token_hex(12)
    try:
        fd = os.open(token, CREATE, 0o600, dir_fd=statefd)
        with os.fdopen(fd, "wb") as stream:
            stream.write(canonical_json(state))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(token, JOURNAL, src_dir_fd=statefd, dst_dir_fd=statefd)
        sync_dir(statefd)
    finally:
        try:
            os.unlink(token, dir_fd=statefd)
        except FileNotFoundError:
            pass


def state_read(statefd):
    try:
        fd = os.open(JOURNAL, RD, dir_fd=statefd)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as inp:
        regular(os.fstat(inp.fileno()), JOURNAL)
        raw = inp.read(4097)
    require(len(raw) <= 4096, "private journal size exceeded")
    state = json.loads(raw)
    require(canonical_json(state) == raw, "invalid private journal")
    return state


@contextmanager
def private_lock(state, nonce):
    with absolute_dir(state) as home:
        identity_state = os.fstat(home)
        require(identity_state.st_uid == os.geteuid() and identity_state.st_mode & 0o077 == 0,
                "journal parent is not private")
        directory = "workshop-export-" + nonce
        try:
            os.mkdir(directory, 0o700, dir_fd=home)
            sync_dir(home)
        except FileExistsError:
            pass
        fd = os.open(directory, DIR, dir_fd=home)
        try:
            loc = os.fstat(fd)
            require(loc.st_uid == os.geteuid() and loc.st_mode & 0o077 == 0, "export journal is not private")
            lock = os.open(LOCK, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CREAT, 0o600, dir_fd=fd)
            try:
                regular(os.fstat(lock), LOCK)
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise ValueError("another private workshop export is running") from exc
                yield fd
            finally:
                os.close(lock)
        finally:
            os.close(fd)


def open_resume(home, leaf, statefd, state, path):
    current = state["current"]
    if current is None:
        require(no_entry(home, leaf), "refusing existing unowned file: " + path)
        # Intent precedes create. Do not adopt even equal bytes after a crash
        # that occurred before our own identity was durably recorded.
        state["current"] = {"identity": None}
        state_write(statefd, state)
        current = state["current"]
    if current["identity"] is None:
        fd = os.open(leaf, CREATE, 0o600, dir_fd=home)
        try:
            st = os.fstat(fd)
            regular(st, path)
            current["identity"] = identity(st)
            state_write(statefd, state)
        except BaseException:
            os.close(fd)
            raise
        return fd, 0
    prior = os.stat(leaf, dir_fd=home, follow_symlinks=False)
    regular(prior, path)
    require(identity(prior) == current["identity"], "interrupted file no longer owned: " + path)
    fd = os.open(leaf, APPEND, dir_fd=home)
    try:
        # A shared Android stat may round timestamps differently across views.
        # verify_prefix still compares every existing byte before any append.
        require(shared_shape(os.fstat(fd), path) == shared_shape(prior, path),
                "interrupted public file was replaced: " + path)
    except BaseException:
        os.close(fd)
        raise
    return fd, prior.st_size


@contextmanager
def source_stream(root, path, handoff):
    if path == HANDOFF:
        from io import BytesIO
        yield BytesIO(handoff)
        return
    with parent(root, path) as (here, leaf):
        fd = os.open(leaf, RD, dir_fd=here)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            regular(before, path)
            yield stream
            require(signature(before) == signature(os.fstat(stream.fileno())) ==
                    signature(os.stat(leaf, dir_fd=here, follow_symlinks=False)),
                    "private input was replaced: " + path)


def verify_prefix(home, leaf, data, previous, fd, path):
    digest = sha256()
    if not previous:
        return digest
    ro = os.open(leaf, RD, dir_fd=home)
    with os.fdopen(ro, "rb") as prior:
        before = os.fstat(prior.fileno())
        require(shared_shape(before, path) == shared_shape(os.fstat(fd), path),
                "interrupted public file was replaced: " + path)
        remaining = previous
        while remaining:
            total = min(remaining, CHUNK)
            block = data.read(total)
            require(len(block) == total and prior.read(total) == block, "interrupted bytes do not match source: " + path)
            digest.update(block)
            remaining -= total
        named = os.stat(leaf, dir_fd=home, follow_symlinks=False)
        require(signature(before) == signature(os.fstat(prior.fileno())) and
                shared_shape(before,path) == shared_shape(named,path),
                "interrupted public prefix changed: " + path)
    return digest


def append_one(src, dest, statefd, state, path, expected, handoff, checkpoint, *, reader=source_stream):
    with reader(src, path, handoff) as data, parent(dest, path, create=True) as (home, leaf):
        fd, previous = open_resume(home, leaf, statefd, state, path)
        written = 0
        with os.fdopen(fd, "wb", buffering=0) as out:
            size = expected["size"]
            require(previous <= size, "interrupted file exceeds attested size: " + path)
            digest = verify_prefix(home, leaf, data, previous, out.fileno(), path)
            while previous + written < size:
                block = data.read(min(CHUNK, size - previous - written))
                require(bool(block), "private input became shorter: " + path)
                digest.update(block)
                view = memoryview(block)
                while view:
                    n = out.write(view)
                    require(n is not None and n > 0, "short external storage write: " + path)
                    written += n
                    view = view[n:]
                if checkpoint is not None:
                    checkpoint(path, previous + written)
            require(not data.read(1) and digest.hexdigest() == expected["sha256"],
                    "copied bytes differ from private attestation: " + path)
            os.fsync(out.fileno())
            current = os.stat(leaf, dir_fd=home, follow_symlinks=False)
            require(identity(current) == state["current"]["identity"] and current.st_size == size,
                    "destination changed during copy: " + path)
        sync_dir(home, shared=True)
        evidence=confirmed_shared_readback(home,leaf,path,expected,phase="public after copy")
        require(evidence["record"] == expected, "destination read-back differs: " + path)
    state["next"] += 1
    state["current"] = None
    state_write(statefd, state)
    return written


def verify_existing(root, rel, expected):
    with parent(root, rel) as (here, leaf):
        evidence=confirmed_shared_readback(here,leaf,rel,expected,phase="public resume recheck")
        require(evidence["record"] == expected, "previously completed transport input changed: " + rel)


def publish_compiler_workshop(private_stage, download_dir, private_state, *,
                              expected_source, expected_owner, expected_transport, _checkpoint=None):
    """Export one owned nonce. Retrying only appends verified interrupted bytes.

    Caller must keep the private source inactive/immutable and not open the
    exported workshop until this returns. Shared Android and JoiPlay behavior
    still require a device check. The external marker is not a compile receipt.
    """
    verify_inventory(expected_source, expected_owner, expected_transport)
    stage, download, journal = map(Path, (private_stage, download_dir, private_state))
    name = PREFIX + expected_owner["nonce"]
    require(stage.name == name and download.name == "Download", "not the exact named private workshop and Download")
    require(not any(one.is_relative_to(other) for one, other in
                ((stage, download), (download, stage), (journal, download),
                 (download, journal), (journal, stage), (stage, journal))),
            "source, Download and private state must be distinct")
    files = expected_transport
    inventory = record(canonical_json(files))["sha256"]
    marker = canonical_json({"schema": 1, "nonce": expected_owner["nonce"], "scope_digest": expected_owner["scope_digest"],
                              "transport_sha256": inventory, "file_count": len(files)})
    names = order(files)
    written = 0
    with absolute_dir(stage) as src, absolute_dir(download) as pub, private_lock(journal, expected_owner["nonce"]) as statefd:
        require(identity(os.fstat(src)) != identity(os.fstat(pub)), "source aliases Download")
        # Refuse changed source / invalid freshness before opening public paths.
        require(selected_files(src, expected_source, expected_owner, phase="private pre-copy recheck") == files,
                "private transport inventory changed")
        expected = {"schema": 1, "inventory": inventory, "download": identity(os.fstat(pub)),
                    "source": identity(os.fstat(src))}
        state = state_read(statefd)
        if state is None:
            os.mkdir(name, mode=0o700, dir_fd=pub)
            sync_dir(pub, shared=True)
        dest = os.open(name, DIR, dir_fd=pub)
        try:
            binding = dict(expected, workshop=identity(os.fstat(dest)))
            require(binding["workshop"] != binding["source"], "destination aliases private source")
            if state is None:
                state = dict(binding, next=0, current=None)
                state_write(statefd, state)
            require(type(state) is dict and state.keys() == binding.keys() | {"next", "current"}
                    and all(state[k] == v for k, v in binding.items()) and
                    type(state["next"]) is int and 0 <= state["next"] <= len(names) and
                    (state["current"] is None or
                     (0 <= state["next"] < len(names) and type(state["current"]) is dict and
                      state["current"].keys() == {"identity"})),
                    "private journal or exact destination ownership changed")
            attest = dict(files, **{HANDOFF: record(marker)})
            next_file = state["next"]
            for rel in NOT_INPUT - {HANDOFF}:
                require(no_entry(dest, rel), "compile already ran or workshop is not pristine: " + rel)
            for rel in names[:next_file]:
                verify_existing(dest, rel, attest[rel])
            for rel in names[next_file:]:
                written += append_one(src, dest, statefd, state, rel, attest[rel], marker, _checkpoint)
            final = os.stat(name, dir_fd=pub, follow_symlinks=False)
            require(identity(final) == binding["workshop"] and stat.S_ISDIR(final.st_mode),
                    "exported workshop was replaced")
        finally:
            os.close(dest)
    return {"path": download / name, "bytes_appended": written, "transport_sha256": inventory,
            "compiled": False, "installable": False}
