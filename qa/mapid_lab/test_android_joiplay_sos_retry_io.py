from pathlib import Path
import os
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement
from qa.mapid_lab.android_joiplay_sos_retry_io import BEFORE,AFTER,apply_retry
from qa.mapid_lab.android_joiplay_sos_retry_plan import LOG
from qa.mapid_lab.android_integrated_compile_receipt import CACHE,ENGINE_REQUEST,REQUEST,STAGE


class RetryIO(TestCase):
    def test_resumes_without_adopting_a_changed_preimage(self):
        pbs="PBS/pokemon.txt"
        order=BEFORE+(("public",pbs),)+AFTER
        for checkpoint in range(len(order)+1):
            with self.subTest(checkpoint=checkpoint), tempfile.TemporaryDirectory() as folder:
                root=Path(folder)
                dirs={k:root/k for k in ("public","private","journal")}
                for path in dirs.values():
                    path.mkdir()
                steps=[]
                snapshot={}
                save=dirs["public"]/"Game.rxdata"
                save.write_bytes(b"unrelated")
                for idx,(target,path) in enumerate(order):
                    a=b"X"*50000 if path in (CACHE,LOG,pbs) else b"before"
                    b=None if path in (CACHE,LOG,STAGE) or idx==0 else b"after"
                    if idx==len(order)-1 or path==ENGINE_REQUEST:
                        a=None
                    snapshot.setdefault((target,path),a)
                    steps.append((target,Replacement(path,a,b)))
                for loc,op in steps[:checkpoint]:
                    snapshot[loc,op.path]=op.after
                for (loc,path),raw in snapshot.items():
                    f=dirs[loc]/path
                    f.parent.mkdir(parents=True,exist_ok=True)
                    if raw is not None:
                        f.write_bytes(raw)
                fds={k:os.open(p,os.O_RDONLY|os.O_DIRECTORY) for k,p in dirs.items()}
                called=[]
                try:
                    assert apply_retry(fds,steps,durable_check=lambda:called.append("evidence"),
                                       before_resume=lambda:called.append("ready"))==(checkpoint!=len(order))
                    self.assertEqual(called,["evidence","ready"])
                    self.assertEqual((dirs["public"]/pbs).read_bytes(),b"after")
                    self.assertEqual((dirs["public"]/REQUEST).read_bytes(),b"after")
                    self.assertEqual(save.read_bytes(),b"unrelated")
                finally:
                    for fd in fds.values():
                        os.close(fd)
