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


def acquire(cache, fetch=download):
    """Allow an explicit staging caller to reuse a verified download."""
    cache = safe_cache(cache)
    final = cache / CACHE_NAME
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
