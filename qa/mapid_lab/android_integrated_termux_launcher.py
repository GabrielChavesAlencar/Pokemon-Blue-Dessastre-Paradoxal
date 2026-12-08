"""Private Termux driver for the integrated MapID compiler workshop.

This module stages user-run JoiPlay compilation and an isolated candidate.
It cannot claim a final installation or edit an old game.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import sys

from qa.mapid_lab.android_integrated_termux_context import HOME, LEASE, ORIGIN, REV, SCOPE, SESSION
from qa.mapid_lab.android_integrated_compile_boundary import ERROR, PREFIX, RECEIPT
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_compile_receipt import SOURCE, OWNER, canonical_json, validate_owner, validate_source

DOWNLOAD=Path("/storage/emulated/0/Download")
TOKEN_SIZE=32
BOOTSTRAP_CHANNEL="android-mapid-integrated-bootstrap"
BOOTSTRAP_CACHE="BlueMapID-Android-Integrado-bootstrap"
PREPARED_REPAIR_REVISION="4259be61ba7efaca4a01e0e9033450122eec4a25"
MAX_JSON=12_000_000


def require(ok,message):
    if not ok:
        raise ValueError(message)


def plain(path, *, limit=MAX_JSON):
    require(path.resolve(strict=True)==path and path.is_file() and not path.is_symlink(),
            "arquivo do instalador não é local")
    st=path.stat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=limit,
            "arquivo do instalador fora do limite")
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    require(len(raw)==st.st_size,"arquivo mudou durante a leitura")
    return raw


def read_json(path):
    raw=plain(path)
    value=json.loads(raw)
    require(raw==canonical_json(value),"recibo inválido")
    return value


def private_dir(path, *, create=False):
    if create:
        path.mkdir(mode=0o700,exist_ok=True)
    require(path.resolve(strict=True)==path and path.is_dir() and not path.is_symlink(),
            "cache indireto ou inexistente")
    st=path.stat()
    require(st.st_uid==os.getuid() and not st.st_mode & 0o077, "cache requer acesso privado")
    return path


def write_private(path,value):
    scratch=path.with_name(path.name+"."+secrets.token_hex(8))
    with scratch.open("xb") as out:
        out.write(canonical_json(value))
        out.flush()
        os.fsync(out.fileno())
    os.replace(scratch,path)


def status(download, owner):
    nonce,scope=owner["nonce"],owner["scope_digest"]
    target=download/(PREFIX+nonce)
    if not target.exists() and not target.is_symlink():
        return "transfer",target
    require(target.resolve(strict=True)==target and target.is_dir() and not target.is_symlink(),
            "pasta pública do compilador foi trocada")
    marker=target/HANDOFF
    if not marker.exists() and not marker.is_symlink():
        return "transfer",target
    h=read_json(marker)
    require(type(h) is dict and h.keys()=={"schema","file_count","nonce","scope_digest","transport_sha256"}
            and type(h["schema"]) is int and h["schema"]==1 and h["nonce"]==nonce and h["scope_digest"]==scope
            and type(h["file_count"]) is int and 1019<=h["file_count"]<=65536
            and isinstance(h["transport_sha256"],str) and len(h["transport_sha256"])==64
            and all(c in "0123456789abcdef" for c in h["transport_sha256"]),
            "oficina pública tem outro recibo")
    if (target/ERROR).exists():
        return "compile_error",target
    if (target/RECEIPT).exists():
        return "compile_output_unverified",target
    return "open_joiplay",target


def checked_bootstrap(cache, home, revision):
    cache=Path(cache)
    expected=home/".cache"/BOOTSTRAP_CACHE/revision/"project"
    require(cache==expected,"cache de inicialização não é desta revisão")
    for path in (cache.parent.parent,cache.parent,cache,cache/".git"):
        private_dir(path)
    owner=read_json(cache.parent/"bootstrap-owner.json")
    require(owner==dict(schema=1,channel=BOOTSTRAP_CHANNEL,revision=revision,origin=ORIGIN),
            "recibo privado da inicialização não confere")
    def read_git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(cache),*args],
                                       text=True,timeout=30).strip()
    require(read_git("rev-parse","--verify","HEAD")==revision and read_git("remote","get-url","origin")==ORIGIN
            and read_git("status","--porcelain=v1","--untracked-files=all")=="",
            "os arquivos da revisão privada foram alterados")
    return cache


def adopt_project(cache, project, revision):
    require(project.is_absolute() and project.name=="project" and not project.exists() and not project.is_symlink()
            and cache!=project and project.parent.resolve(strict=True)==project.parent,
            "a oficina precisa de um checkout novo e separado")
    subprocess.run(["git","--no-replace-objects","-C",str(cache),"worktree","add",
                    "--quiet","--detach",str(project),revision],check=True,timeout=120)
    project.chmod(0o700)
    require(project.resolve(strict=True)==project and project.is_dir(),"checkout privado não confere")


def prepare_new(session, revision, bootstrap_cache=None, *, regional_merged_pbs=None):
    project=session/"project"
    scratch=private_dir(session/"scratch",create=True)
    write_private(session/LEASE,dict(schema=1,channel=SCOPE,revision=revision,session=session.name))
    if bootstrap_cache is not None:
        adopt_project(bootstrap_cache,project,revision)
    else:
        project.mkdir(mode=0o700)
        def git(*args, timeout=120):
            subprocess.run(["git","--no-replace-objects","-C",str(project),*args],check=True,timeout=timeout)
        git("init","-q")
        git("remote","add","origin",ORIGIN)
        git("fetch","--quiet","--no-tags","--depth=1","origin",revision,timeout=900)
        git("checkout","--quiet","--detach",revision)
    env={**os.environ,"PYTHONPATH":os.pathsep.join((str(project/"qa/mapid_lab"),str(project))),
         "PYTHONDONTWRITEBYTECODE":"1"}
    env.pop("GH_TOKEN",None)
    command = [sys.executable,"-u",project/"qa/mapid_lab/android_integrated_workshop.py",scratch,"--termux"]
    if regional_merged_pbs is not None:
        command.extend(("--regional-merged-pbs",regional_merged_pbs))
    subprocess.run(command,cwd=project,env=env,check=True,timeout=7200)
    return project,scratch


def export_manual_candidate(project, scratch, session, private_stage, target, source, owner):
    from qa.mapid_lab.android_integrated_candidate_publish import publish_candidate
    from qa.mapid_lab.android_integrated_compile_handoff import build_transport_inventory
    from qa.mapid_lab.android_compiler_output_receipt import MAX_RECEIPT
    from qa.mapid_lab.android_integrated_compile_receipt import OUTPUT, MAX_RUBY, HOENN_SIMPLE_DOORS
    require(owner.get("schema")==2,"a oficina antiga não tem o novo recibo de compilação")
    raw=plain(target/OUTPUT,limit=MAX_RECEIPT)
    output=json.loads(raw)
    require(canonical_json(output)==raw,"o recibo de compilação não é canônico")
    inventory=build_transport_inventory(private_stage,source,owner)
    if source["schema"] == 2:
        from qa.mapid_lab.android_native_regional_output import verify_owned
        regional = verify_owned(target,source,owner,inventory,output)
        print("Tabelas regionais verificadas: "+str(regional),flush=True)
    state=private_dir(session/"candidate-private",create=True)
    return publish_candidate(
        project,target,DOWNLOAD,state,expected_source=source,expected_owner=owner,
        expected_transport=inventory,expected_output=output,
        hoenn_preimages={rel:plain(private_stage/rel,limit=MAX_RUBY) for rel in HOENN_SIMPLE_DOORS},
        original_archive=plain(scratch/"original-archive.rxdata",limit=MAX_RUBY),
        ordinary_archive=plain(scratch/"ordinary-archive.rxdata",limit=MAX_RUBY), show_progress=True,
    )


def select_work_revision(revision, resume_prepared):
    require(type(resume_prepared) is bool and REV.fullmatch(revision),
            "modo de recuperação ou revisão inválida")
    return PREPARED_REPAIR_REVISION if resume_prepared else revision


def required_active_workshop(active, *, resume_prepared):
    if active.exists() or active.is_symlink():
        return read_json(active)
    require(not resume_prepared,
            "Não encontrei a montagem pronta desta tentativa. Não baixei de novo arquivos nem mexi no jogo.")
    return None


def recover_existing_json(stage, download, session, scratch, source, owner):
    from qa.mapid_lab.android_integrated_compile_receipt import MAX_RUBY
    from qa.mapid_lab.android_integrated_no_json_session import migrate
    state=private_dir(session/"handoff-private")
    print("Verificando e reaproveitando a cópia pronta. Não é necessário baixar os mapas de novo.",flush=True)
    migrated=migrate(stage,download,state,source=source,owner=owner,
                     original=plain(scratch/"original-archive.rxdata",limit=MAX_RUBY),
                     ordinary=plain(scratch/"ordinary-archive.rxdata",limit=MAX_RUBY))
    refreshed=read_json(stage/OWNER)
    validate_owner(source,refreshed)
    require(refreshed["nonce"]==owner["nonce"] and refreshed["scope_digest"]==owner["scope_digest"],
            "a recuperação mudou a identidade da compilação")
    if migrated:
        print("Correção de JSON aplicada à oficina existente.",flush=True)
    return refreshed


def main(revision, *, bootstrap_protocol=None, project_cache=None, resume_prepared=False,
         recover_joiplay_json=False, regional_merged_pbs=None):
    require(__debug__ and REV.fullmatch(revision),"use uma revisão fixa do projeto, sem otimização do Python")
    require(type(recover_joiplay_json) is bool and (not recover_joiplay_json or resume_prepared),
            "a correção de JSON só funciona na oficina existente")
    require(not resume_prepared or regional_merged_pbs is None,
            "não importar preparação nova para uma sessão anterior")
    home=Path.home().resolve(strict=True)
    require(HOME.fullmatch(str(home)),"execute no Termux, não no JoiPlay")
    require((bootstrap_protocol is None and project_cache is None) or
            (bootstrap_protocol==1 and project_cache is not None),"versão do inicializador não aceita")
    bootstrap_cache=checked_bootstrap(project_cache,home,revision) if project_cache is not None else None
    require(DOWNLOAD.resolve(strict=True)==DOWNLOAD and DOWNLOAD.is_dir(),"autorize o armazenamento do Termux")
    missing=[tool for tool in ("git","bsdtar","openssl") if not shutil.which(tool)]
    if not (shutil.which("7z") or shutil.which("7zz")):
        missing.append("7z")
    require(not missing,"dependências do Termux não encontradas: "+", ".join(missing))
    cache_dir=home/".cache"
    cache_dir.mkdir(mode=0o700,exist_ok=True)
    require(cache_dir.resolve(strict=True)==cache_dir and cache_dir.stat().st_uid==os.getuid(),
            "cache base inválido")
    root=private_dir(cache_dir/"BlueMapID-Android-Integrado-build",create=True)
    work_revision=select_work_revision(revision,resume_prepared)
    work=private_dir(root/work_revision,create=not resume_prepared)
    fd=os.open(work/"workshop.lock",os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600)
    with os.fdopen(fd,"r+b") as lock:
        require(os.fstat(lock.fileno()).st_nlink==1,"trava indireta")
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        active=work/"active.json"
        current=required_active_workshop(active,resume_prepared=resume_prepared)
        if current is not None:
            require(regional_merged_pbs is None,
                    "a oficina ativa só retoma a mesma origem; omita a captura e execute novamente")
            require(type(current) is dict and current.keys()=={"schema","revision","session"} and
                    current["schema"]==1 and current["revision"]==work_revision and
                    isinstance(current["session"],str) and SESSION.fullmatch(current["session"]),
                    "sessão privada não reconhecida")
            session=private_dir(work/current["session"])
            scratch=private_dir(session/"scratch")
            project=private_dir(session/"project")
            if resume_prepared:
                from qa.mapid_lab.android_integrated_termux_context import verified
                require(verified(project,scratch)==work_revision,"oficina anterior não verificada")
                print("Reaproveitando a montagem já pronta, sem remontar as fontes.",flush=True)
        else:
            require(regional_merged_pbs is not None,
                    "a oficina nova exige os seis PBS nativos autenticados da fusão DBK; nenhum download iniciado")
            from qa.mapid_lab.android_fresh_regional_runtime import read_native_merge_snapshot
            regional_merged_pbs = Path(regional_merged_pbs).absolute()
            read_native_merge_snapshot(regional_merged_pbs,home)
            session=private_dir(work/("session-"+secrets.token_hex(16)),create=True)
            project,scratch=prepare_new(session,revision,bootstrap_cache=bootstrap_cache,
                                        regional_merged_pbs=regional_merged_pbs)

        candidates=[p for p in scratch.glob(PREFIX+"*") if p.is_dir() and not p.is_symlink()]
        require(len(candidates)==1,"oficina não produziu uma única pasta temporária")
        source=read_json(candidates[0]/SOURCE)
        owner=read_json(candidates[0]/OWNER)
        validate_source(source)
        validate_owner(source,owner)
        require(source["revision"]==work_revision and candidates[0].name==PREFIX+owner["nonce"],
                "revisão/identidade da oficina não confere")
        if not resume_prepared:
            from qa.mapid_lab.android_fresh_regional_runtime import validate_fresh_compiler
            from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE, MAX_RUBY
            validate_fresh_compiler(source,owner,plain(candidates[0]/ARCHIVE,limit=MAX_RUBY))
        if not current:
            write_private(active,dict(schema=1,revision=revision,session=session.name))

        if recover_joiplay_json:
            require(current is not None, "a montagem existente é necessária para recuperar JSON")
            owner=recover_existing_json(candidates[0],DOWNLOAD,session,scratch,source,owner)

        result, target=status(DOWNLOAD,owner)
        require(not recover_joiplay_json or result!="transfer", "a cópia existente não está pronta para abrir; nenhuma recópia foi iniciada")
        if result=="transfer":
            # Only the explicitly trusted checkout supplies the transport helper.
            from qa.mapid_lab.android_integrated_compile_handoff import build_transport_inventory, order, publish_compiler_workshop
            from qa.mapid_lab.android_integrated_copy_progress import copy_progress
            inventory=build_transport_inventory(candidates[0],source,owner)
            state=private_dir(session/"handoff-private",create=True)
            print(f"Copiando a oficina para Downloads ({len(inventory)} arquivos)...",flush=True)
            progress=copy_progress("Copiando a oficina",inventory,order(inventory))
            delivery=publish_compiler_workshop(candidates[0],DOWNLOAD,state,expected_source=source,
                                              expected_owner=owner,expected_transport=inventory,_checkpoint=progress)
            require(Path(delivery["path"])==target,"o destino temporário mudou")
            result,target=status(DOWNLOAD,owner)
        if result=="compile_error":
            print("O JoiPlay registrou erro de compilação. Não alterei o jogo instalado.")
            print(target/ERROR)
        elif result=="compile_output_unverified":
            print("Verificando a compilação e montando a edição integrada para teste...",flush=True)
            out=export_manual_candidate(project,scratch,session,candidates[0],target,source,owner)
            require(out["manual_verification_only"] and not out["stable_installed"],"destino protegido incorreto")
            print("Edição integrada pronta para teste no JoiPlay, com save separado:")
            print(out["entrypoint"])
            print("Abra este novo Game.exe no JoiPlay. A instalação antiga não foi alterada.")
        else:
            require(result=="open_joiplay","a oficina não terminou a transferência")
            print("Abra este Game.exe temporário no JoiPlay para compilar:")
            print(target/"Game.exe")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Preparação integrada MapID para Termux.")
    parser.add_argument("revision")
    parser.add_argument("--bootstrap-protocol",type=int)
    parser.add_argument("--project-cache",type=Path)
    parser.add_argument("--regional-merged-pbs",type=Path)
    parser.add_argument("--resume-4259-workshop",action="store_true")
    parser.add_argument("--recover-joiplay-json",action="store_true")
    args=parser.parse_args()
    try:
        main(args.revision,bootstrap_protocol=args.bootstrap_protocol,project_cache=args.project_cache,
             resume_prepared=args.resume_4259_workshop,regional_merged_pbs=args.regional_merged_pbs)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        raise SystemExit("Oficina não concluída: "+str(exc))
