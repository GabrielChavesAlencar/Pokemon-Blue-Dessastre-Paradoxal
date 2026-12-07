"""Open owned MapID directories on Android without read-opening system ancestors."""
from contextlib import contextmanager
import os
from pathlib import Path
import stat

from qa.mapid_lab.android_integrated_termux_context import HOME

READ_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
DOWNLOAD = Path("/storage/emulated/0/Download")
WORK_CACHE = "BlueMapID-Android-Integrado-build"


def _termux_anchors():
    home = Path.home().resolve(strict=True)
    if not HOME.fullmatch(str(home)):
        return None
    # Android grants search, not directory reads, on system ancestors. Open
    # only the exact shared Download and Termux-owned home as absolute anchors.
    return ((DOWNLOAD, DOWNLOAD, False), (home, home/".cache"/WORK_CACHE, True))


def _anchor_for(path):
    anchors = _termux_anchors()
    if anchors is None:
        return Path("/"), False
    for anchor, allowed, private in anchors:
        if path.is_relative_to(allowed):
            return anchor, private
    raise ValueError("pasta fora da oficina privada ou da pasta Download do MapID")


def _key(info):
    return info.st_dev, info.st_ino


@contextmanager
def open_owned_directory(path):
    if not path.is_absolute() or path.anchor != "/" or ".." in path.parts:
        raise ValueError("compile root must be an explicit absolute owned path")
    anchor, private = _anchor_for(path)
    before = anchor.lstat()
    if not stat.S_ISDIR(before.st_mode) or anchor.resolve(strict=True) != anchor:
        raise ValueError("a raiz da oficina não é a pasta esperada")
    if private and (before.st_uid != os.geteuid() or before.st_mode & 0o077):
        raise ValueError("cache precisa da pasta privada do Termux")
    fd = os.open(anchor, READ_DIR)
    try:
        if _key(before) != _key(os.fstat(fd)) or _key(before) != _key(anchor.lstat()):
            raise ValueError("a raiz da oficina mudou durante a leitura")
        for part in path.relative_to(anchor).parts:
            following = os.open(part, READ_DIR, dir_fd=fd)
            os.close(fd)
            fd = following
        yield fd
    finally:
        os.close(fd)
