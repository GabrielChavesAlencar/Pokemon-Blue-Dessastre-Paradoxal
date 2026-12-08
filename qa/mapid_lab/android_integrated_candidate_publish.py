"""Materialize only the owned manual verification copy, never a stable install."""
from contextlib import contextmanager
from io import BytesIO
import os
from pathlib import Path
import stat

from qa.mapid_lab import android_integrated_compile_handoff as io
from qa.mapid_lab.android_integrated_candidate_plan import describe_candidate
from qa.mapid_lab.android_integrated_compile_receipt import canonical_json, record, require
from qa.mapid_lab.android_integrated_hoenn_candidate import PREFIX, READY
from qa.mapid_lab.android_integrated_postcompile_plan import reject_unknown


def publish_candidate(recipe_root, workshop, download_dir, private_state, *, expected_source,
                      expected_owner, expected_transport, expected_output, hoenn_preimages,
                      original_archive, ordinary_archive, show_progress=False, _checkpoint=None):
    """Stream from the checked existing workshop; no additional private game copy."""
    workshop, download, state_dir = map(Path, (workshop,download_dir,private_state))
    nonce = expected_owner["nonce"]
    require(download.is_absolute() and download.name == "Download" and workshop.parent == download and
            state_dir.is_absolute() and not state_dir.is_relative_to(download) and not download.is_relative_to(state_dir),
            "manual candidate requires the owned Download workshop and separate private journal")
    destination = download/(PREFIX+nonce)
    if show_progress:
        print("Verificando o recibo do JoiPlay e os arquivos da oficina. A cópia ainda não começou.", flush=True)
    plan, generated = describe_candidate(
        recipe_root,workshop,destination,expected_source=expected_source,expected_owner=expected_owner,
        expected_transport=expected_transport,expected_output=expected_output,hoenn_preimages=hoenn_preimages,
        original_archive=original_archive,ordinary_archive=ordinary_archive,
    )
    require(plan["plan_only"] and not plan["publishable"] and READY not in plan["files"],
            "candidate plan closed or contains a ready marker")
    files = {name:{k:item[k] for k in ("size","sha256")} for name,item in plan["files"].items()}
    marker = canonical_json({"schema":1,"nonce":nonce,"scope_digest":plan["source_scope"]})
    files[READY] = record(marker)
    names = sorted(set(files)-{"Game.exe",READY}) + ["Game.exe",READY]
    require(0 < len(names) <= io.MAX_COUNT and set(generated) <= files.keys(),
            "unexpected manual candidate file count")

    @contextmanager
    def stream(src, name, _unused):
        if name == READY:
            yield BytesIO(marker)
        elif name in generated:
            yield BytesIO(generated[name])
        else:
            with io.source_stream(src,name,b"") as data:
                yield data

    if show_progress:
        from qa.mapid_lab.android_integrated_copy_progress import copy_progress
        require(_checkpoint is None,"duplicate manual progress observer")
        _checkpoint=copy_progress("Copiando a versão de teste",files,names)
    written = 0
    with (io.absolute_dir(workshop) as src, io.absolute_dir(download) as shared,
          io.private_lock(state_dir,"candidate-"+nonce) as journal):
        binding = {"schema":1,"source":io.identity(os.fstat(src)),
                   "download":io.identity(os.fstat(shared)),
                   "inventory":record(canonical_json(files))["sha256"]}
        state = io.state_read(journal)
        if state is None:
            os.mkdir(destination.name,0o700,dir_fd=shared)  # exclusive name claim; never overwrite
            io.sync_dir(shared,shared=True)
        dest = os.open(destination.name,io.DIR,dir_fd=shared)
        try:
            binding["workshop"] = io.identity(os.fstat(dest))
            require(binding["workshop"] != binding["source"], "candidate aliases compiled workshop")
            if state is None:
                state = {**binding,"next":0,"current":None}
                io.state_write(journal,state)
            require(type(state) is dict and state.keys() == binding.keys()|{"next","current"}
                    and all(state[k] == v for k,v in binding.items()) and type(state["next"]) is int
                    and 0 <= state["next"] <= len(names) and (state["current"] is None or
                    (state["next"] < len(names) and type(state["current"]) is dict and
                     state["current"].keys() == {"identity"})),
                    "manual candidate journal or destination changed")
            start = state["next"]
            if start < len(names)-1:
                require(io.no_entry(dest,READY), "premature manual candidate marker")
            if show_progress and start:
                print(f"Conferindo {start}/{len(names)} arquivos da cópia anterior.", flush=True)
            for name in names[:start]:
                io.verify_existing(dest,name,files[name])
            if show_progress and start < len(names):
                print("Montando a edição de teste em uma pasta separada.", flush=True)
            for name in names[start:]:
                if name == READY and state["current"] is None:
                    reject_unknown(dest,{rel:meta for rel,meta in files.items() if rel!=READY})
                written += io.append_one(src,dest,journal,state,name,files[name],b"",_checkpoint,reader=stream)
            reject_unknown(dest,files)
            observed=os.stat(destination.name,dir_fd=shared,follow_symlinks=False)
            require(stat.S_ISDIR(observed.st_mode) and io.identity(observed)==binding["workshop"],
                    "manual candidate folder was replaced")
        finally:
            os.close(dest)
    return {"path":destination,"entrypoint":destination/"Game.exe","bytes_appended":written,
            "manual_verification_only":True,"stable_installed":False,"native_play_verified":False}
