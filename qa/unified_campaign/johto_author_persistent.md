# Johto original source: private Termux preflight

Scope: QA library and tests only, no core adoption, release, phone or saves.

The library validates the original donor through the existing immutable
size/SHA verifier and exact author/provider URLs. No mirrors and no legacy
scratch/cache search. A canonical provenance marker plus per-hash lock claim
only the dedicated private directory under
`$HOME/.cache/BlueMapID-Android-Integrado-build/author-archives/johto/<full-sha256>`.
The existing private exclusive writer acquires or resumes the archive there.
Root/ancestor paths are never opened for directory reads. This state is
independent of a project revision or disposable session name.

Suggested core import (not applied in this branch):

```python
early_johto = None
if termux:
    revision = verified(root, tmp)
    # Check original source dependencies before this line. No Kanto work yet.
    from qa.unified_campaign.johto_author_persistent import acquire_verified_termux_johto
    early_johto = acquire_verified_termux_johto()
    # Continue to ensure_source.py, verified audio, stock install and Kanto.
# When extracting Johto:
if termux:
    archive = early_johto
else:
    archive = johto.acquire(disposable_cache, fetch=fetch_johto)
```

Put the import/call ahead of `ensure_source.py`, not just ahead of
`stage_kanto`, so an unavailable Johto source exits before fetching or
staging Kanto. Close no UI or personal profile on failure. Windows and
hosted paths keep their exact existing acquisition call/behavior.
