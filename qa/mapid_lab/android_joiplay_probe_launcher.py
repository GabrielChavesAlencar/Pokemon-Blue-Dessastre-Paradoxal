"""Termux-only opt-in route for the completed repair; it cannot compile or install."""
import fcntl
import os
from pathlib import Path
import stat

from qa.mapid_lab import android_integrated_termux_launcher as l
from qa.mapid_lab.android_integrated_compile_receipt import MAX_RUBY
from qa.mapid_lab.android_integrated_termux_context import verified
from qa.mapid_lab.android_joiplay_entry_probe import probe_payload
from qa.mapid_lab.android_joiplay_probe_publish import write_probe


def existing_probe(home, download):
    revision=l.PREPARED_REPAIR_REVISION
    work=l.private_dir(home/".cache"/"BlueMapID-Android-Integrado-build"/revision)
    fd=os.open(work/"workshop.lock",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as lock:
        st=os.fstat(lock.fileno())
        l.require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.geteuid() and not st.st_mode&0o077,
                  "trava anterior do compilador não confere")
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        receipt=l.read_json(work/"active.json")
        l.require(type(receipt) is dict and receipt.keys()=={"schema","revision","session"} and
                  type(receipt["schema"]) is int and receipt["schema"]==1 and receipt["revision"]==revision and
                  type(receipt["session"]) is str and l.SESSION.fullmatch(receipt["session"]),
                  "sessão privada não reconhecida")
        session=l.private_dir(work/receipt["session"])
        project=l.private_dir(session/"project")
        scratch=l.private_dir(session/"scratch")
        l.require(verified(project,scratch)==revision,"oficina anterior não verificada")
        candidates=list(scratch.glob(l.PREFIX+"*"))
        l.require(len(candidates)==1,"oficina existente não é única")
        stage=l.private_dir(candidates[0])
        source=l.read_json(stage/l.SOURCE)
        owner=l.read_json(stage/l.OWNER)
        l.validate_source(source)
        l.validate_owner(source,owner)
        l.require(source["revision"]==revision and stage.name==l.PREFIX+owner["nonce"],
                  "identidade da oficina existente não confere")
        l.require(l.status(download,owner)[0]=="open_joiplay","oficina não está na etapa de entrada no JoiPlay")
        data=probe_payload(stage,download,l.private_dir(session/"handoff-private"),source=source,owner=owner,
                           original=l.plain(scratch/"original-archive.rxdata",limit=MAX_RUBY),
                           ordinary=l.plain(scratch/"ordinary-archive.rxdata",limit=MAX_RUBY))
        return write_probe(download,owner["nonce"],data)


def main(revision, *, project_cache):
    home=Path.home().resolve(strict=True)
    l.require(__debug__ and l.REV.fullmatch(revision) and l.HOME.fullmatch(str(home)),
              "rode o diagnóstico no Termux, sem modo otimizado")
    l.checked_bootstrap(project_cache,home,revision)
    exe=existing_probe(home,l.DOWNLOAD)
    print("Diagnóstico pronto. Não é o jogo e não altera os saves.",flush=True)
    print(exe,flush=True)
