import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-wellspring-1f-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='c8e5535331813f8127a61075b86492890f5109060071e7000dc385daa95a9b2a'
v=json.loads(raw); a=v['art']; c=v['circulation']; b=v['measured_source_bboxes_px']; w=v['dry_geometry_witness']
assert v['schema']=='unova-private-authored-visual-v1' and v['id']==4076
assert a['grid']==[33,28] and a['native_px']==[1056,896] and a['tile_px']==[32,32] and a['no_unequal_scaling']
assert v['reference']['complete_crop_px']==[528,440] and a['native_px'][1]-440*2==16
assert c['route3_external_exits_drawn']==1 and not c['new_bridge'] and not c['new_dry_shortcut']
assert c['b1f']=={'drawn':False,'stair_mouth_is_1f_geometry':True,'traversal_activated':False}
assert w['components_disjoint'] and w['source_px_only'] and w['does_not_assert_runtime']
assert (w['top_count'],w['south_count'])==(29074,33108)
assert b['route3_mouth'][0]>b['whole_L_lake'][2] and b['b1f_first_floor_stair'][1]>b['whole_L_lake'][3]
points=v['traced_points_source_xy']['water']
xs,ys=zip(*points);assert [min(xs),min(ys),max(xs),max(ys)]==b['whole_L_lake']
assert not any(v['activity'].values()) and not v['registry']['b1f_distinct_id_authenticated']
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']; e=m[v['key']]
assert e['id']==4076 and e['owner']=='unova' and e['state']=='reserved' and e['evidence']==v['registry']['evidence']
assert sum(row.get('id')==4076 for row in m.values())==1
assert a['raw_sha256']=='eda87d5e62cd25e3eb46d29fdf6c70cf78addd1caccc9299e33c684728517414'
print(f"UNOVA_WELLSPRING_1F_APPROVED_V1_GEOMETRY_QA_OK map=4076 grid=33x28 route3_exit=1 b1f_activated=0 source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
