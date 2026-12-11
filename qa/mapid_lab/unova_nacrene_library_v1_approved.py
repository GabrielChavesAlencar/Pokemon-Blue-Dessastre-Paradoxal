import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-nacrene-library-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='3f351067abfdc49213e6a2eeb7b846af802fc14e8de4f1794481b6746da8b66d'
v=json.loads(raw); a=v['art']; g=v['geometry_source_xy']; s=v['separable_layers']
assert v['schema']=='unova-private-authored-visual-v1' and v['id']==4036
assert a['grid']==[25,35] and a['canvas_px']==[800,1120] and a['tile_px']==32 and not a['nonuniform_scale']
assert a['retail_reference_pixels_in_raw']==0 and not any(v['activity'].values())
assert [i*2 for i in v['reference']['complete_bw1_px']]==a['canvas_px']
assert len(set(map(tuple,g['puzzle_locations_south_west_to_north_and_return_east'])))==5
x,y=g['shelf_origin_closed']; x2,y2=g['shelf_origin_open']
assert [x2-x,y2-y]==g['shelf_shift']==[52,0] and g['fixed_stools_both_states']
assert g['stair_bbox'][3]<g['south_museum_threshold'][1] and g['back_alcove_not_exit'][3]<y
x,y,x2,y2=s['closed_open_diff_bbox_half_open_art_px']; l,t,r,b=s['allowed_diff_bbox_half_open_art_px']
assert l<=x<x2<=r and t<=y<y2<=b and s['all_other_pixels_bit_exact']
assert s['difference_pixels']==34026 <= (x2-x)*(y2-y) and s['color_mode']=='RGBA'
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']; e=m[v['key']]
assert e['id']==4036 and e['owner']=='unova' and e['state']=='reserved' and e['evidence']==v['registry']['evidence']
assert m['unova:bw:nacrene_museum']['id']==4037 and not v['registry']['independent_b1f_id_verified']
assert sum(row.get('id')==4036 for row in m.values())==1
assert a['closed_sha256']=='6a106897fac0c0a779e82ad14823e525faa23cf0c694ccd9610dc58170f27ec0'
assert a['open_sha256']=='9a96808397266442dbdb7e760b195931bd8eb493914fa6902cfacafa4374e5dc'
print(f"UNOVA_NACRENE_LIBRARY_APPROVED_V1_GEOMETRY_QA_OK map=4036 grid=25x35 states=2 clue_stairs=5 shelf_shift=52 east_only=true source_only=true new_transfers=0 geometry={digest} closed_ref={a['closed_sha256']} open_ref={a['open_sha256']}")
