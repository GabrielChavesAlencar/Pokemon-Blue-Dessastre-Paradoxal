"""Acquire the creator's public Johto geometry into a disposable staging cache."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

RESOURCE = "https://www.eeveeexpo.com/resources/828/download"
API = "https://g.api.mega.co.nz/cs?id=1"
FILE_ID = "tKIhCRJK"
SIZE = 8_330_075
SHA256 = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
MAGIC = b"7z\xbc\xaf\x27\x1c"
CACHE_NAME = f"johto-author-{SHA256[:12]}.7z"
ROOT = Path(__file__).resolve().parents[2]


class SourceError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_url(url, body=None):
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    return build_opener(NoRedirect()).open(Request(url, headers=headers, data=body), timeout=40)


def public_key(location):
    parts = urlsplit(location)
    if (parts.scheme != "https" or parts.netloc not in {"mega.nz", "www.mega.nz"}
            or parts.path != f"/file/{FILE_ID}" or parts.query
            or not re.fullmatch(r"[A-Za-z0-9_-]{43}", parts.fragment)):
        raise SourceError("O link de download do autor mudou; fonte não substituída.")
    raw = base64.urlsafe_b64decode(parts.fragment + "=")
    return bytes(a ^ b for a, b in zip(raw[:16], raw[16:])), raw[16:24]


def author_location(opener):
    try:
        with opener(RESOURCE):
            raise SourceError("A página do autor não devolveu um download direto.")
    except HTTPError as error:
        with error:
            if error.code not in {301, 302, 303, 307, 308}:
                raise
            return error.headers.get("Location", "")


def content_url(response):
    try:
        rows = json.loads(response.read(65_537))
        row = rows[0]
        link = row["g"]
        parts = urlsplit(link)
        valid = (len(rows) == 1 and row["s"] == SIZE and parts.scheme == "https"
                 and re.fullmatch(r"gfs[0-9]+n[0-9]+\.userstorage\.mega\.co\.nz", parts.netloc)
                 and bool(parts.path) and not parts.fragment)
    except (IndexError, KeyError, ValueError, TypeError, AttributeError):
        valid = False
    if not valid:
        raise SourceError("O provedor não devolveu o tamanho e servidor esperados.")
    return link


def decrypt(encrypted, key, nonce):
    if os.name == "nt":
        # Reuse the Windows CNG implementation already shipped for Sinnoh.
        sys.path.insert(0, str(ROOT / "scripts" / "regions"))
        try:
            from sinnoh_source_download import WindowsAES, decrypt_ctr
            with WindowsAES(key) as aes:
                return decrypt_ctr(aes.encrypt, nonce, 0, encrypted)
        finally:
            sys.path.pop(0)
    tool = shutil.which("openssl")
    if not tool:
        raise SourceError("É necessário OpenSSL nesta plataforma para preparar a fonte.")
    return subprocess.run(
        [tool, "enc", "-d", "-aes-128-ctr", "-K", key.hex(), "-iv", (nonce + bytes(8)).hex()],
        input=encrypted, capture_output=True, check=True, timeout=40,
    ).stdout


def verify(raw):
    if len(raw) != SIZE or not raw.startswith(MAGIC) or hashlib.sha256(raw).hexdigest() != SHA256:
        raise SourceError("Formato, tamanho ou SHA-256 de Johto não confere; nada foi instalado.")


def download(opener=open_url, transform=decrypt):
    key, nonce = public_key(author_location(opener))
    body = json.dumps([{"a": "g", "g": 1, "p": FILE_ID, "ssl": 2}]).encode()
    with opener(API, body) as response:
        url = content_url(response)
    with opener(url) as response:
        encrypted = response.read(SIZE + 1)
    if len(encrypted) != SIZE:
        raise SourceError("Download incompleto ou com tamanho inesperado.")
    raw = transform(encrypted, key, nonce)
    verify(raw)
    return raw


def safe_cache(cache):
    cache = Path(cache).absolute()
    if ".." in cache.parts:
        raise SourceError("Use uma pasta de staging sem caminhos relativos.")
    for path in (*reversed(cache.parents), cache):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise SourceError("Junção ou caminho inválido no cache de staging.")
    return cache


def cached(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != SIZE
            or getattr(info, "st_file_attributes", 0) & 0x400):
        raise SourceError("Arquivo no cache não é a fonte esperada.")
    with path.open("rb") as f:
        verify(f.read(SIZE + 1))
    return path


def _identity(info):
    return [info.st_dev, info.st_ino]


def _private_regular(fd):
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != os.geteuid() or info.st_mode & 0o077):
        raise SourceError("Arquivo privado de Johto é indireto ou não pertence ao atualizador.")
    return info


def _read_private(path, limit):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    with os.fdopen(os.open(path, flags), "rb") as handle:
        first = _private_regular(handle.fileno())
        if first.st_size > limit:
            raise SourceError("Arquivo privado de Johto excede o tamanho esperado.")
        raw = handle.read(limit + 1)
        last = _private_regular(handle.fileno())
        named = path.lstat()
        signature = lambda i: (_identity(i), i.st_size, i.st_mtime_ns, i.st_ctime_ns)
        if len(raw) != first.st_size or signature(first) != signature(last) or signature(first) != signature(named):
            raise SourceError("Arquivo privado de Johto mudou enquanto era lido.")
    return raw, _identity(first)


def _private_sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_state(path, value):
    fd, name = tempfile.mkstemp(prefix=".johto-state-", dir=path.parent)
    stage = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write((json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(stage, path)  # Only the serialized private journal, never the archive.
        _private_sync(path.parent)
    finally:
        stage.unlink(missing_ok=True)


def _staging_state(state, cache, final, fetch):
    try:
        raw, _ = _read_private(state, 1024)
    except FileNotFoundError:
        if os.path.lexists(final):
            raise SourceError("Arquivo de Johto existente sem propriedade verificada; nada foi escrito.")
        body = fetch()
        verify(body)
        fd, name = tempfile.mkstemp(prefix=".johto-verified-", dir=cache)
        with os.fdopen(fd, "wb") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
            key = _identity(_private_regular(handle.fileno()))
        lease = {"schema": 1, "sha256": SHA256, "source": Path(name).name, "source_id": key, "final_id": None}
        _write_state(state, lease)
        return lease, body
    try:
        lease = json.loads(raw)
        ok = (type(lease) is dict and lease.keys() == {"schema","sha256","source","source_id","final_id"}
              and type(lease["schema"]) is int and lease["schema"] == 1 and lease["sha256"] == SHA256
              and type(lease["source"]) is str and re.fullmatch(r"\.johto-verified-[a-z0-9_]{8}", lease["source"])
              and all(type(k) is list and len(k) == 2 and all(type(i) is int and i >= 0 for i in k)
                      for k in (lease["source_id"], lease["final_id"]) if k is not None)
              and lease["source_id"] is not None
              and raw == (json.dumps(lease, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii"))
    except (TypeError, ValueError):
        ok = False
    if not ok:
        raise SourceError("Recibo da cópia privada de Johto inválido; nada foi escrito.")
    body, key = _read_private(cache / lease["source"], SIZE)
    verify(body)
    if key != lease["source_id"]:
        raise SourceError("O arquivo temporário de Johto foi substituído.")
    return lease, body


def _append_verified(fd, raw, offset):
    while offset < len(raw):
        count = os.write(fd, memoryview(raw)[offset:offset + 1024*1024])
        if count <= 0:
            raise SourceError("A gravação do arquivo privado de Johto não avançou.")
        offset += count


def _acquire_private(cache, final, fetch):
    import fcntl

    info = cache.lstat()
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise SourceError("Use uma pasta privada do Termux (modo 0700) para o cache de Johto.")
    flags = os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    lock = cache / ("." + CACHE_NAME + ".lock")
    state = cache / ("." + CACHE_NAME + ".pending")
    lock_fd = os.open(lock, os.O_RDWR | os.O_CREAT | flags, 0o600)
    try:
        _private_regular(lock_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        if os.path.lexists(final):
            prior, _ = _read_private(final, SIZE)
            if len(prior) == SIZE:
                verify(prior)  # An exact completed cache needs no network or journal.
                return final
        lease, raw = _staging_state(state, cache, final, fetch)
        if lease["final_id"] is None:
            # An interruption before our inode was durably recorded leaves a
            # named but ambiguous file. O_EXCL refuses it even if byte-identical.
            fd = os.open(final, os.O_WRONLY | os.O_CREAT | os.O_EXCL | flags, 0o600)
            try:
                lease["final_id"] = _identity(_private_regular(fd))
                _write_state(state, lease)
            except BaseException:
                os.close(fd)
                raise
            offset = 0
        else:
            prefix, key = _read_private(final, SIZE)
            if key != lease["final_id"] or not raw.startswith(prefix):
                raise SourceError("A cópia interrompida de Johto não bate com a fonte; nada foi sobrescrito.")
            fd = os.open(final, os.O_WRONLY | os.O_APPEND | flags)
            try:
                current = _private_regular(fd)
                if _identity(current) != key or current.st_size != len(prefix):
                    raise SourceError("A cópia privada de Johto mudou antes da retomada.")
            except BaseException:
                os.close(fd)
                raise
            offset = len(prefix)
        try:
            _append_verified(fd, raw, offset)
            os.fsync(fd)
        finally:
            os.close(fd)
        completed, key = _read_private(final, SIZE)
        verify(completed)
        if key != lease["final_id"]:
            raise SourceError("O arquivo final de Johto foi substituído.")
        _private_sync(cache)
        # Cleanup is not needed to accept a complete, pinned final file.
        source = cache / lease["source"]
        if _identity(source.lstat()) == lease["source_id"]:
            source.unlink()
        state.unlink()
        return final
    finally:
        os.close(lock_fd)


def acquire(cache, fetch=download, *, private=False):
    """Allow an explicit staging caller to reuse a verified download."""
    cache = safe_cache(cache)
    final = cache / CACHE_NAME
    if private and os.name != "posix":
        raise SourceError("O modo privado sem hard links exige o cache local POSIX.")
    if private or (os.name == "posix" and not callable(getattr(os, "link", None))):
        return _acquire_private(cache, final, fetch)
    try:
        return cached(final)
    except FileNotFoundError:
        pass
    raw = fetch()
    verify(raw)
    # Claim the cache atomically without replacing someone else's file.
    with tempfile.TemporaryDirectory(prefix=".johto-author-", dir=cache) as stage:
        f = Path(stage) / CACHE_NAME
        with f.open("xb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(f, final)
        except FileExistsError:
            return cached(final)
    return cached(final)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, type=Path, help="pasta de staging existente")
    args = parser.parse_args()
    try:
        print(acquire(args.cache))
    except (SourceError, OSError, subprocess.SubprocessError) as error:
        # Do not print provider URLs, tokens or subprocess arguments.
        print(str(error) if isinstance(error, SourceError) else
              "Não foi possível baixar da fonte original; nenhuma instalação foi alterada.", file=sys.stderr)
        return 1
    print("Fonte original verificada. Somente mapas de origem, sem instalar ou republicar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
