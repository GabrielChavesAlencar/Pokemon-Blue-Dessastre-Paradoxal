"""Project only the Decades-owned map fields of the installed PBS inputs."""
from collections import Counter
import re

from decades_9000 import LEGACY_ENCOUNTERS, git_blob
from projection import Source
from registry import need

HEADER = re.compile(r"^(\s*\[)([0-9]+)(?:\s*,\s*([0-9]+))?(\]\s*(?:#[^\r\n]*)?)(\r?\n)?$")
POSITION = re.compile(r"^(\s*(?:Home|HealingSpot|Teleport)\s*=\s*)([0-9]+)(\s*,.*)$")
DIVE = re.compile(r"^(\s*DiveMap\s*=\s*)([0-9]+)(\s*(?:#.*)?)$")
POINT = re.compile(r'^(\s*Point\s*=\s*[0-9]+\s*,\s*[0-9]+\s*,(?:[^,",]|"[^"]*")*\s*,'
                   r'(?:[^,",]|"[^"]*")*\s*,\s*)([0-9]+)(\s*,.*)$')


def section_id(line, match, new_id):
    start, stop = match.span(2)
    return line[:start] + str(new_id) + line[stop:]


def map_sections(lines, resolve, *, encounters=False):
    result = []
    seen = set()
    orphaned = {}
    current_orphan = None
    for line in lines:
        match = HEADER.fullmatch(line)
        if not match:
            need(not line.lstrip().startswith("["), f"unsupported PBS section heading {line.strip()}")
            if current_orphan is None:
                result.append(line)
            else:
                orphaned[current_orphan].append(line)
            continue
        old = int(match[2])
        version = int(match[3] or "0")
        identity = f"{old}_{version}"
        need(identity not in seen, f"duplicate PBS record: {identity}")
        seen.add(identity)
        current_orphan = None
        if encounters and identity in LEGACY_ENCOUNTERS:
            current_orphan = identity
            orphaned[identity] = [line]
            continue
        if encounters:
            result.append(section_id(line, match, resolve(old, "map-metadata")))
        else:
            need(match[3] is None, f"unexpected versioned map metadata: {identity}")
            result.append(section_id(line, match, resolve(old, "map-metadata")))
    if encounters:
        need(set(orphaned) == LEGACY_ENCOUNTERS, "stock encounter exceptions changed")
    return result, orphaned


def replace_destination(lines, regexp, resolve, role):
    count = 0
    rewritten = []
    for line in lines:
        match = regexp.match(line)
        if match:
            count += 1
            line = section_id(line, match, resolve(int(match[2]), role))
        rewritten.append(line)
    return rewritten, count


def open_pbs(folder, filename):
    raw = (folder / filename).read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig").splitlines(keepends=True), bom


def project_stock_pbs(folder, project, manifest):
    revision = manifest["revision"]
    for filename, expected in manifest["pbs"].items():
        raw = (folder / filename).read_bytes()
        need(git_blob(raw.replace(b"\r\n", b"\n")) == expected,
             f"unattested Decades PBS content: {filename}")
    def resolve(mid, role):
        return project.id_for(Source("decades", revision, mid), role)

    files = {}
    counts = Counter()
    def collect(filename, lines, bom):
        files[filename] = (b"\xef\xbb\xbf" if bom else b"") + "".join(lines).encode("utf-8")

    encounters, bom = open_pbs(folder, "encounters.txt")
    projected, orphaned = map_sections(encounters, resolve, encounters=True)
    counts["encounters_quarantined"] = len(orphaned)
    counts["encounters_projected"] = sum(HEADER.fullmatch(l) is not None for l in projected)
    need(counts["encounters_projected"] == 749, "stock encounter count changed")
    collect("encounters.txt", projected, bom)
    metadata, bom = open_pbs(folder, "map_metadata.txt")
    sections, _ = map_sections(metadata, resolve)
    projected, counts["healing"] = replace_destination(sections, POSITION, resolve, "respawn")
    projected, counts["dive"] = replace_destination(projected, DIVE, resolve, "map-metadata")
    collect("map_metadata.txt", projected, bom)
    metadata, bom = open_pbs(folder, "metadata.txt")
    projected, counts["home"] = replace_destination(metadata, POSITION, resolve, "respawn")
    need(counts["home"] == 1, "stock Home source is ambiguous")
    collect("metadata.txt", projected, bom)
    # This file belongs to the pinned stock source; regional suffixes stay out.
    points, bom = open_pbs(folder, "town_map.txt")
    projected, counts["town_map"] = replace_destination(points, POINT, resolve, "world-map")
    need(counts["town_map"] == 101, "authored TownMap destinations changed")
    collect("town_map.txt", projected, bom)
    connection_lines, _ = open_pbs(folder, "map_connections.txt")
    need(not any(l.strip() and not l.lstrip().startswith("#") for l in connection_lines),
         "unattested active base PBS map connections")
    return files, counts, orphaned
