"""Offline QA helper: separate the three legacy Android entry predicates."""
import re

from qa.mapid_lab.android_integrated_compile_boundary import PREFIX, REQUEST, handoff_ruby


def render_guard_probe(nonce, scope):
    """Emit only a three-bit result; never write files, repair inputs or compile."""
    if not re.fullmatch(r"[a-f0-9]{32}", nonce) or not re.fullmatch(r"[a-f0-9]{64}", scope):
        raise ValueError("invalid compile context")
    token = nonce + "," + scope
    return (
        handoff_ruby(nonce, scope)
        + '    android_mapid_cwd_ok = begin\n'
        + f'      File.basename(Dir.pwd) == "{PREFIX}{nonce}"\n'
        + '    rescue SystemCallError\n      false\n    end\n'
        + '    android_mapid_request_ok = begin\n'
        + f'      File.file?("{REQUEST}") && File.binread("{REQUEST}", {len(token)+1}) == "{token}"\n'
        + '    rescue SystemCallError\n      false\n    end\n'
        + '    android_mapid_guard_bits = [android_mapid_cwd_ok, android_mapid_request_ok, android_mapid_verified_handoff].map { |v| v ? "1" : "0" }.join\n'
    )


def probe_archive(nonce, scope):
    """A disposable Main-only RPG Maker XP archive; cannot start the game."""
    import zlib

    from qa.mapid_lab.android_integrated_script_bridge import entries
    from scripts.regions.stage import serialize

    if not re.fullmatch(r"[a-f0-9]{32}", nonce) or not re.fullmatch(r"[a-f0-9]{64}", scope):
        raise ValueError("invalid compile context")
    path = f"/storage/emulated/0/Download/{PREFIX}{nonce}/Data"
    # Independent observations: relative file API in the disposable entry, and
    # read visibility of the two exact production workshop markers. No data
    # from the original game, no captured paths/nonces, and no writes.
    relative = render_guard_probe(nonce, scope)
    absolute = render_guard_probe(nonce, scope).replace('"Data/', '"' + path + '/')
    code = (
        relative + '    blue_relative = android_mapid_guard_bits\n' + absolute
        + '    raise "MapID diagnostico: relativo=#{blue_relative}; oficina=#{android_mapid_guard_bits[1, 2]}"\n'
    ).encode("ascii")
    stub = b"# MapID diagnostic only\n"
    archive = serialize([[0, b"Diagnostic", zlib.compress(stub)], [1, b"Main", zlib.compress(code)]])
    if entries(archive) != [(0, b"Diagnostic", stub), (1, b"Main", code)]:
        raise ValueError("diagnostic archive escaped exact Main-only boundary")
    return archive


def checked_probe_inputs(upgrade, archive, request, marker):
    """Bind observations to the already-authenticated regenerated Main."""
    from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
    from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE, OWNER, record, require
    from qa.mapid_lab.android_integrated_no_json_upgrade import handoff

    expected_archive, expected_owner, expected_marker = upgrade.replacements
    require((expected_archive.path, expected_owner.path, expected_marker.path) == (ARCHIVE, OWNER, HANDOFF),
            "probe requires an authenticated completed repair")
    nonce, scope = upgrade.owner["nonce"], upgrade.owner["scope_digest"]
    if not re.fullmatch(r"[a-f0-9]{32}", nonce) or not re.fullmatch(r"[a-f0-9]{64}", scope):
        raise ValueError("invalid compile context")
    require(archive == expected_archive.after and record(archive) == upgrade.files[ARCHIVE],
            "public compiler differs from regenerated Main")
    require(request == (nonce + "," + scope).encode("ascii") and record(request) == upgrade.files[REQUEST],
            "public request differs from regenerated Main")
    require(marker == expected_marker.after and marker == handoff(upgrade.owner, upgrade.files),
            "public handoff differs from regenerated Main")
    return nonce, scope
