# Installed only by the isolated Windows MapID recipe.
module BlueRegionTravel
  LAB_NEW_BARK = 1002
  LAB_NEW_BARK_ANCHOR = [13,35].freeze

  def self.lab_johto_walkable?(map, x, y, direction)
    map.valid?(x,y) && map.events.values.none? { |event| event.x == x && event.y == y } &&
      map.passable?(x,y,direction)
  end

  def self.lab_johto_points
    unless installed?
      yield :installation if block_given?
      return nil
    end
    index = load_data("Data/MapInfos.rxdata")
    unless index.is_a?(Hash) && index.size == 990 &&
           index[1000]&.name == "BlueLab_johto_Goldenrod City" &&
           index[LAB_NEW_BARK]&.name == "BlueLab_johto_New Bark Town"
      yield :index if block_given?
      return nil
    end
    path = sprintf("Data/Map%03d.rxdata", LAB_NEW_BARK)
    unless pbRgssExists?(path)
      yield :map_file if block_given?
      return nil
    end
    stock = load_data(path)
    unless [stock.width,stock.height] == [22,48]
      yield [:dimensions, stock.width, stock.height] if block_given?
      return nil
    end
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(LAB_NEW_BARK)
    pair = lab_terrain_pair(map, *LAB_NEW_BARK_ANCHOR, 3)
    return pair if pair
    yield :no_passable_pair if block_given?
    nil
  rescue StandardError => error
    yield [error.class, error.message] if block_given?
    nil
  end

  def self.lab_terrain_pair(map, ax, ay, radius, protected_cells = [])
    # Inspect a bounded neighborhood of the source-audited street, excluding
    # authored events and requiring native passage in both directions.
    cells = ((ax-radius)..(ax+radius)).to_a.product(((ay-radius)..(ay+radius)).to_a)
    cells.sort_by! { |x,y| [(x-ax).abs + (y-ay).abs,y,x] }
    cells.each do |x,y|
      next if protected_cells.include?([x,y]) || protected_cells.include?([x,y+1])
      next unless lab_johto_walkable?(map,x,y,2) && lab_johto_walkable?(map,x,y+1,8) &&
        lab_johto_walkable?(map,x,y+1,2) &&
        [4,6,8].any? { |d| lab_johto_walkable?(map,x,y,d) }
      return [[map.map_id,x,y,2], [map.map_id,x,y+1,8]]
    end
    nil
  end

  def self.lab_hoenn_points
    return nil unless installed?
    index = load_data("Data/MapInfos.rxdata")
    return nil unless index.is_a?(Hash) && index.size == 990 &&
                      index[2000]&.name == LAB_LITTLEROOT_NAME
    path = "Data/Map2000.rxdata"
    return nil unless pbRgssExists?(path)
    raw = load_data(path)
    return nil unless [raw.width,raw.height] == LAB_LITTLEROOT_SIZE
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(2000)
    lab_terrain_pair(map, raw.width / 2, raw.height / 2, 8)
  rescue StandardError
    nil
  end

  def self.hoenn_town_point
    lab_hoenn_points&.first
  end

  def self.sinnoh_points
    return nil unless installed?
    index = load_data("Data/MapInfos.rxdata")
    return nil unless index.is_a?(Hash) && index.size == 990 &&
                      index[3002]&.name == LAB_TWINLEAF_NAME
    path = "Data/Map3002.rxdata"
    return nil unless pbRgssExists?(path)
    raw = load_data(path)
    return nil unless [raw.width,raw.height] == LAB_TWINLEAF_SIZE
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(3002)
    lab_terrain_pair(map, raw.width / 2, raw.height / 2, 8)
  rescue StandardError
    nil
  end

  def self.unova_points
    return nil unless installed?
    index = load_data("Data/MapInfos.rxdata")
    metadata = GameData::MapMetadata::DATA[4002]
    return nil unless index.is_a?(Hash) && index.size == 990 &&
                      index[4002]&.name == LAB_NUVEMA_NAME &&
                      metadata && metadata.outdoor_map && metadata.real_name == "Nuvema Town"
    path = "Data/Map4002.rxdata"
    return nil unless pbRgssExists?(path)
    raw = load_data(path)
    return nil unless [raw.width,raw.height] == [30,23]
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(4002)
    lab_terrain_pair(map,10,13,1) || lab_terrain_pair(map,25,15,1)
  rescue StandardError
    nil
  end

  def self.attach_unova_agent(map)
    point = unova_points&.last
    return unless point && map.map_id == point[0] && map.events.is_a?(Hash)
    x, y = point[1,2]
    name = "Agente Regional Unova"
    return if map.events.values.any? { |event| event.name == name }
    return unless lab_johto_walkable?(map,x,y,point[3])
    event = RPG::Event.new(x,y)
    event.id = (map.events.keys.max || 0) + 1
    event.name = name
    page = event.pages.first
    page.graphic.character_name = DECADES_AGENT_GRAPHIC
    page.graphic.direction = point[3]
    page.trigger = 0
    page.list = [RPG::EventCommand.new(355,0,["BlueRegionTravel.agent(true)"]),
                 RPG::EventCommand.new(0,0,[])]
    map.events[event.id] = Game_Event.new(map.map_id,event,map)
  end

  def self.kalos_points
    return nil unless installed?
    index = load_data("Data/MapInfos.rxdata")
    return nil unless index.is_a?(Hash) && index.size == 990 && index[5002]&.name == LAB_VANIVILLE_NAME
    paths = (5000..5010).map { |id| "Data/Map#{id}.rxdata" }
    return nil unless paths.all? { |path| pbRgssExists?(path) }
    maps = paths.map { |path| load_data(path) }
    return nil unless [maps[2].width,maps[2].height] == [19,14]
    # Keep arrival tiles from the authored door overlay free as well as event squares.
    entrances = maps.flat_map do |source|
      source.events.values.flat_map do |event|
        event.pages.flat_map(&:list).filter_map do |command|
          args = command.parameters
          args[2,2] if command.code == 201 && args[0,2] == [0,5002]
        end
      end
    end
    return nil if entrances.empty?
    map = Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe, true)
    map.setup(5002)
    lab_terrain_pair(map,9,7,4,entrances)
  rescue StandardError
    nil
  end

  def self.attach_kalos_agent(map)
    point = kalos_points&.last
    return unless point && map.map_id == point[0] && map.events.is_a?(Hash)
    x, y = point[1,2]
    name = "Agente Regional Kalos"
    return if map.events.values.any? { |event| event.name == name }
    return unless lab_johto_walkable?(map,x,y,point[3])
    event = RPG::Event.new(x,y)
    event.id = (map.events.keys.max || 0) + 1
    event.name = name
    page = event.pages.first
    page.graphic.character_name = DECADES_AGENT_GRAPHIC
    page.graphic.direction = point[3]
    page.trigger = 0
    page.list = [RPG::EventCommand.new(355,0,["BlueRegionTravel.agent(true)"]),
                 RPG::EventCommand.new(0,0,[])]
    map.events[event.id] = Game_Event.new(map.map_id,event,map)
  end

  def self.johto_installed?
    !lab_johto_points.nil?
  end
end
