"""Build the first two campaign maps into a new detached QA folder.

No MapInfos entries are allocated, no existing installation is touched.
Future native/installation steps must verify the actual destination slots,
sprite aliases and title/new-game configuration independently.
"""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import argparse,json
from server.ruby_marshal import loads
from alola_route01_primary import engine_bytes
from alola_route01_primary_home import wire_home
from alola_route01_primary_starter import wire_starter
from alola_route01_primary_hau import wire_hau
from alola_primary_v01_opening import promote,SPRITES,HOME,ROUTE,HOME_SPAWN
from test_alola_primary_v01_opening import native_empty,catalog_test,encounter_test

ROOT=Path(__file__).resolve().parents[3]

def stage(source,out):
    allowed=(ROOT/'.blue-work').resolve()
    out=out.resolve()
    if not out.is_relative_to(allowed) or out==allowed or out.exists():
        raise ValueError('Output must be a new folder under .blue-work')
    source=source.resolve(strict=True)
    if out.is_relative_to(source):
        raise ValueError('Output cannot reside inside the input source')
    catalog_test()
    slots=loads((source/'Data/Tilesets.rxdata').read_bytes())
    atlas=(source/'Graphics/Tilesets/Outside.png').read_bytes()
    interior=(source/'Graphics/Tilesets/Interior general.png').read_bytes()
    chars={s:(source/'Graphics/Characters'/(s+'.png')).read_bytes() for s in SPRITES}
    home=native_empty({'size':[22,16]},[[760]*352,[0]*352,[0]*352],3)
    route=engine_bytes(slots[1],atlas,(1,native_empty))
    base=wire_home(home,route)
    base[ROUTE]=wire_hau(wire_starter(base[ROUTE]),slots[1])
    candidates=promote(base[HOME],base[ROUTE],home_sheet=slots[3],route_sheet=slots[1],
        home_atlas=interior,route_atlas=atlas,source_sprites=chars,mounted_names={s:s for s in chars})
    allowed.mkdir(exist_ok=True)
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='.alola-stage-',dir=out.parent) as work:
        d=Path(work)/'candidate';d.mkdir()
        for mid,buf in candidates.items():(d/f'Map{mid}.rxdata').write_bytes(buf)
        (d/'receipt.json').write_text(json.dumps({
            'schema':'blue-alola-primary-opening-detached-v1','runtime_validated':False,
            'installed':False,'start_role_for_new_game_only':[HOME,*HOME_SPAWN],
            'maps':{str(mid):sha256(buf).hexdigest() for mid,buf in candidates.items()},
            'scope':'palette slots reflect Kanto FRLG source; require audits to mount in destination',
            'sprites_required':SPRITES,
            'wild_rules_checks':encounter_test()
        },ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        if out.exists():raise ValueError('Output appeared during staging')
        d.rename(out)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--frlg',required=True,type=Path)
    ap.add_argument('--output',required=True,type=Path)
    a=ap.parse_args()
    stage(a.frlg,a.output)
    print('ALOLA_PRIMARY_OPENING_DETACHED_STAGED',a.output)
