"""Standalone, source-pinned Termux bootstrap for Blue MapID Android.

Recovery entry for the already prepared MapID integrated Android workshop.
It intentionally never creates a replacement workshop if the checkpoint is absent.
"""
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


def checkout_owned(base, revision, git, *, origin=ORIGIN):
    """Stage/check the private cache. Caller owns the per-revision lock."""
    require(type(revision) is str and REV.fullmatch(revision),"o instalador precisa de uma revisão fixa")
    require(origin == ORIGIN or git.local_fixture and origin.startswith("file://"),
            "origem fora do projeto oficial")
    state = private_dir(base/revision,create=True)
    own_parent(state,revision,origin)
    project = private_dir(state/"project",create=True)
    control = project/".git"
    if not control.exists() and not control.is_symlink():
        require(not any(project.iterdir()), "não substituí um diretório Git ocupado")
        git.run(project,"init","--quiet","--template=")
        git.run(project,"remote","add","origin",origin)
    protect_git_config(project,origin,git)

    def head():
        result=git.run(project,"rev-parse","--verify","HEAD^{commit}",allowed=(0,128))
        return result.stdout.decode("ascii").strip() if result.returncode == 0 else None

    present = head()
    require(present in (None, revision),"o cache tem outra revisão; nada foi executado")
    clean = lambda: not git.out(project,"status","--porcelain=v1","--untracked-files=all","--ignored=matching")
    require(clean(),"o cache contém arquivos alterados ou inesperados; não substituí nada")
    if present is None:
        known = git.run(project,"cat-file","-t",revision,allowed=(0,128))
        if known.returncode != 0:
            for attempt in range(3):
                try:
                    git.run(project,"fetch","--quiet","--no-tags","--depth=1","origin",revision,timeout=360)
                    break
                except (ValueError,subprocess.TimeoutExpired) as exc:
                    if attempt == 2:
                        raise ValueError("Download da revisão interrompido. Tente o mesmo comando novamente.") from exc
        require(git.out(project,"cat-file","-t",revision)=="commit","o download não trouxe a revisão fixa")
        git.run(project,"checkout","--quiet","--detach",revision,timeout=240)
    require(head() == revision and clean() and
            git.run(project,"symbolic-ref","--quiet","HEAD",allowed=(1,)).returncode==1 and
            git.out(project,"rev-parse","--is-shallow-repository")=="true",
            "o checkout raso e limpo da revisão não confere")
    commit = git.run(project,"cat-file","commit",revision).stdout
    require(sha1(f"commit {len(commit)}\0".encode("ascii")+commit).hexdigest()==revision,
            "os bytes do commit não correspondem à revisão fixa")
    protect_git_config(project,origin,git)
    return project,present is not None


def invoke_core(project, revision):
    path = project / (ENTRY.replace(".","/")+".py")
    st = path.lstat()
    require(path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1,
            "a revisão não contém o iniciador oficial esperado")
    with os.fdopen(os.open(path,os.O_RDONLY|O_SAFE),"rb") as source:
        api=source.read(524289)
    require(len(api)<=524288 and b"--bootstrap-protocol" in api and b"--project-cache" in api and b"--resume-4259-workshop" in api,
            "esta revisão ainda não aceita o comando único; não baixei uma segunda cópia")
    command=[sys.executable,"-E","-s","-B","-u","-m",ENTRY,revision,
             "--bootstrap-protocol",PROTOCOL,"--project-cache",str(project),"--resume-4259-workshop"]
    # The core performs its own validation and phase selection. Never fall
    # back to an older entry that would fetch a second checkout.
    return subprocess.run(command,cwd=project,env=safe_env(),umask=0o077).returncode


def main():
    require(__debug__ and type(PINNED_REVISION) is str and REV.fullmatch(PINNED_REVISION),
            "este arquivo é um modelo de teste; ainda não há uma revisão de entrega")
    home = Path.home().resolve(strict=True)
    require(HOME.fullmatch(str(home)),"execute este arquivo no Termux, não no JoiPlay")
    git_path = shutil.which("git")
    require(git_path is not None,"No Termux, instale o Git com: pkg install git")
    private_dir(home)
    cache = private_dir(home/".cache",create=True,base=True)
    base = private_dir(cache/CACHE,create=True)
    with one_session(base,PINNED_REVISION):
        project,reused=checkout_owned(base,PINNED_REVISION,Git(git_path))
        print("Revisão já no cache." if reused else "Revisão oficial preparada.",flush=True)
        return invoke_core(project,PINNED_REVISION)


if __name__ == "__main__":
    try:
        rc=main()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        raise SystemExit("MapID não iniciado: "+str(exc))
    raise SystemExit(rc)
