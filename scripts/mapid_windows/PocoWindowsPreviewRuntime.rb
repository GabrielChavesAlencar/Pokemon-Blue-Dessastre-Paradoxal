# Scope: only the five authenticated POCO preview maps. No saves in either
# preview; never masquerade as the campaign or use stock travel transaction.
module BlueWindowsPocoPreview
  NAMES = {
    6010=>"Rota 1 (1A e 1B)",6027=>"Casa inicial de Melemele",
    7000=>"Galar - Postwick",7001=>"Galar - Wedgehurst",7011=>"Galar - Rota 1"
  }.freeze
  SPECS = {
    "ALOLA"=>{ spawn:[6027,17,4,2].freeze, arrival:[6010,42,37,2].freeze,
               seat:[42,38].freeze, name:"Agente Regional Alola".freeze }.freeze,
    "GALAR"=>{ spawn:[7000,42,16,2].freeze, arrival:[7000,42,17,8].freeze,
               seat:[42,16].freeze, name:"Agente Regional Galar".freeze }.freeze
  }.freeze
  MAP_NAMES = {
    6010=>"FRLG_Preview_Outside",6027=>"FRLG_Preview_Interior general",
    7000=>"QA_Galar_Peer_7000",7001=>"QA_Galar_Peer_7001",7011=>"QA_Galar_Peer_7011"
  }.freeze
  AGENT_ID = 9761
  DIRECTIONS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  RETURN_DIRECTIONS = {2=>8,4=>6,6=>4,8=>2}.freeze

  def self.protected?
    !!(@current || @visit || (@verified && $game_map && NAMES.key?($game_map.map_id)))
  end

  def self.new_game?(region)
    @current == region
  end

  def self.visiting?(region)
    @visit && @visit[:region] == region
  end

  def self.available?(region)
    @bound && SPECS.key?(region) && BlueRegionTravel.installed? &&
      BlueMapIDRegionalPrologue.exact_world?(load_data("Data/MapInfos.rxdata"))
  rescue StandardError
    false
  end

  def self.request(region)
    @pending = nil
    return false unless available?(region)
    @pending = region
    true
  end

  def self.take_request
    value,@pending = @pending,nil
    value
  end

  def self.reset
    @visit=nil
    @current=nil
  end

  def self.mark_fresh(region)
    @current=region
  end

  def self.scope
    @current || (@visit && @visit[:region])
  end

  def self.event_context?(interpreter)
    $game_map && $game_player && $game_temp && !$game_temp.in_battle &&
      !$game_temp.player_transferring && $scene.respond_to?(:transfer_player) &&
      interpreter && interpreter.equal?(pbMapInterpreter)
  end

  def self.admitted?(index)
    index.is_a?(Hash) && @verified && NAMES.all? { |id,name| index[id]&.name==name }
  end

  def self.point
    [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]
  end

  def self.fresh_preparation
    spec=SPECS.fetch(@current)
    raise "Prévia não autorizada" unless $player && $player.party.empty? && $game_player && $data_system
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=spec[:spawn][0,3]
    pbChangePlayer(0)
    $player.name="Visitante"
    $game_player.transparent=false
    $game_player.refresh_charset
  end

  def self.confirm_fresh
    spec=SPECS.fetch(@current)
    raise "O início da prévia não foi confirmado" unless point[0,3]==spec[:spawn][0,3] && $player.party.empty?
    $game_player.turn_down
    if @current=="ALOLA"
      $PokemonGlobal.blue_story_mode=:story
      $PokemonGlobal.blue_regions=BlueRegions.new_state("ALOLA")
      $PokemonGlobal.blue_campaign_mechanics=BlueCampaign.default_mechanics_for("ALOLA")
      raise "Alola: recibo da jornada inicial ausente" unless
        AlolaStarterEvent.begin_journey("ULTRA_SUN","%024x" % rand(2**96))
    end
  end

  def self.target?(region)
    return false unless available?(region)
    spec=SPECS.fetch(region)
    map=Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe,true)
    map.setup(spec[:arrival][0])
    xy=spec[:arrival][1,2]
    dir=spec[:arrival][3]
    seat=spec[:seat]
    return false if map.events.key?(AGENT_ID) || map.events.values.any? { |e| [xy,seat].include?([e.x,e.y]) }
    map.valid?(*xy) && map.valid?(*seat) && map.passable?(*xy,dir) && map.passable?(*seat,RETURN_DIRECTIONS.fetch(dir))
  rescue StandardError
    false
  end

  def self.move(target)
    pbFadeOutIn do
      BlueRegionTravel.move_to(target)
      raise "O embarque da prévia não chegou ao tile confirmado" unless point[0,3]==target[0,3]
    end
  end

  def self.depart(region)
    return false if protected?
    spec=SPECS.fetch(region)
    prior=point.freeze
    @visit={region:region,point:prior,player:$player,global:$PokemonGlobal}.freeze
    move(spec.fetch(:arrival))
    true
  rescue StandardError
    # A failed rollback must retain the only verified return point and keep all
    # save paths disabled until the normal Continue/new-game path takes over.
    begin
      move(prior) unless point[0,3]==prior[0,3]
      @visit=nil
    rescue StandardError
    end
    pbMessage(_INTL("Visita não concluída. Nenhuma partida foi gravada."))
    false
  end

  def self.return_to_departure(interpreter)
    session=@visit
    return false unless session && session[:player].equal?($player) &&
      session[:global].equal?($PokemonGlobal) && event_context?(interpreter)
    spec=SPECS.fetch(session[:region])
    return false unless $game_map.map_id==spec[:arrival][0]
    event=$game_map.events[AGENT_ID]
    delta=DIRECTIONS[$game_player.direction]
    return false unless event && event.name==spec[:name] && delta &&
      [$game_player.x+delta[0],$game_player.y+delta[1]]==spec[:seat] &&
      interpreter.instance_variable_get(:@event_id)==AGENT_ID
    return false unless pbConfirmMessage(_INTL("Voltar para o ponto de embarque?"))
    move(session[:point])
    @visit=nil
    true
  rescue StandardError
    pbMessage(_INTL("Retorno não concluído. Nenhuma partida foi gravada."))
    false
  end

  module Mount
    def exact_world?(index)
      extra=index.is_a?(Hash) && index.keys.any? { |k| BlueWindowsPocoPreview::NAMES.key?(k) }
      return super unless extra
      return false unless BlueWindowsPocoPreview.admitted?(index)
      super(index.reject { |k,_| BlueWindowsPocoPreview::NAMES.key?(k) })
    end
  end

  module Title
    def mapid_new_game_ready?(region)
      return super unless [:alola,:galar].include?(region)
      BlueWindowsPocoPreview.available?(region.to_s.upcase)==true
    end
    def mapid_request_new_game(region)
      return super unless [:alola,:galar].include?(region)
      BlueWindowsPocoPreview.request(region.to_s.upcase)
    end
  end

  module Fresh
    def select_and_prepare(*args,**kw)
      scope=BlueWindowsPocoPreview.scope
      return super unless scope && BlueWindowsPocoPreview.new_game?(scope)
      BlueWindowsPocoPreview.fresh_preparation
    end
  end

  module GameFence
    def start_new(*args,**kw)
      request=BlueWindowsPocoPreview.take_request
      BlueWindowsPocoPreview.reset
      return super unless request
      raise "Prévia indisponível" unless BlueWindowsPocoPreview.available?(request)
      old=[$data_system.start_map_id,$data_system.start_x,$data_system.start_y]
      BlueWindowsPocoPreview.mark_fresh(request)
      begin
        result=super
        BlueWindowsPocoPreview.confirm_fresh
        result
      ensure
        $data_system.start_map_id,$data_system.start_x,$data_system.start_y=old
        # Keep the active preview fence even if the engine raised after
        # creating the new in-memory map. Continue clears it separately.
      end
    end
    def load(*args,**kw)
      BlueWindowsPocoPreview.reset
      BlueWindowsPocoPreview.take_request
      super
    end
    def save(*args,**kw)
      return false if BlueWindowsPocoPreview.protected?
      super
    end
  end

  module AutoFence
    def auto_save(*args,**kw)
      return false if BlueWindowsPocoPreview.protected?
      super
    end
  end
  module FileFence
    def save_to_file(*args,**kw)
      raise IOError,"Esta prévia não grava partidas." if BlueWindowsPocoPreview.protected?
      super
    end
  end
  module EmergencyFence
    private
    def pbEmergencySave(*args,**kw)
      return false if BlueWindowsPocoPreview.protected?
      super
    end
  end

  module Visit
    def destination(state,key)
      return nil if BlueWindowsPocoPreview.protected?
      return super unless SPECS.key?(key)
      return nil unless state && key!=state["current"] && source_valid?(state) && BlueWindowsPocoPreview.target?(key)
      SPECS.fetch(key)[:arrival]
    end
    def travel(key,quiet=false)
      return false if BlueWindowsPocoPreview.protected?
      return super unless SPECS.key?(key)
      state=BlueRegions.snapshot
      return false unless @npc_event_context && available?(state) && at_departure_town?(state) && destination(state,key)
      return false unless pbConfirmMessage(_INTL("Visitar {1}? Volte pelo Agente Regional. Não é possível salvar durante a visita.",key.capitalize))
      BlueWindowsPocoPreview.depart(key)
    end
  end

  module AddAgent
    def setup(*args,**kw)
      result=super
      scope=BlueWindowsPocoPreview.scope
      spec=SPECS[scope]
      if spec && BlueWindowsPocoPreview.visiting?(scope) && map_id==spec[:arrival][0] && !@blue_lab_terrain_probe
        raise "O ponto do Agente Regional foi ocupado" if events.key?(AGENT_ID) ||
          events.values.any? { |e| [e.x,e.y]==spec[:seat] }
        ev=RPG::Event.new(*spec[:seat])
        ev.id=AGENT_ID
        ev.name=spec[:name]
        page=ev.pages.first
        page.graphic.character_name=BlueRegionTravel::DECADES_AGENT_GRAPHIC
        page.graphic.direction=RETURN_DIRECTIONS.fetch(spec[:arrival][3])
        page.trigger=0
        page.list=[RPG::EventCommand.new(355,0,["BlueWindowsPocoPreview.return_to_departure(self)"]),
                   RPG::EventCommand.new(0,0,[])]
        events[ev.id]=Game_Event.new(map_id,ev,self)
      end
      result
    end
  end

  def self.bind!(pin)
    return true if @bound
    path="Data/blue-windows-poco-preview-receipt.json"
    return false unless File.file?(path) && !File.symlink?(path) && BlueSinnohQA.sha256_file(path)==pin
    pins=BlueSinnohQA.parse_json(File.binread(path))
    return false unless pins.is_a?(Hash) && pins.size.between?(15,28)
    return false unless pins.all? { |f,h| f.match?(/\A(?:Data|Graphics)\/[A-Za-z0-9_. \/-]+\z/) &&
      !f.include?("..") && h.match?(/\A[0-9a-f]{64}\z/) && File.file?(f) && !File.symlink?(f) &&
      BlueSinnohQA.sha256_file(f)==h }
    index=load_data("Data/MapInfos.rxdata")
    tilesets=load_data("Data/Tilesets.rxdata")
    return false unless NAMES.all? { |id,name| index[id]&.name==name &&
      tilesets[load_data("Data/Map#{id}.rxdata").tileset_id]&.tileset_name==MAP_NAMES.fetch(id) }
    return false unless defined?(AlolaStarterEvent) && defined?(AlolaPrimaryZones) &&
      Object.private_method_defined?(:pbEmergencySave) && Game.respond_to?(:save) &&
      SaveData.respond_to?(:save_to_file)
    @verified=true
    BlueMapIDRegionalPrologue.singleton_class.prepend(Mount)
    BlueKantoTitle.singleton_class.prepend(Title)
    BlueRegionStart.singleton_class.prepend(Fresh)
    BlueRegionTravel.singleton_class.prepend(Visit)
    Game_Map.prepend(AddAgent)
    Game.singleton_class.prepend(GameFence)
    Game.singleton_class.prepend(AutoFence) if Game.respond_to?(:auto_save)
    SaveData.singleton_class.prepend(FileFence)
    Object.prepend(EmergencyFence)
    @bound=true
  rescue StandardError
    false
  end
end
