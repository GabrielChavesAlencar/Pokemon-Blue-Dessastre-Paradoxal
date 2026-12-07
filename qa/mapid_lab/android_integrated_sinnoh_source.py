"""Android source preparation with OpenSSL on Linux; no Windows CNG or user files."""
from pathlib import Path
import shutil
import subprocess
import sys

from sinnoh_source_download import (
    PAGES, mega_key, mega_url, provider_host, provider_open, redirect_location,
    retry_download, stream_to_file,
)

# Alternate spelling of the same public resource; the same MEGA file ID,
# provider, exact length and archive digest are still mandatory downstream.
EXACT_AUTHOR_PAGES = PAGES["maps"] + ("https://www.eeveeexpo.com/resources/1661/download",)


def ctr(key, nonce, offset, data):
    if len(key) != 16 or len(nonce) != 8 or type(offset) is not int or offset < 0 or offset % 16:
        raise ValueError("invalid CTR transform input")
    tool = shutil.which("openssl")
    if not tool:
        raise RuntimeError("OpenSSL required for portable Sinnoh source")
    counter = nonce + (offset // 16).to_bytes(8, "big")
    p = subprocess.run([str(Path(tool).resolve()), "enc", "-aes-128-ctr", "-nosalt",
                        "-K", key.hex(), "-iv", counter.hex()], input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=20)
    if len(p.stdout) != len(data):
        raise ValueError("CTR transform changed data size")
    return p.stdout


def test_vector():
    # NIST SP800-38A F.5.1. Our path starts with a prescribed high/low IV pair.
    from binascii import unhexlify
    key = unhexlify("2b7e151628aed2a6abf7158809cf4f3c")
    iv = unhexlify("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
    start = int.from_bytes(iv[8:], "big") * 16
    plain = unhexlify("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51")
    encrypted = unhexlify("874d6191b620e3261bef6864990db6ce9806f66b7970fdff8617187bb9fffdff")
    assert ctr(key, iv[:8], start, plain) == encrypted
    assert ctr(key, iv[:8], start, encrypted[:16]) + ctr(key, iv[:8], start+16, encrypted[16:]) == plain
    print("MAPID_ANDROID_SINNOH_CTR_KNOWN_VECTOR_OK", flush=True)


def download_from_verified_author(kind, output):
    if kind != "maps":
        raise ValueError("portable map source expected")
    for position, page in enumerate(EXACT_AUTHOR_PAGES, 1):
        location = redirect_location(page, kind)
        if location is None:
            print(f"MAPID_ANDROID_SINNOH_SOURCE_HTML route={position} verified_redirect=false", flush=True)
            continue
        if not provider_host(location, kind):
            raise ValueError("unexpected author provider")
        key, nonce = mega_key(location)
        url = mega_url()
        print(f"MAPID_ANDROID_SINNOH_SAME_PINNED_PROVIDER route={position}", flush=True)
        with provider_open(url, kind) as response:
            return stream_to_file(response, output, kind, lambda offset, data: ctr(key, nonce, offset, data))
    raise TimeoutError("DOWNLOAD_SOURCE_DID_NOT_REDIRECT:maps")


def retry_linux(output):
    if sys.platform != "linux":
        raise ValueError("disposable Linux run expected")
    retry_download("maps",output,fetch=download_from_verified_author)
