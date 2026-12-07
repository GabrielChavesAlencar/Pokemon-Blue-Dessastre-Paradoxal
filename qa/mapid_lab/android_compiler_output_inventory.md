# Decades: native compiler output inventory for the Android lane

Evidence locked to upstream `ff6091b23603b3298ad72a7584b02a51e1d01c0e`
(Decades 3.0.8), root tree `54c69802a7c228e858e77efd88b90380f3c32909`,
Data tree `7def4fecd4196a4f788b1984805c3de6af1aacf3`. The Linux census
fetches exact official Data blobs and checks Git object IDs and size. All
sections and data are decoded inertly, never loaded by Ruby/JoiPlay. The
source census can prove a **writer exists**, not that a particular real
launch used the branch or changed a particular byte. No Android, Windows,
emulator, release, or real save was used.

## Exact generated table candidates

24 stock Data files (18 typed GameData record maps, six direct tables):
`abilities.dat`, `berry_plants.dat`, `dungeon_parameters.dat`, `dungeon_tilesets.dat`, `encounters.dat`, `items.dat`, `map_connections.dat`, `map_metadata.dat`, `messages_core.dat`, `messages_game.dat`, `metadata.dat`, `move2anim.dat`, `moves.dat`, `phone.dat`, `player_metadata.dat`, `regional_dexes.dat`, `ribbons.dat`, `species.dat`, `species_metrics.dat`, `town_map.dat`, `trainer_lists.dat`, `trainer_types.dat`, `trainers.dat`, `types.dat`.

The pinned core labels/sections are:
- `446875:Compiler`, normal PBS sequence 983–1007, `compile_all` starts
  at 1010, launches the animation/trainer-event compilers and handles
  default message resources; `440523:GameData` defines `save` that joins
  `Data/` to each explicit audited `DATA_FILENAME`.
- `404551:Compiler_CompilePBS`: direct writes of connections (137),
  dexes (620), trainer lists (1017), the two animation outputs
  (1313–1314). `743756:Intl_Messages` writes exact
  `messages_core.dat` and `messages_game.dat` (547–548), not
  arbitrary `messages_*.dat` in this acceptance scope.
- `941446:PluginManager` writes the non-.dat output
  `Data/PluginScripts.rxdata` (596). Independent compiled required plugin
  bindings still apply; a valid Marshal shape alone cannot prove installed
  code. Its compiled stock cache includes the usual hotfixes and DBK PBS
  writers; they must not authorize extra paths outside reviewed inputs.

 `verify_output_family` and the optional closed-scope `same_shape` check
26 exact paths (the tables, plugin cache and wrapped animation archive), with name, size, digest,
or GameData payload family checks. These are detached policy candidates,
not an expansion of the actual publisher. Some outputs may be identical
on rebuild; an owner receipt must still establish exact prior file ownership
(or independently recorded absence) and a live guarded compiler must
emit the actual agreed output receipt. No post hoc wildcard hashing.

## Explicitly unresolved or never copied as generated

- `Data/PkmnAnimations.rxdata`: 14,757,130-byte stock Git blob
  `bfba2e4fec955f46ad263816e54bd5deec5f1c5c`; typed validation uses
  the exact source-declared `PBAnimations` and `PBAnimation` subclasses
  and requires an independently owned preimage. The source only writes
  it together with `move2anim.dat` when animation lookup data changes.
  This is a detached payload-family candidate, not blanket permission to
  overwrite authored animations or to rewrite a shared archive in place.
- `Data/shadow_pokemon.dat`: a declared conditional compiler output with
  no matching stock Data file at the pin. Not allowlisted for adoption.
- `Compiler_MapsAndEvents` can touch shared `MapInfos.rxdata`,
  `Tilesets.rxdata`, `System.rxdata`, `CommonEvents.rxdata` and numbered
  map archives. They are **not** .dat registry outputs; keep exact hashes
  except the existing separately reviewed Hoenn events and Kalos overlays.
- `Scripts.rxdata` is an owned temporary compiler archive in the
  workshop; normal delivery uses the approved private ordinary archive.
  Preserve ordinary Input fix, no QA hook. Save files and directories
  remain entirely out of scan/copy/publication.
- Project-specific `CompileGeography.rb` modifies `map_connections.dat`,
  `map_metadata.dat` **and** `encounters.dat`. Its Unova phase specifically
  adds exactly `4004_0` by preserving preceding compiled encounter data.
  Nuvema creates `Data/blue-mapid-nuvema-metadata.txt` and unlinks it in
  `ensure`; it is a temporary input, never a final output. Kalos overwrites
  only the 11 approved overlay maps, governed by the separate map receipt.
- PBS/Gen 9/DBK hooks may rewrite known source text and plugin-produced
  configuration. Those writes are a separate source-semantics problem; do
  not classify them as binary registry outputs or permit dropping/copying
  arbitrary public paths. Inspect the owning compile candidate scoped
  receipt before lifting any further gate.
