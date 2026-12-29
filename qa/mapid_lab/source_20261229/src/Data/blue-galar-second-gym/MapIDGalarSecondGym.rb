module MapIDGalarSecondGym
  MAPS={7015=>["Galar - Rota 5",84,35,900,"BlueGalarSecondGym_7015",true],7004=>["Galar - Hulbury",56,50,901,"BlueGalarSecondGym_7004",true],7109=>["Galar - Recepcao de Hulbury",26,18,902,"BlueGalarSecondGym_7109",false],7110=>["Galar - Valvulas de Hulbury",34,36,903,"BlueGalarSecondGym_7110",false],7111=>["Galar - Arena de Nessa",40,29,904,"BlueGalarSecondGym_7111",false],7112=>["Galar - Captains Table",29,22,905,"BlueGalarSecondGym_7112",false],7113=>["Galar - Centro Pokemon de Hulbury",28,17,906,"BlueGalarSecondGym_7113",false],7114=>["Galar - Bercario da Rota 5",20,15,907,"FRLG_Preview_Interior general",false]}.freeze
  PINS={"Data/blue-galar-second-gym/Map7015.rxdata"=>"ed1ecd348de18416bd587e80e68d2a4115bcc1ff5578ea51360dbda4ec4e9713","Data/blue-galar-second-gym/Role7015.rxdata"=>"f8485af777c4a8a6e984d77578ac791604ee16dc914893ab879c7d9747b292cb","Graphics/Tilesets/BlueGalarSecondGym_7015.png"=>"5df0f5c41a5d2f1a0201967b7adc8d12cba5d2fb3e9247b1039f7e36a329764f","Data/blue-galar-second-gym/Map7004.rxdata"=>"bd8f307347dcc7a1960a497bb66b63a91b936e352f68996325b64fceeda06aa0","Data/blue-galar-second-gym/Role7004.rxdata"=>"7a262ed397094513ef957de6e4dfd68e58f2e2edfde3c5a2e1b09402f9214bc6","Graphics/Tilesets/BlueGalarSecondGym_7004.png"=>"024b20a27033bd7ce53c0c43910c95f8e4577b9669f34711df633ce249d01c60","Data/blue-galar-second-gym/Map7109.rxdata"=>"c370941ea205614e48fe95291ade452b6aa7a619e3bb4485f3593cd98f14d01d","Data/blue-galar-second-gym/Role7109.rxdata"=>"65fd3f8151ca73c83734e254cd4c478887104a80c0994653286f5a4c1daf6b56","Graphics/Tilesets/BlueGalarSecondGym_7109.png"=>"22229f37ca14dde689a2428a3602f73f0d6cf37db4a851426df7d1692455d61c","Data/blue-galar-second-gym/Map7110.rxdata"=>"cc92be72c23f6f0e9d15b4abee20d9228e63830b0ca35b189ba138d7eeac72e1","Data/blue-galar-second-gym/Role7110.rxdata"=>"2295c758d29e41ecd3910595807ec2abfaabb00dcef4c841b6ed802587e01c74","Graphics/Tilesets/BlueGalarSecondGym_7110.png"=>"071db8c5c13a6fffa7251afeb604951cb23c4143aeb7cbeb3dc41e0a75befeb1","Data/blue-galar-second-gym/Map7111.rxdata"=>"f9aa124023e53c6ffcba473b6ef7071ae1dadf63ab262c37ae51f55478ec25d8","Data/blue-galar-second-gym/Role7111.rxdata"=>"7c68b001f4cb2370b6f29595e4d782d674ff15fa70fb59426e48c504a77beee9","Graphics/Tilesets/BlueGalarSecondGym_7111.png"=>"2dee34f50c01b07643d59e6948e0e0ed3b2cad4fea2a4dd57a980152bf949c65","Data/blue-galar-second-gym/Map7112.rxdata"=>"588119948befbc51dcbf3310399502e9f4aa21326c389ca6dedd532864671139","Data/blue-galar-second-gym/Role7112.rxdata"=>"3ecf1517e0ccf73da44a2f75c34ee3cae71867f985e4cf701961ec3f6127d4d4","Graphics/Tilesets/BlueGalarSecondGym_7112.png"=>"e0a628995e0e33f077f3c5180a22ccc04216f59c737030c6cc4aa7cda81e83be","Data/blue-galar-second-gym/Map7113.rxdata"=>"4ba150c124627d02589a05fbe1752626865dde391c784f268ad7e74cf62fb7b4","Data/blue-galar-second-gym/Role7113.rxdata"=>"979e959be8fabcab68022f9140f8bab2349b8e45252f51bf5fac7a7482aa630c","Graphics/Tilesets/BlueGalarSecondGym_7113.png"=>"9987fb7ad945bf4197a4ca73fb379e85686e921ca97739af6ec6d9e0c4b978e1","Data/blue-galar-second-gym/Map7114.rxdata"=>"142c172c7c3160e2ee54e667b6c297b9e70b217996739d60952f8c979cd21ab5","Data/blue-galar-second-gym/Role7114.rxdata"=>"10c6aac395ffae3bef7b65f8a6d8d8535537694b16146d893264d1bf1f931ea2"}.freeze
  GATES={7003=>[[9801,[61,33],[60,33],6,[7015,1,12,6],"milo"]],7015=>[[9802,[0,12],[1,12],4,[7003,60,33,4],nil],[9803,[83,14],[82,14],6,[7004,1,31,6],"hop"],[9815,[26,9],[26,10],8,[7114,4,7,8],nil]],7004=>[[9804,[0,31],[1,31],4,[7015,82,14,4],nil],[9805,[33,12],[33,13],8,[7109,12,16,8],"hop"],[9811,[8,29],[8,30],8,[7113,14,15,8],nil],[9813,[23,27],[22,27],6,[7112,13,20,8],"nessa"]],7109=>[[9806,[12,17],[12,16],2,[7004,33,13,2],nil],[9807,[12,2],[12,3],8,[7110,16,34,8],"registered"]],7110=>[[9808,[16,35],[16,34],2,[7109,12,3,2],nil],[9809,[16,0],[16,1],8,[7111,19,27,8],"puzzle"]],7111=>[[9810,[19,28],[19,27],2,[7110,16,1,2],nil]],7113=>[[9812,[14,16],[14,15],2,[7004,8,30,2],nil]],7112=>[[9814,[13,21],[13,20],2,[7004,22,27,4],nil]],7114=>[[9816,[4,8],[4,7],2,[7015,26,10,2],nil]]}.freeze
  ACTORS={7114=>[[9850,"nursery",[4,4],"NPC_B2W2_Nursery_Aide","story"]],7015=>[[9851,"doctor",[39,10],"NPC_SWSH_Doctor_Man","story"],[9852,"yell1",[39,12],"NPC_SWSH_Yell_Grunt_Man","battle"],[9853,"yell2",[40,14],"NPC_SWSH_Yell_Grunt_Woman","battle"],[9854,"hop",[60,13],"NPC_SWSH_Youngster","battle"],[9855,"cam",[6,11],"NPC_SWSH_Cameraman","battle"],[9856,"gillian",[6,13],"NPC_SWSH_Reporter","battle"],[9857,"stuart",[13,20],"NPC_SWSH_Cook","battle"],[9858,"gabrielle",[67,12],"NPC_SWSH_Office_Worker_Woman","battle"],[9859,"adrian",[19,29],"NPC_SWSH_Pokemon_Breeder_Man","battle"],[9860,"debra",[34,23],"NPC_SWSH_Pokemon_Breeder_Woman","battle"],[9861,"denise",[33,12],"NPC_SWSH_Pokemon_Breeder_Woman","battle"]],7004=>[[9862,"nessa_lighthouse",[47,20],"NPC_SWSH_Nessa","story"]],7109=>[[9863,"register",[18,7],"NPC_SWSH_LeagueStaff_Man","story"]],7110=>[[9864,"valve1",[20,29],"","valve"],[9865,"valve2",[27,25],"","valve"],[9866,"valve3",[25,22],"","valve"],[9867,"valve4",[19,21],"","valve"],[9868,"valve5",[12,22],"","valve"],[9869,"valve6",[11,12],"","valve"],[9870,"valve7",[16,11],"","valve"],[9871,"gym_julia",[8,16],"NPC_SWSH_Lass","battle"],[9872,"gym_heather",[27,23],"NPC_SWSH_Lass","battle"],[9873,"gym_lynn",[9,10],"NPC_SWSH_Lass","battle"]],7111=>[[9874,"nessa",[20,12],"NPC_SWSH_Nessa","battle"]],7112=>[[9875,"rose",[12,9],"NPC_SWSH_Rose","story"],[9876,"sonia",[14,9],"NPC_XY_Scientist_Woman","story"]],7113=>[[9877,"joy",[14,7],"NPC_B2W2_Nurse","story"]]}.freeze
  TEAMS={"yell1"=>["GALARIAN_SWSH_YELL_GRUNT_MAN","Grunt 1",[["ZIGZAGOON_1",17],["THIEVUL",18]]],"yell2"=>["GALARIAN_SWSH_YELL_GRUNT_WOMAN","Grunt 2",[["SABLEYE",18]]],"hop"=>["GALARIAN_SWSH_YOUNGSTER","Hop",[["WOOLOO",18],["CORVISQUIRE",19],["DRIZZILE",21]]],"cam"=>["GALARIAN_SWSH_CAMERAMAN","Cam",[["KLINK",18]]],"gillian"=>["GALARIAN_SWSH_REPORTER","Gillian",[["HELIOPTILE",18]]],"stuart"=>["GALARIAN_SWSH_COOK","Stuart",[["APPLIN",20]]],"gabrielle"=>["GALARIAN_SWSH_OFFICE_WORKER_WOMAN","Gabrielle",[["CROAGUNK",19]]],"adrian"=>["GALARIAN_SWSH_POKEMON_BREEDER_MAN","Adrian",[["STUFFUL",17],["CUTIEFLY",18],["RALTS",19]]],"debra"=>["GALARIAN_SWSH_POKEMON_BREEDER_WOMAN","Debra",[["MINCCINO",17],["STEENEE",19]]],"denise"=>["GALARIAN_SWSH_POKEMON_BREEDER_WOMAN","Denise",[["CHERUBI",18],["WOOBAT",19]]],"gym_julia"=>["GALARIAN_SWSH_LASS","Julia",[["TYMPOLE",21]]],"gym_heather"=>["GALARIAN_SWSH_LASS","Heather",[["KRABBY",20],["CORPHISH",20]]],"gym_lynn"=>["GALARIAN_SWSH_LASS","Lynn",[["REMORAID",20],["CHEWTLE",21]]],"nessa"=>["GALARIAN_SWSH_NESSA","Nessa",[["GOLDEEN",22],["ARROKUDA",23],["DREDNAW",24]]]}.freeze
  ENC={7015=>["Land",16,21,["NUZLEAF","NINCADA","ESPURR","SWIRLIX","DEWPIDER","DOTTLER","APPLIN","LOMBRE","SPRITZEE","FARFETCHD_1","WOBBUFFET","DRIFLOON","MINCCINO","STUFFUL"]]}.freeze
  FISH={7015=>[16,18,["GOLDEEN","MAGIKARP","CHEWTLE"]],7004=>[20,24,["CHINCHOU","BASCULIN","BASCULIN_1","WISHIWASHI","CHEWTLE","ARROKUDA"]]}.freeze
  VALVES=[[20,29],[27,25],[25,22],[19,21],[12,22],[11,12],[16,11]].freeze
  VARIANTS={0=>[[26,27,426],[27,27,426],[28,27,426],[29,27,426]],1=>[[24,24,427],[25,24,427],[26,24,428],[27,24,429],[28,24,429],[29,24,430]],2=>[[15,20,426],[16,20,426],[17,20,426],[18,20,431],[19,20,432],[20,20,432],[21,20,433],[22,20,426],[23,20,426],[24,20,426],[25,20,426],[26,20,426],[27,20,426]],3=>[[14,21,434],[14,22,435],[14,23,427],[14,24,427]],4=>[[7,17,426],[8,17,426],[9,17,426],[10,17,426],[11,17,426],[12,17,426]],5=>[[14,8,436],[14,9,436],[14,10,436],[14,11,436],[14,12,436]],6=>[[14,7,436],[15,7,436],[16,7,436],[17,7,436],[18,7,436],[19,7,436],[20,7,436]]}.freeze

  ROOT="Data/blue-galar-second-gym"
  BANK=:mapid_galar_second_gym_roles
  STATE=:@mapid_galar_second_gym_v1
  TM=:GALAR_TM36_WHIRLPOOL
  def self.ready?;@ready==true;end
  def self.context?;ready? && MapIDGalarFirstGym.context?;end
  def self.starter?;MapIDGalarFirstGym.starter?;end
  def self.flags
    return nil unless context? && $player && $PokemonGlobal
    s=$PokemonGlobal.instance_variable_get(STATE)
    if s.nil?
      s={owner:$player.id,flags:{},wins:{},stage:0}
      $PokemonGlobal.instance_variable_set(STATE,s)
    end
    return nil unless s.is_a?(Hash) && s[:owner]==$player.id && s[:flags].is_a?(Hash) && s[:wins].is_a?(Hash) && (0..7).include?(s[:stage])
    s
  end
  def self.allowed?(k)
    return true if k.nil?
    s=flags;return false unless s
    case k
    when "milo"
      a=$PokemonGlobal.blue_regions
      a && BlueRegions.local_achievements(a,"GALAR").include?("GRASS")
    when "hop","nessa" then s[:wins][k]==true
    when "puzzle" then s[:stage]==7
    else s[:flags][k]==true
    end
  end
  def self.bind!
    return true if ready?
    raise "first gym and Dynamax prerequisite" unless MapIDGalarFirstGym.ready? && MapIDGalarDynamax.ready?
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "Galar second gym asset mismatch" unless PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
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
      raise "trainer key conflict #{key}" if GameData::Trainer::DATA.key?([type.to_sym,name,90])
    end
    raise "starter variant absent" unless [:THWACKEY,:RABOOT,:DRIZZILE,:TOXEL].all?{|sp|GameData::Species.exists?(sp)}
    raise "Galar encounter conflict" unless ENC.none?{|id,(kind,lo,hi,ss)|GameData::Encounter.get(id,0) || !GameData::EncounterType.exists?(kind.to_sym) || ss.any?{|sp|!GameData::Species.exists?(sp.to_sym)}}
    donor=GameData::Item.try_get(:TM01)
    raise "TM donor missing" unless donor && GameData::Move.exists?(:WHIRLPOOL) && !GameData::Item.exists?(TM)
    raise "Fishing terrain identity conflict" if begin;found=false;GameData::TerrainTag.each{|t|found=true if t.id_number==99};found;end
    GameData::TerrainTag.register(id: :GalarFishingOnly,id_number:99,can_fish:true,battle_environment: :StillWater)
    installed=[];registered=[];trainers=[]
    begin
      MAPS.each do |id,s|
        GameData::MapMetadata.register(id:id,real_name:s[0],outdoor_map:s[5],announce_location:true,
          can_bicycle:(id==7015 || id==7004),wild_battle_BGM:"SwSh 010 Battle! (Wild Pokémon)",trainer_battle_BGM:"SwSh 024 Battle! (Trainer)",
          wild_victory_BGM:"SwSh 011 Victory! (Wild Pokémon)",trainer_victory_BGM:"SwSh 025 Victory! (Trainer)")
        installed<<id
      end
      (ENC.keys|FISH.keys).each do |id|
        raise "Galar encounter conflict #{id}" if GameData::Encounter.get(id,0)
        types={};steps={}
        if ENC[id]
          kind,lo,hi,ss=ENC[id];types[kind.to_sym]=ss.map{|sp|[20,sp.to_sym,lo,hi]};steps[kind.to_sym]=21
        end
        if FISH[id]
          lo,hi,ss=FISH[id]
          raise "missing fishing species" unless ss.all?{|sp|GameData::Species.exists?(sp.to_sym)}
          [:OldRod,:GoodRod,:SuperRod].each do |rod|
            raise "missing rod type" unless GameData::EncounterType.exists?(rod)
            types[rod]=ss.map{|sp|[20,sp.to_sym,lo,hi]};steps[rod]=0
          end
        end
        key="#{id}_0".to_sym
        GameData::Encounter.register(id:key,map:id,version:0,step_chances:steps,types:types,pbs_file_suffix:"galar_second_gym")
        registered<<key
      end
      TEAMS.each do |key,(type,name,members)|
        k=[type.to_sym,name,90]
        GameData::Trainer.register(id:k,trainer_type:type.to_sym,real_name:name,version:90,pokemon:members.map{|sp,lv|{species:sp.to_sym,level:lv}})
        trainers<<k
      end
      GameData::Item.register(id:TM,real_name:"MT36 (Galar)",real_name_plural:"MT36 (Galar)",real_description:"Ensina Whirlpool.",pocket:donor.pocket,field_use:3,move: :WHIRLPOOL,price:0,sell_price:0,consumable:false,flags:["GalarSecondGym"])
      Object.prepend(Loader)
      Game_Map.prepend(Engine)
      BlueMapIDRegionalPrologue.singleton_class.prepend(IndexFilter)
      MapIDRegionalWildRestore.singleton_class.prepend(EncounterScope)
      BlueCampaign.singleton_class.prepend(ScopedLevels)
      BlueStory.singleton_class.prepend(ScopedStoryBosses)
      raise "Nessa gym venue missing" unless MapIDGalarDynamax.mark_venue(7111,:gym)
      BlueMusic.singleton_class.prepend(MapMusic)
      GameData::MapMetadata.prepend(BikeMetadata)
      @ready=true
    rescue StandardError,ScriptError
      installed.each{|id|GameData::MapMetadata::DATA.delete(id)}
      registered.each{|id|GameData::Encounter::DATA.delete(id)}
      trainers.each{|id|GameData::Trainer::DATA.delete(id)}
      GameData::Item::DATA.delete(TM)
      raise
    end
    Paldea02.note("MAPID_GALAR_FIRST_GYM_READY maps=#{MAPS.size} gates=#{GATES.values.sum(&:size)} actors=#{ACTORS.values.sum(&:size)}")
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
      if MapIDGalarSecondGym.context? && (m=key&.match(%r{\AData/Map(\d+)\.rxdata\z})) && MAPS.key?(m[1].to_i)
        return MapIDGalarSecondGym.body(m[1].to_i)
      end
      val=super
      key=="Data/MapInfos.rxdata" ? MapIDGalarSecondGym.add_infos(val) : val
    end
    private :load_data
  end
  module IndexFilter
    def exact_world?(idx)
      if MapIDGalarSecondGym.ready? && idx.is_a?(Hash) && MAPS.keys.all?{|id|idx[id] && idx[id].name==MAPS[id][0]}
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
    def [](*args);MapIDGalarSecondGym.role(self,args) || super;end
  end
  def self.owns_trainer?(trainer)
    context? && trainer && trainer.respond_to?(:version) && trainer.version==90 &&
      TEAMS.values.any?{|t|trainer.trainer_type.to_s==t[0] && trainer.name==t[1]}
  end
  module ScopedStoryBosses
    def regional_first_boss?(trainers)
      list=Array(trainers)
      return true if !list.empty? && list.all?{|t|MapIDGalarSecondGym.owns_trainer?(t)}
      super
    end
  end
  module ScopedLevels
    def boss?(trainer)
      return true if MapIDGalarSecondGym.owns_trainer?(trainer)
      super
    end
    def trainer_level(trainer,party=$player.party)
      return wild_level(party) if MapIDGalarSecondGym.owns_trainer?(trainer)
      super
    end
    def expand_master_teams(trainers,level)
      # The user requested the original authored teams at 45% of the highest player level.
      return trainers if !trainers.empty? && trainers.all?{|t|MapIDGalarSecondGym.owns_trainer?(t)}
      super
    end
  end
  module EncounterScope
    def target_map?
      if MapIDGalarSecondGym.context? && $game_map && (ENC.key?($game_map.map_id) || FISH.key?($game_map.map_id))
        r=MAPS[$game_map.map_id]
        return false if defined?(BlueBattleLab) && BlueBattleLab::ACTIVE
        return [$game_map.width,$game_map.height]==r[1,2]
      end
      super
    end
  end

  MUSIC={7015=>44,7004=>64,7109=>52,7110=>55,7111=>55,7112=>64,7113=>19,7114=>44}.freeze
  module BikeMetadata
    def can_bicycle
      return false if [7015,7004].include?(id) && MapIDGalarSecondGym.context? && !MapIDGalarSecondGym.allowed?("bike")
      super
    end
  end
  module MapMusic
    def apply_map(game_map)
      r=super
      n=MUSIC[game_map.map_id]
      return r unless n && MapIDGalarSecondGym.context?
      row=entry("map",game_map.map_id)
      return r if row && ["mute","custom"].include?(row[1])
      m=game_map.instance_variable_get(:@map);return r unless m
      m.autoplay_bgm=true
      m.bgm=MapIDGalarMusic.audio(MapIDGalarMusic.code(n)) || RPG::AudioFile.new("",100,100)
      r
    end
  end
  def self.puzzle_refresh(map=$game_map)
    return false unless map && map.map_id==7110 && flags
    stage=flags[:stage]
    VARIANTS.each do |k,arr|
      arr.each{|x,y,t|map.data[x,y,1]= (k>=stage ? t : 0)}
    end
    true
  end
  def self.gate_block?(x,y)
    s=flags;return false unless s
    VARIANTS.any?{|k,arr|k>=s[:stage] && arr.any?{|a|a[0]==x && a[1]==y}}
  end
  def self.inject(map,id)
    return unless context? && !map.instance_variable_get(:@blue_lab_terrain_probe)
    Array(GATES[id]).each do |eid,cap,stand,dir,target,guard|
      MapIDGalarFirstGym.event(map,id,eid,cap,"Galar Second Gym portal #{eid}","MapIDGalarSecondGym.cross(self)",nil,1)
    end
    Array(ACTORS[id]).each do |eid,key,xy,sprite,kind|
      next if key=="nessa_lighthouse" && flags && flags[:flags]["lighthouse"]
      MapIDGalarFirstGym.event(map,id,eid,xy,"Galar Second Gym #{key}","MapIDGalarSecondGym.interact(self)",sprite.empty? ? nil : sprite,0)
    end
    puzzle_refresh(map) if id==7110
  end
  module Engine
    def setup(id,*args,&block)
      r=MapIDGalarSecondGym.borrow(id){super(id,*args,&block)}
      MapIDGalarSecondGym.inject(self,id)
      r
    end
    def updateTileset(*args,&block)
      MapIDGalarSecondGym.borrow(@map_id){super(*args,&block)}
    end
    def playerPassable?(x,y,d,self_event=nil)
      if MapIDGalarSecondGym.context?
        return false if @map_id==7110 && MapIDGalarSecondGym.gate_block?(x,y)
        if @map_id==7015 && !MapIDGalarSecondGym.allowed?("bike")
          # The ravine has exactly one bridge, not an alternate water exit.
          return false if x==46
        end
      end
      super
    end
  end
  def self.cross(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !@busy
    id=$game_map.map_id;eid=i.instance_variable_get(:@event_id)
    r=Array(GATES[id]).find{|a|a[0]==eid};return false unless r
    _,cap,stand,dir,target,guard=r
    return false unless MapIDGalarFirstGym.contact(i,id,eid,cap,"Galar Second Gym portal #{eid}") && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,dir]
    unless allowed?(guard)
      words={"milo"=>"Conquiste a insignia de Planta antes de seguir.","hop"=>"Primeiro venca Hop na Rota 5.","registered"=>"Faca a inscricao no ginasio.","puzzle"=>"Resolva a missao das sete valvulas.","nessa"=>"Rose aguarda depois da vitoria contra Nessa."}
      pbMessage(words[guard]||"A passagem continua fechada.");return false
    end
    probe=Game_Map.new;probe.instance_variable_set(:@blue_lab_terrain_probe,true);probe.setup(target[0])
    return false unless probe.valid?(*target[1,2]) && probe.playerPassable?(*target[1,2],target[3])
    old=[id,*stand,dir];@busy=true
    begin
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      raise "unexpected second gym portal" unless [$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
      flags[:stage]=0 if id==7110 && target[0]==7109 && !flags[:flags]["mission_complete"]
      flags[:flags]["mission_complete"]=true if id==7110 && target[0]==7111
      MapIDGalarMusic.play_me(59) if target[0]==7111 && !allowed?("nessa")
      true
    rescue StandardError
      begin;pbFadeOutIn{BlueRegionTravel.move_to(old)};rescue StandardError;end
      pbMessage("Passagem indisponivel. Tente novamente.");false
    ensure;@busy=false;end
  end
  def self.interact(i)
    return false unless context? && flags && $game_map && $game_player && !$game_temp.in_battle
    mid=$game_map.map_id;eid=i.instance_variable_get(:@event_id)
    a=Array(ACTORS[mid]).find{|r|r[0]==eid};return false unless a
    _,key,xy,sprite,kind=a
    return false unless MapIDGalarFirstGym.contact(i,mid,eid,xy,"Galar Second Gym #{key}")
    s=flags;f=s[:flags];wins=s[:wins]
    return fight(key) if kind=="battle"
    if kind=="valve"
      return pbMessage("Missao concluida. As passagens permanecem abertas.") if f["mission_complete"]
      n=key.delete_prefix("valve").to_i
      if n==s[:stage]+1
        s[:stage]=n;puzzle_refresh
        pbMessage("Valvula #{n}: a passagem de agua mudou.")
        MapIDGalarMusic.play_me(58) if n==7
      elsif n==s[:stage]
        # The current lever can be reversed before proceeding; prevent trapping a completed player.
        if n==7 && $game_player.y<7
          pbMessage("A saida precisa permanecer aberta.")
        else
          if VARIANTS[n-1].any?{|x,y,t|[x,y]==[$game_player.x,$game_player.y]};pbMessage("Saia da passagem antes de fechar a valvula.");return false;end
          s[:stage]-=1;puzzle_refresh
          pbMessage("A valvula voltou a fechar a passagem.")
        end
      else
        pbMessage("Observe as cores e o percurso: esta valvula ainda nao e a proxima.")
      end
      return true
    end
    case key
    when "nursery"
      if f["toxel"];pbMessage("Cuidadora: Cuide bem do seu Toxel!");return true;end
      pbMessage("Cuidadora: Temos um Toxel para voce.")
      if pbAddPokemon(:TOXEL,1);f["toxel"]=true;end
    when "doctor"
      return pbMessage("Medico: A Equipe Yell esta atrapalhando a rota. Ajude-me!") unless wins["yell1"] && wins["yell2"]
      unless f["bike"]
        return false unless $bag.has?(:BICYCLE) || pbReceiveItem(:BICYCLE)
        f["bike"]=true;pbMessage("Medico: A Rotom Bike esta liberada em terra. Ainda nao pode andar sobre a agua.")
      else;pbMessage("Medico: Use a bicicleta apenas em terra.");end
    when "nessa_lighthouse"
      f["lighthouse"]=true;pbMessage("Nessa: Espero por voce no estadio de Hulbury.")
    when "register"
      return pbMessage("Funcionario: Encontre Nessa perto do farol primeiro.") unless f["lighthouse"]
      f["registered"]=true
      MapIDGalarMusic.with_cue(54){pbMessage("Funcionario: Abra as sete valvulas e conduza-se pelas passagens secas. Voce pode desfazer a ultima valvula ou reiniciar saindo.")}
    when "joy"
      if pbConfirmMessage("Quer que eu cure sua equipe?")
        $player.party.each(&:heal);pbSetPokemonCenter;pbMEPlay("Blue_Galar_020");MapIDTeraRecharge.recharge! if defined?(MapIDTeraRecharge);pbMessage("Sua equipe foi restaurada.")
      end
    when "rose"
      return false unless wins["nessa"]
      MapIDGalarMusic.with_cue(65){pbMessage("Rose: Parabens por sua segunda insignia! Sonia tem uma descoberta para compartilhar.")}
      f["rose"]=true
    when "sonia"
      return pbMessage("Sonia: Primeiro converse com Rose.") unless f["rose"]
      MapIDGalarMusic.with_cue(17){pbMessage("Sonia: Seguiremos investigando a historia de Galar.")}
      f["restaurant"]=true
    end
    true
  end
  def self.fight(key)
    s=flags;return false unless s && starter? && $player.able_pokemon_count>0
    f=s[:flags];wins=s[:wins]
    if wins[key]
      reward_nessa(s) if key=="nessa"
      pbMessage("Ja concluimos este desafio.");return false
    end
    return pbMessage("Hop: Primeiro ajude o medico.") if key=="hop" && !f["bike"]
    return pbMessage("Nessa: Termine a missao das valvulas.") if key=="nessa" && s[:stage]!=7
    type,name,members=TEAMS[key];return false unless type
    foe=GameData::Trainer.get(type.to_sym,name,90).to_trainer
    if key=="hop"
      starter=$PokemonGlobal.instance_variable_get(MapIDNativeRegions::G_STATE)[:starter][:species]
      sp={GROOKEY: :DRIZZILE,SCORBUNNY: :THWACKEY,SOBBLE: :RABOOT}[starter]
      if sp;foe.party[-1].species=sp;foe.party[-1].reset_moves;end
    end
    level=BlueCampaign.wild_level($player.party)
    foe.party.each{|m|m.level=level;m.reset_moves;m.calc_stats;m.heal} if level
    setBattleRule("single","nopartner","canLose","outcome",-1)
    if key=="nessa";$PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(MapIDGalarMusic::GYM,100,100)
    elsif key=="hop";$PokemonGlobal.nextBattleBGM=MapIDGalarMusic.audio(MapIDGalarMusic.code(8))
    elsif key.start_with?("yell");$PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("SwSh 041 Battle! (Team Yell)",100,100);end
    MapIDGalarMusic.play_me(56) if key.start_with?("gym_")
    win=TrainerBattle.start_core(foe)==1
    return false unless flags.equal?(s)
    unless win
      if key.start_with?("gym_") || key=="nessa"
        s[:stage]=0 unless f["mission_complete"]
        pbFadeOutIn{BlueRegionTravel.move_to([7109,12,16,8])}
      end
      return false
    end
    if key=="nessa"
      reg=$PokemonGlobal.blue_regions
      return false unless reg && BlueRegions.info("GALAR")["milestones"].include?("WATER")
      return false unless BlueRegions.local_achievements(reg,"GALAR").include?("WATER") || BlueRegions.award(reg,"GALAR","WATER")==true
      wins[key]=true;MapIDGalarMusic.play_me(63);pbMessage("Nessa: Parabens! A insignia da Agua e sua.");reward_nessa(s)
    else
      wins[key]=true;MapIDGalarMusic.play_me(57) if key.start_with?("gym_");pbMessage("Muito bem! Continue sua jornada.")
    end
    true
  ensure
    $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
  end
  def self.reward_nessa(s)
    return unless s[:wins]["nessa"] && !s[:flags]["tm36"]
    s[:flags]["tm36"]=true if pbReceiveItem(TM)
  end
  module Boot
    def note(message)
      r=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin;MapIDGalarSecondGym.bind!;rescue StandardError,ScriptError=>e;warn("MAPID_GALAR_SECOND_GYM_REFUSED #{e.class}: #{e.message}");end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarSecondGym::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarSecondGym::Boot)
