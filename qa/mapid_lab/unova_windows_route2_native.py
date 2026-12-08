"""Mount the reviewed Route 2 and authored BW1 N only in disposable Windows QA."""
from build_johto_events import EVENT_CLASSES,event_page,ruby
from scripts.mapid_windows.deployment import need,plain
from scripts.mapid_windows.regional_start_stage import PLUGIN
from scripts.regions.stage import serialize
from server.ruby_marshal import loads
from qa.mapid_lab.unova_windows_trial_provider import IDS
from qa.mapid_lab.unova_windows_trial_scope import ROUTE2_OPTION,plan_route2
from qa.mapid_lab.unova_windows_trial_source import INDEX,dg

CITY="Data/Map4005.rxdata"
ROUTE="Data/Map4047.rxdata"
CITY_SHA="ead0ace533ff319b42cb270ce6240036096186c14c0b856207419a962d14e8dc"
ROUTE_SHA="76c78c5e9d5d7632f0c97135285864364328a043f665d440305aa5ce48227a67"


def author_source(author,filename):
    root=(author/"qa/unova_campaign").resolve(strict=True)
    file=plain(root/filename).resolve(strict=True)
    need(file.parent==root and file.is_file(),"authored Unova source escaped its pinned checkout")
    return file.read_bytes().replace(b"\r\n",b"\n")


def stage(game,author,projection,old,current,selected,start):
    """Do not activate any new mode unless caller already verified hosted-only scope."""
    from qa.mapid_lab.unova_windows_route2_proposal import checked_module
    from scripts.mapid_windows import runtime_prepare as native
    from un02_bianca_house_draft import PLACEHOLDER_PINS
    import un02_n_first_battle as battle
    from un02_route2_passability import native_walkable
    from source_inventory import git_blob
    checked_module(author,battle)
    need(game==native.ROOT/".blue-work/kanto-mapid-reindexed-182","not the disposable runtime")
    report,index,base_city,route=projection
    expanded=plan_route2(old,loads(index),set(current)|{4047},opt_in=ROUTE2_OPTION).ids
    need(dg(base_city)==report["city_sha256"]==CITY_SHA and dg(route)==report["route_sha256"]==ROUTE_SHA and
         report["city_event"]==3 and report["route_event"]==1 and report["corridor_steps_each_way"]==37 and
         {mid:row for mid,row in loads(index).items() if mid!=4047}==loads(selected[INDEX]),
         "authored Route 2 projection drifted")
    need(len(IDS.findall(start))==1 and IDS.search(start)[1]==str(list(current)).encode("ascii"),
         "the trusted start provider is not tied to the prior 992 identities")
    start=IDS.sub(b"  IDS = "+str(list(expanded)).encode("ascii")+b".freeze",start,count=1)
    city=loads(base_city)
    events=city.attrs["@events"]
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    tiles=loads(selected["Data/Tilesets.rxdata"])
    need(battle.ACTOR==(20,14) and battle.APPROACH==(20,15) and not occupied.intersection({battle.ACTOR,battle.APPROACH}) and
         all(native_walkable(city,tiles,cell) for cell in (battle.ACTOR,battle.APPROACH)),
         "N would overlap the gated corridor or spawn on a blocked tile")
    for rel in (f"Graphics/Characters/{battle.ART}.png",f"Graphics/Trainers/{battle.PORTRAIT}.png"):
        blob=plain(game/rel).read_bytes()
        expected,size,_=PLACEHOLDER_PINS[rel]
        need(len(blob)==size and git_blob(blob)==expected,"unverified placeholder art for N")
    event=max(events)+1
    page=event_page(sprite=battle.ART,script="BlueUnovaFirstN.play")
    events[event]=ruby("RPG::Event",id=event,x=battle.ACTOR[0],y=battle.ACTOR[1],
                       name=b"N Accumula BW1 QA",pages=[page])
    blob=serialize(city,EVENT_CLASSES)
    after=loads(blob).attrs["@events"]
    need(len(after)==4 and all(after[key]==value for key,value in loads(base_city).attrs["@events"].items()) and
         after[event].attrs["@pages"][0].attrs["@trigger"]==0,"N touched a prior event")
    config={"edges":[
        {"source":4005,"event":3,"threshold":[15,0],"destination":4047,"arrival":[18,32]},
        {"source":4047,"event":1,"threshold":[18,33],"destination":4005,"arrival":[15,1]}]}
    n_source=author_source(author,"un02_n_first_battle.rb")
    seam=b"  PREVIOUS = BlueUnovaPlasmaSpeech::DONE\n"
    speech=author_source(author,"un02_plasma_speech.rb")
    need(n_source.count(seam)==1 and speech.count(b'  DONE = "UNOVA_U07_PLASMA_SPEECH".freeze\n')==1,
         "prior plaza milestone changed")
    # Scope this stage to authored N. The independent plaza progression is fixture input only.
    n_source=n_source.replace(seam,b'  PREVIOUS = "UNOVA_U07_PLASMA_SPEECH".freeze\n')

    core=b"    TrainerBattle.start_core(build_foe)\n"
    need(n_source.count(core)==1,"authored N battle call changed")
    n_source=n_source.replace(core,b"    with_canonical_foe(build_foe) { |foe| TrainerBattle.start_core(foe) }\n")
    guards=b"""
module BlueUnovaFirstN
  def self.with_canonical_foe(foe)
    raise "invalid scoped N" if @canonical_foe || foe.name!="N" || foe.trainer_type!=TYPE ||
      foe.party.map { |p| [p.species,p.level,p.moves.map(&:id),p.gender] }!=[[SPECIES,LEVEL,MOVES,0]]
    @canonical_foe=foe
    begin
      yield(foe)
    ensure
      @canonical_foe=nil
    end
  end

  def self.canonical_foe?(opponents)
    @canonical_foe && Array(opponents).size==1 && Array(opponents).first.equal?(@canonical_foe)
  end

  module StoryRoster
    def regional_first_boss?(opponents)
      !!BlueUnovaFirstN.canonical_foe?(opponents) || super
    end
  end
end
BlueStory.singleton_class.prepend(BlueUnovaFirstN::StoryRoster)
"""
    campaign=plain(game/PLUGIN/"Campaign.rb")
    old=campaign.read_bytes()
    norm=old.replace(b"\r\n",b"\n")
    # Regional staging can add its own policies outside this method. Validate
    # this exact dynamic-team seam and do not rewrite any existing policy.
    needs=(b"module BlueCampaign\n",b"  module Teams\n",b"        level=BlueCampaign.trainer_level(Array(args[4]).first)",
           b"        args[4]=BlueCampaign.expand_master_teams(trainers,level)",
           b"      BlueTrainerMoves.apply(self) if BlueCampaign.active? && trainerBattle?")
    need(all(norm.count(witness)==1 for witness in needs),
         "the staged Campaign scaling block differs: "+
         ",".join(witness.decode().strip() for witness in needs if norm.count(witness)!=1))
    eol=b"\r\n" if b"\r\n" in old else b"\n"
    prefix=(b"    def initialize(*args)"+eol+
            b"      if BlueCampaign.active? && args[4] && !Array(args[4]).empty?")
    replacement=(b"    def initialize(*args)"+eol+
                 b"      authored_n = defined?(BlueUnovaFirstN) && BlueUnovaFirstN.canonical_foe?(args[4])"+eol+
                 b"      if BlueCampaign.active? && args[4] && !Array(args[4]).empty? && !authored_n")
    need(old.count(prefix)==1,"campaign adapter seam differs")
    patched=old.replace(prefix,replacement,1)
    need(patched.replace(replacement,prefix,1)==old,"campaign protection changed unrelated source")
    campaign.write_bytes(patched)
    plugin=author_source(author,"un02_bianca_scene.rb")+b"\n"+n_source+b"\n"+guards+b"""
module BlueUnovaRoute2Passage
  def self.unlocked?
    return false unless $game_map && $game_map.map_id==4005 &&
                        $game_player && [$game_player.x,$game_player.y]==[15,0]
    state=BlueUnovaBiancaScene.progress
    state && state[BlueUnovaFirstN::PREVIOUS]==true && state[BlueUnovaFirstN::DONE]==true
  end
end
"""
    return {**selected,INDEX:index,CITY:blob,ROUTE:route},start,expanded,plugin,config


def adapt_walk(author):
    source=author_source(author,"un02_route2_native.rb")
    sentinel=b"\nbegin\n  $DEBUG=false\n"
    need(source.count(sentinel)==1,"authored native Route 2 proof seam moved")
    body=source.split(sentinel,1)[0]
    # Normal compiled boot already completed Game initialization. Reuse its isolated
    # profile and stock helpers; only change the authorised index and fixture shape.
    edits=(
        (b'ENV.fetch("BLUE_MAPID_PROFILE")',b'ENV.fetch("BLUE_UNOVA_WALK_PROFILE")'),
        (b'ENV.fetch("BLUE_MAPID_NONCE")',b'ENV.fetch("BLUE_UNOVA_WALK_NONCE")'),
        (b"    SaveData.send(:remove_const,:SAVE_DIR)\n    SaveData.const_set(:SAVE_DIR,saves.freeze)\n    Game.initialize\n    Game.set_up_system\n",b""),
        (b'cfg=load_data("Data/blue-mapid-un02-native-config.dat")',b'cfg=Marshal.load(File.binread(File.join(profile,"route2.dat")))'),
        (b"infos.size==216",b"infos.size==993 && BlueMapIDRegionalPrologue.exact_world?(infos)"),
        (b'edges.size==16 && edges.key?([4005,4006]) && edges.key?([4005,4004])',b'edges.keys.sort==[[4005,4047],[4047,4005]]'),
        (b'raise "wrong BW1 team for N" unless roster==',
         b'raise "wrong BW1 team for N: #{roster.inspect}; campaign=#{BlueCampaign.active?.inspect}; story=#{BlueStory.enabled?.inspect}" unless roster=='),
        (b'        decision=super\n',
         b'        party=args[0].party.map { |m| [m.species,m.level,m.moves.map(&:id),m.gender] }\n'
         b'        raise "incorrect authored N before engine: #{party.inspect}" unless party==[[:PURRLOIN,7,[:SCRATCH,:GROWL],0]]\n'
         b'        decision=super\n'),
    )
    for old,new in edits:
        need(body.count(old)==1,"authored native Route 2 proof shape changed")
        body=body.replace(old,new,1)
    return body
