# Shared read-back timestamp discrepancy: audit and detached proposal

Observed on phone with core `4259be61ba7efaca4a01e0e9033450122eec4a25`:
the 991-map private workshop finished, then the launcher returned
`compile input changed: Audio/BGM/Aesop Rock - Toxic Coffee (Britney Spears Mashup).ogg`.
No one has measured whether the discrepancy was content, inode, or timestamps.
Do not call it a corrupted audio file or a confirmed FUSE quirk.

## Exact source sites in that revision

`android_integrated_compile_handoff.py:fingerprint` line 133 is the sole
emitter of that literal. Its callers are:

- private `selected_files`, line 188: initial transport inventory from
  launcher `build_transport_inventory` line 218, or second inventory check
  before any public files at `publish_compiler_workshop` line 444;
- shared `append_one` line 407: read-back immediately after an attested
  exclusive write and file fsync;
- shared `verify_existing` line 416: check an already-completed item on
  interruption/resume or repeat.

The last two functions also serve the later candidate-copy path, but the
reported message alone does not show that later path was entered. Do not
guess whether the handset reached public copy merely from the filename.
On a future build emit phase before each scan/copy and differentiate
size/type/inode/SHA failures from disagreement limited to mtime or ctime.
Only the four relative phase names and file path are needed; never log
save names, media content, runtime account data or full internal cache paths.

Original signature: `(dev, ino, nlink, size, mtime_ns, ctime_ns)`.
It compares fstat-open, fstat-after-read, and no-follow named stat.
Atime is **not** part of the signature; simple access-time updates do
not explain the error. Independent FUSE metadata cache views can disagree
on timestamp values, but this is only a testable hypothesis here.

## Safe scope for a change after confirming only timestamp drift

Keep original strict comparisons for private inputs, new inventory and any
read with no independent expected digest. On **public read-back only**,
`confirmed_shared_readback` verifies the manifest's exact size+SHA, ordinary
regular type, single link, and same device and inode before/after and across
the named no-follow lookup. A second independent read is allowed only on
timestamp-only discrepancy and must use the same inode and exact digest.
Unknown digest, inode swap, type/link change, wrong size or hash are hard
failures, never retries or acceptance. This detached test implementation
doesn't copy files, edit any application paths, emit a ready marker or
assert real phone/FUSE behavior.

Resume `open_resume` and `verify_prefix`, shared-origin candidate
`source_stream`, and public receipt `observe` also use the stricter time
signature. They produce **different** errors and are outside the present
diagnostic. If real telemetry later isolates those paths, apply the same
private-vs-shared distinction only where private lease identity and exact
expected content/prefix are available. Don't relax the global stat comparison.
