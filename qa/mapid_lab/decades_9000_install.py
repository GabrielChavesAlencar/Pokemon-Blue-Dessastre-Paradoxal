"""Apply the pinned Decades projection to the disposable assembled checkout."""
from hashlib import sha256
import json
import os
import re

from decades_9000 import PINS, git_blob, projection_for, stock_map_ids
from decades_9000_geometry import project_geometry
from decades_9000_pbs import project_stock_pbs
from projection import map_file
from registry import need
from server.ruby_marshal import loads, text
from scripts.mapid_windows.deployment import plain

PRESENTATION = "Plugins/ZZZZ Blue Story and Presentation"
PHONE = "Plugins/Super Yellow Scripts/[007] Fast Travel Phone Key Item.rb"
PHONE_DESTINATION = re.compile(rb"^([ \t]*\$game_temp\.player_new_map_id[ \t]*=[ \t]*)([0-9]+)\b",
                               re.MULTILINE)
ROAMING_MISSING = {2, 5, 21, 28, 31, 39, 41, 44, 47, 66, 69}


def scoped_references(checkout, runtime, manifest, old):
    changed = {}
    for name, field, count in (("Adventure.rb", r"@map_id==1(?!\d)", 3),
                               ("Campaign.rb", r"\$game_map\.map_id!=1(?!\d)", 1),
                               ("RegionTravel.rb", None, 0)):
        target = f"{PRESENTATION}/{name}"
        before = plain(runtime / target).read_text(encoding="utf-8-sig")
        source = plain(checkout / "scripts/battle_polish" / name).read_text(encoding="utf-8-sig")
        need(before == source, f"staged {name} differs from the reviewed plugin")
        if field:
            replacement, applied = re.subn(field, lambda m: m[0][:-1] + "9001", before)
            need(applied == count, f"expected Decades intro checks changed: {name}")
        else:
            begin = before.index("  def self.decades_city_map_id\n")
            end = before.index("\n  #", begin)
            original = before[begin:end]
            need("each_with_index" in original and original.endswith("  end\n"),
                 "expected Cherryhill map resolver changed")
            replacement = before[:begin] + '''  def self.decades_city_map_id
    infos = load_data("Data/MapInfos.rxdata")
    city = infos[DECADES_AGENT_MAP] if infos.is_a?(Hash)
    unless city && city.name.to_s.strip.match?(/\\A(?:Cherryhill(?: City)?|Cidade(?: de)? Cherryhill)\\z/i) &&
           pbRgssExists?(sprintf("Data/Map%03d.rxdata", DECADES_AGENT_MAP))
      raise "Cherryhill is missing from the Decades MapID block"
    end
    DECADES_AGENT_MAP
  end
''' + before[end:]
            need(replacement.count("DECADES_AGENT_MAP = 77\n") == 1, "Cherryhill constant changed")
            replacement = replacement.replace("DECADES_AGENT_MAP = 77\n", "DECADES_AGENT_MAP = 9077\n")
            catalog = json.loads((checkout / "qa/mapid_lab/johto_lab_candidate.json").read_bytes())
            registry = json.loads((checkout / "qa/mapid_lab/extended_registry.json").read_bytes())
            key = "johto:author:map_079"
            town = next(row for row in catalog["maps"] if row["key"] == key)
            need(town["source_id"] == 79 and town["id"] == registry["maps"][key]["id"] == 1002 and
                 registry["maps"][key]["owner"] == "johto" and town["title"] == "New Bark Town",
                 "New Bark ownership changed")
            need(replacement.count("BlueRegionStart.johto_town_point") == 2 and
                 replacement.count("BlueRegionStart.johto_agent_point") == 4,
                 "shared Johto travel call sites changed")
            gate = replacement.index("  def self.johto_installed?\n")
            after_gate = replacement.index("  def self.hoenn_installed?\n", gate)
            replacement = replacement[:gate] + replacement[after_gate:]
            replacement = replacement.replace("BlueRegionStart.johto_town_point", "lab_johto_points&.first")
            replacement = replacement.replace("BlueRegionStart.johto_agent_point", "lab_johto_points&.last")
            need(replacement.count("BlueRegionTravel.attach_agents(self)") == 1,
                 "native agent setup hook changed")
            replacement = replacement.replace("BlueRegionTravel.attach_agents(self)",
                                              "BlueRegionTravel.attach_agents(self) unless @blue_lab_terrain_probe")
            agent_at = replacement.index("  def self.attach_johto_agent(")
            agent_end = replacement.index("  # Pallet Town", agent_at)
            agent = replacement[agent_at:agent_end]
            need(agent.count("    page.trigger = 0") == 1, "Johto agent page changed")
            replacement = replacement[:agent_at] + agent.replace(
                "    page.trigger = 0", "    page.graphic.direction = point[3]\n    page.trigger = 0"
            ) + replacement[agent_end:]
            ledger = json.loads((checkout / "qa/mapid_lab/hoenn_lab_candidate.json").read_bytes())
            little, = [row for row in ledger["maps"] if row["stable"] == "hoenn:littleroot"]
            owner = registry["maps"]["hoenn:littleroot"]
            need(little["source_id"] == 7 and little["origin"] == "author" and
                 little["id"] == owner["id"] == 2000 and owner["owner"] == "hoenn",
                 "Littleroot ownership changed")
            index = loads(plain(runtime / "Data/MapInfos.rxdata").read_bytes())
            label = text(index[2000].attrs["@name"])
            need(label.startswith("BlueLab_hoenn_") and "littleroot" in label.casefold() and
                 label != text(index[2004].attrs["@name"]), "Littleroot outdoor name mismatch")
            raw_map = loads(plain(runtime / "Data/Map2000.rxdata").read_bytes()).attrs
            dimensions = [raw_map["@width"], raw_map["@height"]]
            need(all(type(value) is int and 3 < value < 256 for value in dimensions),
                 "unexpected Littleroot terrain dimensions")
            start = replacement.index("    occupied =", replacement.index("  def self.attach_hoenn_agent("))
            finish = replacement.index("    event = RPG::Event.new", start)
            replacement = replacement[:start] + """    point = lab_hoenn_points&.last
    return unless point && lab_johto_walkable?(map, point[1], point[2], point[3])
""" + replacement[finish:].replace("RPG::Event.new(point[0], point[1])",
                                  "RPG::Event.new(point[1], point[2])", 1)
            start = replacement.index("  def self.attach_hoenn_agent(")
            finish = replacement.index("  SINNOH_AGENT_NAME", start)
            segment = replacement[start:finish].replace("    page.trigger = 0",
                       "    page.graphic.direction = point[3]\n    page.trigger = 0", 1)
            replacement = replacement[:start] + segment + replacement[finish:]
            legacy_start = replacement.index("  def self.hoenn_town_point\n")
            legacy_end = replacement.index("  # The installer writes", legacy_start)
            replacement = replacement[:legacy_start] + replacement[legacy_end:]
            replacement += "\n" + (checkout / "scripts/mapid_windows/JohtoTravel.rb").read_text(encoding="utf8")
            replacement += ("\nmodule BlueRegionTravel\n"
                            f"  LAB_LITTLEROOT_NAME = {json.dumps(label, ensure_ascii=False)}.freeze\n"
                            f"  LAB_LITTLEROOT_SIZE = {dimensions}.freeze\nend\n")
            sinnoh = json.loads((checkout / "qa/mapid_lab/sinnoh_lab_candidate.json").read_bytes())
            twinleaf, = [row for row in sinnoh["maps"] if row["symbol"] == "SINNOH_TWINLEAF_TOWN"]
            owner = registry["maps"][twinleaf["key"]]
            need(twinleaf["reference_index"] == 454 and twinleaf["mapid"] == owner["id"] == 3002 and
                 owner["owner"] == "sinnoh", "Twinleaf ownership changed")
            twin_label = text(index[3002].attrs["@name"])
            need("twinleaf" in twin_label.casefold() and
                 all(twin_label != text(index[mid].attrs["@name"]) for mid in (3000, 3001)),
                 "Twinleaf outdoor name mismatch")
            twin_raw = loads(plain(runtime / "Data/Map3002.rxdata").read_bytes()).attrs
            twin_size = [twin_raw["@width"], twin_raw["@height"]]
            need(all(type(value) is int and 3 < value < 256 for value in twin_size),
                 "unexpected Twinleaf terrain dimensions")
            sinnoh_start = replacement.index("  def self.sinnoh_points\n")
            after = replacement.index("  def self.source_valid?(", sinnoh_start)
            replacement = replacement[:sinnoh_start] + replacement[after:]
            need(replacement.count("sinnoh_points&.[](1)") == 1, "Sinnoh destination call site changed")
            replacement = replacement.replace("sinnoh_points&.[](1)", "sinnoh_points&.first")
            start = replacement.index("  def self.attach_sinnoh_agent(")
            end = replacement.index("    map.events[event.id] =", start)
            block = replacement[start:end].replace("    page.trigger = 0",
                    "    page.graphic.direction = point[3]\n    page.trigger = 0", 1)
            replacement = replacement[:start] + block + replacement[end:]
            replacement += ("\nmodule BlueRegionTravel\n"
                            f"  LAB_TWINLEAF_NAME = {json.dumps(twin_label, ensure_ascii=False)}.freeze\n"
                            f"  LAB_TWINLEAF_SIZE = {twin_size}.freeze\nend\n")
            unova = json.loads((checkout / "qa/mapid_lab/unova_lab_candidate.json").read_bytes())
            nuvema, = [row for row in unova["maps"] if row["symbol"] == "UNOVA_NUVEMA_TOWN"]
            owner = registry["maps"][nuvema["key"]]
            need(nuvema["id"] == owner["id"] == 4002 and owner["owner"] == "unova" and
                 nuvema["source"] == "authored_opening", "Nuvema ownership changed")
            label_unova = text(index[4002].attrs["@name"])
            need("nuvema" in label_unova.casefold() and
                 all(label_unova != text(index[mid].attrs["@name"]) for mid in (4000,4001,4003)),
                 "Nuvema exterior name mismatch")
            for anchor, extension in (
                ('    when "SINNOH" then !!sinnoh_points', '\n    when "UNOVA" then !!unova_points'),
                ('      sinnoh_points&.first\n    elsif key == "DECADES"', ''),
                ('      !!point && $game_map.map_id == point[0]\n    else false',
                 '\n    when "UNOVA"\n      point = unova_points&.last\n      !!point && $game_map.map_id == point[0]'),
                ('           sinnoh_points&.last&.first', '\n         when "UNOVA"\n           unova_points&.last&.first'),
                ('    when "SINNOH"  then attach_sinnoh_agent(map)', '\n    when "UNOVA"   then attach_unova_agent(map)'),
            ):
                need(replacement.count(anchor) == 1, "shared travel hook changed: " + anchor)
                if anchor.endswith('elsif key == "DECADES"'):
                    replacement = replacement.replace(anchor, '      sinnoh_points&.first\n    elsif key == "UNOVA"\n      unova_points&.first\n    elsif key == "DECADES"')
                elif anchor.endswith("else false"):
                    replacement = replacement.replace(anchor, anchor.replace("\n    else false", extension + "\n    else false"))
                else:
                    replacement = replacement.replace(anchor, anchor + extension)
            replacement = replacement.replace("%w[DECADES KANTO JOHTO HOENN SINNOH].include?(region)",
                                              "%w[DECADES KANTO JOHTO HOENN SINNOH UNOVA].include?(region)")
            replacement += ("\nmodule BlueRegionTravel\n"
                            f"  LAB_NUVEMA_NAME = {json.dumps(label_unova, ensure_ascii=False)}.freeze\nend\n")
            kalos = json.loads((checkout / "qa/mapid_lab/kalos_lab_candidate.json").read_bytes())
            vaniville, = [row for row in kalos["maps"] if row["symbol"] == "VANIVILLE"]
            owner = registry["maps"][vaniville["key"]]
            need(vaniville["id"] == owner["id"] == 5002 and owner["owner"] == "kalos" and
                 vaniville["opening"] and [vaniville["width"], vaniville["height"]] == [19, 14],
                 "Vaniville exterior ownership changed")
            vaniville_label = text(index[5002].attrs["@name"])
            need("vaniville" in vaniville_label.casefold() and
                 all(vaniville_label != text(index[mid].attrs["@name"]) for mid in (5000, 5001)),
                 "Vaniville exterior name mismatch")
            for before, after in (
                ('    when "UNOVA" then !!unova_points',
                 '    when "UNOVA" then !!unova_points\n    when "KALOS" then !!kalos_points'),
                ('      unova_points&.first\n    elsif key == "DECADES"',
                 '      unova_points&.first\n    elsif key == "KALOS"\n      kalos_points&.first\n    elsif key == "DECADES"'),
                ('      point = unova_points&.last\n      !!point && $game_map.map_id == point[0]',
                 '      point = unova_points&.last\n      !!point && $game_map.map_id == point[0]\n'
                 '    when "KALOS"\n      point = kalos_points&.last\n      !!point && $game_map.map_id == point[0]'),
                ('           unova_points&.last&.first',
                 '           unova_points&.last&.first\n         when "KALOS"\n           kalos_points&.last&.first'),
                ('    when "UNOVA"   then attach_unova_agent(map)',
                 '    when "UNOVA"   then attach_unova_agent(map)\n    when "KALOS"   then attach_kalos_agent(map)'),
                ("%w[DECADES KANTO JOHTO HOENN SINNOH UNOVA].include?(region)",
                 "%w[DECADES KANTO JOHTO HOENN SINNOH UNOVA KALOS].include?(region)"),
            ):
                need(replacement.count(before) == 1, "shared Kalos travel hook changed: " + before)
                replacement = replacement.replace(before, after)
            replacement += ("\nmodule BlueRegionTravel\n"
                            f"  LAB_VANIVILLE_NAME = {json.dumps(vaniville_label, ensure_ascii=False)}.freeze\nend\n")
            print(f"MAPID_SETUP_VANIVILLE_OWNER map=5002 name={vaniville_label!r}", flush=True)
            print(f"MAPID_SETUP_NUVEMA_OWNER map=4002 name={label_unova!r}", flush=True)
            print(f"MAPID_SETUP_TWINLEAF_OWNER reference=454 map=3002 name={twin_label!r} size={twin_size}", flush=True)
            print(f"MAPID_SETUP_LITTLEROOT_OWNER source=7 map=2000 name={label!r} size={dimensions}", flush=True)
        changed[target] = replacement.encode("utf-8")

    phone = plain(runtime / PHONE).read_bytes()
    need(git_blob(phone.replace(b"\r\n", b"\n")) == manifest["phone"], "unreviewed native fast travel")
    def phone_destination(match):
        mid = int(match[2])
        need(mid in old, f"fast travel destination has no Decades owner: {mid}")
        return match[1] + str(9000 + mid).encode("ascii")

    changed[PHONE], count = PHONE_DESTINATION.subn(phone_destination, phone)
    need(count == 141, "native fast travel inventory changed")
    return changed


def stage_decades(checkout, game, scratch):
    need(game.resolve(strict=True) == checkout / ".blue-work/kanto-mapid-reindexed-182" and
         scratch.is_dir() and not scratch.is_relative_to(game), "requires the isolated installer build")
    manifest = json.loads(PINS.read_text(encoding="utf-8"))
    data = plain(game / "Data")
    world = stock_map_ids(data)
    old = {int(n) for n in manifest["maps"]}
    other = world - old
    # These inherited stock roam templates address maps missing from the
    # source. Leave the rules intact and refuse any accidental new owner.
    need(not (ROAMING_MISSING & world), "an orphaned Decades roam target gained an owner")
    need(len(world) == 990 and len(other) == 783, "assembled ownership changed")
    commons = loads(plain(data / "CommonEvents.rxdata").read_bytes())
    need(not any(command.attrs["@code"] == 201 for event in commons if event
                 for command in event.attrs["@list"]), "unattested common-event map transfer")

    geometry = project_geometry(data, plain(checkout / "game/Data/System.rxdata"), manifest)
    project = projection_for(manifest, other)
    pbs, counts, orphans = project_stock_pbs(plain(game / "PBS"), project, manifest)
    scripts = scoped_references(checkout, game, manifest, old)
    index = loads(geometry["MapInfos.rxdata"])
    need(text(index[9077].attrs["@name"]).strip() == "Cherryhill City", "wrong fixed Cherryhill entry")
    need(set(index) == other | {9000 + mid for mid in old}, "projected ownership is not exact")
    archive = plain(scratch / "blue-mapid-decades-orphan-encounters.json")
    with archive.open("x", encoding="utf-8") as out:
        json.dump({key: sha256("".join(lines).encode("utf-8")).hexdigest()
                   for key, lines in orphans.items()}, out, indent=2, sort_keys=True)
    new_maps = {name: raw for name, raw in geometry.items() if name not in ("MapInfos.rxdata", "System.rxdata")}
    need(all(not os.path.lexists(plain(data / name)) for name in new_maps),
         "new map staging target is already occupied")
    for name, raw in new_maps.items():
        with (data / name).open("xb") as target:
            target.write(raw)
    for name in ("MapInfos.rxdata", "System.rxdata"):
        plain(data / name).write_bytes(geometry[name])
    for name, raw in pbs.items():
        plain(game / "PBS" / name).write_bytes(raw)
    for rel, raw in scripts.items():
        plain(game / rel).write_bytes(raw)
    for mid in sorted(old):
        plain(data / map_file(mid)).unlink()
    need(stock_map_ids(data) == set(index), "projected file inventory differs from MapInfos")
    print("MAPID_QA_DECADES_9000_STAGED maps=990 decades=207 other=783",
          "legacy_missing_transfers=2", json.dumps(counts, sort_keys=True), flush=True)


def verify_compiled_decades(data, *, nuvema_metadata=False, physical_ids=None, unova_test_baseline=None, unova_test_option=None):
    need(unova_test_option is None or unova_test_baseline is not None,"Unova test switch without baseline")
    manifest = json.loads(PINS.read_text(encoding="utf-8"))
    old = {int(n) for n in manifest["maps"]}
    current = {9000 + mid for mid in old}
    world = stock_map_ids(data)
    compiled = loads(plain(data / "encounters.dat").read_bytes())
    records = [(key, row.attrs) for key, row in compiled.items() if row.attrs["@pbs_file_suffix"] in ("", b"")]
    need(len(records) == 749 and all(row["@map"] in current and
         str(key) == f'{row["@map"]}_{row["@version"]}' and row["@id"] == key for key, row in records),
         "Decades encounter compilation changed identity, count or version")
    metadata = loads(plain(data / "map_metadata.dat").read_bytes())
    physical = physical_ids is not None
    expected_metadata = (371 if nuvema_metadata else 370) + int(physical)
    expected_count = 991 if physical else 990
    if unova_test_baseline is not None:
        from qa.mapid_lab.unova_windows_trial_scope import OPTION, ROUTE2_OPTION, plan, plan_route2
        need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
             os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-windows-consolidated" and physical,
             "expanded Decades verification is only for the isolated Unova trial")
        opt=OPTION if unova_test_option is None else unova_test_option
        verifier=plan_route2 if opt==ROUTE2_OPTION else plan
        expected_count=len(verifier(unova_test_baseline,physical_ids,world,opt_in=opt).ids)
    expected_connections = 110 if physical else 107
    need(len(metadata) == expected_metadata and (4002 in metadata) == nuvema_metadata,
         f"unexpected native metadata inventory: total={len(metadata)}, Nuvema={4002 in metadata}")
    if nuvema_metadata:
        nuvema = metadata[4002].attrs
        need(nuvema["@id"] == 4002 and text(nuvema["@real_name"]) == "Nuvema Town" and
             nuvema["@outdoor_map"] is True, "compiled Nuvema outdoor metadata differs")
    home = loads(plain(data / "metadata.dat").read_bytes())[0].attrs["@home"]
    connections = loads(plain(data / "map_connections.dat").read_bytes())
    towns = loads(plain(data / "town_map.dat").read_bytes())
    town_points = [pt for region in towns.values() for pt in region.attrs["@point"]]
    destinations = [pt[4] for pt in town_points if len(pt) > 4 and pt[4]]
    base_destinations = [id_ for id_ in destinations if id_ in current]
    need(len(world) == expected_count and (not physical or world==set(physical_ids)) and
         (1074 in metadata) == physical and current <= world and not old & world and
         len(set(metadata) & current) == 184 and home == [9032,12,16,2] and
         len(compiled) == 789 and len(destinations) == len(base_destinations) == 101 and
         len(connections) == expected_connections and all(row[0] in world and row[3] in world for row in connections),
         "compiled Decades ownership, metadata, Home, TownMap or connection endpoints differ")
    print("MAPID_QA_DECADES_9000_COMPILED maps=990 encounters=749 metadata=184 "
          "home=9032 connections_all_owned=1", flush=True)
