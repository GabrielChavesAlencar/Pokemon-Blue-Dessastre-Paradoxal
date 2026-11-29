"""Build a source-only install plan; never mount/update a live game."""
from hashlib import sha256

from pbs import catalogue

META_LABELS = {
    "QUARTO": ("Casa em Vaniville", False),
    "TERREO": ("Casa em Vaniville", False),
    "VANIVILLE": ("Vaniville", True),
    "R01": ("Rota 1 · Trilha de Vaniville", True),
    "AQUACORDE": ("Aquacorde", True),
    "R02": ("Rota 2 · Trilha do Avanço", True),
    "FLORESTA": ("Floresta de Santalune", True),
    "R03": ("Rota 3 · Caminho Aberto", True),
    "SANTALUNE": ("Santalune", True),
    "CENTRO": ("Centro Pokémon de Santalune", False),
    "GINASIO": ("Ginásio de Santalune", False),
}


def metadata_fragment(base, ids, layouts, *, extra=None):
    labels = META_LABELS | (extra or {})
    if set(ids) != set(labels) or not set(ids) <= set(layouts):
        raise ValueError("Metadados requerem o mapa de reservas centrais completo.")
    existing = {int(key) for key in catalogue(base, "map_metadata") if key.isdecimal()}
    overlap = existing & set(ids.values())
    if overlap:
        raise ValueError(f"Map IDs já usados em metadados: {sorted(overlap)}")
    map_rows = []
    center_entrance = layouts["SANTALUNE"]["links"]["CENTRO"]["standing"]
    for area, (title, outdoor) in labels.items():
        real_map = ids[area]
        map_rows.extend((
            f"[{real_map:03d}]",
            f"Name = {title}",
            f"Outdoor = {'true' if outdoor else 'false'}",
            f"ShowArea = {'true' if outdoor else 'false'}",
            "SnapEdges = true",
        ))
        if area == "CENTRO":
            map_rows.append("HealingSpot = " + ",".join(map(str, (ids["SANTALUNE"], *center_entrance))))
        map_rows.append("")
    return ("\n".join(map_rows) + "\n").encode("utf-8")


def source_plan(base, ids, records, files, *, index, story, battles, reservations,
                extra_pbs=(), extra_runtime=()):
    """Enumerate write ownership and bundle paths for shared-source installers.

    Pure planning, not a release gate: never create a loader marker, copy
    files to the game, patch saves, or pretend native compile was run.
    """
    proposed_files = {
        f"Map{n:03d}.rxdata": f"Data/Map{n:03d}.rxdata" for n in ids.values()
    }
    proposed_files["MapInfos.rxdata"] = "Data/MapInfos.rxdata"
    proposed_files["PBS/map_metadata_kalos_opening.txt"] = "PBS/map_metadata_kalos_opening.txt"
    # Runtime source deliberately has no destination: future Windows AND
    # Android installers must load the same tracked functions in the right
    # order, within one transaction, before the final readiness marker.
    source_only = []
    if story:
        source_only.append("KalosOpeningStory.rb")
    if battles:
        source_only.append("KalosOpeningBattle.rb")
        proposed_files.update({
            name: name for name in (
                "PBS/encounters_kalos_opening.txt", "PBS/trainers_kalos_opening.txt",
                "PBS/trainer_types_kalos_opening.txt",
            )
        })
    proposed_files.update({name: name for name in extra_pbs})
    source_only.extend(extra_runtime)
    if set(files) != set(proposed_files) | set(source_only):
        raise ValueError("Arquivos extras ou ausentes no plano de Kalos.")
    if reservations.get("base_mapinfos_sha256") != sha256(index).hexdigest():
        raise ValueError("MapInfos de base mudou antes de gerar o plano.")
    plan = []
    for source, dest in sorted(proposed_files.items()):
        old = base / dest
        replacing_index = source == "MapInfos.rxdata"
        if not old.parent.is_dir() or old.parent.is_symlink() or old.is_symlink():
            raise ValueError(f"Destino não é uma entrada normal: {dest}")
        prior = sha256(index).hexdigest() if replacing_index else None
        if replacing_index:
            if not old.is_file() or old.read_bytes() != index:
                raise ValueError("MapInfos não está mais na revisão base.")
        elif old.exists() or any(child.name.casefold() == old.name.casefold() for child in old.parent.iterdir()):
            raise ValueError(f"Arquivo de outra instalação seria sobreposto: {dest}")
        plan.append({
            "source": source, "destination": dest,
            "expected_previous_sha256": prior,
            "new_sha256": sha256(files[source]).hexdigest(),
            "mode": "replace_exact_base" if replacing_index else "create_only",
        })
    spawn = records["QUARTO"]["spawn"]
    if not isinstance(spawn, (list, tuple)) or len(spawn) != 2:
        raise ValueError("O quarto não possui spawn na receita.")
    return {
        "schema": 1, "region": "KALOS", "status": "UNMOUNTED_SOURCE_PLAN",
        "runtime_ready": False, "can_install": False,
        "base_mapinfos_sha256": sha256(index).hexdigest(),
        "destinations": {"new_game_candidate": [ids["QUARTO"], *spawn, 2]},
        "preserve_native_saves": True,
        "publication_channels": ["windows", "android_by_source"],
        "file_changes": plan,
        "unmounted_runtime": [{"path": name, "sha256": sha256(files[name]).hexdigest()}
                              for name in source_only],
        "missing_before_enable": [
            "central cross-channel reservation and published revision match",
            "dynamic-reference and other-region ownership review",
            "mount source and compile in separate installer transaction",
            "region travel, start, and blackout adapters plus ready marker",
        ],
    }
