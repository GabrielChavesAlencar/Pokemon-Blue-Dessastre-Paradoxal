# Johto, candidate audio coverage (source-only)

The MapID installer was not changed by this branch. This is a detached candidate for the
single authored **Route 38** address: original **Map118** in the pinned Remastered Kanto
Johto Map Pack (archive SHA-256 `0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2`)
maps to **1039** in the JR04 catalog. Existing shipped
[Decades source bytes](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Audio/BGM/HGSS%20166%20Route%2038.ogg)
can be reused in place: Git blob `e95bf5490e794f60f7d1a47306d0e320643692da`, 774,849 bytes,
SHA-256 `d01a65ea791f11d4bc21bdf274bdc678da82fa9357970fd8a92c48986528ff9d`. This adds no recordings and doesn't claim any new rights.
The optional cue must not override an explicit BlueMusic assignment or native map cue.

**Opening is not resolved:** New Bark (1002, author map 79) was delivered with no authored
autoplay/name; Elm's lab (1074) has no verified original Johto BGM file. All 74 terrain maps
in the pinned Johto map package have autoplay disabled and empty BGM names; the archive's
16 OGGs are Kanto tracks. The pinned FRLG archive and Decades tree have no exact New Bark
or Elm BGM. Johto tracks embedded in Decades' battle assets are not substitutes for field
tracks. ENLS's looped source has the reported New Bark/Elm names, but does not establish
underlying rights. The Johto planning ledger still requires explicit source and license
evidence. No battle/ME, other region, titles, saves, or unverified cues are changed.

Source tests: `python -B -m scripts.mapid_windows.test_johto_verified_bgm`.
A future hosted Windows integration can assert `BlueMusic.current_bgm.name` only on real
map setup/autoplay at 1039, then confirm that neighboring maps and user mute choices remain intact.
