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
