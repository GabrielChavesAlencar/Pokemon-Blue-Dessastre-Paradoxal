# Android MapID: fail-closed finalization and Hoenn provider

This is a design for the detached Android channel, not a release. A compiler 
receipt proves generated files meet a contract; it is not evidence that a
JoiPlay player obtained a starter or that a cold boot restored a save.

## Why Windows cannot be reused as-is

In `scripts/mapid_windows/physical_prologue_release.py`, `seal_hoenn`
selects the pinned Windows `HOENN_PROOF` commit/run/job and binds the exact
verified post-compile digests of Maps 2000, 2001 and 2004 plus Mom and ball
identities. Its `native_boot` alters `Main` just after `Game.set_up_system`
and throws if the installed `BlueMapIDHoennPhysicalRelease.bind_verified_release!`
fails. The companion's binder in `hoenn_physical_release_adapter.py` accepts
`mingw|mswin` and a specific Windows receipt. A JoiPlay boot is neither that
platform nor that run. Copying the Windows receipt fields, removing the platform
check, or claiming equivalence from compiled hashes alone would break the
acceptance boundary; an unbound provider can leave the mother/exit/starter
chain unavailable for a legitimate player.

## Proposed Android replacement (not implemented here)

1. **Pin both archives and compiled identities.** Save independent digests and
   private recipe-owned copies of the pre-Input archive and ordinary post-Input
   archive. Compare their exact script bytes aside from the approved Android
   Input prefix. Bind Android installer version, source revision, build nonce,
   canonical Source and transport digests, compiled Output digest, exact
   resolved Map2000/2001/2004 sizes and SHA-256 to one proof scope. Keep bytes
   of all original reviewed Hoenn maps private for semantic comparison. Bind
   the exact compiled plugin/geography files and current early/Input/UI shim,
   installed title and single regional-travel provider identity. Refuse unknown
   native rewrites even if file sizes and counts happen to match.
2. **Render, don't impersonate.** Reuse audited Hoenn clock/Mom/gate/rescue/grant
   definitions from the pinned `render_provider` inputs (Pilot, bridge,
   digest Ruby) and existing exact sprite identities (Mom's reviewed Git
   blob with size 3075; ball SHA-256). Render a separate Android binder; pin
   its approved generated Ruby and new canonical Android proof receipt digest
   independently of the game folder. Check Android/mkxp-z runtime and isolated
   profile, exact compiled scope and hooks, require a single provider and
   reject compile request/QA marker in ordinary boot. Do not evaluate Ruby
   from a user-selected save or unverified game folder.
3. **Native verification is a separate user-run step.** Set up a separately
   named/nonce-bound disposable Android verification copy and save profile, not
   the stable install. A scoped candidate provider may bind solely in that
   isolated QA copy when compile evidence is complete; that exception cannot
   enter the ordinary release archive. Gabriel can manually start Hoenn in
   JoiPlay, set the clock, see the exit still block before Mom, talk to Mom,
   walk through the exit and Route 101, complete Birch rescue and select one
   starter. Check that it cannot grant twice. Save in that profile, close the
   game fully and use Continue in a separate boot; compare map/position and
   starter/prologue state. Capture passive in-engine records tied to the exact
   build scope for real events and distinct process starts, plus Gabriel's
   native confirmation. A synthetic save or a compiler marker does not count.
4. **Only then design release binding.** Validate the report from that
   authorized Android run independently, retain the Android scope and recorded
   release hashes, and render the non-QA normal boot after `Game.set_up_system`
   and before title / Continue, without copying the Windows assertion. Bind
   the pinned Android provider before exposing Hoenn. A bad file/receipt,
   unavailable Android runtime, unreviewed changed map or missing proof
   refuses publication and leaves both current installs and saves untouched.
   Cold Continue on any final package is a separate compatibility check.

The post-compile plan deliberately returns `publishable=False` and
`hoenn_start_authorized=False` even when the rest of the file plan can be
calculated. It omits compiler-only temporary files from the *plan*, never
from the actual workshop. It rejects any newly written or changed public file
not represented by the initial transport inventory and approved output
contract (currently PluginScripts, metadata and connections, plus the scoped
Hoenn/Kalos map changes). The real compiler can generate additional legitimate
files. Each additional required runtime output needs an explicitly reviewed
source-vs-post inventory, producer-side SHA and safe verifier; never copy a
directory wholesale or accept wildcard output hashes.
