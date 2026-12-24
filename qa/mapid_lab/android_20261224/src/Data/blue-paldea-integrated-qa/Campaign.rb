# Candidate for the station battles, not the later Zero Lab or Titan battles.
module PaldeaQAZeroStationAudio
  # Doador original já catalogado para a Área Zero. Não substituir pela faixa 4-12.
  FILE="SV 410 Battle! (Pokémon in Area Zero).ogg".freeze
  ORIGINAL_SHA="3fcac6b5370de9e7abd049391a3252b1ead354a382c4e43299529ab6d11abea8".freeze
  THRESHOLDS=[49,48,47].zip([57,56,57]).freeze

  def self.verified_file(crypto)
    path="Audio/BGM/"+FILE
    return nil unless File.file?(path) && !File.symlink?(path)
    raw=PaldeaAndroidDisposableProfile.verify!(path,ORIGINAL_SHA,crypto,35_000_000)
    return nil unless raw.start_with?("OggS")
    FILE
  rescue RuntimeError, SystemCallError
    nil
  end

  def self.bind!(crypto)
    @crypto=nil
    return false unless PaldeaZeroCloneScopeQA.owned? && crypto.respond_to?(:sha256)
    return false unless verified_file(crypto)
    @crypto=crypto
    true
  end
  def self.exact_scope?
    witness=Thread.current[:paldea_zero_ally_witness]
    mon=Thread.current[:paldea_zero_target]
    world=$PokemonGlobal
    map=$game_map
    player=$game_player
    return false unless @crypto && witness && mon && world && map && player &&
      map.map_id==8051 && PaldeaIntegrated.approved?(8051) &&
      witness[:map].equal?(map) && witness[:temp].equal?($game_temp) &&
      witness[:world].equal?(world) && witness[:partner].equal?(world.partner)
    edition=PaldeaLegendsTrail.edition(world)
    THRESHOLDS.each_with_index.any? do |(x,y),i|
      station=i+1
      gate=PaldeaAreaZeroPhysical.owned(:"station_#{station}_in",i+3,map.events[i+3],map,player)
      foe=PaldeaZeroStationDuelsQA::FOES[[station,edition]]
      gate && gate[3,2]==[x,y] && foe && mon.species==foe[0] && mon.level==foe[1] &&
        PaldeaAreaZeroPhysical.allowed?(:"station_#{station}_in",gate,world)
    end
  end
  def self.cue
    return nil unless exact_scope?
    verified_file(@crypto)
  end
end

# Area Zero approach ambience. This does not authorize the route or any reward.
module PaldeaQAZeroFieldAudio
  MAP=8051
  TRACK="Blue_Paldea_SV2024_4_09.ogg".freeze
  SHA="9d1481b5b2ca2a9108f5e7ca9a885c481a2d6871f14b42455dde4ff25858182a".freeze

  module Engine
    def apply_map(world)
      result=super
      if world && world.map_id==MAP && BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(MAP)
        data=world.instance_variable_get(:@map)
        if data
          data.autoplay_bgm=true
          data.bgm=RPG::AudioFile.new(TRACK,80,100)
        end
      end
      result
    end
  end

  def self.bind!
    return false if @bound || !BlueKalosAndroidBoot.owned? ||
      !defined?(PaldeaIntegrated) || !defined?(BlueMusic) ||
      Paldea02::PREFIX!="Paldea02-20261219-8f61-"
    verified=PaldeaAndroidDisposableProfile.verify!("Audio/BGM/"+TRACK,SHA,BlueMapIDKalosStartSeal.crypto,35_000_000)
    return false unless verified.start_with?("OggS")
    BlueMusic.singleton_class.prepend(Engine)
    @bound=true
    Paldea02.note("PALDEA_QA_ZERO_FIELD_AUDIO_BOUND")
    true
  end
end

module PaldeaIntegrated
  def self.campus_open?
    !!($PokemonGlobal && $bag && PaldeaBlueberryCoastalClass.open?($PokemonGlobal,$bag))
  end
  module Campus
    def read_owned_map(id,&reader)
      map=super
      if id==8031
        event=load_data(PaldeaIntegrated::ROOT+"AcademyEvent16.rxdata")
        raise "Convite de Cyrano" unless event.id==16 && event.name=="Paldea: Cyrano at the Academy [QA]"
        PaldeaIntegrated.add(map,event)
      end
      map
    end
  end
  module Field
    def apply_map(world)
      result=super
      mid=world&.map_id
      data=world&.instance_variable_get(:@map)
      if data && !BluePocoPaldeaMedaliField::TRACK.key?(mid) && PaldeaIntegrated.approved?(mid) && !entry("map",mid)
        name=PaldeaIntegrated::FIELD[mid]
        if name
          data.autoplay_bgm=true
          data.bgm=RPG::AudioFile.new(name,80,100)
        end
      end
      result
    end
  end
  def self.audio(name,victory)
    return RPG::AudioFile.new("",0,100) unless name
    RPG::AudioFile.new((victory ? "../../Audio/BGM/" : "")+name,85,100)
  end
  # Only exact event-owned battles enter this scope.
  def self.with_audio(track)
    return nil if Thread.current[:paldea_integrated_audio]
    begin
      Thread.current[:paldea_integrated_audio]=track
      yield
    ensure
      Thread.current[:paldea_integrated_audio]=nil
    end
  end
  module BattleAudio
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      pair=Thread.current[:paldea_integrated_audio]
      pair ? PaldeaIntegrated.audio(pair[0],false) : super
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      pair=Thread.current[:paldea_integrated_audio]
      pair ? PaldeaIntegrated.audio(pair[0],false) : super
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      pair=Thread.current[:paldea_integrated_audio]
      pair ? PaldeaIntegrated.audio(pair[1],true) : super
    end
    def pbGetWildBattleBGM(*args,**kw)
      if Thread.current[:paldea_zero_target]
        return PaldeaIntegrated.audio(PaldeaQAZeroStationAudio.cue,false)
      end
      return super unless Thread.current[:paldea_titan_local]
      PaldeaIntegrated.audio(nil,false)
    end
    def pbGetWildVictoryBGM(*args,**kw)
      return super unless Thread.current[:paldea_zero_target] || Thread.current[:paldea_titan_local]
      PaldeaIntegrated.audio(nil,true)
    end
  end
  module Titans
    def native_titan(quest,step)
      prior=Thread.current[:paldea_titan_local]
      Thread.current[:paldea_titan_local]=true
      super
    ensure
      Thread.current[:paldea_titan_local]=prior
    end
  end
  module League
    def owner?(type)
      id=$game_map&.map_id
      super || PaldeaRecursosFinais.owner?(type) || (PaldeaIntegrated.approved?(id) && PaldeaAndroidEndgameScope::KEY.fetch(id,{}).key?(type) && [8002,8033].include?(id)) ||
        (id==8028 && type==PaldeaOpeningArven::TYPE && PaldeaLegendsTrail.ready?($PokemonGlobal) &&
          PaldeaLegendsTrail.owner?(:story,:duel,$game_map,$game_map.events[15],15,$game_player))
    end
    def play(trainer,&block)
      id=$game_map&.map_id
      return super unless [8002,8033,8028].include?(id) && owner?(trainer.trainer_type)
      cue=id==8028 ? "Blue_Paldea_SV_019.ogg" : nil
      PaldeaIntegrated.with_audio([cue,nil]){super(trainer,&block)}
    end
  end
end
module PaldeaAndroidBlueberryAdmission
  def self.invitation_available?
    [8081,8082,8083,8084,8085,8086,8088,8089,8090].all?{|i|PaldeaIntegrated.approved?(i)}
  end
  def self.with_opening_music(key,trainer,id,event)
    return nil unless invitation_available? && $game_temp && !$game_temp.in_battle &&
      !$game_temp.player_transferring && PaldeaExpansionGate.blueberry_story?($PokemonGlobal) &&
      !BattleCreationHelperMethods.skip_battle?
    spec={lacey:[8081,:PALDEA_QA_LACEY,"Lacey",PaldeaBlueberryOpening,"Blue_Paldea_BB_Lacey_Opening_Battle.ogg"],
      carmine:[8086,:PALDEA_QA_BB_CARMINE,"Carmine",PaldeaBlueberryPlazaStory,nil]}[key]
    return unless spec && [$game_map.map_id,trainer.trainer_type,trainer.name]==spec.first(3) &&
      spec[3].place?(key,$game_map,event,id,$game_player)
    PaldeaIntegrated.with_audio([spec[4],nil]){yield}
  end
end
module PaldeaIntegrated
  def self.install!(crypto)
    raise "Clone descartável" unless PaldeaZeroCloneScopeQA.owned?
    mount!
    ready=-> {true == approved?(8033) && approved?(8056)}
    one=method(:approved?)
    raise "Ginásios" unless PaldeaAndroidGymActivation.bind!(crypto:crypto,native_cue_pins:GYM_AUDIO,approved_copy:true)
    PaldeaAndroidGymDuel.singleton_class.prepend(League)
    raise "Lago" unless PaldeaAndroidCasseroyaRide.install!(approved_copy:true)
    doc=File.binread(ROOT+"Endings.json")
    # Static parser for one verified byte sequence only.
    parser=Module.new
    parser.define_singleton_method(:parse){|s| raise "manifesto" unless s==doc; PaldeaIntegrated::ENDINGS}
    ticket=PaldeaAndroidEndings.prepare!(doc,plan_sha:END_SHA,crypto:crypto,json:parser,approved_copy:true,
      authorized_paths:->(k){%w[star league].include?(k)})
    raise "Liga e Star" unless ticket
    st=PaldeaAndroidStarFinaleScope.prepare!(ending:ticket,ready:ready,admit:one,approved_copy:true)
    raise "Clavell" unless st && PaldeaAndroidStarFinaleScope.install!(ticket:st,approved_copy:true)
    raise "Mesagoza" unless PaldeaAndroidEndings.install!(ticket:ticket,ready:ready,approved_copy:true)
    raise "Portão" unless PaldeaAreaZeroApproach.bind!(admit:one,approval:one,approved_copy:true)
    raise "Retorno" unless PaldeaZeroArrivalAndroid.prepare!(crypto:crypto,overlay_raw:doc,overlay_sha:END_SHA,json:parser,approved_copy:true) &&
      PaldeaZeroArrivalAndroid.mount!(ready:ready,approved_copy:true)
    raise "Estações" unless PaldeaZeroManualDoorQA.bind!(approved_copy:true,verified_area_zero:one)
    raise "Painéis das estações" unless PaldeaZeroPanelActionQA.bind!(approved_copy:true)
    raise "Rota principal da Área Zero" unless PaldeaZeroLabBranchQA.bind!(approved_copy:true)
    raise "Combates da Área Zero" unless PaldeaZeroStationIntegrationQA.bind!(approved_copy:true,verified_area_zero:one)
    BluePocoPaldeaNative.singleton_class.prepend(Native,Campus)
    raise "Recepções" unless BluePaldeaCityReceptionAudioQA.install!(crypto,one)
    Game_Event.prepend(Gates)
    PaldeaLegendsTrail.singleton_class.prepend(Titans)
    Object.prepend(BattleAudio)
    BlueMusic.singleton_class.prepend(Field)
    PaldeaQAZeroStationAudio.bind!(crypto)
    # This cue is optional for QA readiness, but never take the stock route
    # down merely because the exact original Area Zero field Ogg is absent.
    if defined?(PaldeaQAZeroFieldAudio) && File.file?("Audio/BGM/"+PaldeaQAZeroFieldAudio::TRACK)
      begin
        PaldeaQAZeroFieldAudio.bind!
      rescue RuntimeError, SystemCallError => error
        Paldea02.note("PALDEA_QA_ZERO_FIELD_AUDIO_WAIT: #{error.class}")
      end
    end
  end
end
