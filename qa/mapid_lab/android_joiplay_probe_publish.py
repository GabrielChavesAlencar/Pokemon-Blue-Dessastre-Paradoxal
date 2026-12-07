"""Place an already-verified miniature probe in a separate new Downloads folder."""
import os
from pathlib import Path
import re
import secrets

PREFIX="BlueMapID-Android-Compile-"
FILES=("Game.ini", "Data/Scripts.rxdata", "Data/blue-mapid-android-integrated-build-request.txt",
       "Data/blue-mapid-android-integrated-handoff.json", "Game.exe")


def write_probe(download, nonce, files):
    """Return the disposable EXE; no file in a pre-existing directory is edited."""
    download=Path(download)
    if download.name!="Download" or download.resolve(strict=True)!=download:
        raise ValueError("diagnóstico precisa da pasta Downloads exata")
    if not re.fullmatch(r"[a-f0-9]{32}",nonce) or set(files)!=set(FILES):
        raise ValueError("escopo do diagnóstico inválido")
    if any(type(files[p]) is not bytes or not 1<=len(files[p])<=32_000_000 for p in FILES):
        raise ValueError("conteúdo do diagnóstico inválido")
    if files["Data/blue-mapid-android-integrated-build-request.txt"][:33]!=nonce.encode()+b",":
        raise ValueError("pedido do diagnóstico não pertence à oficina")
    dirflags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    exclusive=os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW
    outer="BlueMapID-Diagnostico-"+secrets.token_hex(8)
    inner=PREFIX+nonce
    d=os.open(download,dirflags)
    try:
        os.mkdir(outer,0o700,dir_fd=d)
        o=os.open(outer,dirflags,dir_fd=d)
        try:
            os.mkdir(inner,0o700,dir_fd=o)
            g=os.open(inner,dirflags,dir_fd=o)
            try:
                os.mkdir("Data",0o700,dir_fd=g)
                data=os.open("Data",dirflags,dir_fd=g)
                try:
                    for rel in FILES:
                        directory, leaf=(data,rel.split("/")[1]) if "/" in rel else (g,rel)
                        fd=os.open(leaf,exclusive,0o600,dir_fd=directory)
                        with os.fdopen(fd,"wb") as stream:
                            stream.write(files[rel])
                            stream.flush()
                            os.fsync(stream.fileno())
                        fd=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=directory)
                        with os.fdopen(fd,"rb") as stream:
                            if stream.read(len(files[rel])+1)!=files[rel]:
                                raise ValueError("conteúdo do diagnóstico não conferiu")
                finally:
                    os.close(data)
            finally:
                os.close(g)
        finally:
            os.close(o)
    finally:
        os.close(d)
    return download/outer/inner/"Game.exe"
