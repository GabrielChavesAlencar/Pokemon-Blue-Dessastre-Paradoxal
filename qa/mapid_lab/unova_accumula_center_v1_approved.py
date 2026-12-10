import hashlib, json, sys
from pathlib import Path
raw = Path(__file__).with_name('unova-accumula-center-v1-geometry.json').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == '8ad1008afd0bfe26fba9b656aac8c6d5c45b100a19bcde9d408aa608fafcfb18'
v = json.loads(raw)
assert v['schema']=='unova_visual_preview_v1' and v['no_game_change']
assert v['grid']==[20,24] and v['size_px']==[640,768] and v['tile_px']==32
a = v['visual_geo_px']
assert a['left_stairs'][2] < a['cure_counter'][0] < a['cure_counter'][2] < a['right_stairs'][0]
assert a['left_PC'][0] < (a['cure_counter'][0]+a['cure_counter'][2])/2 < a['east_Mart'][0]
assert len(set(a['upper_counter_anchor_x'])) == 3
assert a['both_stairs_ascent']=='south to north (mezzanine)'
assert a['main_exit_at_south'][1] > max(a['left_stairs'][3], a['right_stairs'][3])
assert not any((v['actors_added_or_moved'], v['mechanics_activated'],a['external_connections_new'],a['interior_connections_new']))
assert v['old_game_coordinates_only']['historic_grid']==[20,13]
assert v['old_game_coordinates_only']['new_footprint_does_not_readdress_any_runtime_event']
assert v['proportions']['assets_native_or_uniform_integer'] and v['proportions']['relative_wh_deviation'] < .01
p = (Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
def objects(x):
    if isinstance(x,dict):
        yield x
        for y in x.values(): yield from objects(y)
    if isinstance(x,list):
        for y in x: yield from objects(y)
matches=[x for x in objects(json.loads(p)) if str(x.get('id',x.get('map_id')))=='4006']
registry = v['registry']
entry = json.loads(p)['maps'][registry['key']]
assert matches == [entry] and entry['owner']=='unova' and entry['id']==4006
assert entry['state']==registry['state']=='reserved' and entry['evidence']==registry['evidence']
assert v['raw_sha256']=='62e5f419207febb3701389665eab8c1fceafb44f82bbf0fbd0c4f4b86730f63d'
print(f"UNOVA_ACCUMULA_CENTER_APPROVED_V1_GEOMETRY_QA_OK map=4006 grid=20x24 stairs=2 booths=3 south_exit=1 source_only=true new_transfers=0 geometry={digest} art_ref={v['raw_sha256']}")
