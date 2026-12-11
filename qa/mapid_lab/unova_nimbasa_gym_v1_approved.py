import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-nimbasa-gym-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='6180ded65f9bf15edd3f4fddae665e41cee3a10c76cd8629a81d6aadb1d7ad2a'
v=json.loads(raw); a=v['art']; g=v['geometry']; r=v['registry']
assert v['state']=='visual_not_mounted' and v['mapid']==4039
assert a['canvas']==[832,640] and a['grid']==[26,20] and a['tile_px']==32
assert a['full_board_reference_and_art_same_scale'] and not a['retail_raster_in_raw'] and not a['stretched_tiles']
assert len(g['platforms'])==5 and len(g['glass_tubes'])==6 and len(g['four_plates'])==4
assert g['single_entrance_no_new_warp'] and g['one_room'] and g['end_loop_east_above_stage']
x,y=g['southwest_entry_throat']; xx,yy=g['north_arena_center']
assert x<xx and y>yy
red=[p for p in g['four_plates'] if p['tint']=='red']; assert len(red)==1 and red[0]['pos'][0]<xx and g['return_left_of_elesa_red']
assert not any(v[k] for k in ('battle','dynamic_car_count','event_count','new_passability','npc_count','switch_logic','warp_count'))
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['blob']
m=json.loads(b)['maps']; e=m[r['key']]
assert e['id']==4039 and e['owner']=='unova' and e['state']==r['state']=='reserved' and e['evidence']==r['evidence']
assert not r['separate_id_allocated'] and m['unova:bw:nimbasa_city']['id']==4038
assert a['raw_sha256']=='ae69ff26fd5eee3abfef2ae3d388916d1403c9b7968446ae6d1edc652c1ac351'
print(f"UNOVA_NIMBASA_GYM_APPROVED_V1_GEOMETRY_QA_OK map=4039 grid=26x20 platforms=5 tubes=6 switches_active=0 source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
