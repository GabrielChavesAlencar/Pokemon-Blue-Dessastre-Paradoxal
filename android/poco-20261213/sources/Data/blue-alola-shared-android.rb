require_relative "alola_starter_event"
require_relative "alola_primary_v01_native_zones"

module BlueAlolaSharedAndroid
  NAMES = {6010=>"Rota 1 (1A e 1B)",6027=>"Casa inicial de Melemele"}.freeze
  ARRIVAL = [6010,42,37,2].freeze
  AGENT = [42,38].freeze
  NAME = "Agente Regional Alola".freeze
  PINS = {
    "Data/alola-primary-v01-6010-zones.csv"=>"8f381ea7a21ce41ecf36d566cce89baeff73892f3e856dfd7eda0a4f8fe7bb33",
    "Data/alola_primary_v01_native_zones.rb"=>"e27930cd966d55684ce91f6d48b6f0b562b75031826c1f2c5b1ed3c57a3be9a7",
    "Data/alola_starter_delivery.rb"=>"0540d8e9bf8fd41609b5d7f8d8053b8304c4af1e6637d040a5123203c12216b5",
    "Data/alola_starter_event.rb"=>"bf28fc3a7e4b5f1a52e5965a7fccf557267ea8d943b750d70d10d6dbc3d91dfd",
    "Data/alola_starter_transaction.rb"=>"2e1674da94da55392b90bbbd90e9cf1e13d5edcd1c7089ebee764ff1bd4bb04e",
    "Data/Map6010.rxdata"=>"c8a97423c3e7083eac92412f5cb8862b485ef6e8ee710449ae7406e63601fb7e",
    "Data/Map6027.rxdata"=>"898d01a55b93b83810d69d0f126d746e36999b98eccafc2d37e70645b84b5dca",
    "Graphics/Characters/AlolaV01ItemBallKanto.png"=>"749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d",
    "Graphics/Characters/AlolaV01MeowthKanto.png"=>"97060cda1dd0dda55c72cde6480562bf0fcb8a3eeaf5f1641fbce7a14f6b8528",
    "Graphics/Characters/AlolaV01MomKanto.png"=>"9ebe8327298629e8d32bde59f5956db29cc77c4b0ea3444e5898ab45fe85135d",
  }.freeze
  def self.visiting?; !!@return_point; end
  def self.protected?; visiting? || @new_game.equal?(true); end
  def self.clear; @return_point=nil; @new_game=false; end
  def self.request!
    return false unless @bound && BlueKalosAndroidBoot.owned?
    @pending=true
  end
  def self.take_request
    r=@pending
    @pending=false
    r
  end
  def self.target?
    return false unless @bound && BlueKalosAndroidBoot.owned? && !BlueGalarAndroidVisit.active?
    return @target_ok unless @target_ok.nil?
    test=Game_Map.new
    test.instance_variable_set(:@blue_lab_terrain_probe,true)
    test.setup(6010)
    unavailable=test.events.values.any?{|e| [ARRIVAL[1,2],AGENT].include?([e.x,e.y])}
    @target_ok=!unavailable && test.passable?(*ARRIVAL[1,2],2) && test.passable?(*AGENT,8)
  rescue StandardError
    false
  end
  def self.where; [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]; end
  def self.checked_move(point)
    pbFadeOutIn do
      BlueRegionTravel.move_to(point)
      raise "Alola: destino nao confirmado" unless where.first(3)==point.first(3)
    end
  end
  def self.depart
    @return_point=where.freeze
    begin
      checked_move(ARRIVAL)
      true
    rescue StandardError
      begin
        checked_move(@return_point) unless where.first(3)==@return_point.first(3)
        clear
      rescue StandardError
      end
      pbMessage(_INTL("Nao foi possivel viajar para Alola. Seu save anterior permanece intacto."))
      false
    end
  end
  def self.return_from_agent(interpreter)
    return false unless visiting? && $game_map&.map_id==6010 && interpreter.equal?(pbMapInterpreter) &&
      $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && $scene.respond_to?(:transfer_player)
    npc=$game_map.events.values.find{|e| e.name==NAME}
    dirs={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    delta=dirs[$game_player.direction]
    return false unless npc && delta && [$game_player.x+delta[0],$game_player.y+delta[1]]==AGENT &&
      interpreter.instance_variable_get(:@event_id)==npc.id
    return false unless pbConfirmMessage(_INTL("Voltar para onde voce embarcou?"))
    checked_move(@return_point)
    clear
    true
  rescue StandardError
    pbMessage(_INTL("Retorno indisponivel. Seu save anterior permanece intacto."))
    false
  end
  def self.load_encounters_once!
    return if @encounters_loaded
    AlolaPrimaryZones.load_table("Data/alola-primary-v01-6010-zones.csv")
    AlolaPrimaryZones.install!
    @encounters_loaded=true
  end
  module ExactAppend
    def exact_world?(idx)
      return super unless idx.is_a?(Hash) && idx.size==996
      return false unless NAMES.all?{|id,name| idx[id]&.name==name}
      super(idx.reject{|id,_| NAMES.key?(id)})
    end
  end
  module Travel
    def destination(state,key)
      return nil if BlueAlolaSharedAndroid.protected?
      return super unless key=="ALOLA"
      return ARRIVAL if state && source_valid?(state) && BlueAlolaSharedAndroid.target?
      nil
    end
    def travel(key,quiet=false)
      return super unless key=="ALOLA"
      state=BlueRegions.snapshot
      return false unless @npc_event_context && available?(state) && at_departure_town?(state) &&
        destination(state,key)==ARRIVAL
      return false unless pbConfirmMessage(_INTL("Visitar Alola? Voce pode explorar Melemele e voltar pelo agente da Rota 1. Nao e possivel salvar durante a visita."))
      BlueAlolaSharedAndroid.depart
    end
  end
  module ReturnAgent
    def setup(map_id,*args,**kw)
      result=super
      if map_id==6010 && BlueAlolaSharedAndroid.visiting? && !instance_variable_get(:@blue_lab_terrain_probe)
        raise "Alola: posicao do agente ocupada" if events.values.any?{|e| [e.x,e.y]==AGENT}
        ev=RPG::Event.new(*AGENT)
        ev.id=(events.keys.max||0)+1
        ev.name=NAME
        p=ev.pages.first
        p.graphic.character_name=BlueRegionTravel::DECADES_AGENT_GRAPHIC
        p.graphic.direction=8
        p.trigger=0
        p.list=[RPG::EventCommand.new(355,0,["BlueAlolaSharedAndroid.return_from_agent(self)"]),RPG::EventCommand.new(0,0,[])]
        events[ev.id]=Game_Event.new(map_id,ev,self)
      end
      result
    end
  end
  module NewGame
    def start_new(*args,**kw)
      BlueAlolaSharedAndroid.clear
      return super unless BlueAlolaSharedAndroid.take_request
      BlueAlolaSharedAndroid.begin_new
      prior=[$data_system.start_map_id,$data_system.start_x,$data_system.start_y]
      begin
        $data_system.start_map_id=6027
        $data_system.start_x=17
        $data_system.start_y=4
        result=super
        raise "Alola: inicio nao confirmado" unless BlueAlolaSharedAndroid.where.first(3)==[6027,17,4] && $player.party.empty?
        $PokemonGlobal.blue_story_mode=:story
        $PokemonGlobal.blue_regions=BlueRegions.new_state("ALOLA")
        $PokemonGlobal.blue_campaign_mechanics=BlueCampaign.default_mechanics_for("ALOLA")
        raise "Alola: perfil inicial indisponivel" unless AlolaStarterEvent.begin_journey("ULTRA_SUN","%024x" % rand(2**96))
        BlueAlolaSharedAndroid.load_encounters_once!
        $game_player.turn_down
        result
      rescue StandardError
        BlueAlolaSharedAndroid.clear
        raise
      ensure
        $data_system.start_map_id,$data_system.start_x,$data_system.start_y=prior
      end
    end
    def load(*args,**kw)
      BlueAlolaSharedAndroid.clear
      super
    end
    def save(*args,**kw)
      return false if BlueAlolaSharedAndroid.protected?
      super
    end
    def auto_save(*args,**kw)
      return false if BlueAlolaSharedAndroid.protected?
      super
    end
  end
  def self.begin_new; @new_game=true; end
  def self.new_game?; @new_game.equal?(true); end
  module Start
    def select_and_prepare(*args,**kw)
      return super unless BlueAlolaSharedAndroid.new_game?
      pbChangePlayer(0)
      $player.name="Visitante"
      $game_player.transparent=false
      $game_player.refresh_charset
    end
  end
  module SaveFile
    def save_to_file(*args,**kw)
      raise IOError,"A previa de Alola nao grava saves." if BlueAlolaSharedAndroid.protected?
      super
    end
  end
  module EmergencySave
    def pbEmergencySave
      return false if BlueAlolaSharedAndroid.protected?
      super
    end
    private :pbEmergencySave
  end
  def self.bind_catalog!
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "Alola: artefatos incorretos" unless crypto && PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
    BlueMapIDRegionalPrologue.singleton_class.prepend(ExactAppend)
  end
  def self.bind!
    BlueRegionTravel.singleton_class.prepend(Travel)
    Game_Map.prepend(ReturnAgent)
    Game.singleton_class.prepend(NewGame)
    BlueRegionStart.singleton_class.prepend(Start)
    SaveData.singleton_class.prepend(SaveFile)
    Object.prepend(EmergencySave)
    @bound=true
  end
end
