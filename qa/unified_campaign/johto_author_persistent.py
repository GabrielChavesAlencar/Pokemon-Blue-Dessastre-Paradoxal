"""Owned, revision-independent Johto original archive cache for Termux.

The only network producer is the existing pinned author downloader. No
legacy/session search, donor mirrors, save access, publication or game launch.
Call after the private workshop context is authorized and before expensive
work. Windows must continue to use johto_author_source.acquire directly.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import stat
from time import sleep
from urllib.error import HTTPError, URLError

from qa.mapid_lab.android_integrated_termux_context import HOME
from qa.unified_campaign import johto_author_source as author


NAMESPACE = "BlueMapID-Android-Integrado-build"
RETRYABLE_STATUS = frozenset((408,429,500,502,503,504))


def require(condition, message):
    if not condition:
        raise author.SourceError(message)


def directory(path, *, create=False, private=True):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    require(path.is_absolute() and ".." not in path.parts and path.resolve(strict=True) == path and
            stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid() and
            not info.st_mode & (0o077 if private else 0o022),
            "O cache original de Johto precisa ser uma pasta privada do Termux.")
    return path


def private_file(fd):
    st = os.fstat(fd)
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid() and
            not st.st_mode & 0o077, "Arquivo de propriedade do cache de Johto inválido.")
    return st


def steady(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def expected_marker():
    return (json.dumps({
        "schema":1,"kind":"original-johto-author-archive",
        "resource":author.RESOURCE,"file_id":author.FILE_ID,
        "size":author.SIZE,"sha256":author.SHA256,
    },sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")


@contextmanager
def owned_hash_cache(home):
    """Create/verify the named cache lease; hold a private lock through acquire."""
    require(os.name == "posix", "A fonte persistente de Johto exige o cache POSIX privado.")
    import fcntl
    flags = os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    pinned = author.SHA256
    require(type(pinned) is str and re.fullmatch(r"[a-f0-9]{64}",pinned), "Pin SHA-256 de Johto inválido.")
    directory(home)
    base = directory(home/".cache", create=True, private=False)
    base = directory(base/NAMESPACE, create=True)
    base = directory(base/"author-archives", create=True)
    parent = directory(base/"johto", create=True)
    lock = parent/("."+pinned+".lock")
    lock_fd = os.open(lock,os.O_RDWR | os.O_CREAT | flags,0o600)
    try:
        private_file(lock_fd)
        try:
            fcntl.flock(lock_fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise author.SourceError("Outra oficina está preparando a fonte original de Johto. Aguarde e repita.") from exc
        expected = expected_marker()
        marker = parent/("."+pinned+".owner.json")
        cache = parent/pinned
        try:
            fd = os.open(marker,os.O_RDONLY | flags)
        except FileNotFoundError:
            require(not os.path.lexists(cache),
                    "Cache de Johto existente sem recibo de propriedade; não usei os arquivos.")
            fd = os.open(marker,os.O_WRONLY | os.O_CREAT | os.O_EXCL | flags,0o600)
            with os.fdopen(fd,"wb") as stream:
                private_file(stream.fileno())
                stream.write(expected)
                stream.flush()
                os.fsync(stream.fileno())
            steady(parent)
        else:
            with os.fdopen(fd,"rb") as stream:
                st = private_file(stream.fileno())
                require(st.st_size == len(expected) and stream.read(len(expected)+1) == expected,
                        "O recibo do cache original de Johto não corresponde ao arquivo autorizado.")
        # The marker is claimed first; a process lost before mkdir resumes.
        new = not os.path.lexists(cache)
        cache = directory(cache,create=True)
        if new:
            steady(parent)
        yield cache
    finally:
        os.close(lock_fd)


def retry_verified_original(*, source=None, wait=sleep):
    """Bounded retry of compact transport failures. Never substitute a source."""
    source = source or author.download
    for attempt, delay in enumerate((0,2,6),1):
        if delay:
            wait(delay)
        try:
            payload = source()
            author.verify(payload)
            return payload
        except HTTPError as exc:
            if exc.code not in RETRYABLE_STATUS:
                raise author.SourceError("A fonte oficial de Johto recusou o download.") from None
            if attempt == 3:
                raise author.SourceError("A fonte original de Johto está temporariamente indisponível.") from None
        except (URLError,TimeoutError):
            if attempt == 3:
                raise author.SourceError("Conexão com a fonte original de Johto interrompida.") from None
        except author.SourceError as exc:
            if str(exc) != "A página do autor não devolveu um download direto.":
                raise
            if attempt == 3:
                raise author.SourceError("A página oficial de Johto não entregou o arquivo desta vez.") from None
    raise AssertionError("retry ended outside the defined attempts")


def _acquire_for_home(home, fetch):
    with owned_hash_cache(Path(home)) as cache:
        archive = author.acquire(cache,fetch=fetch,private=True)
        require(archive == cache/author.CACHE_NAME,
                "O caminho da fonte original de Johto mudou durante a preparação.")
        return archive


def acquire_verified_termux_johto():
    """Run before Kanto source fetch and assembly; returns one known archive."""
    home = Path.home().resolve(strict=True)
    require(HOME.fullmatch(str(home)), "A fonte persistente de Johto exige o Termux privado.")
    try:
        return _acquire_for_home(home,retry_verified_original)
    except OSError as exc:
        raise author.SourceError("Não foi possível verificar o cache privado da fonte original de Johto.") from exc
