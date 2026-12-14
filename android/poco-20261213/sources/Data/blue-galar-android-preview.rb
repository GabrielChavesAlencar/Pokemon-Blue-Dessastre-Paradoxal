module BlueGalarAndroidPreview
  IDS = [7000,7011,7001].freeze
  NAMES = {7000=>"Galar - Postwick",7011=>"Galar - Rota 1",7001=>"Galar - Wedgehurst"}.freeze
  DIGESTS = {
    "Data/Map7000.rxdata"=>"5de67e4424cf4112bad420192c57ce5fef5f1bc010974d2e8003b3dff42336c6",
    "Graphics/Tilesets/QA_Galar_Peer_7000.png"=>"31862a7b0aab038f4688ba2c1b8451b118db495b28a635a2fedc8c8d8cbca341",
    "Data/Map7011.rxdata"=>"c03c25d19c7480e47b2ed4b10281640c23a1c74620dbc57288c5ad72743d25a1",
    "Graphics/Tilesets/QA_Galar_Peer_7011.png"=>"722674c93a6b0072d7719325ba3a085ed34a82bade714c630bbf6222706d3318",
    "Data/Map7001.rxdata"=>"864dada275f8858078ac29796b66c4183b761a8760ee6ab472ede576e96e959d",
    "Graphics/Tilesets/QA_Galar_Peer_7001.png"=>"748dd676f7f717186451ff3d93f5652ee22f3469efd59c10f6ec78693821853f",
    "Data/MapInfos.rxdata"=>"2a45c6a97fb8fd43e3d94fbfe045ce7c9fcbd30632f96f8892405774c0f788cb",
    "Data/Tilesets.rxdata"=>"b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569",
    "Data/map_connections.dat"=>"dcbba4f59334f24985ce06c3315389c216feb1d03866c2d4c092765193889b70",
  }.freeze
  def self.bound?; @bound.equal?(true); end
  def self.initialized?
    @active.equal?(true)
  end
  def self.request!
    return false unless @bound && BlueKalosAndroidBoot.owned?
    @pending = true
  end
  def self.consume!
    result = @pending.equal?(true)
    @pending = false
    result
  end
  def self.active=(v)
    @active = v
  end
  module ExactAppend
    def exact_world?(idx)
      return super unless idx.is_a?(Hash) && idx.size == 994
      return false unless NAMES.all? { |id,name| idx[id]&.name == name }
      super(idx.reject { |id,_| IDS.include?(id) })
    end
  end
  module SaveFence
    def save(*args,**kw)
      return false if BlueGalarAndroidPreview.initialized?
      super
    end
    def start_new(*args,**kw)
      BlueGalarAndroidPreview.active = BlueGalarAndroidPreview.consume!
      return super unless BlueGalarAndroidPreview.initialized?
      prior = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
      begin
        $data_system.start_map_id = 7000
        $data_system.start_x = 42
        $data_system.start_y = 16
        result = super
        raise "Galar preview spawn unavailable" unless $game_map&.map_id == 7000 &&
          [$game_player.x,$game_player.y] == [42,16]
        $game_player.turn_down
        File.binwrite("Data/blue-galar-android-preview-start.txt","7000,42,16\n")
        result
      ensure
        $data_system.start_map_id, $data_system.start_x, $data_system.start_y = prior
      end
    end
    def load(*args,**kw)
      BlueGalarAndroidPreview.active = false
      super
    end
  end
  module RegionFence
    def select_and_prepare(*args,**kw)
      return super unless BlueGalarAndroidPreview.initialized?
      pbChangePlayer(0)
      $player.name = "Visitante"
      $game_player.transparent = false
      $game_player.refresh_charset
    end
  end
  module NoPreviewSave
    def save_to_file(*args,**kw)
      raise IOError, "A previa de Galar nao grava saves." if BlueGalarAndroidPreview.initialized?
      super
    end
  end
  def self.bind!
    digest=BlueMapIDKalosStartSeal.crypto
    raise "Galar assets differ from the approved candidate" unless digest && DIGESTS.all? { |path,sha|
      File.file?(path) && !File.symlink?(path) && digest.sha256(File.binread(path)) == sha }
    BlueMapIDRegionalPrologue.singleton_class.prepend(ExactAppend)
    BlueAlolaSharedAndroid.bind_catalog!
    raise "Galar runtime registry differs" unless BlueMapIDRegionalPrologue.exact_world?(load_data("Data/MapInfos.rxdata"))
    BlueRegionStart.singleton_class.prepend(RegionFence)
    Game.singleton_class.prepend(SaveFence)
    SaveData.singleton_class.prepend(NoPreviewSave)
    @bound = true
  end
end

module BlueGalarAndroidVisit
  ARRIVAL = [7000, 42, 17, 8].freeze
  AGENT = [42, 16].freeze
  AGENT_NAME = "Agente Regional Galar".freeze
  def self.active?
    !@return_point.nil?
  end
  def self.clear
    @return_point = nil
  end
  def self.target?
    return false unless BlueKalosAndroidBoot.owned? && BlueGalarAndroidPreview.bound?
    return @target_ok unless @target_ok.nil?
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(ARRIVAL[0])
    @target_ok = map.events.empty? && map.valid?(*AGENT) &&
      map.valid?(*ARRIVAL[1,2]) && map.passable?(*ARRIVAL[1,2], 8) &&
      map.passable?(*AGENT, 2)
  rescue StandardError
    false
  end
  def self.witness(point)
    raise "Destino da visita nao confirmado" unless
      [$game_map.map_id, $game_player.x, $game_player.y] == point.first(3)
  end
  def self.depart
    before = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
    @return_point = before.freeze
    begin
      pbFadeOutIn { BlueRegionTravel.move_to(ARRIVAL); witness(ARRIVAL) }
      true
    rescue StandardError
      begin
        unless [$game_map.map_id, $game_player.x, $game_player.y] == before.first(3)
          pbFadeOutIn { BlueRegionTravel.move_to(before); witness(before) }
        end
        clear
      rescue StandardError
        # Keep the recovery point and save protection if rollback fails.
      end
      pbMessage(_INTL("Nao foi possivel viajar para Galar. Seu save nao foi alterado."))
      false
    end
  end
  def self.return_from_agent(interpreter)
    return false unless active? && $game_map&.map_id == ARRIVAL[0] &&
      $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
      interpreter && $scene.respond_to?(:transfer_player)
    event = $game_map.events.values.find { |e| e.name == AGENT_NAME }
    return false unless event && [$game_player.x,$game_player.y,$game_player.direction] == ARRIVAL[1,3] &&
      interpreter.equal?(pbMapInterpreter) &&
      interpreter.instance_variable_get(:@event_id) == event.id
    return false unless pbConfirmMessage(_INTL("Voltar para onde voce embarcou?"))
    point = @return_point
    pbFadeOutIn { BlueRegionTravel.move_to(point); witness(point) }
    clear
    true
  rescue StandardError
    pbMessage(_INTL("Retorno indisponivel. Seu save anterior permanece intacto."))
    false
  end
  module AgentVisit
    def destination(state,key)
      return nil if BlueGalarAndroidVisit.active?
      if key == "GALAR" && state && source_valid?(state) && BlueGalarAndroidVisit.target?
        return ARRIVAL
      end
      super
    end
    def travel(key,quiet=false)
      return super unless key == "GALAR"
      state = BlueRegions.snapshot
      return false unless @npc_event_context && available?(state) && at_departure_town?(state) &&
        destination(state,key) == ARRIVAL
      return false unless pbConfirmMessage(_INTL("Visitar Galar? Voce pode explorar e retornar pelo agente de Postwick. Nao e possivel salvar durante a visita."))
      BlueGalarAndroidVisit.depart
    end
  end
  module AddReturnAgent
    def setup(map_id,*args,**kwargs)
      result = super
      if map_id == ARRIVAL[0] && BlueGalarAndroidVisit.active? &&
         !instance_variable_get(:@blue_lab_terrain_probe)
        raise "Posicao do agente de Galar ocupada" unless events.empty? && valid?(*AGENT)
        event = RPG::Event.new(*AGENT)
        event.id = 1
        event.name = AGENT_NAME
        page = event.pages.first
        page.graphic.character_name = BlueRegionTravel::DECADES_AGENT_GRAPHIC
        page.graphic.direction = 2
        page.trigger = 0
        page.list = [RPG::EventCommand.new(355,0,["BlueGalarAndroidVisit.return_from_agent(self)"]),
                     RPG::EventCommand.new(0,0,[])]
        events[event.id] = Game_Event.new(map_id,event,self)
      end
      result
    end
  end
  module GameFence
    def start_new(*args,**kwargs)
      BlueGalarAndroidVisit.clear
      super
    end
    def load(*args,**kwargs)
      BlueGalarAndroidVisit.clear
      super
    end
    def save(*args,**kwargs)
      return false if BlueGalarAndroidVisit.active?
      super
    end
  end
  module FileFence
    def save_to_file(*args,**kwargs)
      raise IOError, "Salve depois de voltar de Galar." if BlueGalarAndroidVisit.active?
      super
    end
  end
  module EmergencyFence
    def pbEmergencySave
      return false if BlueGalarAndroidVisit.active? || BlueGalarAndroidPreview.initialized?
      super
    end
    private :pbEmergencySave
  end
  module AutoFence
    def auto_save
      return false if BlueGalarAndroidVisit.active? || BlueGalarAndroidPreview.initialized?
      super
    end
  end
  def self.bind!
    BlueRegionTravel.singleton_class.prepend(AgentVisit)
    Game_Map.prepend(AddReturnAgent)
    Game.singleton_class.prepend(GameFence)
    SaveData.singleton_class.prepend(FileFence)
    Game.singleton_class.prepend(AutoFence)
    Object.prepend(EmergencyFence)
  end
end
