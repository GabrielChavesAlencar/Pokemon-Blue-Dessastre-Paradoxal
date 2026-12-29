module MapIDGalarThirdGym
  MAPS={7027=>["Galar - Mina de Galar 2",42,48,920,"BlueGalarThirdGym_7027",false],7028=>["Galar - Arredores de Motostoke",62,26,921,"BlueGalarThirdGym_7028",true],7116=>["Galar - Desafio de Fogo",33,28,922,"BlueGalarThirdGym_7116",false]}.freeze
  PINS={"Data/blue-galar-third-gym/Map7027.rxdata"=>"d9e5a9fa547bde8208a012bd7ffcfe2c1feeebed08eb1db2ed2cd14f5d5e5497","Data/blue-galar-third-gym/Role7027.rxdata"=>"0260cdd03a52647f880ed8a9df9b64897c97b5686210526244a5c3de3d525f4e","Graphics/Tilesets/BlueGalarThirdGym_7027.png"=>"f2cfdc6cafb174bc68399c09680950adb629bb83e3b5b0164ab54185e9b1c23b","Data/blue-galar-third-gym/Map7028.rxdata"=>"bd4c75474fcadd81d24a212990433ed35dafc724aec41990540c564e057c7f18","Data/blue-galar-third-gym/Role7028.rxdata"=>"a88fa538ce1494d8ff5917e4364e086c8eb68ede654b257e28fc4e39b647878d","Graphics/Tilesets/BlueGalarThirdGym_7028.png"=>"5aa2b4f93a08d6f085d706a836307427cd2a1b06b73bb62ca043e1811d5c3680","Data/blue-galar-third-gym/Map7116.rxdata"=>"3c1b81d76245818535a7eeb85f539e128a09ec8a6e18585d7a841d21e63c052f","Data/blue-galar-third-gym/Role7116.rxdata"=>"63224397a2d6fe5539deb537e8bfdac4dcf722b9e30a5aa2fb0a83448666ebef","Graphics/Tilesets/BlueGalarThirdGym_7116.png"=>"f1ffd9ce9448d1662682d12a5be32596b1068f301f5ba00920ea6f3dc2b8e99d","Graphics/Characters/BlueGalarMission_LITWICK.png"=>"3590dade1926a7ec0ed752210dfdfc815bfa012f80c967b05f8cf5a2e3616d60","Graphics/Characters/BlueGalarMission_SIZZLIPEDE.png"=>"f1218dab7f1328e95ae49a07efe0253445c966ae7bca28c3761b38d3703b994e","Graphics/Characters/BlueGalarMission_VULPIX.png"=>"72f8a2ba3fc9eead452e7fdca7c3197bad0dac421c42768b09379f70f20eed2a"}.freeze
  GATES={7004=>[[9901,[55,45],[54,45],6,[7027,12,1,2],"lunch"]],7027=>[[9902,[12,0],[12,1],8,[7004,54,45,4],nil],[9903,[29,47],[29,46],2,[7028,58,11,2],"mine_done"]],7028=>[[9904,[58,10],[58,11],8,[7027,29,46,8],nil],[9905,[0,15],[1,15],4,[7002,70,14,4],nil]],7002=>[[9906,[71,14],[70,14],6,[7028,1,15,6],"mine_done"]],7103=>[[9907,[12,2],[12,3],8,[7116,16,26,8],"registered"]],7116=>[[9908,[16,27],[16,26],2,[7103,12,3,2],nil],[9909,[16,0],[16,1],8,[7104,19,27,8],"mission"]],7104=>[[9910,[19,28],[19,27],2,[7116,16,1,2],nil]]}.freeze
  ACTORS={7004=>[[9950,"hop_brief",[53,44],"NPC_SWSH_Youngster","story"]],7027=>[[9951,"bede",[20,12],"NPC_SWSH_Bede","battle"],[9952,"francis",[30,18],"NPC_SWSH_Worker_Man","battle"],[9953,"yvonne",[24,24],"NPC_SWSH_Worker_Woman","battle"],[9954,"yell",[19,28],"NPC_SWSH_Yell_Grunt_Man","multi"],[9955,"yell2",[20,28],"NPC_SWSH_Yell_Grunt_Woman","multi"],[9956,"kabu_mine",[28,44],"NPC_SWSH_Kabu","story"],[9957,"vincent",[34,36],"NPC_SWSH_Worker_Man","battle"]],7028=>[[9958,"caroline",[47,13],"NPC_B2W2_Madame","battle"],[9959,"raymond",[15,15],"NPC_B2W2_Officer","battle"]],7105=>[[9960,"rest",[13,5],"NPC_SWSH_Office_Worker_Woman","story"]],7103=>[[9961,"register",[18,7],"NPC_SWSH_LeagueStaff_Man","story"]],7116=>[[9962,"vulpix",[10,20],"BlueGalarMission_VULPIX","wild"],[9963,"litwick",[16,9],"BlueGalarMission_LITWICK","wild"],[9964,"sizzlipede",[22,20],"BlueGalarMission_SIZZLIPEDE","wild"],[9965,"darren",[9,15],"NPC_SWSH_LeagueStaff_Man","rival"],[9966,"chaka",[19,10],"NPC_SWSH_Lass","rival"],[9967,"elle",[24,15],"NPC_SWSH_Lass","rival"],[9968,"score",[16,12],"","story"]],7104=>[[9969,"kabu",[20,12],"NPC_SWSH_Kabu","battle"]]}.freeze
  TEAMS={"bede"=>["GALARIAN_SWSH_BEDE","Bede",[["SOLOSIS",21],["GOTHITA",22],["PONYTA_1",22],["HATENNA",23]]],"francis"=>["GALARIAN_SWSH_WORKER_MAN","Francis",[["CARKOL",21]]],"yvonne"=>["GALARIAN_SWSH_WORKER_WOMAN","Yvonne",[["ROGGENROLA",20],["TIMBURR",21]]],"yell"=>["GALARIAN_SWSH_YELL_GRUNT_MAN","Grunt A",[["THIEVUL",21],["LIEPARD",22]]],"yell2"=>["GALARIAN_SWSH_YELL_GRUNT_WOMAN","Grunt B",[["LINOONE_1",22],["PANCHAM",21]]],"vincent"=>["GALARIAN_SWSH_WORKER_MAN","Vincent",[["DRILBUR",22],["ONIX",23]]],"caroline"=>["GALARIAN_SWSH_LASS","Caroline",[["YAMPER",22],["SWOOBAT",24]]],"raymond"=>["GALARIAN_SWSH_WORKER_MAN","Raymond",[["GROWLITHE",23]]],"darren"=>["GALARIAN_SWSH_WORKER_MAN","Darren",[["ROLYCOLY",24],["GROWLITHE",24]]],"chaka"=>["GALARIAN_SWSH_LASS","Chaka",[["SIZZLIPEDE",24],["SALANDIT",24]]],"elle"=>["GALARIAN_SWSH_LASS","Elle",[["SALANDIT",24]]],"kabu"=>["GALARIAN_SWSH_KABU","Kabu",[["NINETALES",25],["ARCANINE",25],["CENTISKORCH",27]]],"hop_partner"=>["GALARIAN_SWSH_YOUNGSTER","Hop",[["WOOLOO",22],["CORVISQUIRE",21],["DRIZZILE",24]]]}.freeze
  ENC={7027=>["Cave",20,24,["SHELLOS","WIMPOD","BINACLE","SCRAGGY","CHEWTLE","SHUCKLE","NOIBAT","CROAGUNK"]],7028=>["Land",21,24,["SCRAGGY","CROAGUNK","ROGGENROLA","PAWNIARD","CHEWTLE","IMPIDIMP"]]}.freeze
  FISH={7027=>[20,24,["BARBOACH","CHEWTLE","CORPHISH"]]}.freeze

  ROOT="Data/blue-galar-third-gym"
  BANK=:mapid_galar_third_gym_roles
  STATE=:@mapid_galar_third_gym_v1
  TM=:GALAR_TM38_WILLOWISP
  TM79=:GALAR_TM79_RETALIATE
  MISSION={"vulpix"=>[:VULPIX,24,"darren"],"litwick"=>[:LITWICK,25,"chaka"],"sizzlipede"=>[:SIZZLIPEDE,25,"elle"]}.freeze
  def self.ready?;@ready==true;end
  def self.context?;ready? && MapIDGalarSecondGym.context?;end
  def self.water?
    context? && $PokemonGlobal && (r=$PokemonGlobal.blue_regions) && BlueRegions.local_achievements(r,"GALAR").include?("WATER")
  end
  def self.flags
    return nil unless context? && $player && $PokemonGlobal
    s=$PokemonGlobal.instance_variable_get(STATE)
    if s.nil?
      s={owner:$player.id,flags:{},wins:{},score:0,last:nil}
      $PokemonGlobal.instance_variable_set(STATE,s)
    end
    return nil unless s.is_a?(Hash) && s[:owner]==$player.id && s[:flags].is_a?(Hash) && s[:wins].is_a?(Hash) && (0..5).include?(s[:score])
    s
  end
  def self.allowed?(k)
    return true if k.nil?
    s=flags;return false unless s && water?
    case k
    when "lunch" then MapIDGalarSecondGym.flags[:flags]["restaurant"] && s[:flags]["briefed"]
    when "mine_done" then s[:wins]["bede"] && s[:wins]["yell"] && s[:flags]["kabu_mine"]
    when "mission" then s[:score]>=5 && s[:flags]["mission"]
    when "registered" then s[:flags]["registered"] && allowed?("mine_done")
    else s[:flags][k]==true
    end
  end
  def self.bind!
    return true if ready?
    raise "second gym prerequisite" unless MapIDGalarSecondGym.ready? && MapIDGalarDynamax.ready?
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "Galar third gym asset mismatch" unless PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
    idx=load_data("Data/MapInfos.rxdata")
    raise "private map ID conflict" unless MAPS.none?{|id,s|idx.key?(id) || File.exist?(sprintf("Data/Map%03d.rxdata",id)) || GameData::MapMetadata.exists?(id) || $data_tilesets[s[3]]}
    @bodies={};@roles={};@infos={}
    MAPS.each do |id,s|
      bytes=File.binread("#{ROOT}/Map#{id}.rxdata")
      m=Marshal.load(bytes);r=Marshal.load(File.binread("#{ROOT}/Role#{id}.rxdata"))
      raise "map geometry #{id}" unless m.is_a?(RPG::Map) && [m.width,m.height,m.tileset_id]==[s[1],s[2],1] && m.events.empty?
      raise "map role #{id}" unless r.is_a?(Array) && r.size==2 && r[0].nil? && r[1].is_a?(RPG::Tileset) && r[1].id==1 && r[1].tileset_name==s[4]
      r[1].id=s[3];@bodies[id]=bytes.freeze;@roles[id]=r[1]
      info=RPG::MapInfo.new;info.name=s[0];info.parent_id=0;info.order=(idx.values.map(&:order).max||0)+id;info.expanded=false;info.scroll_x=0;info.scroll_y=0
      @infos[id]=Marshal.dump(info).freeze
    end
    # Validate all catalogs before modifying global registries.
    ACTORS.each_value{|rows|rows.each{|r|raise "sprite missing #{r[3]}" unless r[3].empty? || File.file?("Graphics/Characters/#{r[3]}.png")}}
    TEAMS.each do |key,(type,name,members)|
      raise "missing trainer type #{type}" unless GameData::TrainerType.exists?(type.to_sym)
      raise "trainer species #{key}" unless members.all?{|sp,_|GameData::Species.exists?(sp.to_sym)}
      raise "trainer key conflict #{key}" if GameData::Trainer::DATA.key?([type.to_sym,name,91])
    end
    raise "starter variant absent" unless [:THWACKEY,:RABOOT,:DRIZZILE,:TOXEL].all?{|sp|GameData::Species.exists?(sp)}
    raise "Galar encounter conflict" unless ENC.none?{|id,(kind,lo,hi,ss)|GameData::Encounter.get(id,0) || !GameData::EncounterType.exists?(kind.to_sym) || ss.any?{|sp|!GameData::Species.exists?(sp.to_sym)}}
    donor=GameData::Item.try_get(:TM01)
    raise "TM donor missing" unless donor && GameData::Move.exists?(:WILLOWISP) && GameData::Move.exists?(:RETALIATE) && !GameData::Item.exists?(TM) && !GameData::Item.exists?(TM79)
    raise "Fishing terrain missing" unless GameData::TerrainTag.get(:GalarFishingOnly).id_number==99
    installed=[];registered=[];trainers=[]
    begin
      MAPS.each do |id,s|
        GameData::MapMetadata.register(id:id,real_name:s[0],outdoor_map:s[5],announce_location:true,
          can_bicycle:(id==7028),battle_environment:(id==7027 ? :Cave : nil),wild_battle_BGM:"SwSh 010 Battle! (Wild Pokémon)",trainer_battle_BGM:"SwSh 024 Battle! (Trainer)",
          wild_victory_BGM:"SwSh 011 Victory! (Wild Pokémon)",trainer_victory_BGM:"SwSh 025 Victory! (Trainer)")
        installed<<id
      end
      (ENC.keys|FISH.keys).each do |id|
        raise "Galar encounter conflict #{id}" if GameData::Encounter.get(id,0)
        types={};steps={}
        if ENC[id]
          kind,lo,hi,ss=ENC[id];types[kind.to_sym]=ss.each_with_index.map{|sp,i|[(id==7028 ? [18,17,30,20,10,5] : [25,25,8,8,12,5,10,7])[i],sp.to_sym,lo,hi]};steps[kind.to_sym]=21
        end
        if FISH[id]
          lo,hi,ss=FISH[id]
          raise "missing fishing species" unless ss.all?{|sp|GameData::Species.exists?(sp.to_sym)}
          [:OldRod,:GoodRod,:SuperRod].each do |rod|
            raise "missing rod type" unless GameData::EncounterType.exists?(rod)
            types[rod]=ss.each_with_index.map{|sp,i|[[55,30,15][i],sp.to_sym,lo,hi]};steps[rod]=0
          end
        end
        key="#{id}_0".to_sym
        GameData::Encounter.register(id:key,map:id,version:0,step_chances:steps,types:types,pbs_file_suffix:"galar_third_gym")
        registered<<key
      end
      TEAMS.each do |key,(type,name,members)|
        k=[type.to_sym,name,91]
        GameData::Trainer.register(id:k,trainer_type:type.to_sym,real_name:name,version:91,pokemon:members.map{|sp,lv|{species:sp.to_sym,level:lv}})
        trainers<<k
      end
      GameData::Item.register(id:TM,real_name:"MT38 (Galar)",real_name_plural:"MT38 (Galar)",real_description:"Ensina Will-O-Wisp.",pocket:donor.pocket,field_use:3,move: :WILLOWISP,price:0,sell_price:0,consumable:false,flags:["GalarThirdGym"])
      GameData::Item.register(id:TM79,real_name:"MT79 (Galar)",real_name_plural:"MT79 (Galar)",real_description:"Ensina Retaliate.",pocket:donor.pocket,field_use:3,move: :RETALIATE,price:0,sell_price:0,consumable:false,flags:["GalarThirdGym"])
      Object.prepend(Loader)
      Game_Map.prepend(Engine)
      BlueMapIDRegionalPrologue.singleton_class.prepend(IndexFilter)
      MapIDRegionalWildRestore.singleton_class.prepend(EncounterScope)
      BlueCampaign.singleton_class.prepend(ScopedLevels)
      BlueStory.singleton_class.prepend(ScopedStoryBosses)
      raise "Kabu venue missing" unless MapIDGalarDynamax.mark_venue(7104,:gym)
      BlueMusic.singleton_class.prepend(MapMusic)
      MapIDGalarSecondGym.singleton_class.prepend(LunchReward)
      Battle::Battler.prepend(MissionDamage)
      @ready=true
    rescue StandardError,ScriptError
      installed.each{|id|GameData::MapMetadata::DATA.delete(id)}
      registered.each{|id|GameData::Encounter::DATA.delete(id)}
      trainers.each{|id|GameData::Trainer::DATA.delete(id)}
      GameData::Item::DATA.delete(TM);GameData::Item::DATA.delete(TM79)
      raise
    end
    Paldea02.note("MAPID_GALAR_THIRD_GYM_READY maps=#{MAPS.size} gates=#{GATES.values.sum(&:size)} actors=#{ACTORS.values.sum(&:size)}")
    true
  end
  def self.body(id)
    m=Marshal.load(@bodies[id]);m.tileset_id=MAPS[id][3];m
  end
  def self.add_infos(idx)
    return idx unless context? && idx.is_a?(Hash) && MAPS.none?{|id,_|idx.key?(id)}
    idx.merge(@infos.transform_values{|b|Marshal.load(b)})
  end
  module Loader
    def load_data(path)
      key=path.is_a?(String) ? path.tr("\\","/").sub(%r{\A\./},"") : nil
      if MapIDGalarThirdGym.context? && (m=key&.match(%r{\AData/Map(\d+)\.rxdata\z})) && MAPS.key?(m[1].to_i)
        return MapIDGalarThirdGym.body(m[1].to_i)
      end
      val=super
      key=="Data/MapInfos.rxdata" ? MapIDGalarThirdGym.add_infos(val) : val
    end
    private :load_data
  end
  module IndexFilter
    def exact_world?(idx)
      if MapIDGalarThirdGym.ready? && idx.is_a?(Hash) && MAPS.keys.all?{|id|idx[id] && idx[id].name==MAPS[id][0]}
        return super(idx.reject{|id,_|MAPS.key?(id)})
      end
      super
    end
  end
  def self.borrow(id)
    return yield unless context? && MAPS.key?(id)
    rows=$data_tilesets;old=Thread.current[BANK]
    return yield if old && old[0].equal?(rows) && old[1]==id
    raise "private role conflict" unless rows.is_a?(Array) && rows[MAPS[id][3]].nil? && @roles[id]
    rows.singleton_class.prepend(RoleBank) unless rows.singleton_class.ancestors.include?(RoleBank)
    Thread.current[BANK]=[rows,id]
    begin;yield;ensure;Thread.current[BANK]=old;end
  end
  def self.role(rows,args)
    s=Thread.current[BANK]
    s && s[0].equal?(rows) && args==[MAPS[s[1]][3]] ? @roles[s[1]] : nil
  end
  module RoleBank
    def [](*args);MapIDGalarThirdGym.role(self,args) || super;end
  end
  def self.owns_trainer?(trainer)
    context? && trainer && trainer.respond_to?(:version) && trainer.version==91 &&
      TEAMS.values.any?{|t|trainer.trainer_type.to_s==t[0] && trainer.name==t[1]}
  end
  module ScopedStoryBosses
    def replacement(source,limit)
      if MapIDGalarThirdGym.context? && $game_map
        mid=$game_map.map_id
        names=[]
        names+=ENC[mid][3] if ENC[mid]
        names+=FISH[mid][2] if FISH[mid]
        names+=MISSION.values.map{|x|x[0].to_s} if mid==7116 && MapIDGalarThirdGym.mission_active?
        return source if names.include?(source.id.to_s) || names.include?(source.species.to_s)
      end
      super
    end
    def regional_first_boss?(trainers)
      list=Array(trainers)
      return true if !list.empty? && list.all?{|t|MapIDGalarThirdGym.owns_trainer?(t)}
      super
    end
  end
  module ScopedLevels
    def boss?(trainer)
      return true if MapIDGalarThirdGym.owns_trainer?(trainer)
      super
    end
    def trainer_level(trainer,party=$player.party)
      return wild_level(party) if MapIDGalarThirdGym.owns_trainer?(trainer)
      super
    end
    def expand_master_teams(trainers,level)
      # The user requested the original authored teams at 45% of the highest player level.
      return trainers if !trainers.empty? && trainers.all?{|t|MapIDGalarThirdGym.owns_trainer?(t)}
      super
    end
  end
  module EncounterScope
    def target_map?
      if MapIDGalarThirdGym.context? && $game_map && (ENC.key?($game_map.map_id) || FISH.key?($game_map.map_id))
        r=MAPS[$game_map.map_id]
        return false if defined?(BlueBattleLab) && BlueBattleLab::ACTIVE
        return [$game_map.width,$game_map.height]==r[1,2]
      end
      super
    end
  end


  MUSIC={7027=>46,7028=>44,7116=>55,7103=>52,7104=>55}.freeze
  module MapMusic
    def apply_map(game_map)
      r=super
      n=MUSIC[game_map.map_id];return r unless n && MapIDGalarThirdGym.context?
      return r if [7103,7104].include?(game_map.map_id) && !MapIDGalarThirdGym.water?
      row=entry("map",game_map.map_id);return r if row && ["mute","custom"].include?(row[1])
      m=game_map.instance_variable_get(:@map);return r unless m
      m.autoplay_bgm=true;m.bgm=MapIDGalarMusic.audio(MapIDGalarMusic.code(n)) || RPG::AudioFile.new("",100,100);r
    end
  end
  module LunchReward
    def interact(i)
      r=super
      if MapIDGalarThirdGym.water? && $game_map && $game_map.map_id==7112 &&
         (e=$game_map.events[i.instance_variable_get(:@event_id)]) && e.name=="Galar Second Gym sonia" &&
         MapIDGalarSecondGym.flags[:flags]["restaurant"]
        s=MapIDGalarThirdGym.flags
        s[:flags]["retaliate"]=true if !s[:flags]["retaliate"] && ($bag.has?(TM79) || pbReceiveItem(TM79))
      end
      r
    end
  end
  def self.inject(map,id)
    return unless context? && !map.instance_variable_get(:@blue_lab_terrain_probe)
    return if [7004,7002,7103,7104,7105].include?(id) && !water?
    # Reuse the existing stadium and hotel. The ceremony remains untouched before Water.
    if id==7103
      e=map.events[9627];map.events.delete(9627) if e && e.name=="Galar First Gym portal 9627"
    elsif id==7104
      e=map.events[9628];map.events.delete(9628) if e && e.name=="Galar First Gym portal 9628"
      e=map.events[9711];map.events.delete(9711) if e && e.name=="Galar First Gym ceremony"
    elsif id==7105
      e=map.events[9710];map.events.delete(9710) if e && e.name=="Galar First Gym lodge"
    end
    Array(GATES[id]).each do |eid,cap,stand,dir,target,guard|
      MapIDGalarFirstGym.event(map,id,eid,cap,"Galar Third Gym portal #{eid}","MapIDGalarThirdGym.cross(self)",nil,1)
    end
    Array(ACTORS[id]).each do |eid,key,xy,sprite,kind|
      next if key=="hop_brief" && flags[:flags]["briefed"]
      next if key=="kabu_mine" && flags[:flags]["kabu_mine"]
      next if ["yell","yell2"].include?(key) && flags[:wins]["yell"]
      next if kind=="wild" && allowed?("mission")
      MapIDGalarFirstGym.event(map,id,eid,xy,"Galar Third Gym #{key}","MapIDGalarThirdGym.interact(self)",sprite.empty? ? nil : sprite,kind=="wild" ? 1 : 0)
    end
  end
  module Engine
    def setup(id,*args,&block)
      r=MapIDGalarThirdGym.borrow(id){super(id,*args,&block)}
      MapIDGalarThirdGym.inject(self,id);r
    end
    def updateTileset(*args,&block)
      MapIDGalarThirdGym.borrow(@map_id){super(*args,&block)}
    end
  end
  def self.cross(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !@busy
    id=$game_map.map_id;eid=i.instance_variable_get(:@event_id)
    r=Array(GATES[id]).find{|a|a[0]==eid};return false unless r
    _,cap,stand,dir,target,guard=r
    return false unless MapIDGalarFirstGym.contact(i,id,eid,cap,"Galar Third Gym portal #{eid}") && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,dir]
    unless allowed?(guard)
      pbMessage({"lunch"=>"Participe do almoco e fale com Hop antes de seguir.","mine_done"=>"Conclua o encontro na Mina 2 antes de continuar.","registered"=>"Descanse na pousada e faca a inscricao.","mission"=>"Consiga cinco pontos na missao de Fogo."}[guard]||"Passagem fechada.");return false
    end
    probe=Game_Map.new;probe.instance_variable_set(:@blue_lab_terrain_probe,true);probe.setup(target[0])
    return false unless probe.valid?(*target[1,2]) && probe.playerPassable?(*target[1,2],target[3])
    old=[id,*stand,dir];@busy=true
    begin
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      raise "unexpected third gym portal" unless [$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
      if id==7116 && target[0]==7103 && !allowed?("mission");flags[:score]=0;flags[:last]=nil;end
      MapIDGalarMusic.play_me(59) if target[0]==7104 && !flags[:wins]["kabu"]
      true
    rescue StandardError
      begin;pbFadeOutIn{BlueRegionTravel.move_to(old)};rescue StandardError;end
      pbMessage("Passagem indisponivel. Tente novamente.");false
    ensure;@busy=false;end
  end
  def self.interact(i)
    return false unless water? && flags && $game_map && $game_player && !$game_temp.in_battle
    mid=$game_map.map_id;eid=i.instance_variable_get(:@event_id);a=Array(ACTORS[mid]).find{|r|r[0]==eid};return false unless a
    _,key,xy,sprite,kind=a
    return false unless MapIDGalarFirstGym.contact(i,mid,eid,xy,"Galar Third Gym #{key}")
    s=flags;f=s[:flags];wins=s[:wins]
    return fight(key) if kind=="battle"
    return multi_yell if kind=="multi"
    return mission_encounter(key) if kind=="wild"
    return pbMessage("Compita comigo pela captura deste Pokemon!") if kind=="rival"
    case key
    when "hop_brief"
      return pbMessage("Hop: Vamos ao restaurante primeiro!") unless MapIDGalarSecondGym.flags[:flags]["restaurant"]
      f["briefed"]=true;pbMessage("Hop: Vamos pela Mina 2 e encontrar Kabu!")
    when "kabu_mine"
      return pbMessage("Kabu: Ajudem Hop a enfrentar a Equipe Yell.") unless wins["bede"] && wins["yell"]
      f["kabu_mine"]=true;pbMessage("Kabu: Estou treinando para o desafio. Encontro voces no estadio.")
    when "rest"
      return pbMessage("Recepcao: Volte quando Kabu tiver retornado.") unless allowed?("mine_done")
      if pbConfirmMessage("Deseja descansar ate amanha?")
        $player.party.each(&:heal);f["rested"]=true;pbMessage("Bom dia! O terceiro ginasio aguarda.")
      end
    when "register"
      return pbMessage("Funcionario: Descanse na Budew Drop Inn antes do desafio.") unless allowed?("mine_done") && f["rested"]
      f["registered"]=true;MapIDGalarMusic.with_cue(54){pbMessage("Capture um Pokemon por dois pontos, derrote por um ponto. Se o rival derrotar, voce nao pontua. Alcance cinco pontos.")}
    when "score"
      pbMessage("Pontuacao: #{s[:score]}/5.")
    end
    true
  end
  def self.foe(key)
    type,name,_=TEAMS[key];t=GameData::Trainer.get(type.to_sym,name,91).to_trainer
    if key=="hop_partner"
      starter=$PokemonGlobal.instance_variable_get(MapIDNativeRegions::G_STATE)[:starter][:species]
      sp={GROOKEY: :DRIZZILE,SCORBUNNY: :THWACKEY,SOBBLE: :RABOOT}[starter]
      t.party[-1].species=sp if sp
    end
    level=BlueCampaign.wild_level($player.party)
    t.party.each{|m|m.level=level;m.reset_moves;m.calc_stats;m.heal} if level
    t
  end
  def self.set_partner(t)
    t.party.each{|i|i.owner=Pokemon::Owner.new_from_trainer(t);i.calc_stats}
    $PokemonGlobal.partner=[t.trainer_type,t.name,t.id,t.party]
  end
  def self.multi_yell
    s=flags;return false unless s && s[:wins]["bede"] && $player.able_pokemon_count>0
    return pbMessage("Equipe Yell: Ja nos derrotou!") if s[:wins]["yell"]
    prior=$PokemonGlobal.partner;set_partner(foe("hop_partner"))
    begin
      setBattleRule("double","canLose","outcome",-1)
      $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("SwSh 041 Battle! (Team Yell)",100,100)
      result=TrainerBattle.start_core(foe("yell"),foe("yell2"))
      return false unless result==1 && flags.equal?(s)
      s[:wins]["yell"]=true;pbMessage("Hop: Conseguimos! Vamos falar com Kabu.");true
    ensure
      $PokemonGlobal.partner=prior;$game_temp.clear_battle_rules
    end
  end
  def self.fight(key)
    s=flags;return false unless s && $player.able_pokemon_count>0
    f=s[:flags];wins=s[:wins]
    if wins[key]
      reward_kabu(s) if key=="kabu"
      return pbMessage("Ja concluimos este desafio.")
    end
    return pbMessage("Kabu: Complete a missao de cinco pontos primeiro.") if key=="kabu" && !allowed?("mission")
    t=foe(key)
    setBattleRule("single","nopartner","canLose","outcome",-1)
    if key=="kabu"
      ace=t.party.last;ace.gmax_factor=true
      $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(MapIDGalarMusic::GYM,100,100)
    elsif key=="bede"
      $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("SwSh 050 Battle! (Bede)",100,100)
    end
    win=TrainerBattle.start_core(t)==1
    return false unless flags.equal?(s)
    unless win
      pbFadeOutIn{BlueRegionTravel.move_to([7103,12,16,8])} if key=="kabu"
      return false
    end
    if key=="kabu"
      reg=$PokemonGlobal.blue_regions
      return false unless reg && BlueRegions.info("GALAR")["milestones"].include?("FIRE")
      return false unless BlueRegions.local_achievements(reg,"GALAR").include?("FIRE") || BlueRegions.award(reg,"GALAR","FIRE")==true
      wins[key]=true;MapIDGalarMusic.play_me(63);pbMessage("Kabu: A insignia de Fogo e sua!");reward_kabu(s)
    else
      wins[key]=true;pbMessage("Muito bem! Continue a jornada.")
    end
    true
  ensure
    $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
  end
  def self.reward_kabu(s)
    return unless s[:wins]["kabu"] && !s[:flags]["tm38"]
    s[:flags]["tm38"]=true if $bag.has?(TM) || pbReceiveItem(TM)
  end
  def self.mission_active?;@mission==true;end
  def self.record_hit(user,targets,before)
    return unless mission_active?
    targets.each_with_index do |t,i|
      next unless t && t.wild? && before[i] && before[i][0]>0
      @credit=!!user.pbOwnedByPlayer? if t.hp<=0
      @status_credit=!!user.pbOwnedByPlayer? if t.status!=before[i][1] && t.status!=:NONE
    end
  end
  module MissionDamage
    def pbProcessMoveHit(move,user,targets,hitNum,skipAccuracyCheck)
      if MapIDGalarThirdGym.mission_active?
        old=targets.map{|t|t && [t.hp,t.status]}
        result=super
        MapIDGalarThirdGym.record_hit(user,targets,old);return result
      end
      super
    end
  end
  def self.points_for(result,credit)
    result==4 ? 2 : (result==1 && credit==true ? 1 : 0)
  end
  def self.mission_encounter(key)
    s=flags;return false unless s && allowed?("registered") && !allowed?("mission") && $player.able_pokemon_count>0
    return pbMessage("Esse Pokemon precisa descansar. Escolha outro setor.") if s[:last]==key
    sp,lv,rival=MISSION[key];return false unless sp && !@mission
    prior=$PokemonGlobal.partner;set_partner(foe(rival));@mission=true;@credit=nil;@status_credit=nil
    begin
      setBattleRule("2v1","canLose","canRun","outcome",-1)
      result=WildBattle.start_core(Pokemon.new(sp,BlueCampaign.wild_level($player.party)||lv))
      pts=points_for(result,@credit.nil? ? @status_credit : @credit)
      s[:last]=key;s[:score]=[5,s[:score]+pts].min
      pbMessage("Resultado: +#{pts} ponto(s). Total #{s[:score]}/5.")
      if s[:score]>=5
        s[:flags]["mission"]=true;MapIDGalarMusic.play_me(58);pbMessage("Missao concluida! Siga para a batalha com Kabu.")
      elsif [2,5].include?(result)
        s[:score]=0;s[:last]=nil
        pbFadeOutIn{BlueRegionTravel.move_to([7103,12,16,8])}
      end
      true
    ensure
      @mission=false;@credit=nil;@status_credit=nil;$PokemonGlobal.partner=prior;$game_temp.clear_battle_rules
    end
  end
  module Boot
    def note(message)
      r=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin;MapIDGalarThirdGym.bind!;rescue StandardError,ScriptError=>e;warn("MAPID_GALAR_THIRD_GYM_REFUSED #{e.class}: #{e.message}");end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarThirdGym::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarThirdGym::Boot)
