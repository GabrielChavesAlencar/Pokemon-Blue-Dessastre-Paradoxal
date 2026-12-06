"""Authored Kalos opening terrain, adapted to existing Kanto RMXP tiles.

Coordinates are local; no maps in this file receive global MapIDs. Each port
is ((event_x, event_y), (return_x, return_y)) so a return never lands on a
transfer trigger. Tile art itself is not included.
"""

OUTDOOR = {
    "ground": (385, 0), "path": (401, 0),
    "woods_a": (808, 0), "woods_b": (809, 0),
}
INDOOR = {
    "floor": (760, 0), "wall": (542, 0), "trim": (416, 0),
}
# The ground-level facade and doorway occupy exactly the familiar Kanto
# modules already used by Vaniville. Other NPC houses remain facades.
FACADE = (
    (1960, 1961, 1962, 1963, 1964),
    (1968, 1969, 1970, 1971, 1972),
    (1984, 1985, 1986, 1987, 1988),
    (1992, 1994, 1994, 1995, 1996),
)


class Terrain:
    def __init__(self, width, height, *, indoor=False):
        self.width, self.height, self.indoor = width, height, indoor
        floor = INDOOR["floor"] if indoor else OUTDOOR["ground"]
        self.cells = [[floor] * width for _ in range(height)]
        for y in range(height):
            for x in range(width):
                if x in (0, width - 1) or y in (0, height - 1):
                    self.cells[y][x] = self.barrier(x, y)
        self.links = {}
        self.landmarks = {}

    def barrier(self, x, y):
        if self.indoor:
            return INDOOR["trim"] if y == 0 else INDOOR["wall"]
        return OUTDOOR["woods_b" if (x + y) % 2 else "woods_a"]

    def fill(self, left, top, right, bottom, tile):
        if not 0 <= left <= right < self.width or not 0 <= top <= bottom < self.height:
            raise ValueError("Kalos terrain dimensions do not cover a painted area")
        for y in range(top, bottom + 1):
            for x in range(left, right + 1):
                self.cells[y][x] = self.barrier(x, y) if tile == "wall" else tile

    def path(self, left, top, right, bottom):
        self.fill(left, top, right, bottom, OUTDOOR["path"])

    def facade(self, x, y, *, door=False):
        for dy, row in enumerate(FACADE):
            for dx, tile in enumerate(row):
                self.cells[y + dy][x + dx] = (385, 1993 if door and (dx, dy) == (1, 3) else tile)

    def port(self, destination, x, y, sx, sy, *, facade=False):
        self.links[destination] = {"trigger": [x, y], "standing": [sx, sy]}
        # A boundary opening cuts through the frame, and a formatted facade
        # keeps its already known walkable doorway tile.
        if not facade:
            self.cells[y][x] = INDOOR["floor"] if self.indoor else OUTDOOR["path"]
        self.cells[sy][sx] = INDOOR["floor"] if self.indoor else OUTDOOR["path"]

    def layout(self):
        return {
            "sheet_role": "Interior general" if self.indoor else "Outside",
            "kanto_map_role": "7" if self.indoor else "5",
            "local_tile_slots": self.cells, "links": self.links,
            "landmarks": self.landmarks, "new_game_spawn": None,
        }


def opening_extension():
    # R01: short, plainly traversable bent pathway, no encounter prerequisite.
    r01 = Terrain(19, 13)
    r01.path(6, 7, 8, 12)
    r01.path(6, 5, 13, 7)
    r01.path(11, 0, 13, 6)
    r01.fill(2, 2, 5, 3, "wall")
    r01.fill(14, 8, 17, 10, "wall")
    r01.port("VANIVILLE", 7, 12, 7, 11)
    r01.port("AQUACORDE", 12, 0, 12, 1)

    # Aquacorde: central square, a northern crossing and three service
    # counters. Side homes are facades, not extra interior maps.
    aquacorde = Terrain(27, 21)
    aquacorde.path(11, 14, 15, 20)
    aquacorde.path(7, 7, 20, 15)
    aquacorde.path(12, 0, 14, 8)
    aquacorde.fill(1, 3, 11, 4, "wall")
    aquacorde.fill(15, 3, 25, 4, "wall")
    for x, y in ((2, 5), (20, 5), (2, 12), (20, 12)):
        aquacorde.facade(x, y)
    aquacorde.fill(12, 10, 14, 11, OUTDOOR["ground"])
    aquacorde.landmarks.update(starter_table=(10, 9), plaza_center=(13, 10),
                               heal_counter=(4, 9), ball_counter=(4, 16),
                               potion_counter=(22, 16))
    aquacorde.port("R01", 13, 20, 13, 19)
    aquacorde.port("R02", 13, 0, 13, 1)

    # R02: a lane flanked by trees, with three separated encounter zones.
    # Coordinates are supplied for the encounter build; known palettes do
    # not yet include an audited tall-grass terrain tile.
    r02 = Terrain(23, 25)
    r02.path(10, 0, 14, 24)
    for left, top, right, bottom in ((2, 3, 8, 9), (3, 13, 9, 19),
                                     (15, 2, 20, 8), (16, 13, 20, 22)):
        r02.fill(left, top, right, bottom, "wall")
    r02.landmarks.update(grass_a=(10, 17, 14, 18), grass_b=(10, 11, 14, 12),
                         grass_c=(10, 5, 14, 6), catcher=(15, 12), austin=(10, 9))
    r02.port("AQUACORDE", 12, 24, 12, 23)
    r02.port("FLORESTA", 12, 0, 12, 1)

    # Santalune Forest: winding main trail with two rejoining side trails.
    forest = Terrain(31, 29)
    forest.fill(1, 1, 29, 27, "wall")
    for rect in ((5, 22, 24, 25), (6, 16, 9, 28), (20, 17, 23, 25),
                 (6, 15, 23, 18), (17, 6, 21, 17), (11, 5, 20, 8),
                 (11, 0, 14, 6), (8, 10, 12, 15), (9, 8, 13, 11),
                 (22, 9, 26, 12), (23, 12, 26, 18), (20, 8, 25, 10)):
        forest.path(*rect)
    forest.landmarks.update(shauna=(8, 24), clearing=(11, 10), trainer=(18, 15))
    forest.port("R02", 7, 28, 7, 27)
    forest.port("R03", 12, 0, 12, 1)

    # R03: clean middle path; side lawns remain open from the main lane,
    # without a mandatory tall-grass shortcut.
    r03 = Terrain(25, 20)
    r03.path(10, 0, 14, 19)
    r03.path(5, 11, 19, 13)
    for rect in ((2, 2, 8, 4), (2, 14, 5, 17), (16, 3, 22, 6), (18, 14, 23, 15)):
        r03.fill(*rect, "wall")
    r03.landmarks.update(grass_west=(4, 6, 8, 9), grass_east=(16, 7, 21, 10),
                         trainer=(15, 12))
    r03.port("FLORESTA", 12, 19, 12, 18)
    r03.port("SANTALUNE", 12, 0, 12, 1)

    # Santalune: south arrival, central garden, gym on the east side, and
    # the essential Pokemon Center. R04/R22 are sealed in this opening.
    city = Terrain(33, 24)
    city.path(13, 12, 17, 23)
    city.path(5, 10, 29, 14)
    city.path(24, 6, 27, 13)
    city.path(6, 8, 9, 12)
    city.fill(13, 10, 17, 12, OUTDOOR["ground"])
    city.facade(5, 4, door=True)
    city.facade(24, 2, door=True)
    city.facade(12, 5)
    city.facade(3, 15)
    city.facade(25, 16)
    city.landmarks.update(garden=(15, 11), frontier_r04=(15, 1), frontier_r22=(31, 12))
    city.port("R03", 15, 23, 15, 22)
    city.port("CENTRO", 6, 7, 6, 8, facade=True)
    city.port("GINASIO", 25, 5, 25, 6, facade=True)

    # Center: common hall, counter and exit. Do not create separate PC or
    # secondary NPC interiors.
    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.landmarks.update(nurse=(7, 4), pc=(12, 5))
    center.port("SANTALUNE", 7, 10, 7, 9)

    # Gym: connected web-style corridor, side loops, upper stage. Raised
    # edges use the familiar interior wall tile, not a new asset bundle.
    gym = Terrain(23, 20, indoor=True)
    gym.fill(1, 1, 21, 18, "wall")
    for rect in ((10, 13, 12, 19), (4, 12, 18, 14), (4, 5, 6, 13),
                 (16, 5, 18, 13), (5, 5, 17, 7), (9, 1, 13, 6),
                 (10, 8, 12, 13), (5, 9, 17, 10)):
        gym.fill(*rect, INDOOR["floor"])
    gym.landmarks.update(badge_stage=(11, 2), trainer_left=(5, 8), trainer_right=(17, 8))
    gym.port("SANTALUNE", 11, 19, 11, 18)

    return {key: terrain.layout() for key, terrain in (
        ("R01", r01), ("AQUACORDE", aquacorde), ("R02", r02),
        ("FLORESTA", forest), ("R03", r03), ("SANTALUNE", city),
        ("CENTRO", center), ("GINASIO", gym),
    )}
