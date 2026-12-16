# frozen_string_literal: true
# Loaded after all Windows providers, before title and save selection.
load "Data/blue-kanto-route16/Fly.rb"

module MapIDRegional
  NAMES = %w[Kanto Johto Hoenn Sinnoh Unova Kalos Alola Galar Paldea Décadas].freeze
  MACHINES = 10

  def self.owner(id)
    return nil unless id.is_a?(Integer) && @maps.key?(id)
    return "Kitakami" if [8063,8064,8065,8075].include?(id)
    NAMES[id / 1000]
  end

  def self.current
    owner($game_map&.map_id)
  end

  def self.maps
    @maps
  end

  def self.position(id)
    region = owner(id)
    seen = {}
    while region && owner(id) == region && !seen[id]
      seen[id] = true
      point = GameData::MapMetadata.try_get(id)&.town_map_position
      if point && point.length == 3
        atlas = GameData::TownMap.try_get(point[0])
        return point.dup if atlas && (point[0] == 0 ? region == "Décadas" : atlas.real_name == region)
      end
      id = @maps[id].parent_id
    end
    nil
  end

  def self.visited?(id)
    $PokemonGlobal && $PokemonGlobal.visitedMaps[id] == true
  end

  # A name or visited flag is insufficient. Match a real, enabled atlas entry.
  def self.allowed?(dest)
    return false unless dest.is_a?(Array) && [3,4].include?(dest.size)
    id,x,y,region = dest
    return false unless [id,x,y].all? { |n| n.is_a?(Integer) && n >= 0 }
    return false unless current && current == owner(id) && visited?(id)
    origin = position($game_map.map_id)
    target = position(id)
    return false unless origin && target && target.first == origin.first
    return false if region && region != origin.first
    points = GameData::TownMap.get(origin.first).point
    return false unless points.any? { |p| p[4,3] == [id,x,y] &&
      (!p[7] || (p[7] > 0 && $game_switches && $game_switches[p[7]])) }
    path = format("Data/Map%03d.rxdata",id)
    return false unless File.file?(path)
    map = load_data(path)
    x < map.width && y < map.height && !map.events.values.any? { |e| e.x == x && e.y == y }
  rescue SystemCallError, ArgumentError, TypeError
    false
  end

  def self.context
    return unless current && $game_temp && $PokemonGlobal
    state = BlueRegions.snapshot
    region = current == "Décadas" ? "DECADES" : current.upcase
    return unless state.is_a?(Hash) && state["current"] == region
    [region,$game_map.map_id,$game_temp.object_id,$PokemonGlobal.object_id,
     Marshal.dump(state.fetch("travel_history",[]))]
  end

  def self.reset
    @selection = nil
  end

  def self.select_flight(dest)
    reset
    origin = context
    return unless origin && allowed?(dest)
    @selection = [origin,dest.dup.freeze]
    dest
  end

  def self.selected?(dest)
    @selection && @selection == [context,dest] && allowed?(dest)
  end

  module Hidden
    def triggerUseMove(move,*args,&block)
      if move.to_s.upcase == "FLY" && !MapIDRegional.selected?($game_temp&.fly_destination)
        MapIDRegional.reset
        $game_temp.fly_destination = nil if $game_temp
        return false
      end
      super
    end
  end

  module Fly
    private
    def pbFlyToNewLocation(pokemon = nil, move = :FLY, &block)
      return super unless move.to_s.upcase == "FLY"
      dest = $game_temp&.fly_destination
      valid = MapIDRegional.selected?(dest)
      MapIDRegional.reset
      unless valid && [:allowed,:native].include?(BlueRegionalPolicy.field_result(:FLY,pokemon)) &&
          BlueRegionalPolicy.with_field(:FLY) { pbCanFly?(pokemon,false) }
        $game_temp.fly_destination = nil if $game_temp
        block.call if block
        return false
      end
      old = Thread.current[:mapid_flight]
      Thread.current[:mapid_flight] = [MapIDRegional.context, dest.first(3).freeze]
      $game_temp.fly_destination = dest.first(3)
      begin
        BlueRegionalPolicy.with_field(:FLY) do
          catch(:mapid_cancel_flight) { super(pokemon,:FLY,&block) }
        end
      ensure
        Thread.current[:mapid_flight] = old
      end
    end
  end

  module Transfer
    def transfer_player(*args)
      MapIDRegional.reset
      flight = Thread.current[:mapid_flight]
      if flight
        target = [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
        unless flight == [MapIDRegional.context,target] && MapIDRegional.allowed?(target)
          $game_temp.fly_destination = nil
          $game_temp.player_transferring = false
          throw :mapid_cancel_flight, false
        end
        Thread.current[:mapid_flight] = nil
      end
      origin = MapIDRegional.current
      previous = $game_system&.playing_bgm&.name
      result = super
      if origin && origin != MapIDRegional.current && previous && previous == $game_system&.playing_bgm&.name
        # A silent arrival must not retain the source region's soundtrack.
        data = $game_map.instance_variable_get(:@map)
        $game_system.bgm_stop if !data || !data.autoplay_bgm || data.bgm&.name.to_s.empty?
      end
      result
    end
  end

  module Atlas
    def canFlyOtherRegion(*); false; end
    def switchRegionMap; end
    def getAvailableRegions
      point = MapIDRegional.position($game_map.map_id)
      @avRegions = point ? [[MapIDRegional.current,point[0]]] : []
    end
    def pbGetHealingSpot(*args)
      dest = super
      MapIDRegional.allowed?(dest) ? dest : nil
    end
    def getFlyLocations
      super.select do |row|
        spot = row[:flyspot]
        MapIDRegional.allowed?([spot[:map],spot[:x],spot[:y]])
      end
    end
    def getFlyIconPositions
      @mapInfo.each_value do |value|
        value[:positions].each do |pos|
          spot = pos[:flyspot]
          next if !spot || spot.empty?
          spot[:visited] = false unless MapIDRegional.allowed?([spot[:map],spot[:x],spot[:y]])
        end
      end
      super
    end
    def pbStartScene(editor=false, fly=false)
      pos = MapIDRegional.position($game_map.map_id)
      @mapid_missing = !pos
      if @mapid_missing
        label = MapIDRegional.current
        place = MapIDRegional.maps[$game_map.map_id]&.name
        if fly
          pbMessage(_INTL("{1} — não há destinos de Fly confirmados neste mapa.",label))
        else
          visited = MapIDRegional.maps.filter_map do |id,info|
            info.name if MapIDRegional.owner(id) == label && MapIDRegional.visited?(id)
          end
          pbMessage(_INTL("{1} — {2}",label,place),visited.uniq.sort + [_INTL("Voltar")],-1)
        end
        return false
      end
      @region = pos[0]
      super
    end
    def changeRegionOnMapPosition; end
    def checkConnectedRegions; getAvailableRegions; end
    def pbMapScene(*args,&block)
      MapIDRegional.reset
      return nil if @mapid_missing
      result = super
      result ? MapIDRegional.select_flight(result) : result
    end
    def pbEndScene(*args); super unless @mapid_missing; end
  end

  module Dex
    def switchAreaRegion; end
    def refreshAreaVariables
      if $game_map.metadata && MapIDRegional.position($game_map.map_id)
        return super
      end
      @noArea = true
      @mapWidth = @sprites["areamap"].bitmap.width
      @mapHeight = @sprites["areamap"].bitmap.height
      @mapX = @mapY = @mapMaxX = @mapMaxY = 0
    end
    def pbRegionMapControls
      return super if MapIDRegional.position($game_map.map_id)
      entries = MapIDRegional.habitats(@species)
      pbMessage(MapIDRegional.current, entries + [_INTL("Voltar")], -1) unless entries.empty?
    end
    def showLocFilterMenu(*args); super if MapIDRegional.position($game_map.map_id); end
    def showEncTypeFilterMenu(*args); super if MapIDRegional.position($game_map.map_id); end
    def showChoiceFilterMenu(*args); super if MapIDRegional.position($game_map.map_id); end
    def pbStartScene(dexlist,index,region,*args)
      pos = MapIDRegional.position($game_map.map_id)
      super(dexlist,index,pos ? pos[0] : -1,*args)
    end
    def drawPageArea
      return super if MapIDRegional.position($game_map.map_id)
      @noArea = true
      # Never display Beatha underneath an uncalibrated regional habitat.
      [:areamap,:areahighlight,:areaText].each { |key| @sprites[key.to_s].visible = false if @sprites[key.to_s] }
      @sprites["background"].setBitmap(_INTL("Graphics/UI/Pokedex/bg_area"))
      @sprites["areaoverlay"].visible = false if @sprites["areaoverlay"]
      panel = @sprites["areaText"] || @sprites["overlay"]
      panel.visible = true
      bitmap = panel.bitmap
      bitmap.clear
      base = Color.new(248,248,248)
      shadow = Color.new(48,56,64)
      rows = [[MapIDRegional.current.to_s,Graphics.width/2,52,2,base,shadow]]
      names = MapIDRegional.habitats(@species)
      names = [_INTL("Nenhuma área confirmada")] if names.empty?
      names.first(8).each_with_index { |s,i| rows << [s,Graphics.width/2,96+28*i,2,base,shadow] }
      pbDrawTextPositions(bitmap,rows)
    end
  end

  def self.habitats(species)
    names = []
    GameData::Encounter.each_of_version($PokemonGlobal.encounter_version) do |enc|
      next unless owner(enc.map) == current
      next if defined?(BluePaldeaHabitat) && BluePaldeaHabitat.dex_maps.include?(enc.map)
      next if GameData::MapMetadata.try_get(enc.map)&.has_flag?("HideEncountersInPokedex")
      names << @maps[enc.map].name if enc.types.values.flatten(1).any? { |row| row[1] == species }
    end
    if defined?(BluePaldeaHabitat)
      BluePaldeaHabitat.dex_maps.each do |id|
        next unless owner(id) == current
        pools = BluePaldeaHabitat.dex_methods(id,BluePaldeaHabitat.dex_variant)
        names << @maps[id].name if pools.values.flatten(1).any? { |row| row[1] == species }
      end
    end
    names.map { |name| name.delete_suffix(" [QA]") }.uniq.sort
  end

  # A fresh adventure may start on a silent intro map. Discard any BGM
  # the previous game left on the shared game system before autoplay.
  module NewGameAudio
    def load(*args, **kwargs)
      MapIDRegional.reset
      super
    end
    def start_new(*args, **kwargs)
      MapIDRegional.reset
      $game_system.bgm_stop if $game_system && $game_system.playing_bgm
      super
    end
  end

  module Title
    def command_order(commands,show_continue)
      super.select { |entry| entry.is_a?(Integer) }
    end
  end

  module Pockets
    def bag_pocket_names
      super + ["TMs/HMs"]
    end
  end
  module FlashPocket
    def valid_item?(item)
      item && item.id == BlueAndroidKantoFlash::ITEM && item.move == :FLASH &&
        item.is_HM? && item.consumable == false && item.pocket == MACHINES
    end
  end
  module FlashLearnset
    def compatible_with_move?(move)
      if BlueAndroidKantoFlash.flash?(move) && MapIDRegional.current == "Kanto"
        return BlueAndroidKantoFlash.original?(species_data)
      end
      super
    end
  end
  module MachinePocket
    def pocket
      return MACHINES if is_machine?
      super
    end
  end
  module SavedBag
    # Old saves can query quantity before the first bag screen is opened.
    def mapid_restore_machines
      return unless @pockets && @pockets.length <= MACHINES
      migrated = Array.new(MACHINES+1) { [] }
      @pockets.each_with_index do |items,i|
        Array(items).each do |slot|
          machine = slot && GameData::Item.try_get(slot[0])
          target = machine && machine.is_machine? ? MACHINES : i
          migrated[target] << slot
        end
      end
      @last_pocket_selections = Array.new(MACHINES+1,0)
      @pockets = migrated
    end
    [:quantity,:add,:can_add?,:remove,:pockets,:last_viewed_index].each do |method|
      define_method(method) do |*args|
        mapid_restore_machines
        super(*args)
      end
    end
  end

  module BagIcon
    def pbRefresh
      super
      # Draw a disc in the extra slot without changing the nine source icons.
      @sprites["pocketicon"].x = 346
      active = @sprites["itemlist"].pocket == MACHINES
      @sprites["currentpocket"].x -= 16
      sprite = @sprites["machineDisc"] ||= BitmapSprite.new(28,28,@viewport)
      sprite.x = 480
      sprite.y = 0
      b = sprite.bitmap
      b.clear
      color = active ? Color.new(255,206,61) : Color.new(137,209,233)
      28.times do |x|
        28.times do |y|
          r = (x-14)**2 + (y-14)**2
          b.set_pixel(x,y,r >= 121 || r <= 20 ? Color.new(45,55,88) : color) if r.between?(9,156)
        end
      end
    end
  end

  module Erika
    private
    def pbGetTrainerBattleBGM(trainers,*args,**kwargs)
      list = Array(trainers)
      trainer = list.first
      if list.size == 1 && trainer.respond_to?(:trainer_type) && trainer.name == "Erika" &&
          MapIDRegional.erika?(trainer.trainer_type)
        return RPG::AudioFile.new("Kanto/1-27. Battle! (Gym Leader)",100,100)
      end
      super
    end
    def pbGetTrainerBattleBGMFromType(type,*args,**kwargs)
      return RPG::AudioFile.new("Kanto/1-27. Battle! (Gym Leader)",100,100) if MapIDRegional.erika?(type)
      super
    end
  end
  def self.erika?(type)
    type = type.id if type.respond_to?(:id)
    return false unless $game_map&.map_id == 381 && type == :BLUE_KANTO_LEADER_ERIKA
    return false if $PokemonGlobal&.respond_to?(:nextBattleBGM) && $PokemonGlobal.nextBattleBGM
    !%w[mute custom].include?(BlueMusic.entry("global","gym")&.[](1))
  end

  def self.install
    expansion = File.file?("Data/MapIDArtazon.rb")
    world_pin = expansion ? "470d7e55eadc1e250129437ca435b4a5e43b87c54389ee3f823d85fff0911247" :
                            "337e33c668c6e6e425a91e891ad7c5d76aebdcf16f45cbbe6bb9cfa55ee9fe41"
    {"MapInfos.rxdata"=>world_pin,
     "town_map.dat"=>"127a1241a85c50f2d86ce69771791bcd4f66f66d7b89ca4ba20e5205b922fd0b"}.each do |name,sha|
      raise "MapID: índice diferente #{name}" unless BlueMapIDHoennReleaseDigests.sha256(File.binread("Data/"+name)) == sha
    end
    @maps = load_data("Data/MapInfos.rxdata").freeze
    raise "MapID: região incompatível" unless @maps.size == (expansion ? 1018 : 1015) && Settings.bag_pocket_names.size == 9 &&
      Settings.get_zcrystal_pocket == 9 && BlueAndroidKantoFlash.installed?
    MapIDWestGate::IDS.each do |id|
      raise "MapID: metadata #{id}" if GameData::MapMetadata.try_get(id)
      GameData::MapMetadata.register(id:id,real_name:@maps.fetch(id).name,outdoor_map:id==653)
    end
    BlueKantoTitle.singleton_class.prepend(Title)
    Game.singleton_class.prepend(NewGameAudio)
    Settings.singleton_class.prepend(Pockets)
    GameData::Item.prepend(MachinePocket)
    BlueAndroidKantoFlash.singleton_class.prepend(FlashPocket)
    Pokemon.prepend(FlashLearnset)
    PokemonBag.prepend(SavedBag)
    PokemonBag_Scene.prepend(BagIcon)
    PokemonRegionMap_Scene.prepend(Atlas)
    PokemonPokedexInfo_Scene.prepend(Dex)
    HiddenMoveHandlers.singleton_class.prepend(Hidden)
    Object.prepend(Fly)
    Object.prepend(Erika)
    Scene_Map.prepend(Transfer)
  end
end
MapIDRegional.install
