"""Kanto stand-ins for Academy sprite-layout QA only, not character authorization."""
from binascii import crc32
from hashlib import sha1
from struct import unpack, unpack_from
import zlib

MODE = "isolated_paldea_academy_illustration"
DECADES_SHA = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
RAW = f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{DECADES_SHA}/Graphics/Characters"
SIG = b"\x89PNG\r\n\x1a\n"
W = H = 256
FRAME = 64
CANDIDATES = {
    "clavell": ("entrance_hall", "NPC_FRLG_Gentleman.png", "589032fc7fe0f664b5bd376162591afb16b71795", 7613),
    "jacq": ("homeroom_1a", "NPC_LGPE_Scientist.png", "b040e254b4f2067404a90ce508ccfe6c452efaae", 7697),
    "arven": ("cafeteria", "NPC_LGPE_Camer_Boy.png", "83df736aa054725dd427690b04e24564752fc6d1", 7542),
}
MARKER = "MAPID_PALDEA_A05D_KANTO_TEMP_WALKING_ASSET_QA_ONLY_OK"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def candidate(school, *, role, room, mode):
    row = CANDIDATES.get(role)
    status = school.get("roles", {}).get(role, {}).get("status")
    if (mode != MODE or row is None or room != row[0] or status != "exact_actor_not_bound"
            or school.get("mode") != "reference_only" or school.get("contents_installed") is not False
            or school.get("writes_game_state") is not False
            or school.get("rooms", {}).get(room, {}).get("physical_school_binding") is not False):
        return None
    # Never report this as a true actor binding; no world/editor mutation.
    return {"role": role, "room": room, "file": row[1], "git_blob": row[2],
            "provisional": True, "field_motion_qa_only": True, "authentic_actor": False,
            "activation": False, "storage_key": None}


def paeth(left, above, diag):
    p = left + above - diag
    a, b, c = abs(p - left), abs(p - above), abs(p - diag)
    return left if a <= b and a <= c else (above if b <= c else diag)


def prepare_rgba(raw, expected_blob, expected_size):
    need(len(raw) == expected_size and
         sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == expected_blob,
         "Kanto walking asset does not match its pinned Git blob")
    need(raw.startswith(SIG), "not a PNG")
    cursor, names, compressed = len(SIG), [], []
    while cursor < len(raw):
        need(cursor + 12 <= len(raw), "truncated PNG chunk")
        size, name = unpack_from(">I4s", raw, cursor)
        end = cursor + 12 + size
        need(end <= len(raw), "PNG chunk outside file")
        data = raw[cursor + 8:end - 4]
        need(crc32(name + data) == unpack_from(">I", raw, end - 4)[0], "PNG CRC differs")
        if name == b"IHDR":
            need(len(data) == 13 and unpack(">IIBBBBB", data) == (W, H, 8, 6, 0, 0, 0),
                 "expected 256x256 noninterlaced RGBA PNG")
        if name == b"IDAT":
            compressed.append(data)
        names.append(name)
        cursor = end
    need(names == [b"IHDR", b"IDAT", b"IEND"] and bool(compressed), "unexpected PNG chunks")
    stride = W * 4
    decoded = zlib.decompress(b"".join(compressed))
    need(len(decoded) == H * (stride + 1), "unexpected RGBA raster length")
    bounds = [[FRAME, FRAME, -1, -1] for _ in range(16)]
    last = bytearray(stride)
    for y in range(H):
        off = y * (stride + 1)
        kind, row = decoded[off], bytearray(decoded[off + 1:off + 1 + stride])
        need(kind in range(5), "unexpected PNG row filter")
        if kind:
            for b in range(stride):
                left, above = (row[b - 4] if b >= 4 else 0), last[b]
                diag = last[b - 4] if b >= 4 else 0
                delta = (left, above, (left + above) // 2, paeth(left, above, diag))[kind - 1]
                row[b] = (row[b] + delta) & 255
        for x in range(W):
            if row[4 * x + 3]:
                block = bounds[(y // FRAME) * 4 + (x // FRAME)]
                px, py = x % FRAME, y % FRAME
                block[0] = min(block[0], px)
                block[1] = min(block[1], py)
                block[2] = max(block[2], px)
                block[3] = max(block[3], py)
        last = row
    need(all(0 < x0 <= x1 < FRAME - 1 and 0 < y0 <= y1 < FRAME - 1 for x0, y0, x1, y1 in bounds),
         "sprite frame absent or overlaps adjacent cell")
    return bounds


def inspect(school, role, fetch):
    room, file, pin, size = CANDIDATES[role]
    receipt = candidate(school, role=role, room=room, mode=MODE)
    need(receipt is not None, "paldea QA sprite projection is not authorized by phase")
    boxes = prepare_rgba(fetch(file), pin, size)
    return receipt | {"frames": len(boxes), "frame_size": FRAME}
