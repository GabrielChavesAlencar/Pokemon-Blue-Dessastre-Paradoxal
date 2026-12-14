# Android QA: Kalos Rota 7

This is a **candidate to stage**, not an installer. It never writes the archive,
the running game, or a save. It does not change Rota 7 geometry, the bridge
Snorlax event, native battle scaling, encounters on any other map, or the
already signed horde tables.

The exact POCO mirror at `c79c5bc7e7a964732e0fef6c83f07b2d602c348f` maps
5112 to R07_LESTE and 5113 to R07_OESTE. Both are absent from the two normal
X/Y signed PBS tables. The existing port loads the Y table in this installation;
both edition sources are prepared and the project's normal activation remains
unchanged. This adds 12 weighted slots per X/Y and per land/yellow/purple
habitat to each segment. Species, levels and slot weights come from the
[original-game data extracted in PokeAPI](https://github.com/PokeAPI/pokeapi/tree/de6760be38b60a3024f1d9054330ff265f0dc619/data/v2/csv)
(location 609, area 718, X 23/Y 24). X has Swirlix; Y has Spritzee.
The data source normalizes Flabébé colors to the base species; the candidate
does not claim form/color fidelity, Surf/fishing, or a new berry tree system.

The archived Scripts.rxdata calls the external boot file. This tool
regenerates both signed receipt layers while leaving the compiled Scripts
and the Kalos runtime unchanged. If a sibling patch added Flash or another
loader to the same boot file, pass that exact staged boot file as
`--prepared-boot`: only the one port digest is changed and all sibling
bytes are preserved. Other intersecting changes to signed files must
be composed with a fresh full receipt and checked before deploying.

    python android/qa/kalos-r07-encounters/build_overlay.py android/poco-20261213/mapid-poco-20261213.tar.gz
    python android/qa/kalos-r07-encounters/build_overlay.py android/poco-20261213/mapid-poco-20261213.tar.gz --output ./unused-r07-staging --prepared-boot ./QA/kalos-android-boot.rb

Before cable install: compare the live relevant input hashes and the exact
Map5112/5113 binaries against the signed release; do not overwrite later
changes just because this historical snapshot validates. Inspect the real
passable terrain tags (land and flowers), since the POCO archive doesn't
carry these two native map binaries. If a visually grassy/flower tile has
no valid tag, prepare a separate exact map/signature terrain fix; never
mark roads/bridge as encounters. Use a disposable save to observe a battle
on eligible cells, verify XY species and unchanged road/bridge/Snorlax
behavior, and check a cold launch before any canonical promotion.

## Confirmed terrain blocker

The exact archived tilesets have **no encounter tags on either route segment**:
native tileset 232 has 455 zero-valued tags; tileset 233 has 499. The existing
coordinate adapter has no R7 entry. The roster patch alone therefore will
not make encounters appear, and must not be deployed as a full fix.

`inspect_habitats.py <staged-readback>` verifies the two native maps, their
atlases, the exact tilesets and the original runtime against the archived
seal. It inventories the native terrain without writing to game files.
After an actual visual comparison of the signed atlas against in-game crops,
use `--review <json> --candidate <new-local-file>`. The review JSON has keys
`"5112"` and `"5113"`, each with `allow` and `exclude` arrays. Each witness
contains its `role`, integer `x`, `y`, topmost native `tile`, and exact
three-layer `stack` (base to top). Allowed roles are `tall_grass`,
`yellow_flowers`, `purple_flowers`; negative roles are `road`, `bridge`,
`ordinary_lawn`. Confirm the patch using negative cells as well as positive
cells. The tool rejects mismatched graphics evidence, impassable/event cells,
duplicates, mixed habitat uses of the same tile, or a top tile shared with any
reviewed negative tile. Source comparison of tile/pixel semantics still
requires a human or image inspection; a label alone isn't proof.

The result is an isolated Ruby candidate; no coordinates have been supplied.
Add its runtime digest to the same port manifest as the roster patch and
repin the boot installer only after the combined source/runtime checks.
No save, map, atlas, compiled script or main installer is changed.
