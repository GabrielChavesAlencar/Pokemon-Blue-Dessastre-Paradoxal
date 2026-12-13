import hashlib, json, sys
from pathlib import Path
raw = Path(__file__).with_name('unova-striaton-school-v1-geometry.json').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == '4bcaf790ed59e86a69aea7b9c7a423b857c9a7a217833bcdd045d65f8bd3d95c'
v=json.loads(raw)
assert v['schema']=='unova_visual_preview_v1' and v['map_id'] is None and v['gym_unaffected']
assert v['grid']==[16,16] and v['size_px']==[512,512] and v['tile_px']==32 and v['proportion_wh']==1
a=v['art_geometry_px']
d=a['desk_anchors']
assert len({tuple(p) for p in d}) == 6
assert sorted(y for x,y in d) == [172]*3 + [261]*3
assert set(x for x,y in d if y==172)==set(x for x,y in d if y==261)
assert a['SW_desk_mostly_occluded_by_partition']
assert a['board'][3]<a['teacher_desk'][1]<min(y for x,y in d)
assert a['east_library_bay'][0]>max(x for x,y in d)
left,right=a['main_corridor_between_partitions']
x,y,x2,y2=a['south_door_only']
assert left<x<x2<right and 480<y<y2<512
assert not any((v['actors_moved'],v['events_added'],v['warps_added']))
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry_blob']
m=json.loads(p)['maps']
assert not any('striaton' in k and ('school' in k or 'trainer' in k) for k in m)
g=[(k,row) for k,row in m.items() if row.get('id')==4067]
assert len(g)==1 and 'striaton' in g[0][0] and 'gym' in g[0][0]
assert v['raw_sha256']=='1572ec8c92afdca330711b94a6088be5067f4c1fc6c1de30abf4780e1872ff87'
print(f'UNOVA_STRIATON_SCHOOL_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned gym_4067_unchanged=true grid=16x16 desks=6 south_exit=1 source_only=true new_transfers=0 geometry={digest} art_ref={v["raw_sha256"]}')
