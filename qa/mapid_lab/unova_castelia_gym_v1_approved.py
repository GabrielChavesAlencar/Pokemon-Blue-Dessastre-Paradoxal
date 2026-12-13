import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-castelia-gym-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='844ca60c00531ac9acb0d606d0837aeb1dbb9799e3758c8fcdb80180daa104a3'
v=json.loads(raw); a=v['art']; g=v['geometry']; r=v['registry']
assert v['mapid']==4011 and v['state']=='visual_art_only'
assert a['canvas_xy']==[640,768] and a['native_grid_xy']==[20,24] and a['tile_px']==32
assert a['frame_exact_original_size'] and a['no_stretch'] and a['raw_uses_no_retail_pixels']
h=g['honey_curtains']; assert len(h)==g['honey_curtains_total']==7 and sum(x['metal_gate'] for x in h)==g['metal_grate_count']==6
assert max(h,key=lambda x:x['baseline'])['key']=='S_curtain_initial_open' and not h[0]['metal_gate'] and all(x['metal_gate'] for x in h[1:])
assert len({x['key'] for x in h})==7 and len(g['plate_cues_in_full_reference'])==10
assert g['north_arena_aligned_to_south_entry'] and not g['port_px']['different_floor_or_teleport']
assert g['port_px']['north_arena_walkup_xy'][0]==g['port_px']['south_single_entry_exit_xy'][0]
assert not any(v[k] for k in ('battle','event_count','mounted','passability','puzzle_logic','warp_count'))
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['blob']
m=json.loads(b)['maps']; e=m[r['key']]
assert e['id']==4011 and e['owner']=='unova' and e['state']==r['state']=='reserved' and e['evidence']==r['evidence']
assert r['separate_room_id'] is None and sum(x.get('id')==4011 for x in m.values())==1
assert a['raw_sha256']=='d51fac405fee3540adae1ddc4a2e3fa8673cc11870118cc598a4187d6686a123'
assert a['optional_transparent_six_closed_grates_sha256']=='4dff2a7035d17c3cd3fe7d784f08e1e6fbdbc8de5445fe8615341378c6d664ff'
print(f"UNOVA_CASTELIA_GYM_APPROVED_V1_GEOMETRY_QA_OK map=4011 grid=20x24 curtains=7 grates=6 source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
