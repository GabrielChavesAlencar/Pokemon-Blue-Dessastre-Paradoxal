"""Stage the first Johto gate on the pinned, non-installable geometry preview."""
from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import shutil
import sys
import tempfile

from qa.unified_campaign import johto_author_connections as connections
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyData, RubyObject, loads

OUTPUT = "johto-r29-cherrygrove-gate-preview"
SYMBOLS = {
    79: "JOHTO_NEW_BARK_TOWN",
    80: "JOHTO_CHERRYGROVE_CITY",
    104: "JOHTO_ROUTE_29",
    105: "JOHTO_ROUTE_30",
}
# Visible side-door tiles and one step inland, not the inaccessible far road ends.
GATES = {
    104: ((13, 12), (14, 12), 6, "JH_R29_TO_CHERRYGROVE"),
    80: ((74, 24), (73, 24), 4, "JH_CHERRYGROVE_TO_R29"),
}


def require(ok, message):
    if not ok:
        raise source.SourceError(message)


def unpack_table(table, shape):
    require(isinstance(table, RubyData) and table.name == "Table" and len(table.data) >= 20,
            "Tabela RMXP ausente ou incompatível.")
    dim, w, h, z, count = struct.unpack_from("<5I", table.data)
    require(dim == len(shape) and (w, h, z)[:dim] == shape and
            (w, h, z)[dim:] == (1,) * (3 - dim) and count == w*h*z and
            len(table.data) == 20 + 2*count,
            "Dimensões RMXP não correspondem ao conteúdo.")
    return struct.unpack_from(f"<{count}H", table.data, 20)


class Ground:
    def __init__(self, world, tiles):
        require(isinstance(world, RubyObject) and world.name == "RPG::Map",
                "Mapa RMXP inválido.")
        a = world.attrs
        require(a.get("@events") == {}, "A prévia de geometria já contém eventos.")
        self.width, self.height = a["@width"], a["@height"]
        require(all(type(n) is int and 0 < n <= 300 for n in (self.width, self.height)),
                "Dimensões inseguras.")
        tid = a["@tileset_id"]
        require(isinstance(tiles, list) and type(tid) is int and 0 < tid < len(tiles) and
                isinstance(tiles[tid], RubyObject) and tiles[tid].name == "RPG::Tileset",
                "Tileset inválido para o posto.")
        p = tiles[tid].attrs
        self.cells = unpack_table(a["@data"], (self.width, self.height, 3))
        # All three collision tables cover the same active tiles.
        passage = p.get("@passages")
        require(isinstance(passage, RubyData) and passage.name == "Table"
                and len(passage.data) >= 20, "Tabela de colisão ausente.")
        count = struct.unpack_from("<5I", passage.data)[1]
        require(0 < count <= 12000 and max(self.cells) < count,
                "Geometria usa tiles fora do tileset.")
        self.flags, self.priorities, self.terrain = (
            unpack_table(p[key], (count,))
            for key in ("@passages", "@priorities", "@terrain_tags"))
        self.shape = self.width, self.height

    def plain(self, point):
        """Conservative bidirectional dry-foot subset, not an engine emulator."""
        x, y = point
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        area = self.width*self.height
        ids = [self.cells[y*self.width+x+area*z] for z in range(3)]
        ids = [i for i in ids if i]
        return (any(self.priorities[i] == 0 for i in ids) and
                all(self.flags[i] & 15 == 0 and self.terrain[i] in (0, 2) for i in ids))

    def steps(self, start, end):
        if not (self.plain(start) and self.plain(end)):
            return None
        queue = deque([(start, 0)])
        seen = {start}
        while queue:
            (x, y), distance = queue.popleft()
            if (x, y) == end:
                return distance
            for p in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if p not in seen and self.plain(p):
                    seen.add(p)
                    queue.append((p, distance+1))
        return None

    def signature(self):
        return self.shape, self.cells, self.flags, self.priorities, self.terrain


def check_geometry(grounds):
    nb, route, city, route30 = (grounds[i] for i in (79, 104, 80, 105))
    require([g.shape for g in (nb, route, city, route30)] ==
            [(22, 48), (84, 38), (86, 55), (65, 61)], "Geometria não é a revisão fixada.")
    r_door, r_arrive, _, _ = GATES[104]
    c_door, c_arrive, _, _ = GATES[80]
    require(route.steps(r_door, r_arrive) == city.steps(c_door, c_arrive) == 1,
            "Saída do posto bloqueada ou em cima do gatilho.")
    # A seam alone connects two disconnected exterior pockets, not the campaign.
    require(route.steps((83, 14), (0, 12)) is None and
            city.steps((52, 24), (85, 24)) is None and
            route.plain((0, 12)) and city.plain((85, 24)),
            "A lacuna original ou a revisão da geometria mudou.")
    paths = {
        "new_bark_approach_to_authored_border": nb.steps((1, 27), (0, 27)),
        "route29_authored_east_border_to_gate": route.steps((83, 14), r_door),
        "route29_gate_arrival_to_authored_east_border": route.steps(r_arrive, (83, 14)),
        "cherrygrove_gate_arrival_to_town": city.steps(c_arrive, (52, 24)),
        "cherrygrove_town_to_return_gate": city.steps((52, 24), c_door),
        "cherrygrove_gate_arrival_to_authored_route30_border": city.steps(c_arrive, (44, 0)),
    }
    require(all(type(n) is int and n > 0 for n in paths.values()) and
            route30.plain((23, 60)), "Não existe percurso seco verificável nos dois sentidos.")
    return paths


def tools(project):
    sys.path.insert(0, str(project / "scripts" / "regions"))
    try:
        from build_johto_events import EVENT_CLASSES, event_page, normalized_maps, ruby
        from stage import serialize
        from verify_johto import inspect
        return EVENT_CLASSES, event_page, normalized_maps, ruby, serialize, inspect
    finally:
        sys.path.pop(0)


def make_warps(worlds, mapping, event_tools):
    allowed, make_page, _, ruby, serialize, _ = event_tools
    require(set(GATES) <= worlds.keys() and set(GATES) <= mapping.keys(),
            "Mapas do posto ausentes.")
    require(all(type(mapping[sid]) is int and 600 <= mapping[sid] <= 999 for sid in GATES)
            and mapping[80] != mapping[104], "MapIDs de prévia duplicados ou inválidos.")
    files, report = {}, []
    for sid, tid in ((104, 80), (80, 104)):
        trigger, _, _, key = GATES[sid]
        return_trigger, arrival, facing, _ = GATES[tid]
        world = worlds[sid]
        require(world.attrs.get("@events") == {} and arrival != return_trigger,
                "Evento pré-existente ou teleporte de retorno imediato.")
        page = make_page(warp=(mapping[tid], *arrival), touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4] = facing
        e = ruby("RPG::Event", id=1, name=key.encode("ascii"), x=trigger[0], y=trigger[1], pages=[page])
        world = RubyObject(world.name, {**world.attrs, "@events": {1: e}})
        raw = serialize(world, allowed)
        # Round-trip the preview without loading the RMXP file in the engine.
        decoded = loads(raw).attrs["@events"]
        p = decoded[1].attrs["@pages"][0].attrs
        op, end = (c.attrs for c in p["@list"])
        require(p["@trigger"] == 1 and p["@through"] is True and op == {
            "@code": 201, "@indent": 0, "@parameters": [0, mapping[tid], *arrival, facing, 0]
        } and end["@code"] == 0,
            "RMXP não preservou o evento de transferência simples.")
        name = f"Map{mapping[sid]:03d}.rxdata"
        files[name] = raw
        report.append({"map": SYMBOLS[sid], "on_player_touch": list(trigger),
                       "destination": SYMBOLS[tid], "arrival": list(arrival),
                       "arrival_direction": facing, "sha256": hashlib.sha256(raw).hexdigest()})
    return files, report


def build(root, *, project=preview.PROJECT, read=geometry.tar_reader):
    root = source.safe_cache(root)
    require(root != project.resolve(), "Use sandbox descartável, não a instalação.")
    work = source.safe_cache(root/".blue-work")
    stage = source.safe_cache(work/preview.PREVIEW)
    donor = source.safe_cache(work/geometry.REVISION/"Data")
    game = source.safe_cache(root/"game")
    preview.ensure_base(game)
    et = tools(project)
    _, _, normalized_maps, _, _, inspect = et
    require(inspect(stage, game, root=root)["status"] == "STRUCTURAL_PREVIEW_VALIDATED_NOT_PLAYABLE",
            "A prévia não passou na validação de integridade.")
    stage_file = stage/"johto-stage.json"
    preview.checked_file(stage_file, None)
    metadata = json.loads(stage_file.read_text("utf-8"))
    require(metadata.get("source_archive_sha256") == source.SHA256,
            "A prévia não é da revisão pública fixada.")
    symbols = normalized_maps(metadata)
    sid_map = {sid: symbols[key] for sid, key in SYMBOLS.items()}
    require(all(any(row.get("source_id") == sid and row.get("destination_id") == mid
                    and row.get("symbol") == SYMBOLS[sid] for row in metadata["maps"])
                for sid, mid in sid_map.items()), "Mapa da prévia não corresponde ao ID de origem.")
    archive = source.cached(work/source.CACHE_NAME)
    graph = connections.authored_graph(read(archive, [connections.MEMBER]))["connections"]
    keys = ("from_id","from_edge","from_offset","to_id","to_edge","to_offset")
    edges = {tuple(row[k] for k in keys) for row in graph}
    require((79, "West", 13, 104, "East", 0) in edges and
            (80, "North", 21, 105, "South", 0) in edges and
            all({e[0], e[3]} != {80, 104} for e in edges),
            "O PBS da revisão mudou; auditar as bordas novamente.")
    reviewed = geometry.reviewed()
    for f in ("Tilesets.rxdata", *(f"Map{sid:03d}.rxdata" for sid in SYMBOLS)):
        count, digest = reviewed["Data/"+f]
        preview.checked_file(donor/f, digest, count)
    stage_data = source.safe_cache(stage/"Data")
    preview.checked_file(stage_data/"Tilesets.rxdata", None)
    before = loads((donor/"Tilesets.rxdata").read_bytes())
    after = loads((stage_data/"Tilesets.rxdata").read_bytes())
    worlds, grounds = {}, {}
    for sid, mid in sid_map.items():
        src, dest = donor/f"Map{sid:03d}.rxdata", stage_data/f"Map{mid:03d}.rxdata"
        preview.checked_file(dest, None)
        worlds[sid] = loads(dest.read_bytes())
        a = worlds[sid].attrs
        require(a.get("@autoplay_bgm") is False and a.get("@autoplay_bgs") is False,
                "A prévia contém áudio habilitado.")
        native = Ground(loads(src.read_bytes()), before)
        prepared = Ground(worlds[sid], after)
        require(native.signature() == prepared.signature(),
                "Geometria ou colisão divergiu da fonte revisada.")
        grounds[sid] = prepared
    paths = check_geometry(grounds)
    files, warps = make_warps(worlds, sid_map, et)
    preview.ensure_base(game)
    return files, {
        "schema": 1, "region": "JOHTO", "status": "GATE_STRUCTURALLY_STAGED_NOT_PLAYABLE",
        "source_archive_sha256": source.SHA256, "decades_commit": preview.BASE_REV,
        "source_pbs_connections": len(graph), "new_pbs_connections": 0,
        "source_events_imported": 0, "sandbox_preview_ids_only": True,
        "can_install": False, "tested_in_game": False,
        "geometry_preserved": True, "shortest_dry_foot_steps": paths, "warps": warps,
    }


def prepare(root, *, project=preview.PROJECT, read=geometry.tar_reader):
    root = source.safe_cache(root)
    work = source.safe_cache(root/".blue-work")
    out = work/OUTPUT
    require(not out.exists() and not out.is_symlink(), "A saída já existe; nenhuma substituição foi feita.")
    files, report = build(root, project=project, read=read)
    # Publish just the local additions, never replace the audited preview or game.
    with tempfile.TemporaryDirectory(prefix=".r29-gate-", dir=work) as tmp:
        new = Path(tmp)/"result"
        (new/"Data").mkdir(parents=True)
        for name, raw in files.items():
            (new/"Data"/name).write_bytes(raw)
        (new/"receipt.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n",
                                        encoding="utf-8")
        out.mkdir()  # Exclusive claim: never replace an existing destination.
        try:
            for item in new.iterdir():
                item.rename(out/item.name)
        except BaseException:
            shutil.rmtree(out)
            raise
    return out, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sandbox", type=Path, required=True)
    args = p.parse_args()
    try:
        path, report = prepare(args.sandbox)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, struct.error) as error:
        print("Posto de Johto não preparado: "+str(error), file=sys.stderr)
        return 1
    print(path, report["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
