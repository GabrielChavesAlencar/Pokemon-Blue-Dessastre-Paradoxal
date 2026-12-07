"""Read-only MapID diagnosis plus isolated five-file JoiPlay probe; never installs the game."""
import base64
from contextlib import contextmanager
import fcntl
from hashlib import sha1
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile


PINNED_REVISION = "033e4d377435cfe8f0a1537d39b6dcc9a74378a6"
ORIGIN = "https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git"
ENTRY = "qa.mapid_lab.android_integrated_termux_launcher"
PROTOCOL = "1"
CHANNEL = "android-mapid-integrated-bootstrap"
CACHE = "BlueMapID-Android-Integrado-bootstrap"
OWNER = "bootstrap-owner.json"
HOME = re.compile(r"/data/(?:data|user/[0-9]+|user_de/[0-9]+)/com\.termux/files/home\Z")
REV = re.compile(r"[a-f0-9]{40}\Z")
O_SAFE = os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK


def require(condition, message):
    if not condition:
        raise ValueError(message)


def private_dir(path, *, create=False, base=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    st = path.lstat()
    require(path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISDIR(st.st_mode)
            and st.st_uid == os.geteuid() and not st.st_mode & (0o022 if base else 0o077),
            "cache do MapID não é uma pasta privada")
    return path


def safe_env():
    # A user-global git config, inherited credential helper, Python startup
    # path or URL rewrite must not choose the core being executed.
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("GIT_","PYTHON")) and k not in ("GH_TOKEN","GITHUB_TOKEN")}
    env.update(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null",
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_PAGER="cat", LC_ALL="C")
    return env


class Git:
    def __init__(self, executable, *, local_fixture=False):
        self.executable = executable
        # Test support only. main() never allows a local origin.
        self.local_fixture = local_fixture

    def run(self, project, *args, timeout=35, allowed=(0,)):
        guard = [
            "--no-replace-objects",
            "-c","protocol.allow=never",
            "-c","protocol.https.allow=always",
            "-c","protocol.file.allow=" + ("always" if self.local_fixture else "never"),
            "-c","core.hooksPath=/dev/null",
            "-c","core.autocrlf=false",
            "-c","core.fsmonitor=false",
            "-c","core.untrackedCache=false",
            "-c","http.version=HTTP/1.1",
            "-c","submodule.recurse=false",
            "-c","fetch.recurseSubmodules=false",
            "-c","gc.auto=0",
        ]
        result = subprocess.run([self.executable,*guard,"-C",str(project),*args],
                                env=safe_env(), capture_output=True, timeout=timeout, umask=0o077)
        if result.returncode not in allowed:
            # No authentication prompt or alternate remote fallback.
            raise ValueError("Git recusou a etapa " + args[0] + " (" + str(result.returncode) + ").")
        return result

    def out(self, project, *args):
        return self.run(project,*args).stdout.decode("utf-8",errors="strict").strip()


@contextmanager
def one_session(base, revision):
    fd = os.open(base/(revision+".lock"), os.O_CREAT | os.O_RDWR | O_SAFE, 0o600)
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid() and
                not st.st_mode & 0o077,"trava do cache não é privada")
        try:
            fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Já há um comando do MapID rodando. Aguarde terminar.") from exc
        yield
    finally:
        os.close(fd)


def own_parent(state, revision, origin):
    body = (json.dumps({"schema":1,"channel":CHANNEL,"origin":origin,"revision":revision},
                       sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
    marker = state / OWNER
    try:
        fd = os.open(marker,os.O_RDONLY | O_SAFE)
    except FileNotFoundError:
        require(not any(state.iterdir()),"cache sem recibo de propriedade; não usei os arquivos existentes")
        with os.fdopen(os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|O_SAFE,0o600),"wb") as out:
            out.write(body)
            out.flush()
            os.fsync(out.fileno())
    else:
        with os.fdopen(fd,"rb") as stream:
            st = os.fstat(stream.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid() and
                    not st.st_mode & 0o077 and stream.read(len(body)+1) == body,
                    "revisão ou proprietário do cache não corresponde ao comando")


def protect_git_config(project, origin, git):
    # A Git checkout linked to another repository isn't our master cache.
    private_dir(project/".git")
    config_file = project/".git/config"
    st = config_file.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid(),
            "configuração Git do cache indireta")
    # Reject third-party includes, URL substitution and unsafe local helpers
    # before calling Git with this checkout. The config created by init/remote
    # add contains only these vetted fields.
    keys = git.run(project,"config","--file",str(config_file),"--no-includes","--name-only","--list").stdout
    allow = {b"core.repositoryformatversion", b"core.filemode", b"core.bare", b"core.logallrefupdates",
             b"core.ignorecase", b"core.precomposeunicode", b"remote.origin.url", b"remote.origin.fetch"}
    actual = keys.splitlines()
    require(len(set(actual)) == len(actual) and set(actual) <= allow, "configuração Git inesperada no cache")
    require(git.out(project,"rev-parse","--show-toplevel") == str(project),
            "a raiz Git do cache não confere")
    require(git.out(project,"config","--local","--get-all","remote.origin.url")==origin and
            git.out(project,"remote","get-url","origin")==origin,
            "a origem oficial do cache foi alterada")



PATCHES = {
    "android_joiplay_entry_diagnostic.py": ("406b0b6912c9a85886557ff74c8eb4decdaba9be",
        "IiIiT2ZmbGluZSBRQSBoZWxwZXI6IHNlcGFyYXRlIHRoZSB0aHJlZSBsZWdhY3kgQW5kcm9pZCBlbnRyeSBwcmVkaWNhdGVzLiIi"
        "IgppbXBvcnQgcmUKCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX2JvdW5kYXJ5IGltcG9ydCBQ"
        "UkVGSVgsIFJFUVVFU1QsIGhhbmRvZmZfcnVieQoKCmRlZiByZW5kZXJfZ3VhcmRfcHJvYmUobm9uY2UsIHNjb3BlKToKICAgICIi"
        "IkVtaXQgb25seSBhIHRocmVlLWJpdCByZXN1bHQ7IG5ldmVyIHdyaXRlIGZpbGVzLCByZXBhaXIgaW5wdXRzIG9yIGNvbXBpbGUu"
        "IiIiCiAgICBpZiBub3QgcmUuZnVsbG1hdGNoKHIiW2EtZjAtOV17MzJ9Iiwgbm9uY2UpIG9yIG5vdCByZS5mdWxsbWF0Y2gociJb"
        "YS1mMC05XXs2NH0iLCBzY29wZSk6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiaW52YWxpZCBjb21waWxlIGNvbnRleHQiKQog"
        "ICAgdG9rZW4gPSBub25jZSArICIsIiArIHNjb3BlCiAgICByZXR1cm4gKAogICAgICAgIGhhbmRvZmZfcnVieShub25jZSwgc2Nv"
        "cGUpCiAgICAgICAgKyAnICAgIGFuZHJvaWRfbWFwaWRfY3dkX29rID0gYmVnaW5cbicKICAgICAgICArIGYnICAgICAgRmlsZS5i"
        "YXNlbmFtZShEaXIucHdkKSA9PSAie1BSRUZJWH17bm9uY2V9IlxuJwogICAgICAgICsgJyAgICByZXNjdWUgU3lzdGVtQ2FsbEVy"
        "cm9yXG4gICAgICBmYWxzZVxuICAgIGVuZFxuJwogICAgICAgICsgJyAgICBhbmRyb2lkX21hcGlkX3JlcXVlc3Rfb2sgPSBiZWdp"
        "blxuJwogICAgICAgICsgZicgICAgICBGaWxlLmZpbGU/KCJ7UkVRVUVTVH0iKSAmJiBGaWxlLmJpbnJlYWQoIntSRVFVRVNUfSIs"
        "IHtsZW4odG9rZW4pKzF9KSA9PSAie3Rva2VufSJcbicKICAgICAgICArICcgICAgcmVzY3VlIFN5c3RlbUNhbGxFcnJvclxuICAg"
        "ICAgZmFsc2VcbiAgICBlbmRcbicKICAgICAgICArICcgICAgYW5kcm9pZF9tYXBpZF9ndWFyZF9iaXRzID0gW2FuZHJvaWRfbWFw"
        "aWRfY3dkX29rLCBhbmRyb2lkX21hcGlkX3JlcXVlc3Rfb2ssIGFuZHJvaWRfbWFwaWRfdmVyaWZpZWRfaGFuZG9mZl0ubWFwIHsg"
        "fHZ8IHYgPyAiMSIgOiAiMCIgfS5qb2luXG4nCiAgICApCgoKZGVmIHByb2JlX2FyY2hpdmUobm9uY2UsIHNjb3BlKToKICAgICIi"
        "IkEgZGlzcG9zYWJsZSBNYWluLW9ubHkgUlBHIE1ha2VyIFhQIGFyY2hpdmU7IGNhbm5vdCBzdGFydCB0aGUgZ2FtZS4iIiIKICAg"
        "IGltcG9ydCB6bGliCgogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX3NjcmlwdF9icmlkZ2UgaW1wb3J0"
        "IGVudHJpZXMKICAgIGZyb20gc2NyaXB0cy5yZWdpb25zLnN0YWdlIGltcG9ydCBzZXJpYWxpemUKCiAgICBpZiBub3QgcmUuZnVs"
        "bG1hdGNoKHIiW2EtZjAtOV17MzJ9Iiwgbm9uY2UpIG9yIG5vdCByZS5mdWxsbWF0Y2gociJbYS1mMC05XXs2NH0iLCBzY29wZSk6"
        "CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiaW52YWxpZCBjb21waWxlIGNvbnRleHQiKQogICAgcGF0aCA9IGYiL3N0b3JhZ2Uv"
        "ZW11bGF0ZWQvMC9Eb3dubG9hZC97UFJFRklYfXtub25jZX0vRGF0YSIKICAgICMgSW5kZXBlbmRlbnQgb2JzZXJ2YXRpb25zOiBy"
        "ZWxhdGl2ZSBmaWxlIEFQSSBpbiB0aGUgZGlzcG9zYWJsZSBlbnRyeSwgYW5kCiAgICAjIHJlYWQgdmlzaWJpbGl0eSBvZiB0aGUg"
        "dHdvIGV4YWN0IHByb2R1Y3Rpb24gd29ya3Nob3AgbWFya2Vycy4gTm8gZGF0YQogICAgIyBmcm9tIHRoZSBvcmlnaW5hbCBnYW1l"
        "LCBubyBjYXB0dXJlZCBwYXRocy9ub25jZXMsIGFuZCBubyB3cml0ZXMuCiAgICByZWxhdGl2ZSA9IHJlbmRlcl9ndWFyZF9wcm9i"
        "ZShub25jZSwgc2NvcGUpCiAgICBhYnNvbHV0ZSA9IHJlbmRlcl9ndWFyZF9wcm9iZShub25jZSwgc2NvcGUpLnJlcGxhY2UoJyJE"
        "YXRhLycsICciJyArIHBhdGggKyAnLycpCiAgICBjb2RlID0gKAogICAgICAgIHJlbGF0aXZlICsgJyAgICBibHVlX3JlbGF0aXZl"
        "ID0gYW5kcm9pZF9tYXBpZF9ndWFyZF9iaXRzXG4nICsgYWJzb2x1dGUKICAgICAgICArICcgICAgcmFpc2UgIk1hcElEIGRpYWdu"
        "b3N0aWNvOiByZWxhdGl2bz0je2JsdWVfcmVsYXRpdmV9OyBvZmljaW5hPSN7YW5kcm9pZF9tYXBpZF9ndWFyZF9iaXRzWzEsIDJd"
        "fSJcbicKICAgICkuZW5jb2RlKCJhc2NpaSIpCiAgICBzdHViID0gYiIjIE1hcElEIGRpYWdub3N0aWMgb25seVxuIgogICAgYXJj"
        "aGl2ZSA9IHNlcmlhbGl6ZShbWzAsIGIiRGlhZ25vc3RpYyIsIHpsaWIuY29tcHJlc3Moc3R1YildLCBbMSwgYiJNYWluIiwgemxp"
        "Yi5jb21wcmVzcyhjb2RlKV1dKQogICAgaWYgZW50cmllcyhhcmNoaXZlKSAhPSBbKDAsIGIiRGlhZ25vc3RpYyIsIHN0dWIpLCAo"
        "MSwgYiJNYWluIiwgY29kZSldOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoImRpYWdub3N0aWMgYXJjaGl2ZSBlc2NhcGVkIGV4"
        "YWN0IE1haW4tb25seSBib3VuZGFyeSIpCiAgICByZXR1cm4gYXJjaGl2ZQoKCmRlZiBjaGVja2VkX3Byb2JlX2lucHV0cyh1cGdy"
        "YWRlLCBhcmNoaXZlLCByZXF1ZXN0LCBtYXJrZXIpOgogICAgIiIiQmluZCBvYnNlcnZhdGlvbnMgdG8gdGhlIGFscmVhZHktYXV0"
        "aGVudGljYXRlZCByZWdlbmVyYXRlZCBNYWluLiIiIgogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2Nv"
        "bXBpbGVfaGFuZG9mZiBpbXBvcnQgSEFORE9GRgogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2NvbXBp"
        "bGVfcmVjZWlwdCBpbXBvcnQgQVJDSElWRSwgT1dORVIsIHJlY29yZCwgcmVxdWlyZQogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5k"
        "cm9pZF9pbnRlZ3JhdGVkX25vX2pzb25fdXBncmFkZSBpbXBvcnQgaGFuZG9mZgoKICAgIGV4cGVjdGVkX2FyY2hpdmUsIGV4cGVj"
        "dGVkX293bmVyLCBleHBlY3RlZF9tYXJrZXIgPSB1cGdyYWRlLnJlcGxhY2VtZW50cwogICAgcmVxdWlyZSgoZXhwZWN0ZWRfYXJj"
        "aGl2ZS5wYXRoLCBleHBlY3RlZF9vd25lci5wYXRoLCBleHBlY3RlZF9tYXJrZXIucGF0aCkgPT0gKEFSQ0hJVkUsIE9XTkVSLCBI"
        "QU5ET0ZGKSwKICAgICAgICAgICAgInByb2JlIHJlcXVpcmVzIGFuIGF1dGhlbnRpY2F0ZWQgY29tcGxldGVkIHJlcGFpciIpCiAg"
        "ICBub25jZSwgc2NvcGUgPSB1cGdyYWRlLm93bmVyWyJub25jZSJdLCB1cGdyYWRlLm93bmVyWyJzY29wZV9kaWdlc3QiXQogICAg"
        "aWYgbm90IHJlLmZ1bGxtYXRjaChyIlthLWYwLTldezMyfSIsIG5vbmNlKSBvciBub3QgcmUuZnVsbG1hdGNoKHIiW2EtZjAtOV17"
        "NjR9Iiwgc2NvcGUpOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoImludmFsaWQgY29tcGlsZSBjb250ZXh0IikKICAgIHJlcXVp"
        "cmUoYXJjaGl2ZSA9PSBleHBlY3RlZF9hcmNoaXZlLmFmdGVyIGFuZCByZWNvcmQoYXJjaGl2ZSkgPT0gdXBncmFkZS5maWxlc1tB"
        "UkNISVZFXSwKICAgICAgICAgICAgInB1YmxpYyBjb21waWxlciBkaWZmZXJzIGZyb20gcmVnZW5lcmF0ZWQgTWFpbiIpCiAgICBy"
        "ZXF1aXJlKHJlcXVlc3QgPT0gKG5vbmNlICsgIiwiICsgc2NvcGUpLmVuY29kZSgiYXNjaWkiKSBhbmQgcmVjb3JkKHJlcXVlc3Qp"
        "ID09IHVwZ3JhZGUuZmlsZXNbUkVRVUVTVF0sCiAgICAgICAgICAgICJwdWJsaWMgcmVxdWVzdCBkaWZmZXJzIGZyb20gcmVnZW5l"
        "cmF0ZWQgTWFpbiIpCiAgICByZXF1aXJlKG1hcmtlciA9PSBleHBlY3RlZF9tYXJrZXIuYWZ0ZXIgYW5kIG1hcmtlciA9PSBoYW5k"
        "b2ZmKHVwZ3JhZGUub3duZXIsIHVwZ3JhZGUuZmlsZXMpLAogICAgICAgICAgICAicHVibGljIGhhbmRvZmYgZGlmZmVycyBmcm9t"
        "IHJlZ2VuZXJhdGVkIE1haW4iKQogICAgcmV0dXJuIG5vbmNlLCBzY29wZQo="
    ),
    "android_joiplay_entry_probe.py": ("681466f616b2c4495bda2f87700c4340946b52be",
        "IiIiQ3JlYXRlIHRoZSBwYXlsb2FkIGZvciBhIGRpc3Bvc2FibGUgSm9pUGxheSBwcm9iZTsgbm8gZmlsZXN5c3RlbSB3cml0ZXMu"
        "IiIiCmltcG9ydCBiYXNlNjQKaW1wb3J0IGZjbnRsCmltcG9ydCBvcwoKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3Jh"
        "dGVkX2NvbXBpbGVfaGFuZG9mZiBpbXBvcnQgKAogICAgRElSLCBIQU5ET0ZGLCBMT0NLLCBSRCwgYWJzb2x1dGVfZGlyLCBub19l"
        "bnRyeSwgcGFyZW50LCByZWd1bGFyLCBzdGF0ZV9yZWFkLCB2ZXJpZnlfZXhpc3RpbmcsCikKZnJvbSBxYS5tYXBpZF9sYWIuYW5k"
        "cm9pZF9pbnRlZ3JhdGVkX2NvbXBpbGVfcmVjZWlwdCBpbXBvcnQgKAogICAgQVJDSElWRSwgTUFYX1JVQlksIE9XTkVSLCBQUkVG"
        "SVgsIFJFUVVFU1QsIFNPVVJDRSwgY2Fub25pY2FsX2pzb24sIG9ic2VydmUsIHJlY29yZCwgcmVxdWlyZSwgdmFsaWRhdGVfb3du"
        "ZXIsCikKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX25vX2pzb25fc2Vzc2lvbiBpbXBvcnQgcHJpc3RpbmUs"
        "IHJlYWRfcHJlcGFyZWQsIHNjb3BlZF9pZGVudGl0eQpmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2ludGVncmF0ZWRfbm9fanNv"
        "bl91cGdyYWRlIGltcG9ydCBoYW5kb2ZmLCBwbGFuCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9ub19qc29u"
        "X3VwZ3JhZGVfaW8gaW1wb3J0IHJlYWRfZXF1YWwKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9qb2lwbGF5X2VudHJ5X2RpYWdu"
        "b3N0aWMgaW1wb3J0IGNoZWNrZWRfcHJvYmVfaW5wdXRzLCBwcm9iZV9hcmNoaXZlCgpESUFHTk9TVElDX0lOSSA9IChiIltHYW1l"
        "XVxyXG5MaWJyYXJ5PVJHU1MxMDRFLmRsbFxyXG4iCiAgICAgICAgICAgICAgICAgIGIiU2NyaXB0cz1EYXRhXFxTY3JpcHRzLnJ4"
        "ZGF0YVxyXG5UaXRsZT1NYXBJRCBEaWFnbm9zdGljb1xyXG4iKQoKCmRlZiBwcm9iZV9wYXlsb2FkKHByaXZhdGVfc3RhZ2UsIGRv"
        "d25sb2FkX2Rpciwgam91cm5hbF9wYXJlbnQsICosIHNvdXJjZSwgb3duZXIsIG9yaWdpbmFsLCBvcmRpbmFyeSk6CiAgICAiIiJS"
        "ZXF1aXJlIHRoZSBhY3RpdmUgd29ya3Nob3AgbG9jayBpbiB0aGUgY2FsbGVyOyBkbyBub3QgYWx0ZXIgdGhlIHNvdXJjZS4iIiIK"
        "ICAgIHZhbGlkYXRlX293bmVyKHNvdXJjZSwgb3duZXIpCiAgICBub25jZSA9IG93bmVyWyJub25jZSJdCiAgICByZXF1aXJlKG93"
        "bmVyWyJzY2hlbWEiXSA9PSAyIGFuZCBwcml2YXRlX3N0YWdlLm5hbWUgPT0gUFJFRklYK25vbmNlIGFuZCBkb3dubG9hZF9kaXIu"
        "bmFtZSA9PSAiRG93bmxvYWQiLAogICAgICAgICAgICAibm90IGFuIGV4YWN0IGNvbXBsZXRlZCBBbmRyb2lkIHdvcmtzaG9wIikK"
        "ICAgIHdpdGggYWJzb2x1dGVfZGlyKHByaXZhdGVfc3RhZ2UpIGFzIHNyYywgYWJzb2x1dGVfZGlyKGRvd25sb2FkX2RpcikgYXMg"
        "ZG93bmxvYWQsIGFic29sdXRlX2Rpcihqb3VybmFsX3BhcmVudCkgYXMgam91cm5hbHM6CiAgICAgICAgcHViID0gb3Mub3Blbihw"
        "cml2YXRlX3N0YWdlLm5hbWUsIERJUiwgZGlyX2ZkPWRvd25sb2FkKQogICAgICAgIHRyeToKICAgICAgICAgICAgZmQgPSBvcy5v"
        "cGVuKCJ3b3Jrc2hvcC1leHBvcnQtIitub25jZSwgRElSLCBkaXJfZmQ9am91cm5hbHMpCiAgICAgICAgICAgIHRyeToKICAgICAg"
        "ICAgICAgICAgIHN0ID0gb3MuZnN0YXQoZmQpCiAgICAgICAgICAgICAgICByZXF1aXJlKHN0LnN0X3VpZCA9PSBvcy5nZXRldWlk"
        "KCkgYW5kIG5vdCBzdC5zdF9tb2RlICYgMG8wNzcsICJwcm9iZSBqb3VybmFsIGlzIG5vdCBwcml2YXRlIikKICAgICAgICAgICAg"
        "ICAgIGxvY2sgPSBvcy5vcGVuKExPQ0ssIFJELCBkaXJfZmQ9ZmQpCiAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAg"
        "ICAgICAgcmVndWxhcihvcy5mc3RhdChsb2NrKSwgTE9DSykKICAgICAgICAgICAgICAgICAgICBmY250bC5mbG9jayhsb2NrLCBm"
        "Y250bC5MT0NLX0VYfGZjbnRsLkxPQ0tfTkIpCiAgICAgICAgICAgICAgICAgICAgc2F2ZWQgPSByZWFkX3ByZXBhcmVkKGZkKQog"
        "ICAgICAgICAgICAgICAgICAgIGN1cnJlbnQgPSBzdGF0ZV9yZWFkKGZkKQogICAgICAgICAgICAgICAgICAgIGlkcyA9IHNjb3Bl"
        "ZF9pZGVudGl0eShzcmMsIGRvd25sb2FkLCBwdWIpCiAgICAgICAgICAgICAgICAgICAgcmF3X3NvdXJjZSA9IGNhbm9uaWNhbF9q"
        "c29uKHNvdXJjZSkKICAgICAgICAgICAgICAgICAgICByZXF1aXJlKHNhdmVkIGlzIG5vdCBOb25lIGFuZCBzYXZlZFsic291cmNl"
        "X3JlY29yZCJdID09IHJlY29yZChyYXdfc291cmNlKSBhbmQKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHR5cGUoc2F2ZWRb"
        "ImpvdXJuYWwiXSkgaXMgZGljdCBhbmQgYWxsKHNhdmVkWyJqb3VybmFsIl0uZ2V0KGspID09IHYgZm9yIGssdiBpbiBpZHMuaXRl"
        "bXMoKSkgYW5kCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBsZW4oe3R1cGxlKHgpIGZvciB4IGluIGlkcy52YWx1ZXMoKX0p"
        "ID09IDMsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAicHJvYmUgcmVxdWlyZXMgdGhlIGNvbXBsZXRlZCByZXBhaXIgYW5k"
        "IGl0cyBvcmlnaW5hbCBkaXJlY3RvcmllcyIpCiAgICAgICAgICAgICAgICAgICAgcmVxdWlyZShvYnNlcnZlKHNyYywgU09VUkNF"
        "LCByZWNvcmQocmF3X3NvdXJjZSksIGtlZXA9VHJ1ZSkgPT0gcmF3X3NvdXJjZSwKICAgICAgICAgICAgICAgICAgICAgICAgICAg"
        "ICJwcm9iZSBwcml2YXRlIHNvdXJjZSBkaWZmZXJzIikKICAgICAgICAgICAgICAgICAgICByZXF1aXJlKHR5cGUoc2F2ZWRbImFy"
        "Y2hpdmVfYjY0Il0pIGlzIHN0ciBhbmQgbGVuKHNhdmVkWyJhcmNoaXZlX2I2NCJdKSA8PSAoKE1BWF9SVUJZKzIpLy8zKSo0LAog"
        "ICAgICAgICAgICAgICAgICAgICAgICAgICAgInByb2JlIG9sZCBjb21waWxlciBleGNlZWRzIGxpbWl0IikKICAgICAgICAgICAg"
        "ICAgICAgICBvbGRhcmNoaXZlID0gYmFzZTY0LmI2NGRlY29kZShzYXZlZFsiYXJjaGl2ZV9iNjQiXSwgdmFsaWRhdGU9VHJ1ZSkK"
        "ICAgICAgICAgICAgICAgICAgICBwID0gcGxhbihzb3VyY2UsIHNhdmVkWyJvd25lciJdLCBzYXZlZFsiZmlsZXMiXSwgc2F2ZWRb"
        "ImpvdXJuYWwiXSwgb3JpZ2luYWwsIG9yZGluYXJ5LAogICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9sZGFyY2hpdmUsIGhh"
        "bmRvZmYoc2F2ZWRbIm93bmVyIl0sIHNhdmVkWyJmaWxlcyJdKSkKICAgICAgICAgICAgICAgICAgICByZXF1aXJlKG93bmVyID09"
        "IHAub3duZXIgYW5kIGN1cnJlbnQgPT0gZGljdChzYXZlZFsiam91cm5hbCJdLCBpbnZlbnRvcnk9cC5pbnZlbnRvcnlfc2hhMjU2"
        "KSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICJwcm9iZSByZXBhaXIgaGFzIG5vdCByZWFjaGVkIGl0cyBmaW5hbCBjaGVj"
        "a3BvaW50IikKICAgICAgICAgICAgICAgICAgICBwcmlzdGluZShwdWIpCiAgICAgICAgICAgICAgICAgICAgIyBBIGxhcmdlIHJl"
        "YWQgaXMgZG9uZSBvbmx5IGZvciB0aGUgY29tcGlsZXIsIG5vdCBmb3IgYW55IG1hcCBvciBhdWRpby4KICAgICAgICAgICAgICAg"
        "ICAgICB2ZXJpZnlfZXhpc3RpbmcocHViLCBBUkNISVZFLCBwLmZpbGVzW0FSQ0hJVkVdKQogICAgICAgICAgICAgICAgICAgIHJl"
        "cXVlc3QsIG1hcmtlciA9IE5vbmUsIE5vbmUKICAgICAgICAgICAgICAgICAgICB3aXRoIHBhcmVudChwdWIsIFJFUVVFU1QpIGFz"
        "IChwZCwgbGVhZik6CiAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVlc3QgPSByZWFkX2VxdWFsKHBkLCBsZWFmLCAxMjgpWzBd"
        "CiAgICAgICAgICAgICAgICAgICAgd2l0aCBwYXJlbnQocHViLCBIQU5ET0ZGKSBhcyAocGQsIGxlYWYpOgogICAgICAgICAgICAg"
        "ICAgICAgICAgICBtYXJrZXIgPSByZWFkX2VxdWFsKHBkLCBsZWFmLCA1MTIpWzBdCiAgICAgICAgICAgICAgICAgICAgYXJjaGl2"
        "ZSA9IG9ic2VydmUoc3JjLCBBUkNISVZFLCBwLmZpbGVzW0FSQ0hJVkVdLCBrZWVwPVRydWUpCiAgICAgICAgICAgICAgICAgICAg"
        "c2NvcGVfbm9uY2UsIHNjb3BlID0gY2hlY2tlZF9wcm9iZV9pbnB1dHMocCwgYXJjaGl2ZSwgcmVxdWVzdCwgbWFya2VyKQogICAg"
        "ICAgICAgICAgICAgICAgIGV4ZSA9IG9ic2VydmUoc3JjLCAiR2FtZS5leGUiLCBwLmZpbGVzWyJHYW1lLmV4ZSJdLCBrZWVwPVRy"
        "dWUpCiAgICAgICAgICAgICAgICAgICAgcmV0dXJuIHsiR2FtZS5leGUiOmV4ZSwgIkdhbWUuaW5pIjpESUFHTk9TVElDX0lOSSwg"
        "QVJDSElWRTpwcm9iZV9hcmNoaXZlKHNjb3BlX25vbmNlLHNjb3BlKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJFUVVF"
        "U1Q6cmVxdWVzdCwgSEFORE9GRjptYXJrZXJ9CiAgICAgICAgICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICAgICAgICAgIG9z"
        "LmNsb3NlKGxvY2spCiAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICBvcy5jbG9zZShmZCkKICAgICAgICBmaW5h"
        "bGx5OgogICAgICAgICAgICBvcy5jbG9zZShwdWIpCg=="
    ),
    "android_joiplay_probe_publish.py": ("48a4a743abdaf7e717cc17728721c9f58fbba4c4",
        "IiIiUGxhY2UgYW4gYWxyZWFkeS12ZXJpZmllZCBtaW5pYXR1cmUgcHJvYmUgaW4gYSBzZXBhcmF0ZSBuZXcgRG93bmxvYWRzIGZv"
        "bGRlci4iIiIKaW1wb3J0IG9zCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aAppbXBvcnQgcmUKaW1wb3J0IHNlY3JldHMKClBSRUZJ"
        "WD0iQmx1ZU1hcElELUFuZHJvaWQtQ29tcGlsZS0iCkZJTEVTPSgiR2FtZS5pbmkiLCAiRGF0YS9TY3JpcHRzLnJ4ZGF0YSIsICJE"
        "YXRhL2JsdWUtbWFwaWQtYW5kcm9pZC1pbnRlZ3JhdGVkLWJ1aWxkLXJlcXVlc3QudHh0IiwKICAgICAgICJEYXRhL2JsdWUtbWFw"
        "aWQtYW5kcm9pZC1pbnRlZ3JhdGVkLWhhbmRvZmYuanNvbiIsICJHYW1lLmV4ZSIpCgoKZGVmIHdyaXRlX3Byb2JlKGRvd25sb2Fk"
        "LCBub25jZSwgZmlsZXMpOgogICAgIiIiUmV0dXJuIHRoZSBkaXNwb3NhYmxlIEVYRTsgbm8gZmlsZSBpbiBhIHByZS1leGlzdGlu"
        "ZyBkaXJlY3RvcnkgaXMgZWRpdGVkLiIiIgogICAgZG93bmxvYWQ9UGF0aChkb3dubG9hZCkKICAgIGlmIGRvd25sb2FkLm5hbWUh"
        "PSJEb3dubG9hZCIgb3IgZG93bmxvYWQucmVzb2x2ZShzdHJpY3Q9VHJ1ZSkhPWRvd25sb2FkOgogICAgICAgIHJhaXNlIFZhbHVl"
        "RXJyb3IoImRpYWduw7NzdGljbyBwcmVjaXNhIGRhIHBhc3RhIERvd25sb2FkcyBleGF0YSIpCiAgICBpZiBub3QgcmUuZnVsbG1h"
        "dGNoKHIiW2EtZjAtOV17MzJ9Iixub25jZSkgb3Igc2V0KGZpbGVzKSE9c2V0KEZJTEVTKToKICAgICAgICByYWlzZSBWYWx1ZUVy"
        "cm9yKCJlc2NvcG8gZG8gZGlhZ27Ds3N0aWNvIGludsOhbGlkbyIpCiAgICBpZiBhbnkodHlwZShmaWxlc1twXSkgaXMgbm90IGJ5"
        "dGVzIG9yIG5vdCAxPD1sZW4oZmlsZXNbcF0pPD0zMl8wMDBfMDAwIGZvciBwIGluIEZJTEVTKToKICAgICAgICByYWlzZSBWYWx1"
        "ZUVycm9yKCJjb250ZcO6ZG8gZG8gZGlhZ27Ds3N0aWNvIGludsOhbGlkbyIpCiAgICBpZiBmaWxlc1siRGF0YS9ibHVlLW1hcGlk"
        "LWFuZHJvaWQtaW50ZWdyYXRlZC1idWlsZC1yZXF1ZXN0LnR4dCJdWzozM10hPW5vbmNlLmVuY29kZSgpK2IiLCI6CiAgICAgICAg"
        "cmFpc2UgVmFsdWVFcnJvcigicGVkaWRvIGRvIGRpYWduw7NzdGljbyBuw6NvIHBlcnRlbmNlIMOgIG9maWNpbmEiKQogICAgZGly"
        "ZmxhZ3M9b3MuT19SRE9OTFl8b3MuT19ESVJFQ1RPUll8b3MuT19OT0ZPTExPVwogICAgZXhjbHVzaXZlPW9zLk9fV1JPTkxZfG9z"
        "Lk9fQ1JFQVR8b3MuT19FWENMfG9zLk9fTk9GT0xMT1cKICAgIG91dGVyPSJCbHVlTWFwSUQtRGlhZ25vc3RpY28tIitzZWNyZXRz"
        "LnRva2VuX2hleCg4KQogICAgaW5uZXI9UFJFRklYK25vbmNlCiAgICBkPW9zLm9wZW4oZG93bmxvYWQsZGlyZmxhZ3MpCiAgICB0"
        "cnk6CiAgICAgICAgb3MubWtkaXIob3V0ZXIsMG83MDAsZGlyX2ZkPWQpCiAgICAgICAgbz1vcy5vcGVuKG91dGVyLGRpcmZsYWdz"
        "LGRpcl9mZD1kKQogICAgICAgIHRyeToKICAgICAgICAgICAgb3MubWtkaXIoaW5uZXIsMG83MDAsZGlyX2ZkPW8pCiAgICAgICAg"
        "ICAgIGc9b3Mub3Blbihpbm5lcixkaXJmbGFncyxkaXJfZmQ9bykKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgb3Mu"
        "bWtkaXIoIkRhdGEiLDBvNzAwLGRpcl9mZD1nKQogICAgICAgICAgICAgICAgZGF0YT1vcy5vcGVuKCJEYXRhIixkaXJmbGFncyxk"
        "aXJfZmQ9ZykKICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICBmb3IgcmVsIGluIEZJTEVTOgogICAgICAg"
        "ICAgICAgICAgICAgICAgICBkaXJlY3RvcnksIGxlYWY9KGRhdGEscmVsLnNwbGl0KCIvIilbMV0pIGlmICIvIiBpbiByZWwgZWxz"
        "ZSAoZyxyZWwpCiAgICAgICAgICAgICAgICAgICAgICAgIGZkPW9zLm9wZW4obGVhZixleGNsdXNpdmUsMG82MDAsZGlyX2ZkPWRp"
        "cmVjdG9yeSkKICAgICAgICAgICAgICAgICAgICAgICAgd2l0aCBvcy5mZG9wZW4oZmQsIndiIikgYXMgc3RyZWFtOgogICAgICAg"
        "ICAgICAgICAgICAgICAgICAgICAgc3RyZWFtLndyaXRlKGZpbGVzW3JlbF0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBz"
        "dHJlYW0uZmx1c2goKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgb3MuZnN5bmMoc3RyZWFtLmZpbGVubygpKQogICAgICAg"
        "ICAgICAgICAgICAgICAgICBmZD1vcy5vcGVuKGxlYWYsb3MuT19SRE9OTFl8b3MuT19OT0ZPTExPVyxkaXJfZmQ9ZGlyZWN0b3J5"
        "KQogICAgICAgICAgICAgICAgICAgICAgICB3aXRoIG9zLmZkb3BlbihmZCwicmIiKSBhcyBzdHJlYW06CiAgICAgICAgICAgICAg"
        "ICAgICAgICAgICAgICBpZiBzdHJlYW0ucmVhZChsZW4oZmlsZXNbcmVsXSkrMSkhPWZpbGVzW3JlbF06CiAgICAgICAgICAgICAg"
        "ICAgICAgICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiY29udGXDumRvIGRvIGRpYWduw7NzdGljbyBuw6NvIGNvbmZlcml1"
        "IikKICAgICAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICAgICAgb3MuY2xvc2UoZGF0YSkKICAgICAgICAgICAg"
        "ZmluYWxseToKICAgICAgICAgICAgICAgIG9zLmNsb3NlKGcpCiAgICAgICAgZmluYWxseToKICAgICAgICAgICAgb3MuY2xvc2Uo"
        "bykKICAgIGZpbmFsbHk6CiAgICAgICAgb3MuY2xvc2UoZCkKICAgIHJldHVybiBkb3dubG9hZC9vdXRlci9pbm5lci8iR2FtZS5l"
        "eGUiCg=="
    ),
    "android_joiplay_probe_launcher.py": ("4ee90143d5aa93a46647f456d30d4285a958eed0",
        "IiIiVGVybXV4LW9ubHkgb3B0LWluIHJvdXRlIGZvciB0aGUgY29tcGxldGVkIHJlcGFpcjsgaXQgY2Fubm90IGNvbXBpbGUgb3Ig"
        "aW5zdGFsbC4iIiIKaW1wb3J0IGZjbnRsCmltcG9ydCBvcwpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKaW1wb3J0IHN0YXQKCmZy"
        "b20gcWEubWFwaWRfbGFiIGltcG9ydCBhbmRyb2lkX2ludGVncmF0ZWRfdGVybXV4X2xhdW5jaGVyIGFzIGwKZnJvbSBxYS5tYXBp"
        "ZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2NvbXBpbGVfcmVjZWlwdCBpbXBvcnQgTUFYX1JVQlkKZnJvbSBxYS5tYXBpZF9sYWIu"
        "YW5kcm9pZF9pbnRlZ3JhdGVkX3Rlcm11eF9jb250ZXh0IGltcG9ydCB2ZXJpZmllZApmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lk"
        "X2pvaXBsYXlfZW50cnlfcHJvYmUgaW1wb3J0IHByb2JlX3BheWxvYWQKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9qb2lwbGF5"
        "X3Byb2JlX3B1Ymxpc2ggaW1wb3J0IHdyaXRlX3Byb2JlCgoKZGVmIGV4aXN0aW5nX3Byb2JlKGhvbWUsIGRvd25sb2FkKToKICAg"
        "IHJldmlzaW9uPWwuUFJFUEFSRURfUkVQQUlSX1JFVklTSU9OCiAgICB3b3JrPWwucHJpdmF0ZV9kaXIoaG9tZS8iLmNhY2hlIi8i"
        "Qmx1ZU1hcElELUFuZHJvaWQtSW50ZWdyYWRvLWJ1aWxkIi9yZXZpc2lvbikKICAgIGZkPW9zLm9wZW4od29yay8id29ya3Nob3Au"
        "bG9jayIsb3MuT19SRE9OTFl8b3MuT19OT0ZPTExPV3xvcy5PX0NMT0VYRUN8b3MuT19OT05CTE9DSykKICAgIHdpdGggb3MuZmRv"
        "cGVuKGZkLCJyYiIpIGFzIGxvY2s6CiAgICAgICAgc3Q9b3MuZnN0YXQobG9jay5maWxlbm8oKSkKICAgICAgICBsLnJlcXVpcmUo"
        "c3RhdC5TX0lTUkVHKHN0LnN0X21vZGUpIGFuZCBzdC5zdF9ubGluaz09MSBhbmQgc3Quc3RfdWlkPT1vcy5nZXRldWlkKCkgYW5k"
        "IG5vdCBzdC5zdF9tb2RlJjBvMDc3LAogICAgICAgICAgICAgICAgICAidHJhdmEgYW50ZXJpb3IgZG8gY29tcGlsYWRvciBuw6Nv"
        "IGNvbmZlcmUiKQogICAgICAgIGZjbnRsLmZsb2NrKGxvY2suZmlsZW5vKCksZmNudGwuTE9DS19FWHxmY250bC5MT0NLX05CKQog"
        "ICAgICAgIHJlY2VpcHQ9bC5yZWFkX2pzb24od29yay8iYWN0aXZlLmpzb24iKQogICAgICAgIGwucmVxdWlyZSh0eXBlKHJlY2Vp"
        "cHQpIGlzIGRpY3QgYW5kIHJlY2VpcHQua2V5cygpPT17InNjaGVtYSIsInJldmlzaW9uIiwic2Vzc2lvbiJ9IGFuZAogICAgICAg"
        "ICAgICAgICAgICB0eXBlKHJlY2VpcHRbInNjaGVtYSJdKSBpcyBpbnQgYW5kIHJlY2VpcHRbInNjaGVtYSJdPT0xIGFuZCByZWNl"
        "aXB0WyJyZXZpc2lvbiJdPT1yZXZpc2lvbiBhbmQKICAgICAgICAgICAgICAgICAgdHlwZShyZWNlaXB0WyJzZXNzaW9uIl0pIGlz"
        "IHN0ciBhbmQgbC5TRVNTSU9OLmZ1bGxtYXRjaChyZWNlaXB0WyJzZXNzaW9uIl0pLAogICAgICAgICAgICAgICAgICAic2Vzc8Oj"
        "byBwcml2YWRhIG7Do28gcmVjb25oZWNpZGEiKQogICAgICAgIHNlc3Npb249bC5wcml2YXRlX2Rpcih3b3JrL3JlY2VpcHRbInNl"
        "c3Npb24iXSkKICAgICAgICBwcm9qZWN0PWwucHJpdmF0ZV9kaXIoc2Vzc2lvbi8icHJvamVjdCIpCiAgICAgICAgc2NyYXRjaD1s"
        "LnByaXZhdGVfZGlyKHNlc3Npb24vInNjcmF0Y2giKQogICAgICAgIGwucmVxdWlyZSh2ZXJpZmllZChwcm9qZWN0LHNjcmF0Y2gp"
        "PT1yZXZpc2lvbiwib2ZpY2luYSBhbnRlcmlvciBuw6NvIHZlcmlmaWNhZGEiKQogICAgICAgIGNhbmRpZGF0ZXM9bGlzdChzY3Jh"
        "dGNoLmdsb2IobC5QUkVGSVgrIioiKSkKICAgICAgICBsLnJlcXVpcmUobGVuKGNhbmRpZGF0ZXMpPT0xLCJvZmljaW5hIGV4aXN0"
        "ZW50ZSBuw6NvIMOpIMO6bmljYSIpCiAgICAgICAgc3RhZ2U9bC5wcml2YXRlX2RpcihjYW5kaWRhdGVzWzBdKQogICAgICAgIHNv"
        "dXJjZT1sLnJlYWRfanNvbihzdGFnZS9sLlNPVVJDRSkKICAgICAgICBvd25lcj1sLnJlYWRfanNvbihzdGFnZS9sLk9XTkVSKQog"
        "ICAgICAgIGwudmFsaWRhdGVfc291cmNlKHNvdXJjZSkKICAgICAgICBsLnZhbGlkYXRlX293bmVyKHNvdXJjZSxvd25lcikKICAg"
        "ICAgICBsLnJlcXVpcmUoc291cmNlWyJyZXZpc2lvbiJdPT1yZXZpc2lvbiBhbmQgc3RhZ2UubmFtZT09bC5QUkVGSVgrb3duZXJb"
        "Im5vbmNlIl0sCiAgICAgICAgICAgICAgICAgICJpZGVudGlkYWRlIGRhIG9maWNpbmEgZXhpc3RlbnRlIG7Do28gY29uZmVyZSIp"
        "CiAgICAgICAgbC5yZXF1aXJlKGwuc3RhdHVzKGRvd25sb2FkLG93bmVyKVswXT09Im9wZW5fam9pcGxheSIsIm9maWNpbmEgbsOj"
        "byBlc3TDoSBuYSBldGFwYSBkZSBlbnRyYWRhIG5vIEpvaVBsYXkiKQogICAgICAgIGRhdGE9cHJvYmVfcGF5bG9hZChzdGFnZSxk"
        "b3dubG9hZCxsLnByaXZhdGVfZGlyKHNlc3Npb24vImhhbmRvZmYtcHJpdmF0ZSIpLHNvdXJjZT1zb3VyY2Usb3duZXI9b3duZXIs"
        "CiAgICAgICAgICAgICAgICAgICAgICAgICAgIG9yaWdpbmFsPWwucGxhaW4oc2NyYXRjaC8ib3JpZ2luYWwtYXJjaGl2ZS5yeGRh"
        "dGEiLGxpbWl0PU1BWF9SVUJZKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgb3JkaW5hcnk9bC5wbGFpbihzY3JhdGNoLyJv"
        "cmRpbmFyeS1hcmNoaXZlLnJ4ZGF0YSIsbGltaXQ9TUFYX1JVQlkpKQogICAgICAgIHJldHVybiB3cml0ZV9wcm9iZShkb3dubG9h"
        "ZCxvd25lclsibm9uY2UiXSxkYXRhKQoKCmRlZiBtYWluKHJldmlzaW9uLCAqLCBwcm9qZWN0X2NhY2hlKToKICAgIGhvbWU9UGF0"
        "aC5ob21lKCkucmVzb2x2ZShzdHJpY3Q9VHJ1ZSkKICAgIGwucmVxdWlyZShfX2RlYnVnX18gYW5kIGwuUkVWLmZ1bGxtYXRjaChy"
        "ZXZpc2lvbikgYW5kIGwuSE9NRS5mdWxsbWF0Y2goc3RyKGhvbWUpKSwKICAgICAgICAgICAgICAicm9kZSBvIGRpYWduw7NzdGlj"
        "byBubyBUZXJtdXgsIHNlbSBtb2RvIG90aW1pemFkbyIpCiAgICBsLmNoZWNrZWRfYm9vdHN0cmFwKHByb2plY3RfY2FjaGUsaG9t"
        "ZSxyZXZpc2lvbikKICAgIGV4ZT1leGlzdGluZ19wcm9iZShob21lLGwuRE9XTkxPQUQpCiAgICBwcmludCgiRGlhZ27Ds3N0aWNv"
        "IHByb250by4gTsOjbyDDqSBvIGpvZ28gZSBuw6NvIGFsdGVyYSBvcyBzYXZlcy4iLGZsdXNoPVRydWUpCiAgICBwcmludChleGUs"
        "Zmx1c2g9VHJ1ZSkK"
    ),
    "android_integrated_termux_launcher.py": ("d278b32e0f75af6ed0799a29ca565e89ec8c7e9c",
        "IiIiUHJpdmF0ZSBUZXJtdXggZHJpdmVyIGZvciB0aGUgaW50ZWdyYXRlZCBNYXBJRCBjb21waWxlciB3b3Jrc2hvcC4KClRoaXMg"
        "bW9kdWxlIHN0YWdlcyB1c2VyLXJ1biBKb2lQbGF5IGNvbXBpbGF0aW9uIGFuZCBhbiBpc29sYXRlZCBjYW5kaWRhdGUuCkl0IGNh"
        "bm5vdCBjbGFpbSBhIGZpbmFsIGluc3RhbGxhdGlvbiBvciBlZGl0IGFuIG9sZCBnYW1lLgoiIiIKaW1wb3J0IGFyZ3BhcnNlCmlt"
        "cG9ydCBmY250bAppbXBvcnQgaGFzaGxpYgppbXBvcnQganNvbgppbXBvcnQgb3MKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmlt"
        "cG9ydCBzZWNyZXRzCmltcG9ydCBzaHV0aWwKaW1wb3J0IHN0YXQKaW1wb3J0IHN1YnByb2Nlc3MKaW1wb3J0IHN5cwoKZnJvbSBx"
        "YS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX3Rlcm11eF9jb250ZXh0IGltcG9ydCBIT01FLCBMRUFTRSwgT1JJR0lOLCBS"
        "RVYsIFNDT1BFLCBTRVNTSU9OCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX2JvdW5kYXJ5IGlt"
        "cG9ydCBFUlJPUiwgUFJFRklYLCBSRUNFSVBUCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX2hh"
        "bmRvZmYgaW1wb3J0IEhBTkRPRkYKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2NvbXBpbGVfcmVjZWlwdCBp"
        "bXBvcnQgU09VUkNFLCBPV05FUiwgY2Fub25pY2FsX2pzb24sIHZhbGlkYXRlX293bmVyLCB2YWxpZGF0ZV9zb3VyY2UKCkRPV05M"
        "T0FEPVBhdGgoIi9zdG9yYWdlL2VtdWxhdGVkLzAvRG93bmxvYWQiKQpUT0tFTl9TSVpFPTMyCkJPT1RTVFJBUF9DSEFOTkVMPSJh"
        "bmRyb2lkLW1hcGlkLWludGVncmF0ZWQtYm9vdHN0cmFwIgpCT09UU1RSQVBfQ0FDSEU9IkJsdWVNYXBJRC1BbmRyb2lkLUludGVn"
        "cmFkby1ib290c3RyYXAiClBSRVBBUkVEX1JFUEFJUl9SRVZJU0lPTj0iNDI1OWJlNjFiYTdlZmFjYTRhMDFlMGU5MDMzNDUwMTIy"
        "ZWVjNGEyNSIKTUFYX0pTT049MTJfMDAwXzAwMAoKCmRlZiByZXF1aXJlKG9rLG1lc3NhZ2UpOgogICAgaWYgbm90IG9rOgogICAg"
        "ICAgIHJhaXNlIFZhbHVlRXJyb3IobWVzc2FnZSkKCgpkZWYgcGxhaW4ocGF0aCwgKiwgbGltaXQ9TUFYX0pTT04pOgogICAgcmVx"
        "dWlyZShwYXRoLnJlc29sdmUoc3RyaWN0PVRydWUpPT1wYXRoIGFuZCBwYXRoLmlzX2ZpbGUoKSBhbmQgbm90IHBhdGguaXNfc3lt"
        "bGluaygpLAogICAgICAgICAgICAiYXJxdWl2byBkbyBpbnN0YWxhZG9yIG7Do28gw6kgbG9jYWwiKQogICAgc3Q9cGF0aC5zdGF0"
        "KCkKICAgIHJlcXVpcmUoc3RhdC5TX0lTUkVHKHN0LnN0X21vZGUpIGFuZCBzdC5zdF9ubGluaz09MSBhbmQgc3Quc3Rfc2l6ZTw9"
        "bGltaXQsCiAgICAgICAgICAgICJhcnF1aXZvIGRvIGluc3RhbGFkb3IgZm9yYSBkbyBsaW1pdGUiKQogICAgd2l0aCBwYXRoLm9w"
        "ZW4oInJiIikgYXMgc3RyZWFtOgogICAgICAgIHJhdz1zdHJlYW0ucmVhZChsaW1pdCsxKQogICAgcmVxdWlyZShsZW4ocmF3KT09"
        "c3Quc3Rfc2l6ZSwiYXJxdWl2byBtdWRvdSBkdXJhbnRlIGEgbGVpdHVyYSIpCiAgICByZXR1cm4gcmF3CgoKZGVmIHJlYWRfanNv"
        "bihwYXRoKToKICAgIHJhdz1wbGFpbihwYXRoKQogICAgdmFsdWU9anNvbi5sb2FkcyhyYXcpCiAgICByZXF1aXJlKHJhdz09Y2Fu"
        "b25pY2FsX2pzb24odmFsdWUpLCJyZWNpYm8gaW52w6FsaWRvIikKICAgIHJldHVybiB2YWx1ZQoKCmRlZiBwcml2YXRlX2Rpcihw"
        "YXRoLCAqLCBjcmVhdGU9RmFsc2UpOgogICAgaWYgY3JlYXRlOgogICAgICAgIHBhdGgubWtkaXIobW9kZT0wbzcwMCxleGlzdF9v"
        "az1UcnVlKQogICAgcmVxdWlyZShwYXRoLnJlc29sdmUoc3RyaWN0PVRydWUpPT1wYXRoIGFuZCBwYXRoLmlzX2RpcigpIGFuZCBu"
        "b3QgcGF0aC5pc19zeW1saW5rKCksCiAgICAgICAgICAgICJjYWNoZSBpbmRpcmV0byBvdSBpbmV4aXN0ZW50ZSIpCiAgICBzdD1w"
        "YXRoLnN0YXQoKQogICAgcmVxdWlyZShzdC5zdF91aWQ9PW9zLmdldHVpZCgpIGFuZCBub3Qgc3Quc3RfbW9kZSAmIDBvMDc3LCAi"
        "Y2FjaGUgcmVxdWVyIGFjZXNzbyBwcml2YWRvIikKICAgIHJldHVybiBwYXRoCgoKZGVmIHdyaXRlX3ByaXZhdGUocGF0aCx2YWx1"
        "ZSk6CiAgICBzY3JhdGNoPXBhdGgud2l0aF9uYW1lKHBhdGgubmFtZSsiLiIrc2VjcmV0cy50b2tlbl9oZXgoOCkpCiAgICB3aXRo"
        "IHNjcmF0Y2gub3BlbigieGIiKSBhcyBvdXQ6CiAgICAgICAgb3V0LndyaXRlKGNhbm9uaWNhbF9qc29uKHZhbHVlKSkKICAgICAg"
        "ICBvdXQuZmx1c2goKQogICAgICAgIG9zLmZzeW5jKG91dC5maWxlbm8oKSkKICAgIG9zLnJlcGxhY2Uoc2NyYXRjaCxwYXRoKQoK"
        "CmRlZiBzdGF0dXMoZG93bmxvYWQsIG93bmVyKToKICAgIG5vbmNlLHNjb3BlPW93bmVyWyJub25jZSJdLG93bmVyWyJzY29wZV9k"
        "aWdlc3QiXQogICAgdGFyZ2V0PWRvd25sb2FkLyhQUkVGSVgrbm9uY2UpCiAgICBpZiBub3QgdGFyZ2V0LmV4aXN0cygpIGFuZCBu"
        "b3QgdGFyZ2V0LmlzX3N5bWxpbmsoKToKICAgICAgICByZXR1cm4gInRyYW5zZmVyIix0YXJnZXQKICAgIHJlcXVpcmUodGFyZ2V0"
        "LnJlc29sdmUoc3RyaWN0PVRydWUpPT10YXJnZXQgYW5kIHRhcmdldC5pc19kaXIoKSBhbmQgbm90IHRhcmdldC5pc19zeW1saW5r"
        "KCksCiAgICAgICAgICAgICJwYXN0YSBww7pibGljYSBkbyBjb21waWxhZG9yIGZvaSB0cm9jYWRhIikKICAgIG1hcmtlcj10YXJn"
        "ZXQvSEFORE9GRgogICAgaWYgbm90IG1hcmtlci5leGlzdHMoKSBhbmQgbm90IG1hcmtlci5pc19zeW1saW5rKCk6CiAgICAgICAg"
        "cmV0dXJuICJ0cmFuc2ZlciIsdGFyZ2V0CiAgICBoPXJlYWRfanNvbihtYXJrZXIpCiAgICByZXF1aXJlKHR5cGUoaCkgaXMgZGlj"
        "dCBhbmQgaC5rZXlzKCk9PXsic2NoZW1hIiwiZmlsZV9jb3VudCIsIm5vbmNlIiwic2NvcGVfZGlnZXN0IiwidHJhbnNwb3J0X3No"
        "YTI1NiJ9CiAgICAgICAgICAgIGFuZCB0eXBlKGhbInNjaGVtYSJdKSBpcyBpbnQgYW5kIGhbInNjaGVtYSJdPT0xIGFuZCBoWyJu"
        "b25jZSJdPT1ub25jZSBhbmQgaFsic2NvcGVfZGlnZXN0Il09PXNjb3BlCiAgICAgICAgICAgIGFuZCB0eXBlKGhbImZpbGVfY291"
        "bnQiXSkgaXMgaW50IGFuZCAxMDE5PD1oWyJmaWxlX2NvdW50Il08PTY1NTM2CiAgICAgICAgICAgIGFuZCBpc2luc3RhbmNlKGhb"
        "InRyYW5zcG9ydF9zaGEyNTYiXSxzdHIpIGFuZCBsZW4oaFsidHJhbnNwb3J0X3NoYTI1NiJdKT09NjQKICAgICAgICAgICAgYW5k"
        "IGFsbChjIGluICIwMTIzNDU2Nzg5YWJjZGVmIiBmb3IgYyBpbiBoWyJ0cmFuc3BvcnRfc2hhMjU2Il0pLAogICAgICAgICAgICAi"
        "b2ZpY2luYSBww7pibGljYSB0ZW0gb3V0cm8gcmVjaWJvIikKICAgIGlmICh0YXJnZXQvRVJST1IpLmV4aXN0cygpOgogICAgICAg"
        "IHJldHVybiAiY29tcGlsZV9lcnJvciIsdGFyZ2V0CiAgICBpZiAodGFyZ2V0L1JFQ0VJUFQpLmV4aXN0cygpOgogICAgICAgIHJl"
        "dHVybiAiY29tcGlsZV9vdXRwdXRfdW52ZXJpZmllZCIsdGFyZ2V0CiAgICByZXR1cm4gIm9wZW5fam9pcGxheSIsdGFyZ2V0CgoK"
        "ZGVmIGNoZWNrZWRfYm9vdHN0cmFwKGNhY2hlLCBob21lLCByZXZpc2lvbik6CiAgICBjYWNoZT1QYXRoKGNhY2hlKQogICAgZXhw"
        "ZWN0ZWQ9aG9tZS8iLmNhY2hlIi9CT09UU1RSQVBfQ0FDSEUvcmV2aXNpb24vInByb2plY3QiCiAgICByZXF1aXJlKGNhY2hlPT1l"
        "eHBlY3RlZCwiY2FjaGUgZGUgaW5pY2lhbGl6YcOnw6NvIG7Do28gw6kgZGVzdGEgcmV2aXPDo28iKQogICAgZm9yIHBhdGggaW4g"
        "KGNhY2hlLnBhcmVudC5wYXJlbnQsY2FjaGUucGFyZW50LGNhY2hlLGNhY2hlLyIuZ2l0Iik6CiAgICAgICAgcHJpdmF0ZV9kaXIo"
        "cGF0aCkKICAgIG93bmVyPXJlYWRfanNvbihjYWNoZS5wYXJlbnQvImJvb3RzdHJhcC1vd25lci5qc29uIikKICAgIHJlcXVpcmUo"
        "b3duZXI9PWRpY3Qoc2NoZW1hPTEsY2hhbm5lbD1CT09UU1RSQVBfQ0hBTk5FTCxyZXZpc2lvbj1yZXZpc2lvbixvcmlnaW49T1JJ"
        "R0lOKSwKICAgICAgICAgICAgInJlY2libyBwcml2YWRvIGRhIGluaWNpYWxpemHDp8OjbyBuw6NvIGNvbmZlcmUiKQogICAgZGVm"
        "IHJlYWRfZ2l0KCphcmdzKToKICAgICAgICByZXR1cm4gc3VicHJvY2Vzcy5jaGVja19vdXRwdXQoWyJnaXQiLCItLW5vLXJlcGxh"
        "Y2Utb2JqZWN0cyIsIi1DIixzdHIoY2FjaGUpLCphcmdzXSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
        "dGV4dD1UcnVlLHRpbWVvdXQ9MzApLnN0cmlwKCkKICAgIHJlcXVpcmUocmVhZF9naXQoInJldi1wYXJzZSIsIi0tdmVyaWZ5Iiwi"
        "SEVBRCIpPT1yZXZpc2lvbiBhbmQgcmVhZF9naXQoInJlbW90ZSIsImdldC11cmwiLCJvcmlnaW4iKT09T1JJR0lOCiAgICAgICAg"
        "ICAgIGFuZCByZWFkX2dpdCgic3RhdHVzIiwiLS1wb3JjZWxhaW49djEiLCItLXVudHJhY2tlZC1maWxlcz1hbGwiKT09IiIsCiAg"
        "ICAgICAgICAgICJvcyBhcnF1aXZvcyBkYSByZXZpc8OjbyBwcml2YWRhIGZvcmFtIGFsdGVyYWRvcyIpCiAgICByZXR1cm4gY2Fj"
        "aGUKCgpkZWYgYWRvcHRfcHJvamVjdChjYWNoZSwgcHJvamVjdCwgcmV2aXNpb24pOgogICAgcmVxdWlyZShwcm9qZWN0LmlzX2Fi"
        "c29sdXRlKCkgYW5kIHByb2plY3QubmFtZT09InByb2plY3QiIGFuZCBub3QgcHJvamVjdC5leGlzdHMoKSBhbmQgbm90IHByb2pl"
        "Y3QuaXNfc3ltbGluaygpCiAgICAgICAgICAgIGFuZCBjYWNoZSE9cHJvamVjdCBhbmQgcHJvamVjdC5wYXJlbnQucmVzb2x2ZShz"
        "dHJpY3Q9VHJ1ZSk9PXByb2plY3QucGFyZW50LAogICAgICAgICAgICAiYSBvZmljaW5hIHByZWNpc2EgZGUgdW0gY2hlY2tvdXQg"
        "bm92byBlIHNlcGFyYWRvIikKICAgIHN1YnByb2Nlc3MucnVuKFsiZ2l0IiwiLS1uby1yZXBsYWNlLW9iamVjdHMiLCItQyIsc3Ry"
        "KGNhY2hlKSwid29ya3RyZWUiLCJhZGQiLAogICAgICAgICAgICAgICAgICAgICItLXF1aWV0IiwiLS1kZXRhY2giLHN0cihwcm9q"
        "ZWN0KSxyZXZpc2lvbl0sY2hlY2s9VHJ1ZSx0aW1lb3V0PTEyMCkKICAgIHByb2plY3QuY2htb2QoMG83MDApCiAgICByZXF1aXJl"
        "KHByb2plY3QucmVzb2x2ZShzdHJpY3Q9VHJ1ZSk9PXByb2plY3QgYW5kIHByb2plY3QuaXNfZGlyKCksImNoZWNrb3V0IHByaXZh"
        "ZG8gbsOjbyBjb25mZXJlIikKCgpkZWYgcHJlcGFyZV9uZXcoc2Vzc2lvbiwgcmV2aXNpb24sIGJvb3RzdHJhcF9jYWNoZT1Ob25l"
        "KToKICAgIHByb2plY3Q9c2Vzc2lvbi8icHJvamVjdCIKICAgIHNjcmF0Y2g9cHJpdmF0ZV9kaXIoc2Vzc2lvbi8ic2NyYXRjaCIs"
        "Y3JlYXRlPVRydWUpCiAgICB3cml0ZV9wcml2YXRlKHNlc3Npb24vTEVBU0UsZGljdChzY2hlbWE9MSxjaGFubmVsPVNDT1BFLHJl"
        "dmlzaW9uPXJldmlzaW9uLHNlc3Npb249c2Vzc2lvbi5uYW1lKSkKICAgIGlmIGJvb3RzdHJhcF9jYWNoZSBpcyBub3QgTm9uZToK"
        "ICAgICAgICBhZG9wdF9wcm9qZWN0KGJvb3RzdHJhcF9jYWNoZSxwcm9qZWN0LHJldmlzaW9uKQogICAgZWxzZToKICAgICAgICBw"
        "cm9qZWN0Lm1rZGlyKG1vZGU9MG83MDApCiAgICAgICAgZGVmIGdpdCgqYXJncywgdGltZW91dD0xMjApOgogICAgICAgICAgICBz"
        "dWJwcm9jZXNzLnJ1bihbImdpdCIsIi0tbm8tcmVwbGFjZS1vYmplY3RzIiwiLUMiLHN0cihwcm9qZWN0KSwqYXJnc10sY2hlY2s9"
        "VHJ1ZSx0aW1lb3V0PXRpbWVvdXQpCiAgICAgICAgZ2l0KCJpbml0IiwiLXEiKQogICAgICAgIGdpdCgicmVtb3RlIiwiYWRkIiwi"
        "b3JpZ2luIixPUklHSU4pCiAgICAgICAgZ2l0KCJmZXRjaCIsIi0tcXVpZXQiLCItLW5vLXRhZ3MiLCItLWRlcHRoPTEiLCJvcmln"
        "aW4iLHJldmlzaW9uLHRpbWVvdXQ9OTAwKQogICAgICAgIGdpdCgiY2hlY2tvdXQiLCItLXF1aWV0IiwiLS1kZXRhY2giLHJldmlz"
        "aW9uKQogICAgZW52PXsqKm9zLmVudmlyb24sIlBZVEhPTlBBVEgiOm9zLnBhdGhzZXAuam9pbigoc3RyKHByb2plY3QvInFhL21h"
        "cGlkX2xhYiIpLHN0cihwcm9qZWN0KSkpLAogICAgICAgICAiUFlUSE9ORE9OVFdSSVRFQllURUNPREUiOiIxIn0KICAgIGVudi5w"
        "b3AoIkdIX1RPS0VOIixOb25lKQogICAgc3VicHJvY2Vzcy5ydW4oW3N5cy5leGVjdXRhYmxlLCItdSIscHJvamVjdC8icWEvbWFw"
        "aWRfbGFiL2FuZHJvaWRfaW50ZWdyYXRlZF93b3Jrc2hvcC5weSIsCiAgICAgICAgICAgICAgICAgICAgc2NyYXRjaCwiLS10ZXJt"
        "dXgiXSxjd2Q9cHJvamVjdCxlbnY9ZW52LGNoZWNrPVRydWUsdGltZW91dD03MjAwKQogICAgcmV0dXJuIHByb2plY3Qsc2NyYXRj"
        "aAoKCmRlZiBleHBvcnRfbWFudWFsX2NhbmRpZGF0ZShwcm9qZWN0LCBzY3JhdGNoLCBzZXNzaW9uLCBwcml2YXRlX3N0YWdlLCB0"
        "YXJnZXQsIHNvdXJjZSwgb3duZXIpOgogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2NhbmRpZGF0ZV9w"
        "dWJsaXNoIGltcG9ydCBwdWJsaXNoX2NhbmRpZGF0ZQogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2Nv"
        "bXBpbGVfaGFuZG9mZiBpbXBvcnQgYnVpbGRfdHJhbnNwb3J0X2ludmVudG9yeQogICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9p"
        "ZF9jb21waWxlcl9vdXRwdXRfcmVjZWlwdCBpbXBvcnQgTUFYX1JFQ0VJUFQKICAgIGZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRf"
        "aW50ZWdyYXRlZF9jb21waWxlX3JlY2VpcHQgaW1wb3J0IE9VVFBVVCwgTUFYX1JVQlksIEhPRU5OX1NJTVBMRV9ET09SUwogICAg"
        "cmVxdWlyZShvd25lci5nZXQoInNjaGVtYSIpPT0yLCJhIG9maWNpbmEgYW50aWdhIG7Do28gdGVtIG8gbm92byByZWNpYm8gZGUg"
        "Y29tcGlsYcOnw6NvIikKICAgIHJhdz1wbGFpbih0YXJnZXQvT1VUUFVULGxpbWl0PU1BWF9SRUNFSVBUKQogICAgb3V0cHV0PWpz"
        "b24ubG9hZHMocmF3KQogICAgcmVxdWlyZShjYW5vbmljYWxfanNvbihvdXRwdXQpPT1yYXcsIm8gcmVjaWJvIGRlIGNvbXBpbGHD"
        "p8OjbyBuw6NvIMOpIGNhbsO0bmljbyIpCiAgICBpbnZlbnRvcnk9YnVpbGRfdHJhbnNwb3J0X2ludmVudG9yeShwcml2YXRlX3N0"
        "YWdlLHNvdXJjZSxvd25lcikKICAgIHN0YXRlPXByaXZhdGVfZGlyKHNlc3Npb24vImNhbmRpZGF0ZS1wcml2YXRlIixjcmVhdGU9"
        "VHJ1ZSkKICAgIHJldHVybiBwdWJsaXNoX2NhbmRpZGF0ZSgKICAgICAgICBwcm9qZWN0LHRhcmdldCxET1dOTE9BRCxzdGF0ZSxl"
        "eHBlY3RlZF9zb3VyY2U9c291cmNlLGV4cGVjdGVkX293bmVyPW93bmVyLAogICAgICAgIGV4cGVjdGVkX3RyYW5zcG9ydD1pbnZl"
        "bnRvcnksZXhwZWN0ZWRfb3V0cHV0PW91dHB1dCwKICAgICAgICBob2Vubl9wcmVpbWFnZXM9e3JlbDpwbGFpbihwcml2YXRlX3N0"
        "YWdlL3JlbCxsaW1pdD1NQVhfUlVCWSkgZm9yIHJlbCBpbiBIT0VOTl9TSU1QTEVfRE9PUlN9LAogICAgICAgIG9yaWdpbmFsX2Fy"
        "Y2hpdmU9cGxhaW4oc2NyYXRjaC8ib3JpZ2luYWwtYXJjaGl2ZS5yeGRhdGEiLGxpbWl0PU1BWF9SVUJZKSwKICAgICAgICBvcmRp"
        "bmFyeV9hcmNoaXZlPXBsYWluKHNjcmF0Y2gvIm9yZGluYXJ5LWFyY2hpdmUucnhkYXRhIixsaW1pdD1NQVhfUlVCWSksIHNob3df"
        "cHJvZ3Jlc3M9VHJ1ZSwKICAgICkKCgpkZWYgc2VsZWN0X3dvcmtfcmV2aXNpb24ocmV2aXNpb24sIHJlc3VtZV9wcmVwYXJlZCk6"
        "CiAgICByZXF1aXJlKHR5cGUocmVzdW1lX3ByZXBhcmVkKSBpcyBib29sIGFuZCBSRVYuZnVsbG1hdGNoKHJldmlzaW9uKSwKICAg"
        "ICAgICAgICAgIm1vZG8gZGUgcmVjdXBlcmHDp8OjbyBvdSByZXZpc8OjbyBpbnbDoWxpZGEiKQogICAgcmV0dXJuIFBSRVBBUkVE"
        "X1JFUEFJUl9SRVZJU0lPTiBpZiByZXN1bWVfcHJlcGFyZWQgZWxzZSByZXZpc2lvbgoKCmRlZiByZXF1aXJlZF9hY3RpdmVfd29y"
        "a3Nob3AoYWN0aXZlLCAqLCByZXN1bWVfcHJlcGFyZWQpOgogICAgaWYgYWN0aXZlLmV4aXN0cygpIG9yIGFjdGl2ZS5pc19zeW1s"
        "aW5rKCk6CiAgICAgICAgcmV0dXJuIHJlYWRfanNvbihhY3RpdmUpCiAgICByZXF1aXJlKG5vdCByZXN1bWVfcHJlcGFyZWQsCiAg"
        "ICAgICAgICAgICJOw6NvIGVuY29udHJlaSBhIG1vbnRhZ2VtIHByb250YSBkZXN0YSB0ZW50YXRpdmEuIE7Do28gYmFpeGVpIGRl"
        "IG5vdm8gYXJxdWl2b3MgbmVtIG1leGkgbm8gam9nby4iKQogICAgcmV0dXJuIE5vbmUKCgpkZWYgcmVjb3Zlcl9leGlzdGluZ19q"
        "c29uKHN0YWdlLCBkb3dubG9hZCwgc2Vzc2lvbiwgc2NyYXRjaCwgc291cmNlLCBvd25lcik6CiAgICBmcm9tIHFhLm1hcGlkX2xh"
        "Yi5hbmRyb2lkX2ludGVncmF0ZWRfY29tcGlsZV9yZWNlaXB0IGltcG9ydCBNQVhfUlVCWQogICAgZnJvbSBxYS5tYXBpZF9sYWIu"
        "YW5kcm9pZF9pbnRlZ3JhdGVkX25vX2pzb25fc2Vzc2lvbiBpbXBvcnQgbWlncmF0ZQogICAgc3RhdGU9cHJpdmF0ZV9kaXIoc2Vz"
        "c2lvbi8iaGFuZG9mZi1wcml2YXRlIikKICAgIHByaW50KCJWZXJpZmljYW5kbyBlIHJlYXByb3ZlaXRhbmRvIGEgY8OzcGlhIHBy"
        "b250YS4gTsOjbyDDqSBuZWNlc3PDoXJpbyBiYWl4YXIgb3MgbWFwYXMgZGUgbm92by4iLGZsdXNoPVRydWUpCiAgICBtaWdyYXRl"
        "ZD1taWdyYXRlKHN0YWdlLGRvd25sb2FkLHN0YXRlLHNvdXJjZT1zb3VyY2Usb3duZXI9b3duZXIsCiAgICAgICAgICAgICAgICAg"
        "ICAgIG9yaWdpbmFsPXBsYWluKHNjcmF0Y2gvIm9yaWdpbmFsLWFyY2hpdmUucnhkYXRhIixsaW1pdD1NQVhfUlVCWSksCiAgICAg"
        "ICAgICAgICAgICAgICAgIG9yZGluYXJ5PXBsYWluKHNjcmF0Y2gvIm9yZGluYXJ5LWFyY2hpdmUucnhkYXRhIixsaW1pdD1NQVhf"
        "UlVCWSkpCiAgICByZWZyZXNoZWQ9cmVhZF9qc29uKHN0YWdlL09XTkVSKQogICAgdmFsaWRhdGVfb3duZXIoc291cmNlLHJlZnJl"
        "c2hlZCkKICAgIHJlcXVpcmUocmVmcmVzaGVkWyJub25jZSJdPT1vd25lclsibm9uY2UiXSBhbmQgcmVmcmVzaGVkWyJzY29wZV9k"
        "aWdlc3QiXT09b3duZXJbInNjb3BlX2RpZ2VzdCJdLAogICAgICAgICAgICAiYSByZWN1cGVyYcOnw6NvIG11ZG91IGEgaWRlbnRp"
        "ZGFkZSBkYSBjb21waWxhw6fDo28iKQogICAgaWYgbWlncmF0ZWQ6CiAgICAgICAgcHJpbnQoIkNvcnJlw6fDo28gZGUgSlNPTiBh"
        "cGxpY2FkYSDDoCBvZmljaW5hIGV4aXN0ZW50ZS4iLGZsdXNoPVRydWUpCiAgICByZXR1cm4gcmVmcmVzaGVkCgoKZGVmIG1haW4o"
        "cmV2aXNpb24sICosIGJvb3RzdHJhcF9wcm90b2NvbD1Ob25lLCBwcm9qZWN0X2NhY2hlPU5vbmUsIHJlc3VtZV9wcmVwYXJlZD1G"
        "YWxzZSwgcmVjb3Zlcl9qb2lwbGF5X2pzb249RmFsc2UpOgogICAgcmVxdWlyZShfX2RlYnVnX18gYW5kIFJFVi5mdWxsbWF0Y2go"
        "cmV2aXNpb24pLCJ1c2UgdW1hIHJldmlzw6NvIGZpeGEgZG8gcHJvamV0bywgc2VtIG90aW1pemHDp8OjbyBkbyBQeXRob24iKQog"
        "ICAgcmVxdWlyZSh0eXBlKHJlY292ZXJfam9pcGxheV9qc29uKSBpcyBib29sIGFuZCAobm90IHJlY292ZXJfam9pcGxheV9qc29u"
        "IG9yIHJlc3VtZV9wcmVwYXJlZCksCiAgICAgICAgICAgICJhIGNvcnJlw6fDo28gZGUgSlNPTiBzw7MgZnVuY2lvbmEgbmEgb2Zp"
        "Y2luYSBleGlzdGVudGUiKQogICAgaG9tZT1QYXRoLmhvbWUoKS5yZXNvbHZlKHN0cmljdD1UcnVlKQogICAgcmVxdWlyZShIT01F"
        "LmZ1bGxtYXRjaChzdHIoaG9tZSkpLCJleGVjdXRlIG5vIFRlcm11eCwgbsOjbyBubyBKb2lQbGF5IikKICAgIHJlcXVpcmUoKGJv"
        "b3RzdHJhcF9wcm90b2NvbCBpcyBOb25lIGFuZCBwcm9qZWN0X2NhY2hlIGlzIE5vbmUpIG9yCiAgICAgICAgICAgIChib290c3Ry"
        "YXBfcHJvdG9jb2w9PTEgYW5kIHByb2plY3RfY2FjaGUgaXMgbm90IE5vbmUpLCJ2ZXJzw6NvIGRvIGluaWNpYWxpemFkb3IgbsOj"
        "byBhY2VpdGEiKQogICAgYm9vdHN0cmFwX2NhY2hlPWNoZWNrZWRfYm9vdHN0cmFwKHByb2plY3RfY2FjaGUsaG9tZSxyZXZpc2lv"
        "bikgaWYgcHJvamVjdF9jYWNoZSBpcyBub3QgTm9uZSBlbHNlIE5vbmUKICAgIHJlcXVpcmUoRE9XTkxPQUQucmVzb2x2ZShzdHJp"
        "Y3Q9VHJ1ZSk9PURPV05MT0FEIGFuZCBET1dOTE9BRC5pc19kaXIoKSwiYXV0b3JpemUgbyBhcm1hemVuYW1lbnRvIGRvIFRlcm11"
        "eCIpCiAgICBtaXNzaW5nPVt0b29sIGZvciB0b29sIGluICgiZ2l0IiwiYnNkdGFyIiwib3BlbnNzbCIpIGlmIG5vdCBzaHV0aWwu"
        "d2hpY2godG9vbCldCiAgICBpZiBub3QgKHNodXRpbC53aGljaCgiN3oiKSBvciBzaHV0aWwud2hpY2goIjd6eiIpKToKICAgICAg"
        "ICBtaXNzaW5nLmFwcGVuZCgiN3oiKQogICAgcmVxdWlyZShub3QgbWlzc2luZywiZGVwZW5kw6puY2lhcyBkbyBUZXJtdXggbsOj"
        "byBlbmNvbnRyYWRhczogIisiLCAiLmpvaW4obWlzc2luZykpCiAgICBjYWNoZV9kaXI9aG9tZS8iLmNhY2hlIgogICAgY2FjaGVf"
        "ZGlyLm1rZGlyKG1vZGU9MG83MDAsZXhpc3Rfb2s9VHJ1ZSkKICAgIHJlcXVpcmUoY2FjaGVfZGlyLnJlc29sdmUoc3RyaWN0PVRy"
        "dWUpPT1jYWNoZV9kaXIgYW5kIGNhY2hlX2Rpci5zdGF0KCkuc3RfdWlkPT1vcy5nZXR1aWQoKSwKICAgICAgICAgICAgImNhY2hl"
        "IGJhc2UgaW52w6FsaWRvIikKICAgIHJvb3Q9cHJpdmF0ZV9kaXIoY2FjaGVfZGlyLyJCbHVlTWFwSUQtQW5kcm9pZC1JbnRlZ3Jh"
        "ZG8tYnVpbGQiLGNyZWF0ZT1UcnVlKQogICAgd29ya19yZXZpc2lvbj1zZWxlY3Rfd29ya19yZXZpc2lvbihyZXZpc2lvbixyZXN1"
        "bWVfcHJlcGFyZWQpCiAgICB3b3JrPXByaXZhdGVfZGlyKHJvb3Qvd29ya19yZXZpc2lvbixjcmVhdGU9bm90IHJlc3VtZV9wcmVw"
        "YXJlZCkKICAgIGZkPW9zLm9wZW4od29yay8id29ya3Nob3AubG9jayIsb3MuT19DUkVBVHxvcy5PX05PRk9MTE9XfG9zLk9fUkRX"
        "UiwwbzYwMCkKICAgIHdpdGggb3MuZmRvcGVuKGZkLCJyK2IiKSBhcyBsb2NrOgogICAgICAgIHJlcXVpcmUob3MuZnN0YXQobG9j"
        "ay5maWxlbm8oKSkuc3Rfbmxpbms9PTEsInRyYXZhIGluZGlyZXRhIikKICAgICAgICBmY250bC5mbG9jayhsb2NrLmZpbGVubygp"
        "LGZjbnRsLkxPQ0tfRVh8ZmNudGwuTE9DS19OQikKICAgICAgICBhY3RpdmU9d29yay8iYWN0aXZlLmpzb24iCiAgICAgICAgY3Vy"
        "cmVudD1yZXF1aXJlZF9hY3RpdmVfd29ya3Nob3AoYWN0aXZlLHJlc3VtZV9wcmVwYXJlZD1yZXN1bWVfcHJlcGFyZWQpCiAgICAg"
        "ICAgaWYgY3VycmVudCBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmVxdWlyZSh0eXBlKGN1cnJlbnQpIGlzIGRpY3QgYW5kIGN1"
        "cnJlbnQua2V5cygpPT17InNjaGVtYSIsInJldmlzaW9uIiwic2Vzc2lvbiJ9IGFuZAogICAgICAgICAgICAgICAgICAgIGN1cnJl"
        "bnRbInNjaGVtYSJdPT0xIGFuZCBjdXJyZW50WyJyZXZpc2lvbiJdPT13b3JrX3JldmlzaW9uIGFuZAogICAgICAgICAgICAgICAg"
        "ICAgIGlzaW5zdGFuY2UoY3VycmVudFsic2Vzc2lvbiJdLHN0cikgYW5kIFNFU1NJT04uZnVsbG1hdGNoKGN1cnJlbnRbInNlc3Np"
        "b24iXSksCiAgICAgICAgICAgICAgICAgICAgInNlc3PDo28gcHJpdmFkYSBuw6NvIHJlY29uaGVjaWRhIikKICAgICAgICAgICAg"
        "c2Vzc2lvbj1wcml2YXRlX2Rpcih3b3JrL2N1cnJlbnRbInNlc3Npb24iXSkKICAgICAgICAgICAgc2NyYXRjaD1wcml2YXRlX2Rp"
        "cihzZXNzaW9uLyJzY3JhdGNoIikKICAgICAgICAgICAgcHJvamVjdD1wcml2YXRlX2RpcihzZXNzaW9uLyJwcm9qZWN0IikKICAg"
        "ICAgICAgICAgaWYgcmVzdW1lX3ByZXBhcmVkOgogICAgICAgICAgICAgICAgZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRl"
        "Z3JhdGVkX3Rlcm11eF9jb250ZXh0IGltcG9ydCB2ZXJpZmllZAogICAgICAgICAgICAgICAgcmVxdWlyZSh2ZXJpZmllZChwcm9q"
        "ZWN0LHNjcmF0Y2gpPT13b3JrX3JldmlzaW9uLCJvZmljaW5hIGFudGVyaW9yIG7Do28gdmVyaWZpY2FkYSIpCiAgICAgICAgICAg"
        "ICAgICBwcmludCgiUmVhcHJvdmVpdGFuZG8gYSBtb250YWdlbSBqw6EgcHJvbnRhLCBzZW0gcmVtb250YXIgYXMgZm9udGVzLiIs"
        "Zmx1c2g9VHJ1ZSkKICAgICAgICBlbHNlOgogICAgICAgICAgICBzZXNzaW9uPXByaXZhdGVfZGlyKHdvcmsvKCJzZXNzaW9uLSIr"
        "c2VjcmV0cy50b2tlbl9oZXgoMTYpKSxjcmVhdGU9VHJ1ZSkKICAgICAgICAgICAgcHJvamVjdCxzY3JhdGNoPXByZXBhcmVfbmV3"
        "KHNlc3Npb24scmV2aXNpb24sYm9vdHN0cmFwX2NhY2hlPWJvb3RzdHJhcF9jYWNoZSkKCiAgICAgICAgY2FuZGlkYXRlcz1bcCBm"
        "b3IgcCBpbiBzY3JhdGNoLmdsb2IoUFJFRklYKyIqIikgaWYgcC5pc19kaXIoKSBhbmQgbm90IHAuaXNfc3ltbGluaygpXQogICAg"
        "ICAgIHJlcXVpcmUobGVuKGNhbmRpZGF0ZXMpPT0xLCJvZmljaW5hIG7Do28gcHJvZHV6aXUgdW1hIMO6bmljYSBwYXN0YSB0ZW1w"
        "b3LDoXJpYSIpCiAgICAgICAgc291cmNlPXJlYWRfanNvbihjYW5kaWRhdGVzWzBdL1NPVVJDRSkKICAgICAgICBvd25lcj1yZWFk"
        "X2pzb24oY2FuZGlkYXRlc1swXS9PV05FUikKICAgICAgICB2YWxpZGF0ZV9zb3VyY2Uoc291cmNlKQogICAgICAgIHZhbGlkYXRl"
        "X293bmVyKHNvdXJjZSxvd25lcikKICAgICAgICByZXF1aXJlKHNvdXJjZVsicmV2aXNpb24iXT09d29ya19yZXZpc2lvbiBhbmQg"
        "Y2FuZGlkYXRlc1swXS5uYW1lPT1QUkVGSVgrb3duZXJbIm5vbmNlIl0sCiAgICAgICAgICAgICAgICAicmV2aXPDo28vaWRlbnRp"
        "ZGFkZSBkYSBvZmljaW5hIG7Do28gY29uZmVyZSIpCiAgICAgICAgaWYgbm90IGN1cnJlbnQ6CiAgICAgICAgICAgIHdyaXRlX3By"
        "aXZhdGUoYWN0aXZlLGRpY3Qoc2NoZW1hPTEscmV2aXNpb249cmV2aXNpb24sc2Vzc2lvbj1zZXNzaW9uLm5hbWUpKQoKICAgICAg"
        "ICBpZiByZWNvdmVyX2pvaXBsYXlfanNvbjoKICAgICAgICAgICAgcmVxdWlyZShjdXJyZW50IGlzIG5vdCBOb25lLCAiYSBtb250"
        "YWdlbSBleGlzdGVudGUgw6kgbmVjZXNzw6FyaWEgcGFyYSByZWN1cGVyYXIgSlNPTiIpCiAgICAgICAgICAgIG93bmVyPXJlY292"
        "ZXJfZXhpc3RpbmdfanNvbihjYW5kaWRhdGVzWzBdLERPV05MT0FELHNlc3Npb24sc2NyYXRjaCxzb3VyY2Usb3duZXIpCgogICAg"
        "ICAgIHJlc3VsdCwgdGFyZ2V0PXN0YXR1cyhET1dOTE9BRCxvd25lcikKICAgICAgICByZXF1aXJlKG5vdCByZWNvdmVyX2pvaXBs"
        "YXlfanNvbiBvciByZXN1bHQhPSJ0cmFuc2ZlciIsICJhIGPDs3BpYSBleGlzdGVudGUgbsOjbyBlc3TDoSBwcm9udGEgcGFyYSBh"
        "YnJpcjsgbmVuaHVtYSByZWPDs3BpYSBmb2kgaW5pY2lhZGEiKQogICAgICAgIGlmIHJlc3VsdD09InRyYW5zZmVyIjoKICAgICAg"
        "ICAgICAgIyBPbmx5IHRoZSBleHBsaWNpdGx5IHRydXN0ZWQgY2hlY2tvdXQgc3VwcGxpZXMgdGhlIHRyYW5zcG9ydCBoZWxwZXIu"
        "CiAgICAgICAgICAgIGZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX2hhbmRvZmYgaW1wb3J0IGJ1"
        "aWxkX3RyYW5zcG9ydF9pbnZlbnRvcnksIG9yZGVyLCBwdWJsaXNoX2NvbXBpbGVyX3dvcmtzaG9wCiAgICAgICAgICAgIGZyb20g"
        "cWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb3B5X3Byb2dyZXNzIGltcG9ydCBjb3B5X3Byb2dyZXNzCiAgICAgICAg"
        "ICAgIGludmVudG9yeT1idWlsZF90cmFuc3BvcnRfaW52ZW50b3J5KGNhbmRpZGF0ZXNbMF0sc291cmNlLG93bmVyKQogICAgICAg"
        "ICAgICBzdGF0ZT1wcml2YXRlX2RpcihzZXNzaW9uLyJoYW5kb2ZmLXByaXZhdGUiLGNyZWF0ZT1UcnVlKQogICAgICAgICAgICBw"
        "cmludChmIkNvcGlhbmRvIGEgb2ZpY2luYSBwYXJhIERvd25sb2FkcyAoe2xlbihpbnZlbnRvcnkpfSBhcnF1aXZvcykuLi4iLGZs"
        "dXNoPVRydWUpCiAgICAgICAgICAgIHByb2dyZXNzPWNvcHlfcHJvZ3Jlc3MoIkNvcGlhbmRvIGEgb2ZpY2luYSIsaW52ZW50b3J5"
        "LG9yZGVyKGludmVudG9yeSkpCiAgICAgICAgICAgIGRlbGl2ZXJ5PXB1Ymxpc2hfY29tcGlsZXJfd29ya3Nob3AoY2FuZGlkYXRl"
        "c1swXSxET1dOTE9BRCxzdGF0ZSxleHBlY3RlZF9zb3VyY2U9c291cmNlLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
        "ICAgICAgICAgICAgICAgZXhwZWN0ZWRfb3duZXI9b3duZXIsZXhwZWN0ZWRfdHJhbnNwb3J0PWludmVudG9yeSxfY2hlY2twb2lu"
        "dD1wcm9ncmVzcykKICAgICAgICAgICAgcmVxdWlyZShQYXRoKGRlbGl2ZXJ5WyJwYXRoIl0pPT10YXJnZXQsIm8gZGVzdGlubyB0"
        "ZW1wb3LDoXJpbyBtdWRvdSIpCiAgICAgICAgICAgIHJlc3VsdCx0YXJnZXQ9c3RhdHVzKERPV05MT0FELG93bmVyKQogICAgICAg"
        "IGlmIHJlc3VsdD09ImNvbXBpbGVfZXJyb3IiOgogICAgICAgICAgICBwcmludCgiTyBKb2lQbGF5IHJlZ2lzdHJvdSBlcnJvIGRl"
        "IGNvbXBpbGHDp8Ojby4gTsOjbyBhbHRlcmVpIG8gam9nbyBpbnN0YWxhZG8uIikKICAgICAgICAgICAgcHJpbnQodGFyZ2V0L0VS"
        "Uk9SKQogICAgICAgIGVsaWYgcmVzdWx0PT0iY29tcGlsZV9vdXRwdXRfdW52ZXJpZmllZCI6CiAgICAgICAgICAgIHByaW50KCJW"
        "ZXJpZmljYW5kbyBhIGNvbXBpbGHDp8OjbyBlIG1vbnRhbmRvIGEgZWRpw6fDo28gaW50ZWdyYWRhIHBhcmEgdGVzdGUuLi4iLGZs"
        "dXNoPVRydWUpCiAgICAgICAgICAgIG91dD1leHBvcnRfbWFudWFsX2NhbmRpZGF0ZShwcm9qZWN0LHNjcmF0Y2gsc2Vzc2lvbixj"
        "YW5kaWRhdGVzWzBdLHRhcmdldCxzb3VyY2Usb3duZXIpCiAgICAgICAgICAgIHJlcXVpcmUob3V0WyJtYW51YWxfdmVyaWZpY2F0"
        "aW9uX29ubHkiXSBhbmQgbm90IG91dFsic3RhYmxlX2luc3RhbGxlZCJdLCJkZXN0aW5vIHByb3RlZ2lkbyBpbmNvcnJldG8iKQog"
        "ICAgICAgICAgICBwcmludCgiRWRpw6fDo28gaW50ZWdyYWRhIHByb250YSBwYXJhIHRlc3RlIG5vIEpvaVBsYXksIGNvbSBzYXZl"
        "IHNlcGFyYWRvOiIpCiAgICAgICAgICAgIHByaW50KG91dFsiZW50cnlwb2ludCJdKQogICAgICAgICAgICBwcmludCgiQWJyYSBl"
        "c3RlIG5vdm8gR2FtZS5leGUgbm8gSm9pUGxheS4gQSBpbnN0YWxhw6fDo28gYW50aWdhIG7Do28gZm9pIGFsdGVyYWRhLiIpCiAg"
        "ICAgICAgZWxzZToKICAgICAgICAgICAgcmVxdWlyZShyZXN1bHQ9PSJvcGVuX2pvaXBsYXkiLCJhIG9maWNpbmEgbsOjbyB0ZXJt"
        "aW5vdSBhIHRyYW5zZmVyw6puY2lhIikKICAgICAgICAgICAgcHJpbnQoIkFicmEgZXN0ZSBHYW1lLmV4ZSB0ZW1wb3LDoXJpbyBu"
        "byBKb2lQbGF5IHBhcmEgY29tcGlsYXI6IikKICAgICAgICAgICAgcHJpbnQodGFyZ2V0LyJHYW1lLmV4ZSIpCgoKaWYgX19uYW1l"
        "X189PSJfX21haW5fXyI6CiAgICBwYXJzZXI9YXJncGFyc2UuQXJndW1lbnRQYXJzZXIoZGVzY3JpcHRpb249IlByZXBhcmHDp8Oj"
        "byBpbnRlZ3JhZGEgTWFwSUQgcGFyYSBUZXJtdXguIikKICAgIHBhcnNlci5hZGRfYXJndW1lbnQoInJldmlzaW9uIikKICAgIHBh"
        "cnNlci5hZGRfYXJndW1lbnQoIi0tYm9vdHN0cmFwLXByb3RvY29sIix0eXBlPWludCkKICAgIHBhcnNlci5hZGRfYXJndW1lbnQo"
        "Ii0tcHJvamVjdC1jYWNoZSIsdHlwZT1QYXRoKQogICAgcGFyc2VyLmFkZF9hcmd1bWVudCgiLS1yZXN1bWUtNDI1OS13b3Jrc2hv"
        "cCIsYWN0aW9uPSJzdG9yZV90cnVlIikKICAgIHBhcnNlci5hZGRfYXJndW1lbnQoIi0tcmVjb3Zlci1qb2lwbGF5LWpzb24iLGFj"
        "dGlvbj0ic3RvcmVfdHJ1ZSIpCiAgICBhcmdzPXBhcnNlci5wYXJzZV9hcmdzKCkKICAgIHRyeToKICAgICAgICBtYWluKGFyZ3Mu"
        "cmV2aXNpb24sYm9vdHN0cmFwX3Byb3RvY29sPWFyZ3MuYm9vdHN0cmFwX3Byb3RvY29sLHByb2plY3RfY2FjaGU9YXJncy5wcm9q"
        "ZWN0X2NhY2hlLAogICAgICAgICAgICAgcmVzdW1lX3ByZXBhcmVkPWFyZ3MucmVzdW1lXzQyNTlfd29ya3Nob3ApCiAgICBleGNl"
        "cHQgKE9TRXJyb3IsVmFsdWVFcnJvcixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5TdWJwcm9jZXNzRXJyb3IpIGFzIGV4YzoKICAg"
        "ICAgICByYWlzZSBTeXN0ZW1FeGl0KCJPZmljaW5hIG7Do28gY29uY2x1w61kYTogIitzdHIoZXhjKSkK"
    ),
    "android_integrated_no_json_session.py": ("506b8930e5e29b66d19cbb00424f49420c0d2883",
        "IiIiQmluZCB0aGUgdjIgcmVjb3ZlcnkgdG8gb25lIHN0b3BwZWQsIGFscmVhZHkgZXhwb3J0ZWQgaW5zdGFsbGVyLW93bmVkIHNl"
        "c3Npb24uIiIiCmltcG9ydCBiYXNlNjQKaW1wb3J0IGpzb24KaW1wb3J0IG9zCgpmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2lu"
        "dGVncmF0ZWRfY29tcGlsZV9oYW5kb2ZmIGltcG9ydCAoCiAgICBESVIsIEhBTkRPRkYsIEpPVVJOQUwsIE5PVF9JTlBVVCwgYWJz"
        "b2x1dGVfZGlyLCBpZGVudGl0eSwgbm9fZW50cnksIHBhcmVudCwKICAgIHByaXZhdGVfbG9jaywgc2VsZWN0ZWRfZmlsZXMsIHN0"
        "YXRlX3JlYWQsIHN5bmNfZGlyLCB2ZXJpZnlfZXhpc3RpbmcsCikKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVk"
        "X2NvbXBpbGVfcmVjZWlwdCBpbXBvcnQgKAogICAgQVJDSElWRSwgRU5HSU5FX1JFUVVFU1QsIEVSUk9SLCBNQVhfUlVCWSwgT1dO"
        "RVIsIFBSRUZJWCwgUkVDRUlQVCwgUkVRVUVTVCwgU09VUkNFLCBTVEFHRSwgY2Fub25pY2FsX2pzb24sIG9ic2VydmUsCiAgICBy"
        "ZWNvcmQsIHJlcXVpcmUsIHZhbGlkYXRlX293bmVyLAopCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9ub19q"
        "c29uX3VwZ3JhZGUgaW1wb3J0IGhhbmRvZmYsIHBsYW4sIHRyYW5zYWN0aW9uX3N0ZXBzCmZyb20gcWEubWFwaWRfbGFiLmFuZHJv"
        "aWRfaW50ZWdyYXRlZF9ub19qc29uX3VwZ3JhZGVfaW8gaW1wb3J0IGFwcGx5LCBtYWtlLCByZWFkX2VxdWFsCgpQUkVQQVJFRCA9"
        "ICJuby1qc29uLXJlY292ZXJ5LXYxLmpzb24iCkxJTUlUID0gNjRfMDAwXzAwMAoKCmRlZiByZWFkX3ByZXBhcmVkKGpvdXJuYWxf"
        "ZmQpOgogICAgcmF3LF8gPSByZWFkX2VxdWFsKGpvdXJuYWxfZmQsUFJFUEFSRUQsTElNSVQpCiAgICBpZiByYXcgaXMgTm9uZToK"
        "ICAgICAgICByZXR1cm4gTm9uZQogICAgZGF0YT1qc29uLmxvYWRzKHJhdykKICAgIHJlcXVpcmUodHlwZShkYXRhKSBpcyBkaWN0"
        "IGFuZCBjYW5vbmljYWxfanNvbihkYXRhKT09cmF3IGFuZCBkYXRhLmtleXMoKT09CiAgICAgICAgICAgIHsic2NoZW1hIiwic291"
        "cmNlX3JlY29yZCIsIm93bmVyIiwiYXJjaGl2ZV9iNjQiLCJmaWxlcyIsImpvdXJuYWwifSwKICAgICAgICAgICAgInByaXZhdGUg"
        "bm8tSlNPTiByZWNvdmVyeSByZWNvcmQgaXMgaW52YWxpZCIpCiAgICByZXF1aXJlKHR5cGUoZGF0YVsic2NoZW1hIl0pIGlzIGlu"
        "dCBhbmQgZGF0YVsic2NoZW1hIl09PTEsCiAgICAgICAgICAgICJ1bnN1cHBvcnRlZCBuby1KU09OIHJlY292ZXJ5IHJlY29yZCIp"
        "CiAgICByZXR1cm4gZGF0YQoKCmRlZiBzYXZlX3ByZXBhcmVkKGpvdXJuYWxfZmQsIHByZXBhcmVkKToKICAgIGJsb2I9Y2Fub25p"
        "Y2FsX2pzb24ocHJlcGFyZWQpCiAgICByZXF1aXJlKGxlbihibG9iKTw9TElNSVQgYW5kIG5vX2VudHJ5KGpvdXJuYWxfZmQsUFJF"
        "UEFSRUQpLAogICAgICAgICAgICAicHJpdmF0ZSBuby1KU09OIHJlY292ZXJ5IHJlY29yZCBpcyBhbHJlYWR5IHByZXNlbnQgb3Ig"
        "dG9vIGxhcmdlIikKICAgIHRtcD1tYWtlKGpvdXJuYWxfZmQsYmxvYikKICAgIHRyeToKICAgICAgICBvcy5yZXBsYWNlKHRtcCxQ"
        "UkVQQVJFRCxzcmNfZGlyX2ZkPWpvdXJuYWxfZmQsZHN0X2Rpcl9mZD1qb3VybmFsX2ZkKQogICAgICAgIHN5bmNfZGlyKGpvdXJu"
        "YWxfZmQpCiAgICBmaW5hbGx5OgogICAgICAgIHRyeToKICAgICAgICAgICAgb3MudW5saW5rKHRtcCxkaXJfZmQ9am91cm5hbF9m"
        "ZCkKICAgICAgICBleGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAgICAgIHBhc3MKICAgIHJlcXVpcmUocmVhZF9lcXVh"
        "bChqb3VybmFsX2ZkLFBSRVBBUkVELExJTUlUKVswXT09YmxvYiwgInByaXZhdGUgcmVjb3ZlcnkgcmVjb3JkIGZhaWxlZCByZWFk"
        "YmFjayIpCgoKZGVmIHNjb3BlZF9pZGVudGl0eShzcmMsIGRvd25sb2FkLCBwdWIpOgogICAgcmV0dXJuIGRpY3Qoc291cmNlPWlk"
        "ZW50aXR5KG9zLmZzdGF0KHNyYykpLGRvd25sb2FkPWlkZW50aXR5KG9zLmZzdGF0KGRvd25sb2FkKSksCiAgICAgICAgICAgICAg"
        "ICB3b3Jrc2hvcD1pZGVudGl0eShvcy5mc3RhdChwdWIpKSkKCgpkZWYgbWFya2VyX2J5dGVzKHB1Yik6CiAgICB3aXRoIHBhcmVu"
        "dChwdWIsSEFORE9GRikgYXMgKGhlcmUsbGVhZik6CiAgICAgICAgcmV0dXJuIHJlYWRfZXF1YWwoaGVyZSxsZWFmLDQwOTYpWzBd"
        "CgoKZGVmIHByaXN0aW5lKHB1Yik6CiAgICBmb3IgcmVsIGluIE5PVF9JTlBVVC17SEFORE9GRn06CiAgICAgICAgcmVxdWlyZShu"
        "b19lbnRyeShwdWIscmVsKSwgIkpvaVBsYXkgYWxyZWFkeSBwcm9kdWNlZCBvdXRwdXQgb3Igd3JvdGUgYSBkaWFnbm9zdGljOiAi"
        "K3JlbCkKCgpkZWYgcmVhcm1fY29uc3VtZWRfcmVxdWVzdChzcmMscHViLG1ldGEpOgogICAgIyBKb2lQbGF5IGNhbiBjb25zdW1l"
        "IHRoaXMgc3RvY2sgY29tcGlsZSB0cmlnZ2VyIGJlZm9yZSB0aGUgcGF0Y2hlZCBNYWluCiAgICAjIHJlYWNoZXMgaXRzIG93biBz"
        "dGFnZSBtYXJrZXIuIEV2ZXJ5IG90aGVyIG9yaWdpbmFsIGZpbGUgbXVzdCBhbHJlYWR5CiAgICAjIGhhdmUgbWF0Y2hlZDsgbmV2"
        "ZXIgY29weSB1bnZlcmlmaWVkIGJ5dGVzIG9yIG92ZXJ3cml0ZSBhbiBleGlzdGluZyBmaWxlLgogICAgcmVxdWlyZShub19lbnRy"
        "eShwdWIsRU5HSU5FX1JFUVVFU1QpLCAiY29tcGlsZSByZXF1ZXN0IGFwcGVhcmVkIGR1cmluZyByZWFybSIpCiAgICByZXF1aXJl"
        "KHR5cGUobWV0YSkgaXMgZGljdCBhbmQgdHlwZShtZXRhLmdldCgic2l6ZSIpKSBpcyBpbnQgYW5kIDA8PW1ldGFbInNpemUiXTw9"
        "MTI4LAogICAgICAgICAgICAiaW52YWxpZCBwcml2YXRlIGNvbXBpbGUgcmVxdWVzdCBsZW5ndGgiKQogICAgcmF3PW9ic2VydmUo"
        "c3JjLEVOR0lORV9SRVFVRVNULG1ldGEsa2VlcD1UcnVlKQogICAgd2l0aCBwYXJlbnQocHViLEVOR0lORV9SRVFVRVNUKSBhcyAo"
        "aGVyZSxsZWFmKToKICAgICAgICBmZD1vcy5vcGVuKGxlYWYsb3MuT19XUk9OTFl8b3MuT19DUkVBVHxvcy5PX0VYQ0x8b3MuT19O"
        "T0ZPTExPVywwbzYwMCxkaXJfZmQ9aGVyZSkKICAgICAgICB3aXRoIG9zLmZkb3BlbihmZCwid2IiKSBhcyBvdXQ6CiAgICAgICAg"
        "ICAgIG91dC53cml0ZShyYXcpCiAgICAgICAgICAgIG91dC5mbHVzaCgpCiAgICAgICAgICAgIG9zLmZzeW5jKG91dC5maWxlbm8o"
        "KSkKICAgICAgICBzeW5jX2RpcihoZXJlLHNoYXJlZD1UcnVlKQogICAgdmVyaWZ5X2V4aXN0aW5nKHB1YixFTkdJTkVfUkVRVUVT"
        "VCxtZXRhKQoKCmRlZiBtaWdyYXRlKHByaXZhdGVfc3RhZ2UsIGRvd25sb2FkX2Rpciwgam91cm5hbF9wYXJlbnQsICosCiAgICAg"
        "ICAgICAgIHNvdXJjZSwgb3duZXIsIG9yaWdpbmFsLCBvcmRpbmFyeSwgY2hlY2twb2ludD1Ob25lKToKICAgICIiIlJlY29uY2ls"
        "ZSB0aGUgb2xkIGFyY2hpdmUgYW5kIGV4YWN0IGludmVudG9yeSB1bmRlciB0aGUgb3JpZ2luYWwgdHJhbnNmZXIgbGVhc2UuCgog"
        "ICAgVGhlIGxhdW5jaGVyIG11c3QgaGF2ZSB2ZXJpZmllZCB0aGUgcHJpdmF0ZSBhY3RpdmUtc2Vzc2lvbiBsZWFzZSBhbmQgaG9s"
        "ZAogICAgdGhlIHdvcmtzaG9wIGxvY2suIE5vIHB1YmxpYyBmb2xkZXJzIGFyZSBjcmVhdGVkLCBzZWFyY2hlZCBvciBjb3BpZWQg"
        "aGVyZS4KICAgIFJldHVybiBGYWxzZSBvbiBhIHBlcnNpc3RlZCBmaW5pc2hlZCBtaWdyYXRpb24sIGluY2x1ZGluZyBhZnRlciBj"
        "b21waWxhdGlvbi4KICAgICIiIgogICAgdmFsaWRhdGVfb3duZXIoc291cmNlLG93bmVyKQogICAgcmVxdWlyZShvd25lclsic2No"
        "ZW1hIl09PTIgYW5kIHByaXZhdGVfc3RhZ2UubmFtZT09UFJFRklYK293bmVyWyJub25jZSJdIGFuZAogICAgICAgICAgICBkb3du"
        "bG9hZF9kaXIubmFtZT09IkRvd25sb2FkIiwgIm5vdCB0aGUgYWxyZWFkeSBjb3BpZWQgdjIgY29tcGlsZXIiKQogICAgd2l0aCBh"
        "YnNvbHV0ZV9kaXIocHJpdmF0ZV9zdGFnZSkgYXMgc3JjLCBhYnNvbHV0ZV9kaXIoZG93bmxvYWRfZGlyKSBhcyBkb3dubG9hZCwg"
        "XAogICAgICAgICAgICBwcml2YXRlX2xvY2soam91cm5hbF9wYXJlbnQsb3duZXJbIm5vbmNlIl0pIGFzIGpvdXJuYWxfZmQ6CiAg"
        "ICAgICAgcHViPW9zLm9wZW4ocHJpdmF0ZV9zdGFnZS5uYW1lLERJUixkaXJfZmQ9ZG93bmxvYWQpCiAgICAgICAgdHJ5OgogICAg"
        "ICAgICAgICBpZHM9c2NvcGVkX2lkZW50aXR5KHNyYyxkb3dubG9hZCxwdWIpCiAgICAgICAgICAgIHJlcXVpcmUobGVuKHt0dXBs"
        "ZSh2KSBmb3IgdiBpbiBpZHMudmFsdWVzKCl9KT09MywicmVjb3Zlcnkgc2NvcGVzIGFsaWFzIikKICAgICAgICAgICAgcmVxdWly"
        "ZShvYnNlcnZlKHNyYyxTT1VSQ0UscmVjb3JkKGNhbm9uaWNhbF9qc29uKHNvdXJjZSkpLGtlZXA9VHJ1ZSk9PWNhbm9uaWNhbF9q"
        "c29uKHNvdXJjZSksCiAgICAgICAgICAgICAgICAgICAgInJlY292ZXJ5IHNvdXJjZSByZWNvcmQgZGlmZmVycyIpCiAgICAgICAg"
        "ICAgIGN1cnJlbnQ9c3RhdGVfcmVhZChqb3VybmFsX2ZkKQogICAgICAgICAgICBzYXZlZD1yZWFkX3ByZXBhcmVkKGpvdXJuYWxf"
        "ZmQpCiAgICAgICAgICAgIGZpcnN0PXNhdmVkIGlzIE5vbmUKICAgICAgICAgICAgaWYgZmlyc3Q6CiAgICAgICAgICAgICAgICBw"
        "cmlzdGluZShwdWIpCiAgICAgICAgICAgICAgICByZXF1aXJlKHR5cGUoY3VycmVudCkgaXMgZGljdCBhbmQgYWxsKGN1cnJlbnQu"
        "Z2V0KGspPT12IGZvciBrLHYgaW4gaWRzLml0ZW1zKCkpLAogICAgICAgICAgICAgICAgICAgICAgICAib2xkIHRyYW5zZmVyIGpv"
        "dXJuYWwgZG9lcyBub3Qgb3duIHRoZXNlIHRocmVlIGRpcmVjdG9yaWVzIikKICAgICAgICAgICAgICAgIGJlZm9yZT1zZWxlY3Rl"
        "ZF9maWxlcyhzcmMsc291cmNlLG93bmVyKQogICAgICAgICAgICAgICAgYXJjaGl2ZWQ9b2JzZXJ2ZShzcmMsQVJDSElWRSxvd25l"
        "clsiY29tcGlsZXIiXSxrZWVwPVRydWUpCiAgICAgICAgICAgICAgICBzYXZlZD1kaWN0KHNjaGVtYT0xLHNvdXJjZV9yZWNvcmQ9"
        "cmVjb3JkKGNhbm9uaWNhbF9qc29uKHNvdXJjZSkpLG93bmVyPW93bmVyLAogICAgICAgICAgICAgICAgICAgICAgICAgICBhcmNo"
        "aXZlX2I2ND1iYXNlNjQuYjY0ZW5jb2RlKGFyY2hpdmVkKS5kZWNvZGUoImFzY2lpIiksZmlsZXM9YmVmb3JlLGpvdXJuYWw9Y3Vy"
        "cmVudCkKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIHJlcXVpcmUoc2F2ZWRbInNvdXJjZV9yZWNvcmQiXT09cmVj"
        "b3JkKGNhbm9uaWNhbF9qc29uKHNvdXJjZSkpIGFuZAogICAgICAgICAgICAgICAgICAgICAgICB0eXBlKHNhdmVkWyJqb3VybmFs"
        "Il0pIGlzIGRpY3QgYW5kIGFsbChzYXZlZFsiam91cm5hbCJdLmdldChrKT09diBmb3Igayx2IGluIGlkcy5pdGVtcygpKSwKICAg"
        "ICAgICAgICAgICAgICAgICAgICAgInN0b3JlZCByZWNvdmVyeSBwbGFuIGJlbG9uZ3MgdG8gYSBkaWZmZXJlbnQgd29ya3Nob3Ai"
        "KQogICAgICAgICAgICAgICAgcmVxdWlyZSh0eXBlKHNhdmVkWyJhcmNoaXZlX2I2NCJdKSBpcyBzdHIgYW5kIGxlbihzYXZlZFsi"
        "YXJjaGl2ZV9iNjQiXSk8PShNQVhfUlVCWSsyKS8vMyo0LAogICAgICAgICAgICAgICAgICAgICAgICAic3RvcmVkIGNvbXBpbGVy"
        "IGFyY2hpdmUgZXhjZWVkcyBsaW1pdCIpCiAgICAgICAgICAgICAgICBhcmNoaXZlZD1iYXNlNjQuYjY0ZGVjb2RlKHNhdmVkWyJh"
        "cmNoaXZlX2I2NCJdLHZhbGlkYXRlPVRydWUpCiAgICAgICAgICAgIGJlZm9yZT1zYXZlZFsiZmlsZXMiXQogICAgICAgICAgICBv"
        "bGQ9c2F2ZWRbIm93bmVyIl0KICAgICAgICAgICAgbmV3PXBsYW4oc291cmNlLG9sZCxiZWZvcmUsc2F2ZWRbImpvdXJuYWwiXSxv"
        "cmlnaW5hbCxvcmRpbmFyeSxhcmNoaXZlZCwKICAgICAgICAgICAgICAgICAgICAgbWFya2VyX2J5dGVzKHB1YikgaWYgZmlyc3Qg"
        "ZWxzZSBoYW5kb2ZmKG9sZCxiZWZvcmUpKQogICAgICAgICAgICByZXF1aXJlKG93bmVyIGluIChvbGQsbmV3Lm93bmVyKSwgImxh"
        "dW5jaGVyIHJlYWQgYSBkaWZmZXJlbnQgY29tcGlsZXIgb3duZXIiKQogICAgICAgICAgICBzdGVwcz10cmFuc2FjdGlvbl9zdGVw"
        "cyhuZXcsc2F2ZWRbImpvdXJuYWwiXSwob3duZXJbIm5vbmNlIl0rIiwiK293bmVyWyJzY29wZV9kaWdlc3QiXSkuZW5jb2RlKCJh"
        "c2NpaSIpKQogICAgICAgICAgICBpZiBmaXJzdDoKICAgICAgICAgICAgICAgIG1pc3NpbmdfdHJpZ2dlcj1ub19lbnRyeShwdWIs"
        "RU5HSU5FX1JFUVVFU1QpCiAgICAgICAgICAgICAgICBmb3IgcmVsLG1ldGEgaW4gYmVmb3JlLml0ZW1zKCk6CiAgICAgICAgICAg"
        "ICAgICAgICAgaWYgbm90IChtaXNzaW5nX3RyaWdnZXIgYW5kIHJlbD09RU5HSU5FX1JFUVVFU1QpOgogICAgICAgICAgICAgICAg"
        "ICAgICAgICB2ZXJpZnlfZXhpc3RpbmcocHViLHJlbCxtZXRhKQogICAgICAgICAgICAgICAgaWYgbWlzc2luZ190cmlnZ2VyOgog"
        "ICAgICAgICAgICAgICAgICAgIHJlYXJtX2NvbnN1bWVkX3JlcXVlc3Qoc3JjLHB1YixiZWZvcmVbRU5HSU5FX1JFUVVFU1RdKQog"
        "ICAgICAgICAgICAgICAgIyBEdXJhYmxlIGJlZm9yZSBieXRlcyBhcmUgcmVxdWlyZWQgZm9yIHJlZ2VuZXJhdGlvbiBhZnRlciBh"
        "bnkgaW50ZXJydXB0aW9uLgogICAgICAgICAgICAgICAgc2F2ZV9wcmVwYXJlZChqb3VybmFsX2ZkLHNhdmVkKQogICAgICAgICAg"
        "ICBlbHNlOgogICAgICAgICAgICAgICAgd2l0aCBwYXJlbnQocHViLFJFUVVFU1QpIGFzIChoZXJlLGxlYWYpOgogICAgICAgICAg"
        "ICAgICAgICAgIHJlcXVlc3Q9cmVhZF9lcXVhbChoZXJlLGxlYWYsMTI4KVswXQogICAgICAgICAgICAgICAgaWYgKG93bmVyPT1u"
        "ZXcub3duZXIgYW5kIGN1cnJlbnQ9PWRpY3Qoc2F2ZWRbImpvdXJuYWwiXSxpbnZlbnRvcnk9bmV3LmludmVudG9yeV9zaGEyNTYp"
        "CiAgICAgICAgICAgICAgICAgICAgICAgIGFuZCByZXF1ZXN0PT1zdGVwc1stMV1bMV0uYWZ0ZXIgYW5kIG1hcmtlcl9ieXRlcyhw"
        "dWIpPT1uZXcucmVwbGFjZW1lbnRzWy0xXS5hZnRlcik6CiAgICAgICAgICAgICAgICAgICAgIyBPbmNlIEpvaVBsYXkgaGFzIHJ1"
        "biwgaXQgbWF5IGxlZ2l0aW1hdGVseSBjb25zdW1lIHJlcXVlc3Qgb3Igd3JpdGUKICAgICAgICAgICAgICAgICAgICAjIG91dHB1"
        "dHM7IHRoZSBub3JtYWwgZXhwb3J0IHBhdGggd2lsbCBpbmRlcGVuZGVudGx5IHZlcmlmeSByZWNlaXB0cy4KICAgICAgICAgICAg"
        "ICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICAgICAgICAgIGlmIG93bmVyPT1uZXcub3duZXIgYW5kIGN1cnJlbnQ9PWRpY3Qo"
        "c2F2ZWRbImpvdXJuYWwiXSxpbnZlbnRvcnk9bmV3LmludmVudG9yeV9zaGEyNTYpOgogICAgICAgICAgICAgICAgICAgIGlmICht"
        "YXJrZXJfYnl0ZXMocHViKT09bmV3LnJlcGxhY2VtZW50c1stMV0uYWZ0ZXIgYW5kCiAgICAgICAgICAgICAgICAgICAgICAgICAg"
        "ICBhbnkobm90IG5vX2VudHJ5KHB1YixwKSBmb3IgcCBpbiAoUkVDRUlQVCxFUlJPUixTVEFHRSkpKToKICAgICAgICAgICAgICAg"
        "ICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgICAgICAgICBwcmlzdGluZShwdWIpCgogICAgICAgICAgICBkZWYgZmluYWxf"
        "Y2hlY2soKToKICAgICAgICAgICAgICAgIHN0PW9zLnN0YXQocHJpdmF0ZV9zdGFnZS5uYW1lLGRpcl9mZD1kb3dubG9hZCxmb2xs"
        "b3dfc3ltbGlua3M9RmFsc2UpCiAgICAgICAgICAgICAgICByZXF1aXJlKGlkZW50aXR5KHN0KT09aWRzWyJ3b3Jrc2hvcCJdLCAi"
        "cHVibGljIHdvcmtzaG9wIHBhdGggd2FzIHJlcGxhY2VkIikKICAgICAgICAgICAgICAgIHJlcXVpcmUoc2VsZWN0ZWRfZmlsZXMo"
        "c3JjLHNvdXJjZSxuZXcub3duZXIpPT1uZXcuZmlsZXMsICJyZWNvdmVyZWQgcHJpdmF0ZSBpbnZlbnRvcnkgZGlmZmVycyIpCiAg"
        "ICAgICAgICAgICAgICBmb3IgcmVsLG1ldGEgaW4gbmV3LmZpbGVzLml0ZW1zKCk6CiAgICAgICAgICAgICAgICAgICAgaWYgcmVs"
        "IT1SRVFVRVNUOgogICAgICAgICAgICAgICAgICAgICAgICB2ZXJpZnlfZXhpc3RpbmcocHViLHJlbCxtZXRhKQogICAgICAgICAg"
        "ICAgICAgcmVxdWlyZShtYXJrZXJfYnl0ZXMocHViKT09bmV3LnJlcGxhY2VtZW50c1stMV0uYWZ0ZXIsICJyZWNvdmVyZWQgcHVi"
        "bGljIG1hcmtlciBkaWZmZXJzIikKCiAgICAgICAgICAgIGFwcGx5KHsicHJpdmF0ZSI6c3JjLCJwdWJsaWMiOnB1Yiwiam91cm5h"
        "bCI6am91cm5hbF9mZH0sc3RlcHMsCiAgICAgICAgICAgICAgICAgIGJlZm9yZV9yZXN1bWU9ZmluYWxfY2hlY2ssY2hlY2twb2lu"
        "dD1jaGVja3BvaW50KQogICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgIG9zLmNsb3Nl"
        "KHB1YikK"
    ),
    "android_integrated_compile_boundary.py": ("01b5e1c65af81b37432f5248556d86f1a30edd52",
        "IiIiSXNvbGF0ZWQgSm9pUGxheSBjb21waWxlLWVudHJ5IHJlbmRlcmVyLCBubyBlbXVsYXRvciBieSBpdHNlbGYuCgpUaGUgbm9y"
        "bWFsIGFyY2hpdmUgaXMgbmV2ZXIgcmVwbGFjZWQgaGVyZS4gVGhlIGZ1dHVyZSBpbnN0YWxsZXIgb3ducyBib3RoIHRoZQpkaXNw"
        "b3NhYmxlIGNvbXBpbGUgZGlyZWN0b3J5IGFuZCB0aGUgdHJhbnNmZXIgYmFjayB0byB0aGUgZmluYWwgaW5zdGFsbGF0aW9uLgoi"
        "IiIKZnJvbSBoYXNobGliIGltcG9ydCBzaGEyNTYKaW1wb3J0IHJlCmltcG9ydCB6bGliCgpmcm9tIHNjcmlwdHMuYW5kcm9pZC5l"
        "YXJseV9pbnB1dCBpbXBvcnQgdmVyaWZ5CmZyb20gc2NyaXB0cy5tYXBpZF93aW5kb3dzIGltcG9ydCBydW50aW1lX3ByZXBhcmUK"
        "ZnJvbSBzY3JpcHRzLm9mZmljaWFsX3J1bGVzLnByZXBhcmVfcmVzdG9yZSBpbXBvcnQgTWFyc2hhbCwgUnVieVN0cmluZywgZHVt"
        "cApmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2ludGVncmF0ZWRfc2NyaXB0X2JyaWRnZSBpbXBvcnQgZW50cmllcwoKUkVRVUVT"
        "VCA9ICJEYXRhL2JsdWUtbWFwaWQtYW5kcm9pZC1pbnRlZ3JhdGVkLWJ1aWxkLXJlcXVlc3QudHh0IgpSRUNFSVBUID0gIkRhdGEv"
        "Ymx1ZS1tYXBpZC1hbmRyb2lkLWludGVncmF0ZWQtY29tcGlsZWQudHh0IgpFUlJPUiA9ICJEYXRhL2JsdWUtbWFwaWQtYW5kcm9p"
        "ZC1pbnRlZ3JhdGVkLWNvbXBpbGUtZXJyb3IudHh0IgpTVEFHRSA9ICJEYXRhL2JsdWUtbWFwaWQtYW5kcm9pZC1pbnRlZ3JhdGVk"
        "LWNvbXBpbGUtc3RhZ2UudHh0IgpQUkVGSVggPSAiQmx1ZU1hcElELUFuZHJvaWQtQ29tcGlsZS0iCgoKZGVmIHJlcGxhY2Vfb25j"
        "ZShzLCBvbGQsIG5ldyk6CiAgICBpZiBzLmNvdW50KG9sZCkhPTE6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiY29tcGlsZSBl"
        "bnRyeSBkb2VzIG5vdCBtYXRjaCB0aGUgcGlubmVkIGJvdW5kYXJ5IikKICAgIHJldHVybiBzLnJlcGxhY2Uob2xkLG5ldykKCgpP"
        "VVRQVVRTID0gIkRhdGEvYmx1ZS1tYXBpZC1hbmRyb2lkLWludGVncmF0ZWQtY29tcGlsZS1vdXRwdXRzLmpzb24iCkNPTVBJTEVE"
        "X0ZJTEVTID0gKCJEYXRhL1BsdWdpblNjcmlwdHMucnhkYXRhIiwgIkRhdGEvbWFwX21ldGFkYXRhLmRhdCIsICJEYXRhL21hcF9j"
        "b25uZWN0aW9ucy5kYXQiKQoKCmRlZiBvdXRwdXRfcnVieShub25jZSwgZGlnZXN0KToKICAgICIiIkNhcHR1cmUgZXhhY3QgcmVz"
        "dWx0aW5nIGJ5dGVzLCBiZWZvcmUgdGhlIGZpbmFsIGNvbXBpbGVyIHJlY2VpcHQgZXhpc3RzLiIiIgogICAgaWYgbm90IHJlLmZ1"
        "bGxtYXRjaChyIlthLWYwLTldezMyfSIsbm9uY2UpIG9yIG5vdCByZS5mdWxsbWF0Y2gociJbYS1mMC05XXs2NH0iLGRpZ2VzdCk6"
        "CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiaW52YWxpZCBleGFjdCBjb21waWxlIHRva2VuIikKICAgIHBhdGhzID0gIiwgIi5q"
        "b2luKCciJytwYXRoKyciJyBmb3IgcGF0aCBpbiBDT01QSUxFRF9GSUxFUykKICAgIHJldHVybiBmJycnICAgICAgcmVxdWlyZSAi"
        "ZGlnZXN0IgogICAgICByZXF1aXJlICJqc29uIgogICAgICBhbmRyb2lkX291dHB1dHMgPSBbe3BhdGhzfV0uc29ydC50b19oIGRv"
        "IHxuYW1lfAogICAgICAgIHJhaXNlICJjb21waWxlZCBvdXRwdXQgaXMgYWJzZW50IG9yIGluZGlyZWN0OiAje3tuYW1lfX0iIHVu"
        "bGVzcyBGaWxlLmZpbGU/KG5hbWUpICYmICFGaWxlLnN5bWxpbms/KG5hbWUpCiAgICAgICAgc2l6ZSA9IEZpbGUuc2l6ZShuYW1l"
        "KQogICAgICAgIHJhaXNlICJjb21waWxlZCBvdXRwdXQgc2l6ZSBpcyBvdXRzaWRlIGl0cyBhbGxvd2VkIHJhbmdlOiAje3tuYW1l"
        "fX0iIHVubGVzcyBzaXplID49IDIgJiYgc2l6ZSA8PSAxMjggKiAxMDI0ICogMTAyNAogICAgICAgIFtuYW1lLCB7eyJzaGEyNTYi"
        "PT5EaWdlc3Q6OlNIQTI1Ni5maWxlKG5hbWUpLmhleGRpZ2VzdCwic2l6ZSI9PnNpemV9fV0KICAgICAgZW5kCiAgICAgIGFuZHJv"
        "aWRfcmVjZWlwdCA9IHt7ImNvdW50cyI9PmNvdW50cywiZmlsZXMiPT5hbmRyb2lkX291dHB1dHMsIm5vbmNlIj0+Intub25jZX0i"
        "LCJzY2hlbWEiPT4xLCJzY29wZV9kaWdlc3QiPT4ie2RpZ2VzdH0ifX0KICAgICAgRmlsZS5vcGVuKCJ7T1VUUFVUU30iLCAid2J4"
        "Iikge3sgfGlvfCBpby53cml0ZShKU09OLmdlbmVyYXRlKGFuZHJvaWRfcmVjZWlwdCxhc2NpaV9vbmx5OiB0cnVlKSsiXFxuIik7"
        "IGlvLmZsdXNoOyBpby5mc3luYyB9fQonJycKCgpkZWYgaGFuZG9mZl9ydWJ5KG5vbmNlLCBzY29wZSk6CiAgICAiIiJWYWxpZGF0"
        "ZSBvbmx5IHRoZSBjYW5vbmljYWwgZml2ZS1maWVsZCB0cmFuc3BvcnQgZW52ZWxvcGUsIHdpdGhvdXQgUnVieSBKU09OLiIiIgog"
        "ICAgaWYgbm90IHJlLmZ1bGxtYXRjaChyIlthLWYwLTldezMyfSIsIG5vbmNlKSBvciBub3QgcmUuZnVsbG1hdGNoKHIiW2EtZjAt"
        "OV17NjR9Iiwgc2NvcGUpOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoImludmFsaWQgZXhhY3QgaGFuZG9mZiB0b2tlbiIpCiAg"
        "ICByZXR1cm4gKAogICAgICAgICcgICAgYW5kcm9pZF9tYXBpZF92ZXJpZmllZF9oYW5kb2ZmID0gYmVnaW5cbicKICAgICAgICAn"
        "ICAgICAgcGF0aCA9ICJEYXRhL2JsdWUtbWFwaWQtYW5kcm9pZC1pbnRlZ3JhdGVkLWhhbmRvZmYuanNvbiJcbicKICAgICAgICAn"
        "ICAgICAgcmF3ID0gRmlsZS5maWxlPyhwYXRoKSAmJiAhRmlsZS5zeW1saW5rPyhwYXRoKSA/IEZpbGUuYmlucmVhZChwYXRoLCA1"
        "MTMpIDogbmlsXG4nCiAgICAgICAgJyAgICAgIHNoYXBlID0gL1xcQVxceyJmaWxlX2NvdW50IjooWzEtOV1bMC05XXszLDR9KSwi"
        "bm9uY2UiOiInICsgbm9uY2UgKwogICAgICAgICciLCJzY2hlbWEiOjEsInNjb3BlX2RpZ2VzdCI6IicgKyBzY29wZSArICciLCJ0"
        "cmFuc3BvcnRfc2hhMjU2IjoiWzAtOWEtZl17NjR9IlxcfVxcblxcei9uXG4nCiAgICAgICAgJyAgICAgIG1hdGNoZWQgPSByYXcg"
        "JiYgcmF3LmJ5dGVzaXplIDw9IDUxMiA/IHNoYXBlLm1hdGNoKHJhdykgOiBuaWxcbicKICAgICAgICAnICAgICAgIW1hdGNoZWQu"
        "bmlsPyAmJiBtYXRjaGVkWzFdLnRvX2kuYmV0d2Vlbj8oMTAxOSwgNjU1MzYpXG4nCiAgICAgICAgJyAgICByZXNjdWUgU3lzdGVt"
        "Q2FsbEVycm9yXG4nCiAgICAgICAgJyAgICAgIGZhbHNlXG4nCiAgICAgICAgJyAgICBlbmRcbicKICAgICkKCgpkZWYgcmVuZGVy"
        "KGFyY2hpdmUsIGlkcywgc2NvcGVfZGlnZXN0LCBub25jZSwgKiwgYmVmb3JlX291dHB1dHM9Tm9uZSk6CiAgICAiIiJSZXR1cm4g"
        "dGhlIGNvbXBpbGVyIGFyY2hpdmUgYW5kIGV4YWN0IGNvbnRlbnQgb2YgdGhlIHBlbmRpbmcgcmVxdWVzdC4iIiIKICAgIGlmIG5v"
        "dCBpc2luc3RhbmNlKG5vbmNlLHN0cikgb3Igbm90IHJlLmZ1bGxtYXRjaChyIlthLWYwLTldezMyfSIsbm9uY2UpOgogICAgICAg"
        "IHJhaXNlIFZhbHVlRXJyb3IoImludmFsaWQgZGlzcG9zYWJsZSBjb21waWxlIHRva2VuIikKICAgIGlmIG5vdCBpc2luc3RhbmNl"
        "KHNjb3BlX2RpZ2VzdCxzdHIpIG9yIG5vdCByZS5mdWxsbWF0Y2gociJbYS1mMC05XXs2NH0iLHNjb3BlX2RpZ2VzdCk6CiAgICAg"
        "ICAgcmFpc2UgVmFsdWVFcnJvcigiaW52YWxpZCBleHBlY3RlZCBzb3VyY2UgZGlnZXN0IikKICAgIHZlcmlmeShhcmNoaXZlKQog"
        "ICAgd29yaz1ydW50aW1lX3ByZXBhcmUuaW5qZWN0KGFyY2hpdmUsbm9uY2UscGh5c2ljYWxfaWRzPWlkcykKICAgIHI9TWFyc2hh"
        "bCh3b3JrKQogICAgc2NyaXB0cz1yLnJlYWQoKQogICAgbWFpbnM9W3ggZm9yIHggaW4gc2NyaXB0cyBpZiB4WzFdPT1iIk1haW4i"
        "XQogICAgaWYgbGVuKG1haW5zKSE9MSBvciByLmkhPWxlbih3b3JrKToKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCJtaXNzaW5n"
        "IGV4YWN0IGNvbXBpbGUgYXJjaGl2ZSIpCiAgICByb3c9bWFpbnNbMF0KICAgIG9yaWdpbmFsPXpsaWIuZGVjb21wcmVzcyhyb3db"
        "Ml0pLmRlY29kZSgidXRmLTgiKQogICAgdG9rZW49bm9uY2UrIiwiK3Njb3BlX2RpZ2VzdAogICAgZm9sZGVyPVBSRUZJWCtub25j"
        "ZQogICAgZ3VhcmQ9KGYnRmlsZS5maWxlPygie1JFUVVFU1R9IikgJiYgRmlsZS5iaW5yZWFkKCJ7UkVRVUVTVH0iKSA9PSAie3Rv"
        "a2VufSIgJiYgJwogICAgICAgICAgIGYnRmlsZS5iYXNlbmFtZShEaXIucHdkKSA9PSAie2ZvbGRlcn0iJykKICAgIGd1YXJkICs9"
        "ICcgJiYgYW5kcm9pZF9tYXBpZF92ZXJpZmllZF9oYW5kb2ZmJwogICAgaGFuZG9mZl9zZXR1cD1oYW5kb2ZmX3J1Ynkobm9uY2Us"
        "IHNjb3BlX2RpZ2VzdCkKICAgIGVhcmx5PSIgICAgRmlsZS5iaW53cml0ZSgiK2NocigzNCkrcnVudGltZV9wcmVwYXJlLlNUQUdF"
        "K2NocigzNCkrIiwgIitjaHIoMzQpKyJwbHVnaW5zIitjaHIoMzQpKyIpIgogICAgaG9vaz0oCiAgICAgICAgJyAgICAjIE1PQklM"
        "RV9NQVBJRF9JU09MQVRFRF9DT01QSUxFXG4nCiAgICAgICAgZicgICAgcmFpc2UgIkFicmEgbyBHYW1lLmV4ZSB0ZW1wb3Jhcmlv"
        "IGluZGljYWRvIHBlbG8gYXR1YWxpemFkb3IgQW5kcm9pZCIgdW5sZXNzIHtndWFyZH1cbicKICAgICAgICAnICAgICRERUJVRyA9"
        "IHRydWVcbicKICAgICAgICAnICAgIFBsdWdpbk1hbmFnZXIuZGVmaW5lX3NpbmdsZXRvbl9tZXRob2QoOnBsdWdpbkVycm9yTXNn"
        "KSBkbyB8cGx1Z2luLCBzY3JpcHR8XG4nCiAgICAgICAgJyAgICAgIGVycm9yID0gJCFcbicKICAgICAgICBmJyAgICAgIEZpbGUu"
        "Ymlud3JpdGUoIntFUlJPUn0iLCBbZXJyb3IuY2xhc3MsIGVycm9yLm1lc3NhZ2UsIHBsdWdpbiwgc2NyaXB0LCAqQXJyYXkoZXJy"
        "b3IuYmFja3RyYWNlKS5maXJzdCgyMCldLmpvaW4oIlxcbiIpKVxuJwogICAgICAgICcgICAgICBleGl0ISAxXG4nCiAgICAgICAg"
        "JyAgICBlbmRcbicKICAgICkKICAgIHN0ZXA9cmVwbGFjZV9vbmNlKG9yaWdpbmFsLGVhcmx5LGhhbmRvZmZfc2V0dXAraG9vaytl"
        "YXJseSkKICAgIHN0ZXA9cmVwbGFjZV9vbmNlKHN0ZXAsZidFTlZbIkJMVUVfTUFQSURfU0VUVVBfTk9OQ0UiXSA9PSAie25vbmNl"
        "fSInLGd1YXJkKQogICAgc3RlcD1yZXBsYWNlX29uY2Uoc3RlcCxmJ0ZpbGUuYmlud3JpdGUoIntydW50aW1lX3ByZXBhcmUuUkVD"
        "RUlQVH0iLCAie25vbmNlfSwiICsgY291bnRzLmpvaW4oIiwiKSknLAogICAgICAgICAgICAgICAgICAgICBmJ0ZpbGUub3Blbigi"
        "e1JFQ0VJUFR9IiwgIndieCIpIHt7IHxpb3wgaW8ud3JpdGUoInt0b2tlbn0sIiArIGNvdW50cy5qb2luKCIsIikpIH19JykKICAg"
        "IHByb29mX2xpbmU9ZicgICAgICBGaWxlLm9wZW4oIntSRUNFSVBUfSIsICJ3YngiKSB7eyB8aW98IGlvLndyaXRlKCJ7dG9rZW59"
        "LCIgKyBjb3VudHMuam9pbigiLCIpKSB9fScKICAgIGlmIGJlZm9yZV9vdXRwdXRzIGlzIE5vbmU6CiAgICAgICAgZW1pdHRlciA9"
        "IG91dHB1dF9ydWJ5KG5vbmNlLCBzY29wZV9kaWdlc3QpCiAgICBlbHNlOgogICAgICAgIGZyb20gcWEubWFwaWRfbGFiLmFuZHJv"
        "aWRfY29tcGlsZXJfb3V0cHV0X3JlY2VpcHQgaW1wb3J0IHJlbmRlcl9vdXRwdXRfYXR0ZXN0YXRpb24KICAgICAgICBlbWl0dGVy"
        "ID0gcmVuZGVyX291dHB1dF9hdHRlc3RhdGlvbihub25jZSwgc2NvcGVfZGlnZXN0LCBiZWZvcmVfb3V0cHV0cykKICAgIHN0ZXA9"
        "cmVwbGFjZV9vbmNlKHN0ZXAscHJvb2ZfbGluZSxlbWl0dGVyK3Byb29mX2xpbmUpCiAgICBzdGVwPXN0ZXAucmVwbGFjZShydW50"
        "aW1lX3ByZXBhcmUuRVJST1IsRVJST1IpLnJlcGxhY2UocnVudGltZV9wcmVwYXJlLlNUQUdFLFNUQUdFKQogICAgaWYgIkJMVUVf"
        "TUFQSURfU0VUVVBfTk9OQ0UiIGluIHN0ZXAgb3IgcnVudGltZV9wcmVwYXJlLlJFQ0VJUFQgaW4gc3RlcDoKICAgICAgICByYWlz"
        "ZSBWYWx1ZUVycm9yKCJXaW5kb3dzLW9ubHkgcmVjZWlwdCBsZWFrZWQgaW50byBBbmRyb2lkIGNvbXBpbGUgc291cmNlIikKICAg"
        "IHJvd1syXT1SdWJ5U3RyaW5nKHpsaWIuY29tcHJlc3Moc3RlcC5lbmNvZGUoInV0Zi04IikpKQogICAgcmVzdWx0PWIiXHgwNFx4"
        "MDgiK2R1bXAoc2NyaXB0cykKICAgIHZlcmlmeShyZXN1bHQpCiAgICBiZWZvcmUsIGFmdGVyPWVudHJpZXMoYXJjaGl2ZSksZW50"
        "cmllcyhyZXN1bHQpCiAgICBpZiBsZW4oYmVmb3JlKSE9bGVuKGFmdGVyKSBvciBbYVsxXSBmb3IgYSxiIGluIHppcChiZWZvcmUs"
        "YWZ0ZXIpIGlmIGEhPWJdIT1bYiJNYWluIl06CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigiY29tcGlsZSBzdGFnaW5nIGNoYW5n"
        "ZWQgYSBub24tTWFpbiBzY3JpcHQiKQogICAgaWYgc3RlcC5jb3VudChndWFyZCkhPTIgb3Igc3RlcC5jb3VudChmJyJ7UkVDRUlQ"
        "VH0iJykhPTE6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigicmVjZWlwdCBjYW4gZXNjYXBlIHZhbGlkYXRlZCBjb21waWxlIHN0"
        "YWdlIikKICAgIHJldHVybiByZXN1bHQsdG9rZW4uZW5jb2RlKCJhc2NpaSIpLGZvbGRlcgo="
    ),
    "android_compiler_output_receipt.py": ("0d9d88de5ef1ec9c2aded22c3be093c45272e69f",
        "IiIiRXhhY3QgdjIgZGV0YWNoZWQgY29tcGlsZXItb3V0cHV0IGNvbnRyYWN0OyBwcm92ZW5hbmNlIHJlbWFpbnMgZXh0ZXJuYWwu"
        "CgpFbWJlZCByZW5kZXJfb3V0cHV0X2F0dGVzdGF0aW9uJ3MgUnVieSBvbmx5IGluIHRoZSBndWFyZGVkIEFuZHJvaWQgY29tcGls"
        "ZXIncwphY3RpdmUgc3VjY2VzcyBwYXRoLCBqdXN0IGJlZm9yZSB0aGUgc2VwYXJhdGUgcGxhaW4gY29tcGxldGlvbiBtYXJrZXIu"
        "IFRoZQpjYWxsZXIgaW5kZXBlbmRlbnRseSBvd25zIHRoZSBpbW11dGFibGUgYmVmb3JlIGludmVudG9yeTsgbmV2ZXIgbWludCBp"
        "dCBmcm9tCmFuIGFscmVhZHktY29tcGlsZWQgc2VsZWN0ZWQgd29ya3Nob3AuIE5vIG5vcm1hbCBsYXVuY2hlciwgcHVibGljYXRp"
        "b24sIG1hcHMsCnNoYXJlZCBmaWxlcywgcGVyc29uYWwgcHJvZmlsZXMgb3Igc2F2ZSBwYXRocyBhcmUgYXV0aG9yaXplZCBoZXJl"
        "LgoiIiIKZnJvbSBoYXNobGliIGltcG9ydCBzaGEyNTYKaW1wb3J0IGpzb24KZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCgpmcm9t"
        "IHFhLm1hcGlkX2xhYi5hbmRyb2lkX2NvbXBpbGVyX291dHB1dF90eXBlcyBpbXBvcnQgU1RBVElDX0FVRElURUQsIHZlcmlmeV9v"
        "dXRwdXRfZmFtaWx5CmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX2JvdW5kYXJ5IGltcG9ydCBF"
        "UlJPUiwgUFJFRklYLCBSRUNFSVBULCBSRVFVRVNULCBTVEFHRQpmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2ludGVncmF0ZWRf"
        "Y29tcGlsZV9yZWNlaXB0IGltcG9ydCAoCiAgICBDSEFOTkVMLCBDT1VOVFMsIEVOR0lORV9SRVFVRVNULCBIRVgsIE9VVFBVVCwg"
        "T1dORVIsIFRPS0VOLCBhYnNlbnQsIGNhbm9uaWNhbF9qc29uLCBkaXJlY3RvcnksCiAgICBvYnNlcnZlLCByZWNvcmQsIHJlcXVp"
        "cmUsIHZhbGlkX3JlY29yZCwKKQoKVjIgPSAyClBBSVIgPSBmcm96ZW5zZXQoKCJEYXRhL1BrbW5BbmltYXRpb25zLnJ4ZGF0YSIs"
        "IkRhdGEvbW92ZTJhbmltLmRhdCIpKQpNQU5EQVRPUlkgPSBmcm96ZW5zZXQoU1RBVElDX0FVRElURUQgLSBQQUlSKQpHRU9HUkFQ"
        "SFlfUkVRVUlSRURfQ0hBTkdFID0gZnJvemVuc2V0KCgiRGF0YS9lbmNvdW50ZXJzLmRhdCIsIkRhdGEvbWFwX21ldGFkYXRhLmRh"
        "dCIsIkRhdGEvbWFwX2Nvbm5lY3Rpb25zLmRhdCIpKQpNQVhfQllURVMgPSAzMl8wMDBfMDAwCk1BWF9UT1RBTCA9IDk2XzAwMF8w"
        "MDAKTUFYX1JFQ0VJUFQgPSA4MTkyCgoKZGVmIHZhbGlkX3Rva2VuKG5vbmNlLCBzY29wZSk6CiAgICByZXF1aXJlKHR5cGUobm9u"
        "Y2UpIGlzIHN0ciBhbmQgVE9LRU4uZnVsbG1hdGNoKG5vbmNlKSBhbmQgdHlwZShzY29wZSkgaXMgc3RyIGFuZCBIRVguZnVsbG1h"
        "dGNoKHNjb3BlKSwKICAgICAgICAgICAgImludmFsaWQgb3duZWQgb3V0cHV0IHRva2VuIikKCgpkZWYgdmFsaWRhdGVfYmVmb3Jl"
        "KGJlZm9yZSk6CiAgICByZXF1aXJlKHR5cGUoYmVmb3JlKSBpcyBkaWN0IGFuZCBiZWZvcmUua2V5cygpID09IFNUQVRJQ19BVURJ"
        "VEVELCAiYmVmb3JlIGludmVudG9yeSBtdXN0IHVzZSBhbGwgZXhhY3QgMjYgcGF0aHMiKQogICAgZm9yIG1ldGEgaW4gYmVmb3Jl"
        "LnZhbHVlcygpOgogICAgICAgIGlmIG1ldGEgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHZhbGlkX3JlY29yZChtZXRhLG1pbmlt"
        "dW09MixtYXhpbXVtPU1BWF9CWVRFUykKICAgIHJlcXVpcmUoYWxsKGJlZm9yZVtwXSBpcyBub3QgTm9uZSBmb3IgcCBpbiBQQUlS"
        "KSwgInN0b2NrIGFuaW1hdGlvbiBwYWlyIG5lZWRzIHByaXZhdGUgcHJlaW1hZ2VzIikKICAgIHJlcXVpcmUoc3VtKG1ldGFbInNp"
        "emUiXSBmb3IgbWV0YSBpbiBiZWZvcmUudmFsdWVzKCkgaWYgbWV0YSBpcyBub3QgTm9uZSkgPD0gTUFYX1RPVEFMLAogICAgICAg"
        "ICAgICAiYmVmb3JlIHJlY29yZHMgZXhjZWVkIHRoZSBvdXRwdXQgYnVkZ2V0IikKICAgIHJldHVybiByZWNvcmQoY2Fub25pY2Fs"
        "X2pzb24oYmVmb3JlKSlbInNoYTI1NiJdCgoKZGVmIGNvbGxlY3RfcHJpdmF0ZV9iZWZvcmUocm9vdCk6CiAgICAiIiJDYXB0dXJl"
        "IGV4YWN0IHByZWltYWdlcyBpbiB0aGUgY2Fub25pY2FsLCBpbmRlcGVuZGVudGx5IG93bmVkIHByaXZhdGUgc3RhZ2UuIiIiCiAg"
        "ICB3aXRoIGRpcmVjdG9yeShQYXRoKHJvb3QpKSBhcyBmZDoKICAgICAgICBiZWZvcmUgPSB7fQogICAgICAgIGZvciByZWwgaW4g"
        "c29ydGVkKFNUQVRJQ19BVURJVEVEKToKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgcmF3ID0gb2JzZXJ2ZShmZCxy"
        "ZWwsTm9uZSxrZWVwPVRydWUpCiAgICAgICAgICAgIGV4Y2VwdCBGaWxlTm90Rm91bmRFcnJvcjoKICAgICAgICAgICAgICAgIGJl"
        "Zm9yZVtyZWxdID0gTm9uZQogICAgICAgICAgICBlbHNlOgogICAgICAgICAgICAgICAgYmVmb3JlW3JlbF0gPSByZWNvcmQocmF3"
        "KQogICAgdmFsaWRhdGVfYmVmb3JlKGJlZm9yZSkKICAgIHJldHVybiBiZWZvcmUKCgpkZWYgdmFsaWRhdGVfY29udHJhY3Qob3du"
        "ZXIsIGFmdGVyKToKICAgICIiIkNoZWNrIHRoZSBleGFjdCBwcm9zcGVjdGl2ZSB0cmFuc2l0aW9uIGZyb20gaW5kZXBlbmRlbnRs"
        "eSBvd25lZCBiZWZvcmUgcmVjb3Jkcy4iIiIKICAgIHJlcXVpcmUodHlwZShvd25lcikgaXMgZGljdCBhbmQgb3duZXIuZ2V0KCJj"
        "aGFubmVsIikgPT0gQ0hBTk5FTCwgIndyb25nIG91dHB1dCBvd25lciIpCiAgICBub25jZSwgc2NvcGUgPSBvd25lci5nZXQoIm5v"
        "bmNlIiksIG93bmVyLmdldCgic2NvcGVfZGlnZXN0IikKICAgIHZhbGlkX3Rva2VuKG5vbmNlLCBzY29wZSkKICAgIGJlZm9yZSA9"
        "IG93bmVyLmdldCgiYmVmb3JlX291dHB1dHMiKQogICAgZm9ybWVyID0gdmFsaWRhdGVfYmVmb3JlKGJlZm9yZSkKICAgIHJlcXVp"
        "cmUodHlwZShhZnRlcikgaXMgZGljdCBhbmQgYWZ0ZXIua2V5cygpID09CiAgICAgICAgICAgIHsic2NoZW1hIiwibm9uY2UiLCJz"
        "Y29wZV9kaWdlc3QiLCJjb3VudHMiLCJiZWZvcmVfb3V0cHV0c19zaGEyNTYiLCJmaWxlcyJ9IGFuZAogICAgICAgICAgICB0eXBl"
        "KGFmdGVyWyJzY2hlbWEiXSkgaXMgaW50IGFuZCBhZnRlclsic2NoZW1hIl0gPT0gVjIgYW5kIGFmdGVyWyJub25jZSJdID09IG5v"
        "bmNlIGFuZAogICAgICAgICAgICBhZnRlclsic2NvcGVfZGlnZXN0Il0gPT0gc2NvcGUgYW5kIGFmdGVyWyJiZWZvcmVfb3V0cHV0"
        "c19zaGEyNTYiXSA9PSBmb3JtZXIgYW5kCiAgICAgICAgICAgIHR5cGUoYWZ0ZXJbImNvdW50cyJdKSBpcyBsaXN0IGFuZCBhbGwo"
        "dHlwZSh2KSBpcyBpbnQgZm9yIHYgaW4gYWZ0ZXJbImNvdW50cyJdKSBhbmQKICAgICAgICAgICAgdHVwbGUoYWZ0ZXJbImNvdW50"
        "cyJdKSA9PSBDT1VOVFMsICJvdXRwdXQgcmVjZWlwdCBkb2VzIG5vdCBtYXRjaCB0aGUgb3duZWQgYnVpbGQiKQogICAgZmlsZXMg"
        "PSBhZnRlclsiZmlsZXMiXQogICAgcmVxdWlyZSh0eXBlKGZpbGVzKSBpcyBkaWN0IGFuZCAoZmlsZXMua2V5cygpID09IE1BTkRB"
        "VE9SWSBvciBmaWxlcy5rZXlzKCkgPT0gU1RBVElDX0FVRElURUQpLAogICAgICAgICAgICAidW5leHBlY3RlZCBwYXRocyBvciBo"
        "YWxmIGFuIGFuaW1hdGlvbiBwYWlyIGluIG91dHB1dCByZWNlaXB0IikKICAgIGZvciBtZXRhIGluIGZpbGVzLnZhbHVlcygpOgog"
        "ICAgICAgIHZhbGlkX3JlY29yZChtZXRhLCBtaW5pbXVtPTIsIG1heGltdW09TUFYX0JZVEVTKQogICAgY2hhbmdlZCA9IGZyb3pl"
        "bnNldChwIGZvciBwLG1ldGEgaW4gZmlsZXMuaXRlbXMoKSBpZiBiZWZvcmVbcF0gIT0gbWV0YSkKICAgIHJlcXVpcmUoR0VPR1JB"
        "UEhZX1JFUVVJUkVEX0NIQU5HRSA8PSBjaGFuZ2VkLCAicmVxdWlyZWQgZ2VvZ3JhcGh5IG91dHB1dHMgYXJlIG9ubHkgdGhlaXIg"
        "cHJpdmF0ZSBwcmVpbWFnZXMiKQogICAgcmVxdWlyZSgobm90IFBBSVIgPD0gZmlsZXMua2V5cygpKSBvciBib29sKFBBSVIgJiBj"
        "aGFuZ2VkKSwgInVuY2hhbmdlZCBhbmltYXRpb24gcGFpciBtdXN0IG5vdCBiZSBsaXN0ZWQiKQogICAgcmVxdWlyZShzdW0odlsi"
        "c2l6ZSJdIGZvciB2IGluIGZpbGVzLnZhbHVlcygpKSArIHN1bShiZWZvcmVbcF1bInNpemUiXSBmb3IgcCBpbiBQQUlSIC0gZmls"
        "ZXMua2V5cygpKSA8PSBNQVhfVE9UQUwsCiAgICAgICAgICAgICJvd25lZCBvdXRwdXQgYnl0ZXMgZXhjZWVkIHRvdGFsIGJ1ZGdl"
        "dCIpCiAgICByZXF1aXJlKGxlbihjYW5vbmljYWxfanNvbihhZnRlcikpIDw9IE1BWF9SRUNFSVBULCAib3V0cHV0IHJlY2VpcHQg"
        "ZXhjZWVkcyBjYW5vbmljYWwgc2l6ZSBsaW1pdCIpCiAgICByZXR1cm4gY2hhbmdlZAoKCmRlZiByZW5kZXJfb3V0cHV0X2F0dGVz"
        "dGF0aW9uKG5vbmNlLCBzY29wZSwgYmVmb3JlKToKICAgICIiIlJldHVybiB0aGUgc21hbGwgcG9zdC1nZW9ncmFwaHkgUnVieSB3"
        "cml0ZXI7IG5vIHNjYW5zIG9yIFJ1YnkgZGVzZXJpYWxpemF0aW9uLiIiIgogICAgdmFsaWRfdG9rZW4obm9uY2UsIHNjb3BlKQog"
        "ICAgZm9ybWVyID0gdmFsaWRhdGVfYmVmb3JlKGJlZm9yZSkKICAgIHJhd19iZWZvcmUgPSBjYW5vbmljYWxfanNvbihiZWZvcmUp"
        "LmRlY29kZSgiYXNjaWkiKQogICAgcmJfYmVmb3JlID0ganNvbi5kdW1wcyhyYXdfYmVmb3JlLCBlbnN1cmVfYXNjaWk9VHJ1ZSkK"
        "ICAgIHByaW9yX2xpdGVyYWwgPSAieyIgKyAiLCIuam9pbigKICAgICAgICBqc29uLmR1bXBzKHJlbCkgKyAiPT4iICsgKCJuaWwi"
        "IGlmIG1ldGEgaXMgTm9uZSBlbHNlCiAgICAgICAgICAgICd7InNoYTI1NiI9PicgKyBqc29uLmR1bXBzKG1ldGFbInNoYTI1NiJd"
        "KSArICcsInNpemUiPT4nICsgc3RyKG1ldGFbInNpemUiXSkgKyAifSIpCiAgICAgICAgZm9yIHJlbCwgbWV0YSBpbiBzb3J0ZWQo"
        "YmVmb3JlLml0ZW1zKCkpKSArICJ9IgogICAgZml4ZWRfY291bnRzID0gcmVwcihsaXN0KENPVU5UUykpCiAgICBwYXRocyA9ICIg"
        "Ii5qb2luKHNvcnRlZChTVEFUSUNfQVVESVRFRCkpCiAgICBwYWlyID0gIiAiLmpvaW4oc29ydGVkKFBBSVIpKQogICAgbXVzdF9j"
        "aGFuZ2UgPSAiICIuam9pbihzb3J0ZWQoR0VPR1JBUEhZX1JFUVVJUkVEX0NIQU5HRSkpCiAgICAjIFRoZSBtYWluIGd1YXJkIGNo"
        "ZWNrcyBhbmQgcGlucyB0aGUgd29ya3Nob3AgZm9sZGVyL3JlcXVlc3QgYmVmb3JlCiAgICAjIGNvbXBpbGVyIGV4ZWN1dGlvbi4g"
        "VGhpcyBpc29sYXRlcyB0aGUgb25seSBleHRyYSB3cml0ZSAoT1VUUFVUKS4KICAgIHJldHVybiBmJycnICAgICAgcmVxdWlyZSAi"
        "ZGlnZXN0IgogICAgICByYWlzZSAiaW52YWxpZCBnZW9ncmFwaHkgY291bnRzIGZvciBvdXRwdXQgcmVjZWlwdCIgdW5sZXNzIGNv"
        "dW50cyA9PSB7Zml4ZWRfY291bnRzfQogICAgICBwcmlvciA9IHtwcmlvcl9saXRlcmFsfQogICAgICByYWlzZSAiQW5kcm9pZCBv"
        "dXRwdXQgcHJlaW1hZ2VzIGRpZmZlciBmcm9tIG93bmVkIFNIQSIgdW5sZXNzIERpZ2VzdDo6U0hBMjU2LmhleGRpZ2VzdCh7cmJf"
        "YmVmb3JlfSkgPT0gIntmb3JtZXJ9IgogICAgICBwYXRocyA9ICV3W3twYXRoc31dCiAgICAgIHBhaXIgPSAld1t7cGFpcn1dCiAg"
        "ICAgIGJlZm9yZV9kaXIgPSBGaWxlLmxzdGF0KCJEYXRhIikKICAgICAgcmFpc2UgIkFuZHJvaWQgb3V0cHV0IERhdGEgaXMgaW5k"
        "aXJlY3QiIHVubGVzcyBiZWZvcmVfZGlyLmRpcmVjdG9yeT8gJiYgIWJlZm9yZV9kaXIuc3ltbGluaz8KICAgICAgc2lnID0gLT4o"
        "c3QpIHt7IFtzdC5kZXYsc3QuaW5vLHN0Lm5saW5rLHN0LnNpemUsc3QubXRpbWUsc3QuY3RpbWVdIH19CiAgICAgIHRvdGFsID0g"
        "MAogICAgICBhZnRlciA9IHBhdGhzLnRvX2ggZG8gfHJlbHwKICAgICAgICBzdCA9IEZpbGUubHN0YXQocmVsKQogICAgICAgIHJh"
        "aXNlICJBbmRyb2lkIG91dHB1dCBpcyBpbmRpcmVjdDogI3t7cmVsfX0iIHVubGVzcyBzdC5maWxlPyAmJiAhc3Quc3ltbGluaz8g"
        "JiYgc3QubmxpbmsgPT0gMQogICAgICAgIHJhaXNlICJBbmRyb2lkIG91dHB1dCBpcyBvdXRzaWRlIHNpemUgYm91bmQ6ICN7e3Jl"
        "bH19IiB1bmxlc3Mgc3Quc2l6ZS5iZXR3ZWVuPygyLHtNQVhfQllURVN9KQogICAgICAgIHRvdGFsICs9IHN0LnNpemUKICAgICAg"
        "ICByYWlzZSAiQW5kcm9pZCBvdXRwdXQgdG90YWwgZXhjZWVkcyBzY29wZSIgaWYgdG90YWwgPiB7TUFYX1RPVEFMfQogICAgICAg"
        "IHNoYSA9IERpZ2VzdDo6U0hBMjU2Lm5ldwogICAgICAgIEZpbGUub3BlbihyZWwsRmlsZTo6UkRPTkxZIHwgRmlsZTo6Tk9GT0xM"
        "T1cgfCBGaWxlOjpOT05CTE9DSykgZG8gfGlvfAogICAgICAgICAgcmFpc2UgIkFuZHJvaWQgb3V0cHV0IGlub2RlIGNoYW5nZWQ6"
        "ICN7e3JlbH19IiB1bmxlc3Mgc2lnLmNhbGwoaW8uc3RhdCkgPT0gc2lnLmNhbGwoc3QpCiAgICAgICAgICByZWFkID0gMAogICAg"
        "ICAgICAgd2hpbGUgKGJ5dGVzID0gaW8ucmVhZCgxMDQ4NTc2KSkKICAgICAgICAgICAgcmVhZCArPSBieXRlcy5ieXRlc2l6ZQog"
        "ICAgICAgICAgICByYWlzZSAiQW5kcm9pZCBvdXRwdXQgZ3JldzogI3t7cmVsfX0iIGlmIHJlYWQgPiBzdC5zaXplCiAgICAgICAg"
        "ICAgIHNoYS51cGRhdGUoYnl0ZXMpCiAgICAgICAgICBlbmQKICAgICAgICAgIHJhaXNlICJBbmRyb2lkIG91dHB1dCBjaGFuZ2Vk"
        "OiAje3tyZWx9fSIgdW5sZXNzIHJlYWQgPT0gc3Quc2l6ZSAmJiBzaWcuY2FsbChpby5zdGF0KSA9PSBzaWcuY2FsbChzdCkKICAg"
        "ICAgICBlbmQKICAgICAgICByYWlzZSAiQW5kcm9pZCBvdXRwdXQgcGF0aCBjaGFuZ2VkOiAje3tyZWx9fSIgdW5sZXNzIHNpZy5j"
        "YWxsKEZpbGUubHN0YXQocmVsKSkgPT0gc2lnLmNhbGwoc3QpCiAgICAgICAgW3JlbCx7eyJzaGEyNTYiPT5zaGEuaGV4ZGlnZXN0"
        "LCJzaXplIj0+c3Quc2l6ZX19XQogICAgICBlbmQKICAgICAgbGFzdF9kaXIgPSBGaWxlLmxzdGF0KCJEYXRhIikKICAgICAgcmFp"
        "c2UgIkFuZHJvaWQgb3V0cHV0IGRpcmVjdG9yeSBjaGFuZ2VkIiB1bmxlc3MgbGFzdF9kaXIuZGlyZWN0b3J5PyAmJiBbbGFzdF9k"
        "aXIuZGV2LGxhc3RfZGlyLmlub10gPT0gW2JlZm9yZV9kaXIuZGV2LGJlZm9yZV9kaXIuaW5vXQogICAgICByZXF1aXJlZF9jaGFu"
        "Z2VzID0gJXdbe211c3RfY2hhbmdlfV0KICAgICAgcmFpc2UgIm1pc3NpbmcgY29tcGlsZWQgZ2VvZ3JhcGh5IGNoYW5nZXMiIHVu"
        "bGVzcyByZXF1aXJlZF9jaGFuZ2VzLmFsbD8ge3sgfHJlbHwgYWZ0ZXJbcmVsXSAhPSBwcmlvcltyZWxdIH19CiAgICAgIHBhaXIu"
        "ZWFjaCB7eyB8cmVsfCBhZnRlci5kZWxldGUocmVsKSB9fSBpZiBwYWlyLmFsbD8ge3sgfHJlbHwgYWZ0ZXJbcmVsXSA9PSBwcmlv"
        "cltyZWxdIH19CiAgICAgIHJlY2VpcHQgPSB7eyJiZWZvcmVfb3V0cHV0c19zaGEyNTYiPT4ie2Zvcm1lcn0iLCJjb3VudHMiPT5j"
        "b3VudHMsImZpbGVzIj0+YWZ0ZXIsIm5vbmNlIj0+Intub25jZX0iLCJzY2hlbWEiPT57VjJ9LCJzY29wZV9kaWdlc3QiPT4ie3Nj"
        "b3BlfSJ9fQogICAgICAjIFRoZSByZWNlaXB0IGhhcyBvbmx5IEFTQ0lJIHBhdGgva2V5L3Rva2VuIHN0cmluZ3MsIGludGVnZXIg"
        "Y291bnRzIGFuZAogICAgICAjIGJvdW5kZWQgZmlsZSBtZXRhZGF0YS4gUmVqZWN0IGFueXRoaW5nIG91dHNpZGUgdGhpcyBjbG9z"
        "ZWQgZm9ybWF0LgogICAgICBlbmNvZGVfcmVjZWlwdCA9IGxhbWJkYSBkbyB8dmFsdWV8CiAgICAgICAgY2FzZSB2YWx1ZQogICAg"
        "ICAgIHdoZW4gSGFzaAogICAgICAgICAgInt7IiArIHZhbHVlLmtleXMuc29ydC5tYXAge3sgfGtleXwgZW5jb2RlX3JlY2VpcHQu"
        "Y2FsbChrZXkpKyI6IitlbmNvZGVfcmVjZWlwdC5jYWxsKHZhbHVlLmZldGNoKGtleSkpIH19LmpvaW4oIiwiKSArICJ9fSIKICAg"
        "ICAgICB3aGVuIEFycmF5CiAgICAgICAgICAiWyIgKyB2YWx1ZS5tYXAge3sgfGVudHJ5fCBlbmNvZGVfcmVjZWlwdC5jYWxsKGVu"
        "dHJ5KSB9fS5qb2luKCIsIikgKyAiXSIKICAgICAgICB3aGVuIEludGVnZXIKICAgICAgICAgIHZhbHVlLnRvX3MKICAgICAgICB3"
        "aGVuIFN0cmluZwogICAgICAgICAgcmFpc2UgIm5vbmNhbm9uaWNhbCByZWNlaXB0IHN0cmluZyIgdW5sZXNzIHZhbHVlLm1hdGNo"
        "PygvXFxBW0EtWmEtejAtOV8uXFwvLV0rXFx6L24pCiAgICAgICAgICAnIicgKyB2YWx1ZSArICciJwogICAgICAgIHdoZW4gTmls"
        "Q2xhc3MKICAgICAgICAgICJudWxsIgogICAgICAgIGVsc2UKICAgICAgICAgIHJhaXNlICJ1bnN1cHBvcnRlZCByZWNlaXB0IHZh"
        "bHVlIgogICAgICAgIGVuZAogICAgICBlbmQKICAgICAgcHJpb3JfYmxvYiA9IGVuY29kZV9yZWNlaXB0LmNhbGwocHJpb3IpKyJc"
        "XG4iCiAgICAgIHJhaXNlICJjb21waWxlZCBwcmlvciBzZXJpYWxpemF0aW9uIGRpZmZlcnMiIHVubGVzcyBwcmlvcl9ibG9iID09"
        "IHtyYl9iZWZvcmV9CiAgICAgIGJsb2IgPSBlbmNvZGVfcmVjZWlwdC5jYWxsKHJlY2VpcHQpKyJcXG4iCiAgICAgIHJhaXNlICJB"
        "bmRyb2lkIGNhbm9uaWNhbCBvdXRwdXQgcmVjZWlwdCBleGNlZWRlZCBzY29wZSIgaWYgYmxvYi5ieXRlc2l6ZSA+IHtNQVhfUkVD"
        "RUlQVH0KICAgICAgRmlsZS5vcGVuKCJ7T1VUUFVUfSIsICJ3YngiKSB7eyB8aW98IGlvLndyaXRlKGJsb2IpOyBpby5mbHVzaDsg"
        "aW8uZnN5bmMgfX0KJycnCgoKZGVmIHZlcmlmeV9vdXRwdXRfYXR0ZXN0YXRpb24ocm9vdCwgZXhwZWN0ZWRfb3duZXIsIGV4cGVj"
        "dGVkX291dHB1dCk6CiAgICAiIiJDcm9zcy1jaGVjayBleGFjdCBub24tc3ltbGluayBieXRlczsgbmV2ZXIgc2NhbiBwYXRocyBv"
        "ciBydW4gdGhlIGVuZ2luZS4KCiAgICBLZWVwIGV4aXN0aW5nIFNvdXJjZS9jb21waWxlZCBnZW9tZXRyeS9jYWNoZSBiaW5kaW5n"
        "IGFuZCBmdWxsIHRyYW5zcG9ydGVkCiAgICBmaWxlIHByb3RlY3Rpb25zIGFyb3VuZCB0aGlzIGhlbHBlci4gSXQgY2VydGlmaWVz"
        "IHByb3RvY29sIGFncmVlbWVudCBhbmQKICAgIHRoZSBkYXRhIGZhbWlsaWVzIG9ubHksIG5vdCBuYXRpdmUgcGxhdGZvcm0vbWFr"
        "ZXIgaWRlbnRpdHkuCiAgICAiIiIKICAgIGNoYW5nZWQgPSB2YWxpZGF0ZV9jb250cmFjdChleHBlY3RlZF9vd25lciwgZXhwZWN0"
        "ZWRfb3V0cHV0KQogICAgcm9vdCA9IFBhdGgocm9vdCkKICAgIG5vbmNlLCBzY29wZSA9IGV4cGVjdGVkX293bmVyWyJub25jZSJd"
        "LCBleHBlY3RlZF9vd25lclsic2NvcGVfZGlnZXN0Il0KICAgIHJlcXVpcmUocm9vdC5uYW1lID09IFBSRUZJWCtub25jZSwgIndy"
        "b25nIHNjb3BlZCBjb21waWxlciBkaXJlY3RvcnkiKQogICAgYmVmb3JlLCBmaWxlcyA9IGV4cGVjdGVkX293bmVyWyJiZWZvcmVf"
        "b3V0cHV0cyJdLCBleHBlY3RlZF9vdXRwdXRbImZpbGVzIl0KICAgIHdpdGggZGlyZWN0b3J5KHJvb3QpIGFzIGZkOgogICAgICAg"
        "IGFic2VudChmZCwgRU5HSU5FX1JFUVVFU1QpCiAgICAgICAgYWJzZW50KGZkLCBFUlJPUikKICAgICAgICBmb3IgcmVsLCByYXcg"
        "aW4gKChPV05FUixjYW5vbmljYWxfanNvbihleHBlY3RlZF9vd25lcikpLCAoT1VUUFVULGNhbm9uaWNhbF9qc29uKGV4cGVjdGVk"
        "X291dHB1dCkpLAogICAgICAgICAgICAgICAgICAgICAgICAgKFJFUVVFU1QsKG5vbmNlKyIsIitzY29wZSkuZW5jb2RlKCJhc2Np"
        "aSIpKSwgKFNUQUdFLGIiZ2VvZ3JhcGh5IiksCiAgICAgICAgICAgICAgICAgICAgICAgICAoUkVDRUlQVCwobm9uY2UrIiwiK3Nj"
        "b3BlKyIsIisiLCIuam9pbihtYXAoc3RyLENPVU5UUykpKS5lbmNvZGUoImFzY2lpIikpKToKICAgICAgICAgICAgb2JzZXJ2ZShm"
        "ZCxyZWwscmVjb3JkKHJhdykpCiAgICAgICAgZm9yIHJlbCBpbiBzb3J0ZWQoZmlsZXMpOgogICAgICAgICAgICByYXcgPSBvYnNl"
        "cnZlKGZkLHJlbCxmaWxlc1tyZWxdLGtlZXA9VHJ1ZSkKICAgICAgICAgICAgdmVyaWZ5X291dHB1dF9mYW1pbHkocmVsLHJhdykK"
        "ICAgICAgICBmb3IgcmVsIGluIFBBSVIgLSBmaWxlcy5rZXlzKCk6CiAgICAgICAgICAgIG9ic2VydmUoZmQscmVsLGJlZm9yZVty"
        "ZWxdKQogICAgcmV0dXJuIHsKICAgICAgICAiY29tcGlsZXJfb3V0cHV0X2NvbnRyYWN0X3YyIjogVHJ1ZSwKICAgICAgICAidmVy"
        "aWZpZWRfb3V0cHV0cyI6IHNvcnRlZChmaWxlcyksCiAgICAgICAgImNoYW5nZWRfYWdhaW5zdF9wcml2YXRlX2JlZm9yZSI6IHNv"
        "cnRlZChjaGFuZ2VkKSwKICAgICAgICAidmVyaWZpZXNfbmF0aXZlX3BsYXkiOiBGYWxzZSwgInZlcmlmaWVzX2VuZ2luZV9wcm92"
        "ZW5hbmNlIjogRmFsc2UsICJpbnN0YWxsYWJsZSI6IEZhbHNlLAogICAgfQo="
    ),
    "android_integrated_no_json_upgrade.py": ("6ea4f21d993d0ef8aff1c5243467c20e1f6f020e",
        "IiIiUmVhZC1vbmx5IHBsYW5uaW5nIGZvciBtaWdyYXRpbmcgYW4gYWxyZWFkeSBjb3BpZWQgdjIgY29tcGlsZXIgd29ya3Nob3Au"
        "CgpUaGlzIG1vZHVsZSBuZWl0aGVyIHdyaXRlcyB0byBEb3dubG9hZCBub3IgcHJvZHVjZXMgYSBnYW1lIG9yIGNvbXBpbGVyIHJl"
        "Y2VpcHQuClRoZSBjYWxsZXIgbXVzdCBvYnRhaW4gYnl0ZXMgdW5kZXIgdGhlIGV4aXN0aW5nIG93bmVyc2hpcCBjaGVja3MgYW5k"
        "IGxvY2tzLgoiIiIKZnJvbSBkYXRhY2xhc3NlcyBpbXBvcnQgZGF0YWNsYXNzCgpmcm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2lu"
        "dGVncmF0ZWRfY29tcGlsZV9ib3VuZGFyeSBpbXBvcnQgcmVuZGVyCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRl"
        "ZF9jb21waWxlX2hhbmRvZmYgaW1wb3J0IEhBTkRPRkYsIG9yZGVyLCB2ZXJpZnlfaW52ZW50b3J5CmZyb20gcWEubWFwaWRfbGFi"
        "LmFuZHJvaWRfaW50ZWdyYXRlZF9jb21waWxlX3JlY2VpcHQgaW1wb3J0ICgKICAgIEFSQ0hJVkUsIE9XTkVSLCBQUkVGSVgsIFJF"
        "UVVFU1QsIGNhbm9uaWNhbF9qc29uLCByZWNvcmQsIHJlcXVpcmUsCiAgICB2YWxpZGF0ZV9jb21waWxlcl9hcmNoaXZlLCB2YWxp"
        "ZGF0ZV9vd25lciwgdmFsaWRhdGVfc291cmNlLAopCmZyb20gcWEubWFwaWRfbGFiLmFuZHJvaWRfaW50ZWdyYXRlZF9wb3N0Y29t"
        "cGlsZV9wbGFuIGltcG9ydCBhcHByb3ZlZF9ub3JtYWwKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX3Njcmlw"
        "dF9icmlkZ2UgaW1wb3J0IGVudHJpZXMKCgpAZGF0YWNsYXNzKGZyb3plbj1UcnVlKQpjbGFzcyBSZXBsYWNlbWVudDoKICAgIHBh"
        "dGg6IHN0cgogICAgYmVmb3JlOiBieXRlcyB8IE5vbmUKICAgIGFmdGVyOiBieXRlcyB8IE5vbmUKCgpAZGF0YWNsYXNzKGZyb3pl"
        "bj1UcnVlKQpjbGFzcyBVcGdyYWRlUGxhbjoKICAgIG93bmVyOiBkaWN0CiAgICBmaWxlczogZGljdAogICAgaW52ZW50b3J5X3No"
        "YTI1Njogc3RyCiAgICByZXBsYWNlbWVudHM6IHR1cGxlCgoKZGVmIGhhbmRvZmYob3duZXIsIGZpbGVzKToKICAgIHJldHVybiBj"
        "YW5vbmljYWxfanNvbihkaWN0KHNjaGVtYT0xLCBub25jZT1vd25lclsibm9uY2UiXSwgc2NvcGVfZGlnZXN0PW93bmVyWyJzY29w"
        "ZV9kaWdlc3QiXSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZpbGVfY291bnQ9bGVuKGZpbGVzKSwgdHJhbnNwb3J0"
        "X3NoYTI1Nj1yZWNvcmQoY2Fub25pY2FsX2pzb24oZmlsZXMpKVsic2hhMjU2Il0pKQoKCmRlZiBwbGFuKHNvdXJjZSwgb3duZXIs"
        "IGZpbGVzLCBqb3VybmFsLCBvcmlnaW5hbCwgb3JkaW5hcnksIG9sZF9hcmNoaXZlLCBwdWJsaWNfbWFya2VyKToKICAgIGlkcyA9"
        "IHZhbGlkYXRlX3NvdXJjZShzb3VyY2UpCiAgICB2YWxpZGF0ZV9vd25lcihzb3VyY2UsIG93bmVyKQogICAgcmVxdWlyZShvd25l"
        "clsic2NoZW1hIl0gPT0gMiwgIm9ubHkgdGhlIG93bmVkIHYyIGNvbXBpbGVyIGlzIHN1cHBvcnRlZCIpCiAgICB2ZXJpZnlfaW52"
        "ZW50b3J5KHNvdXJjZSwgb3duZXIsIGZpbGVzKQogICAgb2xkX21hcmtlciA9IGhhbmRvZmYob3duZXIsIGZpbGVzKQogICAgcmVx"
        "dWlyZShwdWJsaWNfbWFya2VyID09IG9sZF9tYXJrZXIsICJwdWJsaWMgaGFuZG9mZiBkb2VzIG5vdCBtYXRjaCBleGFjdCBvbGQg"
        "aW52ZW50b3J5IikKICAgIHJlcXVpcmUodHlwZShqb3VybmFsKSBpcyBkaWN0IGFuZCBqb3VybmFsLmtleXMoKSA9PQogICAgICAg"
        "ICAgICB7InNjaGVtYSIsImludmVudG9yeSIsImRvd25sb2FkIiwic291cmNlIiwid29ya3Nob3AiLCJuZXh0IiwiY3VycmVudCJ9"
        "IGFuZAogICAgICAgICAgICB0eXBlKGpvdXJuYWxbInNjaGVtYSJdKSBpcyBpbnQgYW5kIGpvdXJuYWxbInNjaGVtYSJdID09IDEg"
        "YW5kCiAgICAgICAgICAgIGpvdXJuYWxbImludmVudG9yeSJdID09IHJlY29yZChjYW5vbmljYWxfanNvbihmaWxlcykpWyJzaGEy"
        "NTYiXSBhbmQKICAgICAgICAgICAgdHlwZShqb3VybmFsWyJuZXh0Il0pIGlzIGludCBhbmQgam91cm5hbFsibmV4dCJdID09IGxl"
        "bihvcmRlcihmaWxlcykpIGFuZAogICAgICAgICAgICBqb3VybmFsWyJjdXJyZW50Il0gaXMgTm9uZSwgIm9ubHkgYSBmdWxseSBl"
        "eHBvcnRlZCBvbGQgd29ya3Nob3AgY2FuIGJlIHVwZ3JhZGVkIikKICAgIHJlcXVpcmUoYXBwcm92ZWRfbm9ybWFsKG9yaWdpbmFs"
        "LCBvcmRpbmFyeSkgPT0gcmVjb3JkKG9yZGluYXJ5KSwgIm9yZGluYXJ5IGNvbXBpbGVyIHByZWltYWdlIGRpZmZlcnMiKQogICAg"
        "cmVxdWlyZShyZWNvcmQob2xkX2FyY2hpdmUpID09IG93bmVyWyJjb21waWxlciJdLCAib2xkIGNvbXBpbGVyIGFyY2hpdmUgZGlm"
        "ZmVycyIpCiAgICB2YWxpZGF0ZV9jb21waWxlcl9hcmNoaXZlKG9sZF9hcmNoaXZlLCBvd25lcikKICAgIG9sZF9tYWluID0gbmV4"
        "dChyb3dbMl0gZm9yIHJvdyBpbiBlbnRyaWVzKG9sZF9hcmNoaXZlKSBpZiByb3dbMV0gPT0gYiJNYWluIikKICAgIHJlcXVpcmUo"
        "YiJKU09OLnBhcnNlKHJhdykiIGluIG9sZF9tYWluIGFuZCBiIkpTT04uZ2VuZXJhdGUocmVjZWlwdCIgaW4gb2xkX21haW4sCiAg"
        "ICAgICAgICAgICJvbGQgYXJjaGl2ZSBpcyBub3QgdGhlIGV4cGVjdGVkIEpTT04tZGVwZW5kZW50IGNvbXBpbGVyIikKCiAgICBu"
        "ZXdfYXJjaGl2ZSwgcmVxdWVzdCwgZm9sZGVyID0gcmVuZGVyKAogICAgICAgIG9yZGluYXJ5LCBzb3J0ZWQoaWRzKSwgb3duZXJb"
        "InNjb3BlX2RpZ2VzdCJdLCBvd25lclsibm9uY2UiXSwKICAgICAgICBiZWZvcmVfb3V0cHV0cz1vd25lclsiYmVmb3JlX291dHB1"
        "dHMiXSkKICAgIHJlcXVpcmUoZm9sZGVyID09IFBSRUZJWCArIG93bmVyWyJub25jZSJdIGFuZCBmaWxlc1tSRVFVRVNUXSA9PSBy"
        "ZWNvcmQocmVxdWVzdCksCiAgICAgICAgICAgICJjb21waWxlciByZXF1ZXN0IGNoYW5nZWQiKQogICAgb2xkX3Jvd3MsIG5ld19y"
        "b3dzID0gZW50cmllcyhvbGRfYXJjaGl2ZSksIGVudHJpZXMobmV3X2FyY2hpdmUpCiAgICByZXF1aXJlKGxlbihvbGRfcm93cykg"
        "PT0gbGVuKG5ld19yb3dzKSBhbmQKICAgICAgICAgICAgW2FbMV0gZm9yIGEsYiBpbiB6aXAob2xkX3Jvd3MsbmV3X3Jvd3MpIGlm"
        "IGEgIT0gYl0gPT0gW2IiTWFpbiJdLAogICAgICAgICAgICAibWlncmF0aW9uIG11c3QgYWZmZWN0IG9ubHkgTWFpbiIpCiAgICBu"
        "ZXdfbWFpbiA9IG5leHQocm93WzJdIGZvciByb3cgaW4gbmV3X3Jvd3MgaWYgcm93WzFdID09IGIiTWFpbiIpCiAgICByZXF1aXJl"
        "KGIiSlNPTi5wYXJzZSIgbm90IGluIG5ld19tYWluIGFuZCBiIkpTT04uZ2VuZXJhdGUiIG5vdCBpbiBuZXdfbWFpbiwKICAgICAg"
        "ICAgICAgIm5ldyBpbnRlZ3JhdGVkIGNvbXBpbGVyIHN0aWxsIHJlcXVpcmVzIFJ1YnkgSlNPTiIpCiAgICBuZXdfb3duZXIgPSBk"
        "aWN0KG93bmVyLCBjb21waWxlcj1yZWNvcmQobmV3X2FyY2hpdmUpKQogICAgdmFsaWRhdGVfY29tcGlsZXJfYXJjaGl2ZShuZXdf"
        "YXJjaGl2ZSwgbmV3X293bmVyKQogICAgbmV3X2ZpbGVzID0gZGljdChmaWxlcykKICAgIG5ld19maWxlcy51cGRhdGUoe0FSQ0hJ"
        "VkU6IG5ld19vd25lclsiY29tcGlsZXIiXSwgT1dORVI6IHJlY29yZChjYW5vbmljYWxfanNvbihuZXdfb3duZXIpKX0pCiAgICB2"
        "ZXJpZnlfaW52ZW50b3J5KHNvdXJjZSxuZXdfb3duZXIsbmV3X2ZpbGVzKQogICAgbmV3X21hcmtlciA9IGhhbmRvZmYobmV3X293"
        "bmVyLCBuZXdfZmlsZXMpCiAgICByZXR1cm4gVXBncmFkZVBsYW4obmV3X293bmVyLCBuZXdfZmlsZXMsIHJlY29yZChjYW5vbmlj"
        "YWxfanNvbihuZXdfZmlsZXMpKVsic2hhMjU2Il0sICgKICAgICAgICBSZXBsYWNlbWVudChBUkNISVZFLCBvbGRfYXJjaGl2ZSwg"
        "bmV3X2FyY2hpdmUpLAogICAgICAgIFJlcGxhY2VtZW50KE9XTkVSLCBjYW5vbmljYWxfanNvbihvd25lciksIGNhbm9uaWNhbF9q"
        "c29uKG5ld19vd25lcikpLAogICAgICAgIFJlcGxhY2VtZW50KEhBTkRPRkYsIG9sZF9tYXJrZXIsIG5ld19tYXJrZXIpLAogICAg"
        "KSkKCgpkZWYgdHJhbnNhY3Rpb25fc3RlcHModXBncmFkZSwgam91cm5hbF9iZWZvcmUsIHJlcXVlc3QpOgogICAgIiIiQWNjZXB0"
        "IG9ubHkga25vd24gZmlsZXMuIFJlbW92ZSB0aGUgcHVibGljIGxhdW5jaCByZXF1ZXN0IGZpcnN0IGFuZCByZXN0b3JlIGl0IGxh"
        "c3QuIiIiCiAgICBhcmNoaXZlLCBvd25lciwgbWFya2VyID0gdXBncmFkZS5yZXBsYWNlbWVudHMKICAgIHJlcXVpcmUoKGFyY2hp"
        "dmUucGF0aCxvd25lci5wYXRoLG1hcmtlci5wYXRoKSA9PSAoQVJDSElWRSxPV05FUixIQU5ET0ZGKSwKICAgICAgICAgICAgInVu"
        "ZXhwZWN0ZWQgcmVjb3ZlcnkgcGF0aHMiKQogICAgcmVxdWlyZSh0eXBlKHJlcXVlc3QpIGlzIGJ5dGVzIGFuZCBsZW4ocmVxdWVz"
        "dCkgPT0gOTcgYW5kCiAgICAgICAgICAgIHJlY29yZChyZXF1ZXN0KSA9PSB1cGdyYWRlLmZpbGVzW1JFUVVFU1RdLCAibGF1bmNo"
        "IGludGVybG9jayBkaWdlc3QgZGlmZmVycyIpCiAgICByZXF1aXJlKHR5cGUoam91cm5hbF9iZWZvcmUpIGlzIGRpY3QgYW5kICJp"
        "bnZlbnRvcnkiIGluIGpvdXJuYWxfYmVmb3JlIGFuZAogICAgICAgICAgICBqb3VybmFsX2JlZm9yZVsiaW52ZW50b3J5Il0gIT0g"
        "dXBncmFkZS5pbnZlbnRvcnlfc2hhMjU2LAogICAgICAgICAgICAiaW52YWxpZCBvbGQgdHJhbnNmZXIgam91cm5hbCIpCiAgICBy"
        "ZXR1cm4gKAogICAgICAgICgicHVibGljIixSZXBsYWNlbWVudChSRVFVRVNULHJlcXVlc3QsTm9uZSkpLAogICAgICAgICgicHJp"
        "dmF0ZSIsYXJjaGl2ZSksKCJwcml2YXRlIixvd25lciksCiAgICAgICAgKCJwdWJsaWMiLGFyY2hpdmUpLCgicHVibGljIixvd25l"
        "ciksKCJwdWJsaWMiLG1hcmtlciksCiAgICAgICAgKCJqb3VybmFsIixSZXBsYWNlbWVudCgic3RhdGUuanNvbiIsY2Fub25pY2Fs"
        "X2pzb24oam91cm5hbF9iZWZvcmUpLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY2Fub25pY2FsX2pzb24oZGljdChq"
        "b3VybmFsX2JlZm9yZSxpbnZlbnRvcnk9dXBncmFkZS5pbnZlbnRvcnlfc2hhMjU2KSkpKSwKICAgICAgICAoInB1YmxpYyIsUmVw"
        "bGFjZW1lbnQoUkVRVUVTVCxOb25lLHJlcXVlc3QpKSwKICAgICkKCgpkZWYgcGVuZGluZ19zdGVwcyhzdGVwcywgb2JzZXJ2ZWQp"
        "OgogICAgIiIiU2VsZWN0IGEgdW5pcXVlIHZhbGlkIHByZWZpeCB1bmRlciB0aGUgbGVhc2UsIHdpdGhvdXQgbXV0YXRpbmcgdGhl"
        "IHdvcmtzaG9wLiIiIgogICAgZXhwZWN0ZWQgPSB7fQogICAgZm9yIGxvY2F0aW9uLCBvcCBpbiBzdGVwczoKICAgICAgICBleHBl"
        "Y3RlZC5zZXRkZWZhdWx0KChsb2NhdGlvbixvcC5wYXRoKSxvcC5iZWZvcmUpCiAgICByZXF1aXJlKHR5cGUob2JzZXJ2ZWQpIGlz"
        "IGRpY3QgYW5kIG9ic2VydmVkLmtleXMoKSA9PSBleHBlY3RlZC5rZXlzKCksCiAgICAgICAgICAgICJpbmNvbXBsZXRlIHJlY292"
        "ZXJ5IG9ic2VydmF0aW9uIikKICAgIGNhbmRpZGF0ZXMgPSBbMF0gaWYgb2JzZXJ2ZWQgPT0gZXhwZWN0ZWQgZWxzZSBbXQogICAg"
        "Zm9yIGksKGxvY2F0aW9uLG9wKSBpbiBlbnVtZXJhdGUoc3RlcHMsMSk6CiAgICAgICAga2V5ID0gKGxvY2F0aW9uLG9wLnBhdGgp"
        "CiAgICAgICAgcmVxdWlyZShleHBlY3RlZFtrZXldID09IG9wLmJlZm9yZSwgIm5vbmNvbnRpZ3VvdXMgcmVjb3ZlcnkgdHJhbnNp"
        "dGlvbiIpCiAgICAgICAgZXhwZWN0ZWRba2V5XSA9IG9wLmFmdGVyCiAgICAgICAgaWYgb2JzZXJ2ZWQgPT0gZXhwZWN0ZWQ6CiAg"
        "ICAgICAgICAgIGNhbmRpZGF0ZXMuYXBwZW5kKGkpCiAgICByZXF1aXJlKGxlbihjYW5kaWRhdGVzKSA9PSAxLCAid29ya3Nob3Ag"
        "ZGlmZmVycyBmcm9tIGV2ZXJ5IHZhbGlkIHJlY292ZXJ5IGNoZWNrcG9pbnQiKQogICAgcmV0dXJuIHN0ZXBzW2NhbmRpZGF0ZXNb"
        "MF06XQo="
    ),
    "android_integrated_no_json_upgrade_io.py": ("3c12154954f36aa0eba1b9ea511a249704ead1db",
        "IiIiRml4ZWQtcGF0aCBieXRlIHRyYW5zaXRpb24gYWRhcHRlciBmb3IgYSBwcmV2aW91c2x5IHZhbGlkYXRlZCByZWNvdmVyeSBw"
        "bGFuLgoKVGhlIGNhbGxlciBvd25zIGxvY2tlZCwgY2Fub25pY2FsIGZkcyBhbmQgcGVyc2lzdHMgdGhlIG9yaWdpbmFsIHBsYW4g"
        "YmVmb3JlCmludm9raW5nIHRoaXMgYWRhcHRlci4gTm8gZmFsbGJhY2sgdXNlcyB0cnVuY2F0ZSwgYSBkZXN0cnVjdGl2ZSByZWNv"
        "cHksIG9yCmV4dGVybmFsIHBhdGhzLiBOZXZlciBjYWxsIHRoaXMgd2l0aG91dCB0aGUgbGF1bmNoZXIgc3RvcHBlZC4KIiIiCmlt"
        "cG9ydCBvcwpmcm9tIHNlY3JldHMgaW1wb3J0IHRva2VuX2hleAppbXBvcnQgc3RhdAoKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9p"
        "ZF9pbnRlZ3JhdGVkX2NvbXBpbGVfaGFuZG9mZiBpbXBvcnQgcGFyZW50LCBzeW5jX2Rpcgpmcm9tIHFhLm1hcGlkX2xhYi5hbmRy"
        "b2lkX2ludGVncmF0ZWRfY29tcGlsZV9yZWNlaXB0IGltcG9ydCBBUkNISVZFLCBNQVhfUlVCWSwgT1dORVIsIFJFUVVFU1QsIHJl"
        "cXVpcmUKZnJvbSBxYS5tYXBpZF9sYWIuYW5kcm9pZF9pbnRlZ3JhdGVkX2NvbXBpbGVfaGFuZG9mZiBpbXBvcnQgSEFORE9GRgpm"
        "cm9tIHFhLm1hcGlkX2xhYi5hbmRyb2lkX2ludGVncmF0ZWRfbm9fanNvbl91cGdyYWRlIGltcG9ydCBwZW5kaW5nX3N0ZXBzCgpQ"
        "QVRIUyA9IHsicHJpdmF0ZSI6IHtBUkNISVZFLCBPV05FUn0sICJwdWJsaWMiOiB7UkVRVUVTVCwgQVJDSElWRSwgT1dORVIsIEhB"
        "TkRPRkZ9LAogICAgICAgICAiam91cm5hbCI6IHsic3RhdGUuanNvbiJ9fQpSRCA9IG9zLk9fUkRPTkxZIHwgb3MuT19OT0ZPTExP"
        "VyB8IG9zLk9fTk9OQkxPQ0sKV1IgPSBvcy5PX1dST05MWSB8IG9zLk9fQ1JFQVQgfCBvcy5PX0VYQ0wgfCBvcy5PX05PRk9MTE9X"
        "CgoKZGVmIGlkZW50aXR5KHN0KToKICAgIHJldHVybiBzdC5zdF9kZXYsIHN0LnN0X2lubywgc3Quc3Rfc2l6ZSwgc3Quc3Rfbmxp"
        "bmssIHN0YXQuU19JRk1UKHN0LnN0X21vZGUpCgoKZGVmIHNjYW4oaGVyZSwgbmFtZSwgbGltaXQpOgogICAgdHJ5OgogICAgICAg"
        "IGZkID0gb3Mub3BlbihuYW1lLCBSRCwgZGlyX2ZkPWhlcmUpCiAgICBleGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAg"
        "cmV0dXJuIE5vbmUsIE5vbmUKICAgIHdpdGggb3MuZmRvcGVuKGZkLCAicmIiKSBhcyBpbnA6CiAgICAgICAgc3QgPSBvcy5mc3Rh"
        "dChpbnAuZmlsZW5vKCkpCiAgICAgICAgcmVxdWlyZShzdGF0LlNfSVNSRUcoc3Quc3RfbW9kZSkgYW5kIHN0LnN0X25saW5rID09"
        "IDEgYW5kIHN0LnN0X3NpemUgPD0gbGltaXQsCiAgICAgICAgICAgICAgICAicmVjb3ZlcnkgaW5wdXQgaXMgbm90IGFuIG93bmVk"
        "IGJvdW5kZWQgc2luZ2xlIGZpbGUiKQogICAgICAgIGJhc2VsaW5lID0gaWRlbnRpdHkoc3QpCiAgICAgICAgdmFsdWUgPSBpbnAu"
        "cmVhZChsaW1pdCsxKQogICAgICAgIHJlcXVpcmUobGVuKHZhbHVlKSA9PSBzdC5zdF9zaXplIGFuZAogICAgICAgICAgICAgICAg"
        "aWRlbnRpdHkob3MuZnN0YXQoaW5wLmZpbGVubygpKSkgPT0gYmFzZWxpbmUgPT0KICAgICAgICAgICAgICAgIGlkZW50aXR5KG9z"
        "LnN0YXQobmFtZSxkaXJfZmQ9aGVyZSxmb2xsb3dfc3ltbGlua3M9RmFsc2UpKSwgInJlY292ZXJ5IGZpbGUgY2hhbmdlZCBkdXJp"
        "bmcgcmVhZCIpCiAgICAgICAgcmV0dXJuIHZhbHVlLCBiYXNlbGluZQoKCmRlZiByZWFkX2VxdWFsKGhlcmUsIG5hbWUsIGxpbWl0"
        "KToKICAgIGEgPSBzY2FuKGhlcmUsbmFtZSxsaW1pdCkKICAgIHJlcXVpcmUoYSA9PSBzY2FuKGhlcmUsbmFtZSxsaW1pdCksICJy"
        "ZWNvdmVyeSBmaWxlIGlzIHVuc3RhYmxlIikKICAgIHJldHVybiBhCgoKZGVmIG1ha2UoaGVyZSwgYmxvYik6CiAgICBuYW1lID0g"
        "Ii5ibHVlLW1hcGlkLXVwZ3JhZGUtIiArIHRva2VuX2hleCgxNikKICAgIGZkID0gb3Mub3BlbihuYW1lLFdSLDBvNjAwLGRpcl9m"
        "ZD1oZXJlKQogICAgdHJ5OgogICAgICAgIHdpdGggb3MuZmRvcGVuKGZkLCJ3YiIpIGFzIG91dDoKICAgICAgICAgICAgb3V0Lndy"
        "aXRlKGJsb2IpCiAgICAgICAgICAgIG91dC5mbHVzaCgpCiAgICAgICAgICAgIG9zLmZzeW5jKG91dC5maWxlbm8oKSkKICAgICAg"
        "ICByZXF1aXJlKHJlYWRfZXF1YWwoaGVyZSxuYW1lLGxlbihibG9iKSlbMF0gPT0gYmxvYiwgInN0YWdlZCByZWNvdmVyeSBieXRl"
        "cyBkaWZmZXIiKQogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgb3MudW5saW5rKG5hbWUsZGlyX2ZkPWhlcmUpCiAg"
        "ICAgICAgcmFpc2UKICAgIHJldHVybiBuYW1lCgoKZGVmIHByb2JlX3NoYXJlZChoZXJlKToKICAgICIiIlJlcXVpcmUgcmVndWxh"
        "ci1maWxlIGF0b21pYyBvdmVyd3JpdGUgYmVmb3JlIGV2ZXIgbW9kaWZ5aW5nIGFuIG93bmVkIGlucHV0LiIiIgogICAgYSA9IGIg"
        "PSBOb25lCiAgICB0cnk6CiAgICAgICAgYSA9IG1ha2UoaGVyZSxiImJsdWUtb2xkIikKICAgICAgICBiID0gbWFrZShoZXJlLGIi"
        "Ymx1ZS1uZXciKQogICAgICAgIG9zLnJlcGxhY2UoYixhLHNyY19kaXJfZmQ9aGVyZSxkc3RfZGlyX2ZkPWhlcmUpCiAgICAgICAg"
        "YiA9IE5vbmUKICAgICAgICBzeW5jX2RpcihoZXJlLHNoYXJlZD1UcnVlKQogICAgICAgIHJlcXVpcmUocmVhZF9lcXVhbChoZXJl"
        "LGEsMzIpWzBdID09IGIiYmx1ZS1uZXciLCAiQW5kcm9pZCBmaWxlIHJlcGxhY2UgZmFpbGVkIHJlYWRiYWNrIikKICAgIGZpbmFs"
        "bHk6CiAgICAgICAgZm9yIG5hbWUgaW4gKGEsYik6CiAgICAgICAgICAgIGlmIG5hbWUgaXMgbm90IE5vbmU6CiAgICAgICAgICAg"
        "ICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgb3MudW5saW5rKG5hbWUsZGlyX2ZkPWhlcmUpCiAgICAgICAgICAgICAgICBl"
        "eGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAgICAgICAgICAgICAgcGFzcwogICAgICAgIHN5bmNfZGlyKGhlcmUsc2hh"
        "cmVkPVRydWUpCgoKZGVmIGluc3RhbGwoaGVyZSwgbGVhZiwgb3AsICosIHNoYXJlZCk6CiAgICBsaW1pdCA9IE1BWF9SVUJZIGlm"
        "IG9wLnBhdGggPT0gQVJDSElWRSBlbHNlIDMyNzY4CiAgICBiZWZvcmUgPSByZWFkX2VxdWFsKGhlcmUsbGVhZixsaW1pdCkKICAg"
        "IHJlcXVpcmUoYmVmb3JlWzBdID09IG9wLmJlZm9yZSwgInJlY292ZXJ5IGlucHV0IGlzIG5vdCBhdCB0aGUgcmVjb3JkZWQgc3Rh"
        "dGU6ICIrb3AucGF0aCkKICAgIGlmIG9wLmFmdGVyIGlzIE5vbmU6CiAgICAgICAgcmVxdWlyZShyZWFkX2VxdWFsKGhlcmUsbGVh"
        "ZixsaW1pdCkgPT0gYmVmb3JlIGFuZCBiZWZvcmVbMV0gaXMgbm90IE5vbmUsCiAgICAgICAgICAgICAgICAibGF1bmNoLXJlcXVl"
        "c3Qgb3duZXJzaGlwIGNoYW5nZWQiKQogICAgICAgIG9zLnVubGluayhsZWFmLGRpcl9mZD1oZXJlKQogICAgZWxzZToKICAgICAg"
        "ICB0bXAgPSBtYWtlKGhlcmUsIG9wLmFmdGVyKQogICAgICAgIHRyeToKICAgICAgICAgICAgcmVxdWlyZShyZWFkX2VxdWFsKGhl"
        "cmUsbGVhZixsaW1pdCkgPT0gYmVmb3JlLCAicmVjb3ZlcnkgYnl0ZXMgY2hhbmdlZCBiZWZvcmUgcmVwbGFjZW1lbnQiKQogICAg"
        "ICAgICAgICBpZiBvcC5iZWZvcmUgaXMgTm9uZToKICAgICAgICAgICAgICAgICMgUmVzdG9yZSB0aGUgZmluYWwgcmVxdWVzdCB2"
        "aWEgYW4gb3JkaW5hcnkgc2FtZS1kaXJlY3RvcnkgcmVuYW1lLgogICAgICAgICAgICAgICAgIyBUaGUgc3RvcHBlZCBydW50aW1l"
        "IGFuZCBzaW5nbGUgdHJhbnNmZXIgbGVhc2UgYXJlIHJlcXVpcmVkLgogICAgICAgICAgICAgICAgb3MucmVuYW1lKHRtcCxsZWFm"
        "LHNyY19kaXJfZmQ9aGVyZSxkc3RfZGlyX2ZkPWhlcmUpCiAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICBvcy5yZXBs"
        "YWNlKHRtcCxsZWFmLHNyY19kaXJfZmQ9aGVyZSxkc3RfZGlyX2ZkPWhlcmUpCiAgICAgICAgZmluYWxseToKICAgICAgICAgICAg"
        "dHJ5OgogICAgICAgICAgICAgICAgb3MudW5saW5rKHRtcCxkaXJfZmQ9aGVyZSkKICAgICAgICAgICAgZXhjZXB0IEZpbGVOb3RG"
        "b3VuZEVycm9yOgogICAgICAgICAgICAgICAgcGFzcwogICAgc3luY19kaXIoaGVyZSxzaGFyZWQ9c2hhcmVkKQogICAgcmVxdWly"
        "ZShyZWFkX2VxdWFsKGhlcmUsbGVhZixsaW1pdClbMF0gPT0gb3AuYWZ0ZXIsICJ1cGRhdGVkIHJlY292ZXJ5IGZpbGUgZmFpbGVk"
        "IHJlYWRiYWNrIikKCgpkZWYgYXBwbHkoZmRzLCBzdGVwcywgKiwgYmVmb3JlX3Jlc3VtZT1Ob25lLCBjaGVja3BvaW50PU5vbmUp"
        "OgogICAgIiIiQXBwbHkgdmVyaWZpZWQgY2hhbmdlcyBhZnRlciBhIHN1Y2Nlc3NmdWwgc2hhcmVkLWZpbGUgZmlsZXN5c3RlbSBw"
        "cm9iZS4KCiAgICBiZWZvcmVfcmVzdW1lIGlzIHRoZSBjYWxsZXIncyBmdWxsIGNhbmRpZGF0ZS1zb3VyY2UgYW5kIGlkZW50aXR5"
        "IHJlY2hlY2s7CiAgICBpdCBtdXN0IHJhaXNlIG9uIG1pc21hdGNoLCBiZWZvcmUgdGhlIGd1YXJkIGlzIHJlLWVuYWJsZWQuCiAg"
        "ICAiIiIKICAgIGV4cGVjdGVkX29yZGVyID0gKCgicHVibGljIixSRVFVRVNUKSwoInByaXZhdGUiLEFSQ0hJVkUpLCgicHJpdmF0"
        "ZSIsT1dORVIpLAogICAgICAgICAgICAgICAgICAgICAgKCJwdWJsaWMiLEFSQ0hJVkUpLCgicHVibGljIixPV05FUiksKCJwdWJs"
        "aWMiLEhBTkRPRkYpLAogICAgICAgICAgICAgICAgICAgICAgKCJqb3VybmFsIiwic3RhdGUuanNvbiIpLCgicHVibGljIixSRVFV"
        "RVNUKSkKICAgIHJlcXVpcmUoc2V0KGZkcykgPT0gc2V0KFBBVEhTKSBhbmQgdHVwbGUoKGxvYyxvcC5wYXRoKSBmb3IgbG9jLG9w"
        "IGluIHN0ZXBzKSA9PSBleHBlY3RlZF9vcmRlciBhbmQKICAgICAgICAgICAgc3RlcHNbMF1bMV0uYWZ0ZXIgaXMgTm9uZSBhbmQg"
        "c3RlcHNbLTFdWzFdLmJlZm9yZSBpcyBOb25lIGFuZCBiZWZvcmVfcmVzdW1lIGlzIG5vdCBOb25lLAogICAgICAgICAgICAicmVj"
        "b3ZlcnkgcmVxdWlyZXMgdGhyZWUgbG9ja2VkIHNjb3BlcyBhbmQgZmluYWwgZnVsbCB2ZXJpZmljYXRpb24iKQogICAgcmVxdWly"
        "ZShsZW4oeyhvcy5mc3RhdChmZCkuc3RfZGV2LG9zLmZzdGF0KGZkKS5zdF9pbm8pIGZvciBmZCBpbiBmZHMudmFsdWVzKCl9KSA9"
        "PSAzLAogICAgICAgICAgICAicmVjb3Zlcnkgc2NvcGUgZGlyZWN0b3J5IGFsaWFzIikKICAgIG9ic2VydmVkID0ge30KICAgIGZv"
        "ciBsb2NhdGlvbixvcCBpbiBzdGVwczoKICAgICAgICByZXF1aXJlKGxvY2F0aW9uIGluIFBBVEhTIGFuZCBvcC5wYXRoIGluIFBB"
        "VEhTW2xvY2F0aW9uXSwgInVuZXhwZWN0ZWQgcmVjb3ZlcnkgcGF0aCIpCiAgICAgICAga2V5ID0gKGxvY2F0aW9uLG9wLnBhdGgp"
        "CiAgICAgICAgaWYga2V5IGluIG9ic2VydmVkOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGxpbWl0ID0gTUFYX1JVQlkg"
        "aWYgb3AucGF0aD09QVJDSElWRSBlbHNlIDMyNzY4CiAgICAgICAgd2l0aCBwYXJlbnQoZmRzW2xvY2F0aW9uXSxvcC5wYXRoKSBh"
        "cyAoaGVyZSxsZWFmKToKICAgICAgICAgICAgb2JzZXJ2ZWRba2V5XSA9IHJlYWRfZXF1YWwoaGVyZSxsZWFmLGxpbWl0KVswXQog"
        "ICAgdG9kbyA9IHBlbmRpbmdfc3RlcHMoc3RlcHMsb2JzZXJ2ZWQpCiAgICBpZiBub3QgdG9kbzoKICAgICAgICBiZWZvcmVfcmVz"
        "dW1lKCkKICAgICAgICByZXR1cm4KICAgIHdpdGggcGFyZW50KGZkc1sicHVibGljIl0sUkVRVUVTVCkgYXMgKGhlcmUsXyk6CiAg"
        "ICAgICAgcHJvYmVfc2hhcmVkKGhlcmUpCiAgICBmb3IgbG9jYXRpb24sb3AgaW4gdG9kbzoKICAgICAgICBpZiBsb2NhdGlvbj09"
        "InB1YmxpYyIgYW5kIG9wLnBhdGg9PVJFUVVFU1QgYW5kIG9wLmJlZm9yZSBpcyBOb25lOgogICAgICAgICAgICBiZWZvcmVfcmVz"
        "dW1lKCkKICAgICAgICB3aXRoIHBhcmVudChmZHNbbG9jYXRpb25dLG9wLnBhdGgpIGFzIChoZXJlLGxlYWYpOgogICAgICAgICAg"
        "ICBpbnN0YWxsKGhlcmUsbGVhZixvcCxzaGFyZWQ9KGxvY2F0aW9uPT0icHVibGljIikpCiAgICAgICAgaWYgY2hlY2twb2ludDoK"
        "ICAgICAgICAgICAgY2hlY2twb2ludChsb2NhdGlvbixvcC5wYXRoKQo="
    ),
}


def retained_checkout(base, git):
    state=private_dir(base/PINNED_REVISION)
    project=private_dir(state/"project")
    protect_git_config(project,ORIGIN,git)
    require(git.out(project,"rev-parse","--verify","HEAD^{commit}")==PINNED_REVISION and
            git.run(project,"symbolic-ref","--quiet","HEAD",allowed=(1,)).returncode==1 and
            git.out(project,"rev-parse","--is-shallow-repository")=="true",
            "o cache não contém a revisão oficial já preparada")
    require(not git.out(project,"status","--porcelain=v1","--untracked-files=all","--ignored=matching"),
            "o cache antigo contém mudanças; nada foi executado")
    commit=git.run(project,"cat-file","commit",PINNED_REVISION).stdout
    require(sha1(f"commit {len(commit)}\0".encode("ascii")+commit).hexdigest()==PINNED_REVISION,
            "a revisão no cache não corresponde ao hash fixado")
    return project


def materialize_patch(directory):
    path=directory/"qa"/"mapid_lab"
    values={}
    for name,(expected,encoded) in PATCHES.items():
        require(re.fullmatch(r"android_[a-z0-9_]+\.py",name),"nome inválido no reparo")
        data=base64.b64decode(encoded,validate=True)
        require(sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()==expected,
                "o código do reparo não corresponde aos arquivos fixados")
        values[name]=data
    path.mkdir(parents=True,mode=0o700)
    for name,data in values.items():
        with (path/name).open("xb") as out:
            out.write(data)


RUNNER = '''import importlib
import importlib.abc
import importlib.util
import sys
from pathlib import Path
overlay, project, rev = sys.argv[1:]
package = "qa.mapid_lab."
patch_root = Path(overlay) / "qa/mapid_lab"
module_names = (
    "android_integrated_termux_launcher",
    "android_integrated_compile_boundary",
    "android_compiler_output_receipt",
    "android_integrated_no_json_upgrade",
    "android_integrated_no_json_upgrade_io",
    "android_integrated_no_json_session",
    "android_joiplay_entry_diagnostic",
    "android_joiplay_entry_probe",
    "android_joiplay_probe_publish",
    "android_joiplay_probe_launcher",
)
expected_files = {package + name: patch_root / (name + ".py") for name in module_names}

class ExactPatchFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        expected = expected_files.get(fullname)
        if expected is None:
            return None
        if not expected.is_file() or expected.resolve() != expected:
            raise ImportError("Módulo da correção ausente ou indireto: " + fullname)
        return importlib.util.spec_from_file_location(fullname, expected)

sys.path[:0] = [overlay, project]
sys.meta_path.insert(0, ExactPatchFinder())
for fullname, expected in expected_files.items():
    module = importlib.import_module(fullname)
    if Path(module.__file__).resolve() != expected:
        raise SystemExit("A versão antiga de um módulo foi recusada: " + fullname)
launcher = sys.modules[package + "android_joiplay_probe_launcher"]
launcher.main(rev, project_cache=Path(project))
'''


def main():
    require(__debug__,"execute sem otimização do Python")
    home=Path.home().resolve(strict=True)
    require(HOME.fullmatch(str(home)),"execute este arquivo no Termux, não no JoiPlay")
    git_path=shutil.which("git")
    require(git_path is not None,"o Git necessário ao cache não está disponível")
    private_dir(home)
    base=private_dir(private_dir(home/".cache",base=True)/CACHE)
    with one_session(base,PINNED_REVISION):
        project=retained_checkout(base,Git(git_path))
        with tempfile.TemporaryDirectory(prefix="patch-joiplay-probe-",dir=base) as tmp:
            overlay=Path(tmp)
            materialize_patch(overlay)
            return subprocess.run([sys.executable,"-I","-B","-u","-c",RUNNER,
                                    str(overlay),str(project),PINNED_REVISION],
                                   cwd=project,env=safe_env(),umask=0o077).returncode


if __name__=="__main__":
    try:
        rc=main()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        raise SystemExit("Diagnóstico não iniciado: "+str(exc))
    raise SystemExit(rc)
