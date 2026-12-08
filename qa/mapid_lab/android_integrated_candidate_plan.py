"""Plan a nonce-bound manual verification copy, not an installer or release."""
from pathlib import Path
import json

from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, KANTO_RUNTIME, RUNTIME_SOURCE_SCHEMA, canonical_json, directory, observe, record, require,
)
from qa.mapid_lab.android_integrated_hoenn_candidate import (
    FIXED, PREFIX, PROVIDER, STAMP, render_manual_candidate, trusted_stamp, with_manual_boot,
)
from qa.mapid_lab.android_integrated_postcompile_plan import STABLE, plan_postcompile


def describe_candidate(recipe_root, workshop, destination, *, expected_source, expected_owner,
                       expected_transport, expected_output, hoenn_preimages,
                       original_archive, ordinary_archive):
    """Read and attest the workshop, then compute only four exact replacement blobs.

    Return the planned copy with its own name and save namespace. The caller must
    still select the owned transport and verify each source again when copying.
    """
    require(expected_source.get('schema') == RUNTIME_SOURCE_SCHEMA,
            'Oficina anterior sem a prova Kanto da montagem. Esta sessão fica intacta; '
            'use uma nova oficina com os arquivos regionais verificados.')
    workshop, destination = map(Path, (workshop, destination))
    nonce = expected_owner.get("nonce")
    require(isinstance(nonce, str) and workshop.is_absolute() and destination.is_absolute() and
            ".." not in workshop.parts and ".." not in destination.parts and
            destination.parent == workshop.parent and destination.name == PREFIX + nonce,
            "manual candidate must be a separate sibling with the exact owned nonce")
    checked = plan_postcompile(
        workshop, destination.parent / STABLE, expected_source=expected_source,
        expected_owner=expected_owner, expected_transport=expected_transport,
        expected_output=expected_output, hoenn_preimages=hoenn_preimages,
        original_archive=original_archive, ordinary_archive=ordinary_archive,
    )
    chosen = checked["files"]
    require(KANTO_RUNTIME <= chosen.keys(), "manual candidate lost pinned Kanto runtime proofs")
    require((FIXED | {"Game.exe"}) <= chosen.keys() and not ({STAMP, PROVIDER} & chosen.keys()),
            "manual candidate is missing exact Hoenn assets or already contains a provider")
    with directory(workshop) as root:
        cfg = json.loads(observe(root, "mkxp.json", {k: chosen["mkxp.json"][k]
                                                      for k in ("size", "sha256")}, keep=True))
    cfg["dataPathApp"] = "Android Verificacao " + nonce
    cfg["windowTitle"] = "Blue MapID - teste Android"
    launch = canonical_json(cfg)
    bound = {rel: chosen[rel]["sha256"] for rel in FIXED}
    bound["mkxp.json"] = record(launch)["sha256"]
    stamp = trusted_stamp(nonce, checked["source_scope"],
                          record(canonical_json(expected_output))["sha256"], bound)
    provider = render_manual_candidate(Path(recipe_root), stamp, record(stamp)["sha256"])
    generated = {
        ARCHIVE: with_manual_boot(ordinary_archive), "mkxp.json": launch,
        STAMP: stamp, PROVIDER: provider,
    }
    files = {**chosen, **{rel: {"origin": "private-candidate-generated", **record(raw)}
                          for rel, raw in generated.items()}}
    return {
        **checked, "target": str(destination), "files": dict(sorted(files.items())),
        "kind": "manual-verification-only", "requires_native_play": True,
        "entrypoint": "Game.exe", "save_profile": cfg["dataPathApp"],
    }, generated
