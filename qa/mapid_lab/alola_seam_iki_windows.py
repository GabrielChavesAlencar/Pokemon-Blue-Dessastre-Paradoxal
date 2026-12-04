"""AP06g derives a scratch-only two-map runner from proven AP06f source.

The prepared workflow branch is push-only and must not exist while parked.
No pre-existing package, map, save, plugin or shared installed source is changed.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NATIVE_BRANCH = "refs/heads/qa/mapid-alola-hau-iki-seam-native"
NATIVE_MARKER = "MAPID_ALOLA_AP06G_SCRATCH_HAU_AND_IKI_NATIVE_ROUNDTRIP_OK"
LAST_COLUMNS = "1,2,3,1,2,3"
BASE_RB = "alola_hau_campaign_native_probe.rb"
BASE_PY = "alola_hau_campaign_native_runner.py"


def exact(source, a, b):
    if source.count(a) != 1:
        raise ValueError("AP06f source drift at " + repr(a.splitlines()[0])[:140])
    return source.replace(a, b)


def native_probe(source):
    source = exact(source, "module AlolaHauCampaignNative",
                   'require_relative "alola_seam_iki_windows"\nrequire_relative "alola_seam_iki_diagnose"\nmodule AlolaHauCampaignNative')
    source = exact(source, "  def self.money_trace; @money_trace; end",
                   "  def self.money_trace; @money_trace; end\n  def self.seam_probe; @seam; end")
    source = exact(source, "      AlolaHauCampaignNative.active.started(battle,true)",
        "      AlolaHauCampaignNative.active.started(battle,true)\n"
        "      AlolaHauCampaignNative.seam_probe.native_started(AlolaHauCampaignNative.active,battle)")
    source = exact(source, "    @completed=@witness.returned(raw)",
        "    @completed=@witness.returned(raw)\n    @seam.native_returned(@witness,accepted)")
    source = exact(source, "    $game_map.events[ACTOR]=placed",
        "    source_actor_map=$game_map\n    source_actor_map.events[ACTOR]=placed")
    source = exact(source, "      snapshot=progress_snapshot\n      warm_delta=",
        "      snapshot=progress_snapshot\n      @seam=AlolaIkiSeamNative::Witness.new(scene,saves)\n      warm_delta=")
    source = exact(source, "      use_actor(scene,placed)\n      decline_delta",
        "      @seam.route_cap!\n      use_actor(scene,placed)\n      decline_delta")
    source = exact(source, "      @choice=true\n      use_actor",
        "      @seam.route_cap!\n      @choice=true\n      use_actor")
    source = exact(source, "      return [played,ordinary_delta,control]",
        '''      @seam.roundtrip!(goal)
      @seam.dispose!
      @seam.retouched_caps!
      walked_delta=progress_delta(after_battle,progress_snapshot)
      need(walked_delta.empty? && Dir.empty?(saves),"roundtrip mutated stock progress or save: #{walked_delta.inspect}")
      return [played,ordinary_delta,control,@seam.roundtrip,@seam.cold_controls,@seam.untouched_caps]''')
    source = exact(source, "      $game_map.events.delete(ACTOR) if $game_map.map_id==MAP",
        '''      begin
        @seam.dispose! if @seam
      ensure
        @seam=nil
        if source_actor_map
          need(source_actor_map.events[ACTOR].equal?(placed),"Hau actor instance replaced during transfer")
          source_actor_map.events.delete(ACTOR)
        end
      end''')
    source = exact(source, '!File.exist?("Data/Map6010.rxdata"),"Route 1 was already mounted for baseline"',
        '!File.exist?("Data/Map6010.rxdata") && !File.exist?("Data/Map6000.rxdata"),"Alola map mounted before baseline"')
    source = exact(source,"      win=exercise(1,saves)\n      loss=exercise(2,saves)",
        '      AlolaIkiSeamSaveBoundary.install!\n'
        '      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)\n'
        '      win,loss=AlolaIkiSeamSaveBoundary.with(fence) { [exercise(1,saves),exercise(2,saves)] }')
    return exact(source,"MAPID_ALOLA_AP06F_SCRATCH_CAMPAIGN_FIXED_HAU_AND_CONTROL_OK",NATIVE_MARKER)


def native_runner(source):
    substitutions = [
        ("from alola_iki_stage import ROOT, need",
         "from alola_iki_stage import ROOT, need, build as assemble_iki"),
        ('BRANCH = "refs/heads/qa/mapid-pilot-alola-hau-campaign-native"',
         f'BRANCH = "{NATIVE_BRANCH}"'),
        ('PROBE = "alola_hau_campaign_native_probe.rb"', 'PROBE = "alola_seam_iki_generated.rb"'),
        ('load "Data/alola_hau_campaign_native_probe.rb"', 'load "Data/alola_seam_iki_generated.rb"'),
        ("MAPID_ALOLA_AP06F_SCRATCH_CAMPAIGN_FIXED_HAU_AND_CONTROL_OK", NATIVE_MARKER),
        ('"map6010.rxdata" not in uncompiled_files',
         'not set(uncompiled_files).intersection({"map6000.rxdata","map6010.rxdata","map6028.rxdata"})'),
        ('helpers=("alola_hau_native_witness.rb","alola_hau_scaler_exemption.rb")',
         'helpers=("alola_hau_native_witness.rb","alola_hau_scaler_exemption.rb",\n'
         '             "alola_seam_iki_gate.rb","alola_seam_iki_windows.rb","alola_seam_iki_diagnose.rb")'),
        ('for script in (PROBE,*helpers):\n        shutil.copy2(Path(__file__).with_name(script),data/script)',
         'for script in helpers:\n        shutil.copy2(Path(__file__).with_name(script),data/script)\n'
         '    (data/PROBE).write_text(AP06G_GENERATED_SOURCE,encoding="utf8")'),
        ('    print("MAPID_ALOLA_AP06F_SCRATCH_ROUTE01_OVERLAY_STAGED",flush=True)',
         '''    iki_overlay=runner/"blue-ap06g-iki-overlay"
    iki=assemble_iki(game,iki_overlay,diagrams[6000][0],donor)
    need(iki["id"]==6000 and iki["inbound_ports_enabled"]==iki["outbound_ports_enabled"]==0 and
         loads((data/"Map6010.rxdata").read_bytes()).attrs["@tileset_id"]==iki["kanto_palette_slot"],"two sealed native terrains differ")
    shutil.copy2(iki_overlay/"Data/Map6000.rxdata",data/"Map6000.rxdata")
    shutil.copy2(iki_overlay/"Data/MapInfos.rxdata",data/"MapInfos.rxdata")
    print("MAPID_ALOLA_AP06G_TWO_SEALED_TERRAINS_STAGED",flush=True)'''),
        ('len(cols)==8','len(cols)==14'),
        ('all(re.fullmatch(r"-?[0-9]+",c) for c in cols[2:])',
         'all(re.fullmatch(r"-?[0-9]+",c) for c in cols[2:]) and\n'
         f'                ",".join(cols[i] for i in (5,6,7,11,12,13))=="{LAST_COLUMNS}"'),
        ('for i in (2,5)', 'for i in (2,8)'),
        ('for i in (3,6)', 'for i in (3,9)'),
        ('for i in (4,7)', 'for i in (4,10)'),
        ('expected_mapset={**stock,"map6010.rxdata":staged["map_sha256"]}',
         'expected_mapset={**stock,"map6010.rxdata":staged["map_sha256"],"map6000.rxdata":iki["map_sha256"]}'),
        ('set(old)|{6010}', 'set(old)|{6000,6010}'),
        ('win_moves,win_money,win_control,loss_moves,loss_money,loss_control=map(',
         'win_moves,win_money,win_control,tw,dcw,cw,loss_moves,loss_money,loss_control,tl,dcl,cl=map('),
        ('starter_fixture="ROWLET",actor_runtime_slot=2,route_links_enabled=0,',
         '''starter_fixture="ROWLET",actor_runtime_slot=2,route_links_enabled=0,
                  native_scratch_roundtrips=[tw,tl],cold_controls=[dcw,dcl],untouched_caps=[cw,cl],
                  native_runtime_transfers=4,save_files=0,mahalo_mounted=False,'''),
    ]
    for before, after in substitutions:
        source = exact(source,before,after)
    return source


def cli(argv):
    if argv == ["--emit-ruby"]:
        return "emit",()
    if len(argv)==2 and argv[0]=="--prepare-kanto" and not argv[1].startswith("-"):
        return "kanto",(Path(argv[1]),)
    if len(argv)==4 and all(value and not value.startswith("-") for value in argv):
        return "native",tuple(Path(value) for value in argv)
    raise SystemExit("expected --emit-ruby, --prepare-kanto RECEIPT, or GAME KANTO_RECEIPT MESA NATIVE_RECEIPT")


def main():
    action, params=cli(sys.argv[1:])
    probe = native_probe((HERE/BASE_RB).read_text(encoding="utf8"))
    runner = compile(native_runner((HERE/BASE_PY).read_text(encoding="utf8")),str(HERE/BASE_PY),"exec")
    if action=="emit":
        sys.stdout.buffer.write(probe.encode("utf8"))
        return
    scope={"__name__":"__ap06g_derived__", "__file__":__file__,"AP06G_GENERATED_SOURCE":probe}
    exec(runner,scope)
    scope["prepare_kanto" if action=="kanto" else "run"](*params)


if __name__ == "__main__":
    main()
