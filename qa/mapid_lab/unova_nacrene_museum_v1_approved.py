import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-nacrene-museum-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='c2945693c0419d8c66ff4bbc00053dcb3c98d8c2e537cc4bd808b119588ac202'
v=json.loads(raw); a=v['art']; g=v['geometry']; s=v['separable_head']
assert v['schema']=='unova-private-authored-visual-v1' and v['id']==4037
assert a['grid']==[18,21] and a['map_size_px']==[576,672] and a['native_tile_px']==32 and not a['tile_stretch']
assert a['retail_reference_pixels_in_raw']==0 and not any(v['activity'].values())
assert s['all_changes_in_skull_mask'] and s['rest_of_map_bit_exact'] and not s['geometry_or_event_change']
x,y,x2,y2=s['map_diff_bbox_half_open_px']
assert s['map_paste_px']==[x,y] and s['layer_native_px']==[x2-x,y2-y]==[41,56]
assert s['pixel_diff_count']==1577 <= (x2-x)*(y2-y) and s['layer_mode']=='RGBA'
assert g['northern_gym_threshold_visual_only_px'][3]<g['central_stair_bbox_px'][1]<y<g['single_exterior_south_threshold_px'][1]
assert g['fossil_west_bbox_px'][2]<x<x2<g['artifacts_east_bbox_px'][0]
assert v['reference']['library_red_entrance_mat_excluded'] and not v['registry']['Lenora_basement_in_scope']
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']; e=m[v['key']]
assert e['id']==4037 and e['owner']=='unova' and e['state']=='reserved' and e['evidence']==v['registry']['evidence']
assert m['unova:bw:nacrene_city']['id']==4035 and m['unova:bw:nacrene_gym']['id']==4036
assert sum(row.get('id')==4037 for row in m.values())==1
assert a['map_with_skull_sha256']=='14a7512e2c8a42035d493ccb9f2e85894e8890bcb17e42048a2dbf8df9122c15'
assert len({a[k] for k in ('map_with_skull_sha256','map_without_skull_sha256','skull_layer_sha256')})==3
print(f"UNOVA_NACRENE_MUSEUM_APPROVED_V1_GEOMETRY_QA_OK map=4037 grid=18x21 skull_diff_report=1577 north_threshold=1 south_exit=1 source_only=true new_transfers=0 geometry={digest} art_ref={a['map_with_skull_sha256']}")
