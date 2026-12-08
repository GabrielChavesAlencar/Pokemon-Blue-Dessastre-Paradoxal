"""Dispatch only the retained Android workshop, with the exact controller retry."""
import json
from pathlib import Path

from qa.mapid_lab import android_integrated_termux_launcher as launcher
from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, OWNER, OUTPUT, HOENN_SIMPLE_DOORS, canonical_json, validate_owner,
)
from qa.mapid_lab.android_joiplay_controller_retry_session import migrate


def repair(stage,download,session,scratch,source,owner):
    print("Reaproveitando a oficina existente para corrigir os controles.",flush=True)
    applied=migrate(stage,download,launcher.private_dir(session/"handoff-private"),
                    source=source,owner=owner,
                    original=launcher.plain(scratch/"original-archive.rxdata",limit=MAX_RUBY),
                    ordinary=launcher.plain(scratch/"ordinary-archive.rxdata",limit=MAX_RUBY))
    final=launcher.read_json(stage/OWNER)
    validate_owner(source,final)
    launcher.require((final["nonce"],final["scope_digest"])==(owner["nonce"],owner["scope_digest"]),
                     "a oficina de compilação não é a mesma")
    if applied:
        print("Arquivo original de compatibilidade do JoiPlay restaurado. Nenhum mapa foi baixado.",flush=True)
    return final


def candidate(project,scratch,session,private_stage,target,source,owner):
    from qa.mapid_lab.android_integrated_candidate_publish import publish_candidate
    from qa.mapid_lab.android_integrated_compile_handoff import build_transport_inventory
    from qa.mapid_lab.android_compiler_output_receipt import MAX_RECEIPT
    raw=launcher.plain(target/OUTPUT,limit=MAX_RECEIPT)
    output=json.loads(raw)
    launcher.require(canonical_json(output)==raw,"recibo de compilação inválido")
    print("Conferindo os arquivos originais da montagem. Não haverá novo download.", flush=True)
    inventory=build_transport_inventory(private_stage,source,owner)
    original=launcher.plain(scratch/"original-archive.rxdata",limit=MAX_RUBY)
    normal=launcher.plain(scratch/"ordinary-archive.rxdata",limit=MAX_RUBY)
    return publish_candidate(
        project,target,launcher.DOWNLOAD,launcher.private_dir(session/"candidate-private",create=True),
        expected_source=source,expected_owner=owner,expected_transport=inventory,expected_output=output,
        hoenn_preimages={rel:launcher.plain(private_stage/rel,limit=MAX_RUBY) for rel in HOENN_SIMPLE_DOORS},
        original_archive=original,ordinary_archive=normal,show_progress=True,
    )


def main(revision, project_cache):
    launcher.recover_existing_json=repair
    launcher.export_manual_candidate=candidate
    launcher.main(revision,bootstrap_protocol=1,project_cache=Path(project_cache),
                  resume_prepared=True,recover_joiplay_json=True)
