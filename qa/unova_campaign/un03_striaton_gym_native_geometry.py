"""Check the gym sketch against actual RPG::Map passage data in memory only."""
from source_inventory import opening, require
from generate_sinnoh_original_j10a import FLOOR, RUG, WALL, at
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_passability import borders, map_objects, palette, validate_palette
from un03_striaton_gym_floorplan import ENTRY, GUIDE_TALK, HEIGHT, LEADER_TALK, ROOMS, WIDTH, tile_open, walk


def geometry_variant(solved):
    scene=opening.layout("Striaton gym: collision specimen",WIDTH,HEIGHT,FLOOR,exterior=False)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            at(scene,1,x,y,0 if tile_open((x,y),solved) else WALL)
            # The generic indoor template draws passable priority-zero window
            # art on layer 2. RGSS sees that layer first and can ignore a wall
            # below it. This collision-only sketch has no upper decoration.
            at(scene,2,x,y,0)
    plates=[p for room in ROOMS for p in room.plates]
    for x,y in plates:
        at(scene,0,x,y,RUG)
    # Intentionally disconnected rooms and no externally accessible threshold.
    scene["access"]=[]
    scene["landmarks"]=[ENTRY,GUIDE_TALK,LEADER_TALK,*plates]
    return scene


def inspect():
    png,digest,tiles=palette()
    rules=validate_palette(tiles)
    states={str(i):geometry_variant(i) for i in range(len(ROOMS)+1)}
    worlds=map_objects(states,png)
    distances={}
    for name,world in worlds.items():
        solved=int(name)
        require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and
                not borders(world,tiles),"gym specimen must stay sealed with no native events")
        for x in range(WIDTH):
            for y in range(HEIGHT):
                require(native_walkable(world,tiles,(x,y))==tile_open((x,y),solved),
                        f"collision differs at {(x,y)} in curtain state {solved}")
        distance=tile_path(world,tiles,ENTRY,LEADER_TALK)
        require(distance==walk(ENTRY,LEADER_TALK,solved) and
                distance==tile_path(world,tiles,LEADER_TALK,ENTRY),
                "return collision differs from the floor plan")
        distances[name]=distance
    return {"terrain_shapes":len(states),"entry_to_leader":distances,"palette_sha256":digest,
            "passage_table_sha256":rules,"checked_cells":len(states)*WIDTH*HEIGHT,
            "event_count":0,"map_ids_allocated":0,"maps_mounted":0,"native_tested":False,"published":False}
