import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-striaton-gym-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest()
assert digest=='b899923b57d5abf1317095acf00b871c4ccb11087f36152f4333d1bb53856bab'
v=json.loads(raw); a=v['art']; geo=v['geometry_px_top_left']
assert v['schema']=='unova-private-authored-visual-v1' and v['id']==4067
assert a['grid']==[18,32] and a['size']==[576,1024] and a['tile_px']==32
assert a['retail_reference_pixels_in_raw']==0 and not a['tiles_resampled']
assert not any(v['activity'].values())
c=geo['curtains_south_to_north']; rows=geo['panel_row_centers_south_to_north']
assert [r[-1] for r in c]==['fire','water','leaf']
assert rows[0]>c[0][3]>c[0][1]>rows[1]>c[1][3]>c[1][1]>rows[2]>c[2][3]>c[2][1]>geo['stage_stair_bbox'][3]
assert geo['panels_west_to_east']==['leaf','fire','water'] and geo['answers_south_to_north']==['water','leaf','fire']
x,y,x2,y2=geo['single_south_entrance_mat']; stairs=geo['stage_stair_bbox']; left,right=geo['curtain_openings_visual_x']
assert 950<y<y2<1024 and x<geo['axis_x']<x2 and stairs[0]<geo['axis_x']<stairs[2]
assert all(r[0]==left and r[2]==right for r in c)
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']; e=m[v['key']]
assert e['id']==4067 and e['owner']=='unova' and e['state']=='reserved' and e['evidence']==v['registry']['evidence']
assert sum(row.get('id')==4067 for row in m.values())==1
assert a['sha256']=='236a9ffff670a85c9734ad00465759646e051b385f7b8b1c5d5c121ed2ba90bb'
print(f"UNOVA_STRIATON_GYM_APPROVED_V1_GEOMETRY_QA_OK map=4067 grid=18x32 curtains=3 south_exit=1 source_only=true new_transfers=0 geometry={digest} art_ref={a['sha256']}")
