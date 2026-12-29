# Inactive fifth-gym battle quiz candidate. Native integration must call
# with_quiz with exact map IDs allocated after conflict checks.
module MapIDGalarOpalQuiz
  QUIZZES={
    "annette"=>{1=>["Qual tipo é forte contra Fada?",["Veneno","Aço"],[0,1],[:ATTACK,:SPECIAL_ATTACK],1]},
    "teresa"=>{1=>["Qual era o nome da treinadora anterior?",["Annetta","Annette"],[1],[:SPEED],1]},
    "theodora"=>{1=>["O que eu como no café da manhã?",["Curry","Omelete"],[1],[:DEFENSE,:SPECIAL_DEFENSE],1]},
    "opal"=>{
      1=>["Você sabe qual é meu apelido?",["Usuária de magia","Feiticeira"],[1],[:SPEED],2],
      4=>["Qual é minha cor favorita?",["Rosa","Roxo"],[1],[:DEFENSE,:SPECIAL_DEFENSE],2],
      8=>["Quantos anos eu tenho?",["16 anos","88 anos"],[0],[:ATTACK,:SPECIAL_ATTACK],2]
    }
  }.freeze
  # The English distinction magic-user/wizard is localized as Usuária de magia/Feiticeira to
  # preserve the original two-answer structure without copying dialog.
  NAMES={"annette"=>"Annette","teresa"=>"Teresa","theodora"=>"Theodora","opal"=>"Opal"}.freeze
  def self.with_quiz(key,map_id)
    raise ArgumentError,"quiz key" unless QUIZZES.key?(key)
    raise ArgumentError,"map id" unless map_id.is_a?(Integer) && map_id>0
    raise RuntimeError,"nested quiz" if @scope
    @scope={key:key,map_id:map_id,battle:nil}
    begin
      yield
    ensure
      @scope=nil
    end
  end
  def self.bind(battle,opponents)
    s=@scope
    return nil unless s && $game_map && $game_map.map_id==s[:map_id]
    return nil unless opponents.is_a?(Array) && opponents.length==1
    t=opponents[0]
    return nil unless t && t.respond_to?(:name) && t.name==NAMES[s[:key]]
    return nil if s[:battle] && !s[:battle].equal?(battle)
    s[:battle]=battle
    s[:key]
  end
  def self.scoped?(battle)
    s=@scope
    s && s[:battle].equal?(battle) && $game_map && $game_map.map_id==s[:map_id]
  end
  module BattleHook
    def initialize(*args,**kwargs,&block)
      result=super
      @mapid_opal_quiz_key=MapIDGalarOpalQuiz.bind(self,@opponent)
      @mapid_opal_quiz_done={}
      result
    end
    def pbEndOfRoundPhase
      result=super
      return result unless @decision==0 && @mapid_opal_quiz_key && MapIDGalarOpalQuiz.scoped?(self)
      # Engine @turnCount is 0-based inside this method.
      turn=@turnCount+1
      q=MapIDGalarOpalQuiz::QUIZZES[@mapid_opal_quiz_key][turn]
      return result unless q && !@mapid_opal_quiz_done[turn]
      # Never ask a question after all player battlers are gone.
      active=allBattlers.select do |b|
        b && !b.fainted? && !opposes?(b.index) && pbOwnedByPlayer?(b.index)
      end
      return result if active.empty?
      @mapid_opal_quiz_done[turn]=true
      message,options,correct,stats,stages=q
      response=pbShowCommands(message,options,-1)
      good=correct.include?(response)
      pbDisplay(good ? "Boa resposta!" : "Resposta incorreta!")
      active.each do |b|
        stats.each do |stat|
          if good
            b.pbRaiseStatStage(stat,stages,b,true) if b.pbCanRaiseStatStage?(stat,b)
          else
            b.pbLowerStatStage(stat,stages,b,true) if b.pbCanLowerStatStage?(stat,b)
          end
        end
      end
      result
    end
  end
  def self.install!
    raise "engine battle interface missing" unless defined?(Battle) && Battle.method_defined?(:pbEndOfRoundPhase) && Battle.method_defined?(:pbShowCommands)
    Battle.prepend(BattleHook) unless Battle.ancestors.include?(BattleHook)
    true
  end
end


module MapIDGalarFifthGym
  MAPS={7029=>["Galar - Glimwood Tangle",54,60,945,"BlueGalarFifthGym_7029",true],7007=>["Galar - Ballonlea",43,35,946,"BlueGalarFifthGym_7007",true],7124=>["Galar - Estadio Ballonlea Recepcao",29,19,947,"BlueGalarFifthGym_7124",false],7125=>["Galar - Desafio de Opal",28,19,948,"BlueGalarFifthGym_7125",false],7126=>["Galar - Arena de Ballonlea",34,24,949,"BlueGalarFifthGym_7126",false],7127=>["Galar - Casa norte de Ballonlea",20,15,950,"BlueGalarFifthGym_7127",false]}.freeze
  GATES={7006=>[[9800,[52,4],[51,4],6,[7029,18,58,8],"mural"]],7029=>[[9801,[18,59],[18,58],2,[7006,51,4,4],nil],[9802,[44,0],[44,1],8,[7007,18,33,8],nil]],7007=>[[9803,[18,34],[18,33],2,[7029,44,1,2],nil],[9804,[29,8],[29,9],8,[7124,14,17,8],nil],[9806,[10,9],[10,10],8,[7127,4,7,8],nil]],7124=>[[9805,[14,18],[14,17],2,[7007,29,9,2],nil],[9808,[14,4],[14,5],8,[7125,14,17,8],"registered"]],7127=>[[9807,[4,8],[4,7],2,[7007,10,10,2],nil]],7125=>[[9809,[14,18],[14,17],2,[7124,14,5,2],nil],[9810,[14,4],[14,5],8,[7126,17,22,8],"mission"]],7126=>[[9811,[17,23],[17,22],2,[7125,14,5,2],nil]]}.freeze
  ACTORS={7029=>[[9850,"derek",[20,44],["NPC_SWSH_Cook","NPC_SWSH_Gentleman"],"battle"],[9851,"couple",[28,26],["NPC_SWSH_Gentleman","NPC_SWSH_Youngster"],"battle"],[9852,"couple_partner",[29,26],["NPC_SWSH_Beauty","NPC_SWSH_Lass"],"battle"],[9853,"judy",[42,10],["NPC_COLO_Fun_Old_Lady","NPC_SWSH_Beauty"],"battle"]],7007=>[[9854,"joy",[12,26],["NPC_Nurse_Joy","NPC_DPP_PokeCenter_Nurse","NPC_B2W2_Nurse","NPC_SWSH_Office_Worker_Woman"],"heal"],[9855,"opal_taxi",[28,11],["NPC_SWSH_Opal","NPC_COLO_Fun_Old_Lady"],"story"]],7124=>[[9856,"register",[14,8],["NPC_SWSH_LeagueStaff_Man"],"story"],[9857,"marnie",[10,13],["NPC_SWSH_Marnie"],"story"],[9858,"ballguy",[18,13],["NPC_SWSH_Ball_Guy"],"story"]],7125=>[[9859,"annette",[9,11],["NPC_SWSH_Gym_Trainer_Woman","NPC_SWSH_Lass"],"quiz"],[9860,"teresa",[15,12],["NPC_SWSH_Gym_Trainer_Woman","NPC_SWSH_Lass"],"quiz"],[9861,"theodora",[21,11],["NPC_SWSH_Gym_Trainer_Woman","NPC_SWSH_Lass"],"quiz"]],7126=>[[9862,"opal",[17,10],["NPC_SWSH_Opal","NPC_COLO_Fun_Old_Lady"],"boss"]],7005=>[[9863,"bede_succession",[49,18],["NPC_SWSH_Bede"],"story"],[9864,"opal_succession",[47,19],["NPC_SWSH_Opal","NPC_COLO_Fun_Old_Lady"],"story"]],7127=>[[9865,"tm_other",[3,3],["NPC_COLO_Fun_Old_Lady","NPC_SWSH_Beauty"],"story"],[9866,"elena",[9,3],["NPC_SWSH_Pokemon_Breeder_Woman","NPC_SWSH_Lass"],"battle"]]}.freeze
  TEAMS={"derek"=>[["GALARIAN_SWSH_COOK","GALARIAN_SWSH_GENTLEMAN"],"Derek",[["MILCERY",33,1,nil,nil,nil],["SINISTEA",33,nil,nil,nil,nil],["SHIINOTIC",34,1,nil,nil,nil]]],"couple"=>[["GALARIAN_SWSH_GENTLEMAN","GALARIAN_SWSH_YOUNGSTER"],"Robert e Jacqueline",[["NINETALES",34,0,nil,nil,nil],["KIRLIA",34,1,nil,nil,nil]]],"judy"=>[["GALARIAN_SWSH_MADAME","GALARIAN_SWSH_BEAUTY"],"Judy",[["INDEEDEE",33,0,nil,nil,nil],["INDEEDEE",33,0,nil,nil,nil]]],"annette"=>[["GALARIAN_SWSH_GYM_TRAINER_WOMAN","GALARIAN_SWSH_LASS"],"Annette",[["SPRITZEE",34,1,nil,nil,nil],["SLURPUFF",34,1,nil,nil,nil]]],"teresa"=>[["GALARIAN_SWSH_GYM_TRAINER_WOMAN","GALARIAN_SWSH_LASS"],"Teresa",[["SWIRLIX",34,0,nil,nil,nil],["AROMATISSE",34,0,nil,nil,nil]]],"theodora"=>[["GALARIAN_SWSH_GYM_TRAINER_WOMAN","GALARIAN_SWSH_LASS"],"Theodora",[["MORGREM",35,0,nil,nil,nil],["GARDEVOIR",35,0,nil,nil,nil]]],"opal"=>[["GALARIAN_SWSH_OPAL","GALARIAN_SWSH_BEAUTY","GALARIAN_SWSH_LASS"],"Opal",[["WEEZING_1",36,1,["SLUDGE","FAIRYWIND","TACKLE"],"LEVITATE",nil],["MAWILE",36,1,["DRAININGKISS","CRUNCH","IRONDEFENSE","ASTONISH"],"INTIMIDATE",nil],["TOGEKISS",37,1,["AIRSLASH","DRAININGKISS","ANCIENTPOWER"],"HUSTLE",nil],["ALCREMIE",38,1,["DRAININGKISS","ACIDARMOR","SWEETKISS"],"SWEETVEIL",nil]]],"elena"=>[["GALARIAN_SWSH_POKEMON_BREEDER_WOMAN","GALARIAN_SWSH_LASS"],"Elena",[["DOTTLER",30,1,nil,nil,"EVIOLITE"]]]}.freeze
  ENC={"sword"=>[[20,"MORGREM"],[20,"SHIINOTIC"],[15,"HATTREM"],[10,"SINISTEA"],[10,"PHANTUMP"],[10,"SWIRLIX"],[9,"PASSIMIAN"],[5,"INDEEDEE"],[1,"SINISTEA_1"]],"shield"=>[[20,"MORGREM"],[15,"SHIINOTIC"],[10,"PONYTA_1"],[10,"HATTREM"],[10,"PHANTUMP"],[10,"SPRITZEE"],[10,"SINISTEA"],[9,"ORANGURU"],[5,"INDEEDEE_1"],[1,"SINISTEA_1"]]}.freeze
  PINS={"Data/blue-galar-fifth-gym/Map7029.rxdata"=>"3979d8606cb7ad4b1ed29e370955277b627b8d5d983fffb798d205cc07aa4f36","Data/blue-galar-fifth-gym/Role7029.rxdata"=>"9f117216485112e159f1056292969d792885a07ff8efa31e2b2619c67ae4c822","Graphics/Tilesets/BlueGalarFifthGym_7029.png"=>"92513369770751d0a8f355b4bd1522417275bb969a087664280bb3b807b57225","Data/blue-galar-fifth-gym/Map7007.rxdata"=>"1648ecb86b58a84767a28ee9c2474b0f7c9f3151bad661d59fe13383ad152c33","Data/blue-galar-fifth-gym/Role7007.rxdata"=>"c1cadbffe45945c232016ec1625f55ea6d82638d06555ac2fb331ad84674d98e","Graphics/Tilesets/BlueGalarFifthGym_7007.png"=>"536e28bf2715bac15f6a5c53af5012adf84067078fc9640333a7ac34c7fdbbdf","Data/blue-galar-fifth-gym/Map7124.rxdata"=>"9facd9362d14ee88777bc011fcdee5d65a7e58792dbe571cc1b60f592f2b5d7c","Data/blue-galar-fifth-gym/Role7124.rxdata"=>"01bc2eb20c8d02a4deb4690d9c3c2bafe3c622bfcdd3138a21579cbc3cfeb843","Graphics/Tilesets/BlueGalarFifthGym_7124.png"=>"cefddd9c66b4241880cc09b8832463c9a8e4011ab43c44e61ade6b290c2c0172","Data/blue-galar-fifth-gym/Map7125.rxdata"=>"7cd367013a609030a9379f26d1086f693ddff8478a42bff56bf75d7d9657873b","Data/blue-galar-fifth-gym/Role7125.rxdata"=>"ac11d6d61a2bb5913bd5686843ed54fbca8e64be9a7cf98b264f4d3f62fcc40e","Graphics/Tilesets/BlueGalarFifthGym_7125.png"=>"fbadcfc78f0c6ede5a2d7f44584b20dd9df70e7657e6197eec7cc20cc0169220","Data/blue-galar-fifth-gym/Map7126.rxdata"=>"c8ea1815c053920fed85049e5d02c2e0b62bf1bcdc9c1a439d98bea0ce9b10ab","Data/blue-galar-fifth-gym/Role7126.rxdata"=>"b57c2c8d46a19aeddea6a29a1989ca8e56237d4e9314b039063ac694313ec2f1","Graphics/Tilesets/BlueGalarFifthGym_7126.png"=>"bf4416f19a25f877a58d39729197aaae30dfdcccdccac64e03df8fe7e4ced488","Data/blue-galar-fifth-gym/Map7127.rxdata"=>"276160571dc59e827d2cf7d2e2bbc2f06b4898436b19408f49a90c95cf7de750","Data/blue-galar-fifth-gym/Role7127.rxdata"=>"0ff860d2605303585c5ad7d4df5c10808c031048a58238cc79cabeb9d2e5314f","Graphics/Tilesets/BlueGalarFifthGym_7127.png"=>"8bbc19549e200cdadff00bf34d0134eb389533542ad78fe452a1bec39380ac7e"}.freeze
  TAXI_DEST=[7005,48,20,8].freeze
  ROOT="Data/blue-galar-fifth-gym"
  BANK=:mapid_galar_fifth_gym_roles
  STATE=:@mapid_galar_fifth_gym_v1
  VERSION=93
  BADGE="FAIRY"
  TM87=:GALAR_TM87_DRAININGKISS
  COURSE=%w[annette teresa theodora].freeze
  # User-selected rule: both original editions in one save. A 200-point combined
  # table is equivalent to choosing Sword or Shield with probability 1/2 and
  # then rolling that edition's original 100-point pool. Gym variant is unchanged.
  MIXED_ENCOUNTER=ENC.values.flatten(1).each_with_object(Hash.new(0)){|(pct,sp),h|h[sp]+=pct}.map{|sp,pct|[pct,sp]}.freeze
  MUSIC={7029=>"SwSh 079 Glimwood Tangle",7007=>"SwSh 079 Glimwood Tangle",7124=>52,7125=>55,7126=>55,7127=>"SwSh 079 Glimwood Tangle"}.freeze
  def self.ready?;@ready==true;end
  def self.context?;ready? && MapIDGalarFourthGym.context?;end
  def self.g4;MapIDGalarFourthGym.flags;end
  def self.mural?
    return false unless context? && (s=g4) && s[:flags]["mural"]==true
    v=s[:variant];key=MapIDGalarFourthGym::BOSSES[v]
    key && s[:wins][key]==true && BlueRegions.local_achievements($PokemonGlobal.blue_regions,"GALAR").include?("FIGHTING_GHOST")
  end
  def self.variant
    s=g4
    s && ENC.key?(s[:variant]) ? s[:variant] : nil
  end
  def self.flags
    return nil unless mural? && $player && (v=variant)
    s=$PokemonGlobal.instance_variable_get(STATE)
    if s.nil?
      s={owner:$player.id,variant:v,flags:{},wins:{}}
      $PokemonGlobal.instance_variable_set(STATE,s)
    end
    return nil unless s.is_a?(Hash) && s[:owner]==$player.id && s[:variant]==v && s[:flags].is_a?(Hash) && s[:wins].is_a?(Hash)
    s
  end
  def self.mission?(s=flags)
    s && s[:flags]["registered"]==true && COURSE.all?{|k|s[:wins][k]==true}
  end
  def self.fairy?
    (s=flags) && s[:wins]["opal"]==true && BlueRegions.local_achievements($PokemonGlobal.blue_regions,"GALAR").include?(BADGE)
  end
  def self.complete?
    fairy? && flags[:flags]["succession"]==true
  end
  def self.allowed?(guard,s=flags)
    return true unless guard
    case guard
    when "mural" then mural?
    when "registered" then s && s[:flags]["registered"]==true
    when "mission" then mission?(s)
    else false
    end
  end
  def self.resolve_sprite(names)
    names.find{|n|File.file?("Graphics/Characters/#{n}.png")}
  end
  # Native GameData::Trainer#to_trainer constructs Pokemon from base species.
  # Pass the resolved Blue form explicitly or regional forms become base.
  def self.member_data(sp,lv,sex,moves,ability,it)
    definition=GameData::Species.get(sp.to_sym)
    p={species:definition.species,form:definition.form,level:lv}
    p[:gender]=sex unless sex.nil?
    p[:moves]=moves.map(&:to_sym) if moves
    p[:ability]=ability.to_sym if ability
    p[:item]=it.to_sym if it
    p
  end
  def self.ensure_trainer_form!(pk,sp)
    definition=GameData::Species.get(sp.to_sym)
    if pk.species!=definition.species || pk.form_simple!=definition.form
      pk.species=definition.species if pk.species!=definition.species
      pk.forced_form=definition.form if defined?(MultipleForms) && MultipleForms.hasFunction?(definition.species,"getForm")
      pk.form_simple=definition.form
    end
    raise "G5 actual trainer form mismatch #{sp}" unless pk.species_data.id==definition.id && pk.form_simple==definition.form && pk.species_data.types==definition.types
    definition
  end
  def self.bind!
    return true if ready?
    raise "fourth gym prerequisite" unless MapIDGalarFourthGym.ready? && MapIDGalarDynamax.ready?
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "Galar fifth gym asset mismatch" unless PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
    idx=load_data("Data/MapInfos.rxdata")
    raise "private map ID conflict" unless MAPS.none?{|id,s|idx.key?(id) || File.exist?(sprintf("Data/Map%03d.rxdata",id)) || GameData::MapMetadata.exists?(id) || $data_tilesets[s[3]] || MapIDGalarFourthGym::MAPS.key?(id) || MapIDGalarFourthGym::MAPS.values.any?{|old|old[3]==s[3]}}
    raise "regional fifth badge mismatch" unless BlueRegions.info("GALAR")["milestones"].include?(BADGE)
    @bodies={};@roles={};@infos={};@sprites={};@types={}
    MAPS.each do |id,s|
      bytes=File.binread("#{ROOT}/Map#{id}.rxdata")
      m=Marshal.load(bytes);r=Marshal.load(File.binread("#{ROOT}/Role#{id}.rxdata"))
      raise "map geometry #{id}" unless m.is_a?(RPG::Map) && [m.width,m.height,m.tileset_id]==[s[1],s[2],1] && m.events.empty?
      raise "map role #{id}" unless r.is_a?(Array) && r.size==2 && r[0].nil? && r[1].is_a?(RPG::Tileset) && r[1].id==1 && r[1].tileset_name==s[4]
      r[1].id=s[3];@bodies[id]=bytes.freeze;@roles[id]=r[1]
      info=RPG::MapInfo.new;info.name=s[0];info.parent_id=0;info.order=(idx.values.map(&:order).max||0)+id;info.expanded=false;info.scroll_x=0;info.scroll_y=0
      @infos[id]=Marshal.dump(info).freeze
    end
    ACTORS.each_value{|rows|rows.each{|r|
      sprite=resolve_sprite(r[3]);raise "sprite missing #{r[1]}" unless sprite || r[3].empty?
      @sprites[r[1]]=sprite
      Paldea02.note("MAPID_GALAR_FIFTH_GYM_SPRITE #{r[1]} #{sprite} fallback=#{sprite!=r[3].first}")
    }}
    TEAMS.each do |key,(types,name,members)|
      type=types.find{|t|GameData::TrainerType.exists?(t.to_sym)}
      raise "missing trainer type #{key}" unless type
      @types[key]=type.to_sym
      raise "trainer species #{key}" unless members.all?{|sp,lv,sex,moves,ability,it|
        GameData::Species.exists?(sp.to_sym) && (!moves || moves.all?{|m|GameData::Move.exists?(m.to_sym)}) &&
          (!ability || GameData::Ability.exists?(ability.to_sym)) && (!it || GameData::Item.exists?(it.to_sym))
      }
      raise "trainer key conflict #{key}" if GameData::Trainer::DATA.key?([type.to_sym,name,VERSION])
      Paldea02.note("MAPID_GALAR_FIFTH_GYM_TYPE #{key} #{type} fallback=#{type!=types.first}")
    end
    raise "Galar fifth encounter conflict" if GameData::Encounter::DATA.key?(:"7029_0") || GameData::Encounter::DATA.key?(:"7029_1")
    raise "Glimwood encounter species" unless ENC.values.all?{|pool|pool.sum{|r|r[0]}==100 && pool.all?{|_,sp|GameData::Species.exists?(sp.to_sym)}}
    raise "Galar encounter land type" unless GameData::EncounterType.exists?(:Land)
    donor=GameData::Item.try_get(:TM01)
    raise "TM87 donor missing" unless donor && GameData::Move.exists?(:DRAININGKISS) && !GameData::Item.exists?(TM87)
    installed=[];registered=[];trainers=[];items=[]
    begin
      MAPS.each do |id,s|
        GameData::MapMetadata.register(id:id,real_name:s[0],outdoor_map:s[5],announce_location:true,can_bicycle:s[5],
          wild_battle_BGM:MapIDGalarMusic::WILD,trainer_battle_BGM:MapIDGalarMusic::TRAINER,
          wild_victory_BGM:MapIDGalarMusic::WILD_WIN,trainer_victory_BGM:MapIDGalarMusic::TRAINER_WIN)
        installed<<id
      end
      [0,1].each do |ver|
        key="7029_#{ver}".to_sym
        GameData::Encounter.register(id:key,map:7029,version:ver,step_chances:{Land:21},types:{Land:MIXED_ENCOUNTER.map{|pct,sp|[pct,sp.to_sym,34,36]}},pbs_file_suffix:"galar_fifth_gym")
        registered<<key
      end
      TEAMS.each do |key,(_,name,members)|
        type=@types.fetch(key);k=[type,name,VERSION]
        party=members.map{|sp,lv,sex,moves,ability,it|member_data(sp,lv,sex,moves,ability,it)}
        GameData::Trainer.register(id:k,trainer_type:type,real_name:name,version:VERSION,pokemon:party)
        trainers<<k
      end
      GameData::Item.register(id:TM87,real_name:"MT87 (Galar)",real_name_plural:"MT87 (Galar)",real_description:"Ensina #{GameData::Move.get(:DRAININGKISS).name}.",pocket:donor.pocket,field_use:3,move: :DRAININGKISS,price:0,sell_price:0,consumable:false,flags:["GalarFifthGym"])
      items<<TM87
      raise "Ballonlea gym venue missing" unless MapIDGalarDynamax.mark_venue(7126,:gym)
      Object.prepend(Loader);Object.prepend(WildIndeedeeIdentity);Game_Map.prepend(Engine)
      BlueMapIDRegionalPrologue.singleton_class.prepend(IndexFilter)
      MapIDRegionalWildRestore.singleton_class.prepend(EncounterScope)
      BlueCampaign.singleton_class.prepend(ScopedLevels)
      BlueStory.singleton_class.prepend(ScopedStoryBosses)
      BlueMusic.singleton_class.prepend(MapMusic)
      MapIDGalarOpalQuiz.install!
      PaldeaBlackoutTravelQA.singleton_class.prepend(ReceptionBlackoutScope) if defined?(PaldeaBlackoutTravelQA)
      @ready=true
    rescue StandardError,ScriptError
      installed.each{|id|GameData::MapMetadata::DATA.delete(id)}
      registered.each{|id|GameData::Encounter::DATA.delete(id)}
      trainers.each{|id|GameData::Trainer::DATA.delete(id)}
      items.each{|id|GameData::Item::DATA.delete(id)}
      raise
    end
    Paldea02.note("MAPID_GALAR_FIFTH_GYM_READY maps=#{MAPS.size} gates=#{GATES.values.sum(&:size)} actors=#{ACTORS.values.sum(&:size)} teams=#{TEAMS.size}")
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
      if MapIDGalarFifthGym.context? && (m=key&.match(%r{\AData/Map(\d+)\.rxdata\z})) && MAPS.key?(m[1].to_i)
        return MapIDGalarFifthGym.body(m[1].to_i)
      end
      val=super
      key=="Data/MapInfos.rxdata" ? MapIDGalarFifthGym.add_infos(val) : val
    end
    private :load_data
  end
  module IndexFilter
    def exact_world?(idx)
      if MapIDGalarFifthGym.ready? && idx.is_a?(Hash) && MAPS.keys.all?{|id|idx[id] && idx[id].name==MAPS[id][0]}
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
    s=Thread.current[BANK];s && s[0].equal?(rows) && args==[MAPS[s[1]][3]] ? @roles[s[1]] : nil
  end
  module RoleBank
    def [](*args);MapIDGalarFifthGym.role(self,args) || super;end
  end
  # Scoped native canLose gym retry; ordinary trainer losses retain normal blackout.
  def self.reception_battle?
    @reception_battle==true && context? && $game_map && [7125,7126].include?($game_map.map_id)
  end
  module ReceptionBlackoutScope
    def prepare(battle)
      return if MapIDGalarFifthGym.reception_battle?
      super
    end
  end
  def self.owns_trainer?(trainer)
    context? && trainer && trainer.respond_to?(:version) && trainer.version==VERSION &&
      TEAMS.any?{|key,t|trainer.trainer_type==@types[key] && trainer.name==t[1]}
  end
  module ScopedStoryBosses
    def replacement(source,limit)
      if MapIDGalarFifthGym.context? && $game_map && $game_map.map_id==7029
        return source if MIXED_ENCOUNTER.any?{|_,sp|sp==source.id.to_s}
      end
      super
    end
    def regional_first_boss?(trainers)
      list=Array(trainers)
      return true if !list.empty? && list.all?{|t|MapIDGalarFifthGym.owns_trainer?(t)}
      super
    end
  end
  module ScopedLevels
    def boss?(trainer);return true if MapIDGalarFifthGym.owns_trainer?(trainer);super;end
    def trainer_level(trainer,party=$player.party);return wild_level(party) if MapIDGalarFifthGym.owns_trainer?(trainer);super;end
    def expand_master_teams(trainers,level)
      return trainers if !trainers.empty? && trainers.all?{|t|MapIDGalarFifthGym.owns_trainer?(t)}
      super
    end
  end
  # Native FormHandlers computes Indeedee form from gender. For explicit wild
  # slots in Glimwood only, ensure the matching gender after native generation;
  # no forced form on wild captures and no change to other maps/species.
  module WildIndeedeeIdentity
    def pbGenerateWildPokemon(species,level,isRoamer=false)
      pk=super
      if !isRoamer && MapIDGalarFifthGym.context? && $game_map && $game_map.map_id==7029
        d=GameData::Species.get(species)
        if d.species==:INDEEDEE && [0,1].include?(d.form)
          pk.species=d.species if pk.species!=d.species
          pk.gender=d.form
          pk.form_simple=d.form
          pk.reset_moves;pk.calc_stats;pk.heal
        end
      end
      pk
    end
    private :pbGenerateWildPokemon
  end
  module EncounterScope
    def target_map?
      if MapIDGalarFifthGym.context? && $game_map && $game_map.map_id==7029
        r=MAPS[7029];return false if defined?(BlueBattleLab) && BlueBattleLab::ACTIVE
        return [$game_map.width,$game_map.height]==r[1,2]
      end
      super
    end
  end
  module MapMusic
    def apply_map(game_map)
      r=super;n=MUSIC[game_map.map_id];return r unless n && MapIDGalarFifthGym.context?
      row=entry("map",game_map.map_id);return r if row && ["mute","custom"].include?(row[1])
      m=game_map.instance_variable_get(:@map);return r unless m
      a=MapIDGalarMusic.audio(n.is_a?(Integer) ? MapIDGalarMusic.code(n) : n)
      a||=MapIDGalarMusic.audio(MapIDGalarMusic.code(36))
      m.autoplay_bgm=true;m.bgm=a || RPG::AudioFile.new("",100,100);r
    end
  end
  def self.visible?(key,kind,s)
    return false unless s
    return fairy? if key=="opal_taxi"
    return fairy? && !s[:flags]["succession"] if ["bede_succession","opal_succession"].include?(key)
    return !s[:flags]["marnie"] if key=="marnie"
    return !s[:wins][key] if kind=="quiz"
    return true if kind=="boss"
    true
  end
  def self.inject(map,id)
    return unless context? && [GATES[id],ACTORS[id]].any?
    return if map.instance_variable_get(:@blue_lab_terrain_probe)
    s=flags
    Array(GATES[id]).each do |eid,cap,stand,dir,target,guard|
      MapIDGalarFirstGym.event(map,id,eid,cap,"Galar Fifth Gym portal #{eid}","MapIDGalarFifthGym.cross(self)",nil,1)
    end
    Array(ACTORS[id]).each do |eid,key,xy,sprites,kind|
      next unless visible?(key,kind,s)
      MapIDGalarFirstGym.event(map,id,eid,xy,"Galar Fifth Gym #{key}","MapIDGalarFifthGym.interact(self)",@sprites[key],0)
    end
  end
  module Engine
    def setup(id,*args,&block)
      r=MapIDGalarFifthGym.borrow(id){super(id,*args,&block)}
      MapIDGalarFifthGym.inject(self,id);r
    end
    def updateTileset(*args,&block);MapIDGalarFifthGym.borrow(@map_id){super(*args,&block)};end
  end
  def self.cross(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !@busy
    id=$game_map.map_id;eid=i.instance_variable_get(:@event_id)
    row=Array(GATES[id]).find{|a|a[0]==eid};return false unless row
    _,cap,stand,dir,target,guard=row
    return false unless MapIDGalarFirstGym.contact(i,id,eid,cap,"Galar Fifth Gym portal #{eid}") && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,dir]
    s=flags
    unless allowed?(guard,s)
      pbMessage({"mural"=>"Resolva o incidente do mural antes de seguir para Glimwood.","registered"=>"Fale com Marnie e inscreva-se no desafio.","mission"=>"Venca as tres treinadoras do quiz."}[guard]||"Passagem fechada.")
      return false
    end
    # Upon course completion, the same lobby access goes straight to Opal; no repeated quiz required.
    target=[7126,17,22,8] if id==7124 && guard=="registered" && mission?(s)
    target=[7124,14,5,2] if id==7126
    travel(target,[id,*stand,dir])
  end
  def self.travel(target,old=nil)
    return false if @busy
    probe=Game_Map.new;probe.instance_variable_set(:@blue_lab_terrain_probe,true);probe.setup(target[0])
    return false unless probe.valid?(*target[1,2]) && probe.playerPassable?(*target[1,2],target[3])
    @busy=true
    begin
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      raise "unexpected fifth gym portal" unless [$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
      true
    rescue StandardError
      begin;pbFadeOutIn{BlueRegionTravel.move_to(old)} if old;rescue StandardError;end
      pbMessage("Passagem indisponivel. Tente novamente.");false
    ensure;@busy=false;end
  end

  def self.register(s)
    return false unless s
    return reward(s) if s[:wins]["opal"]
    return pbMessage("Fale com Marnie antes do desafio.") unless s[:flags]["marnie"]
    s[:flags]["registered"]=true
    pbMessage("Enfrente as tres treinadoras. Opal fara perguntas durante cada luta, mas uma resposta errada nao elimina voce. Boa sorte!")
    true
  end
  def self.interact(i)
    return false unless (s=flags) && $game_map && $game_player && $game_temp && !$game_temp.in_battle
    mid=$game_map.map_id;eid=i.instance_variable_get(:@event_id);a=Array(ACTORS[mid]).find{|r|r[0]==eid};return false unless a
    _,key,xy,_,kind=a
    return false unless visible?(key,kind,s) && MapIDGalarFirstGym.contact(i,mid,eid,xy,"Galar Fifth Gym #{key}")
    f=s[:flags];w=s[:wins]
    if ["battle","quiz","boss"].include?(kind)
      original=key;key="couple" if key=="couple_partner"
      win=fight(key)
      if win && kind=="quiz" && $game_map && $game_map.map_id==mid
        e=$game_map.events[eid];e.erase if e && e.respond_to?(:erase)
      end
      return win
    end
    if kind=="heal"
      if pbConfirmMessage("Deseja curar sua equipe?")
        $player.party.each(&:heal);MapIDGalarMusic.play_me(20);pbMessage("Seus Pokemon estao recuperados!")
      end
      return true
    end
    case key
    when "register";return register(s)
    when "marnie"
      pbMessage("Marnie: Tambem estou disputando o desafio. Tome meu cartao da Liga. Boa sorte!")
      f["marnie"]=true;e=$game_map.events[eid];e.erase if e && e.respond_to?(:erase)
    when "ballguy"
      if !f["love_ball"] && GameData::Item.exists?(:LOVEBALL)
        f["love_ball"]=true if pbReceiveItem(:LOVEBALL)
      else
        pbMessage("Ball Guy: Boa sorte no desafio!")
      end
    when "opal_taxi"
      return false unless fairy?
      return false unless pbConfirmMessage("Opal: Quer voltar comigo para Hammerlocke?")
      ok=travel(TAXI_DEST)
      f["returned"]=true if ok
      return ok
    when "tm_other"
      return other_tm(s)
    when "bede_succession","opal_succession"
      return false unless fairy?
      pbMessage("Bede: Rose me afastou do Desafio de Ginasio. Opal: Eu vim procurar meu sucessor. Bede, venha treinar comigo. O caminho de voces e diferente agora.")
      f["succession"]=true
      Array(ACTORS[mid]).select{|r|["bede_succession","opal_succession"].include?(r[1])}.each do |row|
        e=$game_map.events[row[0]];e.erase if e && e.respond_to?(:erase)
      end
    end
    true
  end
  def self.foe(key)
    type=@types.fetch(key);_,name,members=TEAMS.fetch(key);t=GameData::Trainer.get(type,name,VERSION).to_trainer
    level=BlueCampaign.wild_level($player.party)
    t.party.zip(members).each do |pk,(sp,source_level,sex,moves,ability,it)|
      ensure_trainer_form!(pk,sp)
      pk.level=level if level
      pk.gender=sex if !sex.nil? && pk.respond_to?(:gender=)
      if moves;pk.moves=moves.map{|m|Pokemon::Move.new(m.to_sym)};else;pk.reset_moves;end
      pk.ability=ability.to_sym if ability && pk.respond_to?(:ability=)
      pk.item=it.to_sym if it && pk.respond_to?(:item=)
      pk.calc_stats;pk.heal
      ensure_trainer_form!(pk,sp)
    end
    t.party.last.gmax_factor=true if key=="opal"
    t
  end
  def self.fight(key)
    s=flags;return false unless s && TEAMS.key?(key) && $game_map && $game_temp && !$game_temp.in_battle && $player.able_pokemon_count>0
    mid=$game_map.map_id;w=s[:wins];f=s[:flags]
    if key=="opal"
      return false unless mid==7126 && mission?(s)
    elsif COURSE.include?(key)
      return false unless mid==7125 && f["registered"]
      return false unless COURSE.take(COURSE.index(key)).all?{|k|w[k]==true}
    else
      return false unless mid==(key=="elena" ? 7127 : 7029)
    end
    return reward(s) if w[key] && key=="opal"
    return reward_elena(s) if key=="elena" && w[key]
    if w[key];pbMessage("Voce ja venceu esse treinador.");return true;end
    t=foe(key)
    if key=="couple"
      if $player.able_pokemon_count<2
        pbMessage("Este casal batalha em dupla. Traga dois Pokemon aptos.");return false
      end
      setBattleRule("double","nopartner","canLose","outcome",-1)
    elsif key=="opal" || COURSE.include?(key) || t.party.length<2 || $player.able_pokemon_count<2
      setBattleRule("single","nopartner","canLose","outcome",-1)
    else
      setBattleRule("nopartner","canLose","outcome",-1)
    end
    $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(MapIDGalarMusic::GYM,100,100) if key=="opal"
    if key=="opal" || COURSE.include?(key)
      @reception_battle=true
      begin
        win=MapIDGalarOpalQuiz.with_quiz(key,mid){TrainerBattle.start_core(t)==1}
      ensure
        @reception_battle=false
      end
    else
      win=TrainerBattle.start_core(t)==1
    end
    return false unless flags.equal?(s)
    unless win
      travel([7124,14,16,8]) if key=="opal" || COURSE.include?(key)
      return false
    end
    if key=="opal"
      reg=$PokemonGlobal.blue_regions
      return false unless reg && BlueRegions.info("GALAR")["milestones"].include?(BADGE)
      return false unless BlueRegions.local_achievements(reg,"GALAR").include?(BADGE) || BlueRegions.award(reg,"GALAR",BADGE)==true
      w[key]=true;MapIDGalarMusic.play_me(63);pbMessage("Voce conquistou a quinta insignia de Galar, a Insignia Fada!");reward(s)
    else
      w[key]=true
      reward_elena(s) if key=="elena"
      if COURSE.include?(key)
        MapIDGalarMusic.play_me(mission?(s) ? 58 : 57)
        pbMessage(mission?(s) ? "Missao concluida! Siga para a arena." : "Voce venceu. Siga para a proxima treinadora.")
      end
    end
    true
  ensure
    $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
  end
  def self.other_tm(s)
    return false unless s && $game_map && $game_map.map_id==7127
    item=s[:variant]=="sword" ? MapIDGalarFourthGym::TM77 : MapIDGalarFourthGym::TM42
    return false unless GameData::Item.exists?(item)
    return true if s[:flags]["opposite_tm"]
    s[:flags]["opposite_tm"]=true if $bag.has?(item) || pbReceiveItem(item)
    true
  end
  def self.reward_elena(s)
    return false unless s && s[:wins]["elena"]==true && GameData::Item.exists?(:EVIOLITE)
    return true if s[:flags]["elena_eviolite"]
    s[:flags]["elena_eviolite"]=true if pbReceiveItem(:EVIOLITE)
    true
  end
  def self.reward(s)
    return false unless s && s[:wins]["opal"] && fairy?
    unless s[:flags]["tm"]
      s[:flags]["tm"]=true if $bag.has?(TM87) || pbReceiveItem(TM87)
    end
    if GameData::Item.exists?(:FAIRYUNIFORM) && !s[:flags]["uniform"]
      s[:flags]["uniform"]=true if $bag.has?(:FAIRYUNIFORM) || pbReceiveItem(:FAIRYUNIFORM)
    end
    true
  end
  module Boot
    def note(message)
      r=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin;MapIDGalarFifthGym.bind!;rescue StandardError,ScriptError=>e;Paldea02.note("MAPID_GALAR_FIFTH_GYM_REFUSED #{e.class}: #{e.message}");end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarFifthGym::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarFifthGym::Boot)
