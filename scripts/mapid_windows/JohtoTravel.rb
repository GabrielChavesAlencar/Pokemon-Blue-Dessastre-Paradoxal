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
    ax, ay = LAB_NEW_BARK_ANCHOR
    # Inspect a bounded neighborhood of the source-audited street, excluding
    # authored events and requiring native passage in both directions.
    cells = ((ax-3)..(ax+3)).to_a.product(((ay-3)..(ay+3)).to_a)
    cells.sort_by! { |x,y| [(x-ax).abs + (y-ay).abs,y,x] }
    cells.each do |x,y|
      next unless lab_johto_walkable?(map,x,y,2) && lab_johto_walkable?(map,x,y+1,8) &&
        lab_johto_walkable?(map,x,y+1,2) &&
        [4,6,8].any? { |d| lab_johto_walkable?(map,x,y,d) }
      return [[LAB_NEW_BARK,x,y,2], [LAB_NEW_BARK,x,y+1,8]]
    end
    yield :no_passable_pair if block_given?
    nil
  rescue StandardError => error
    yield [error.class, error.message] if block_given?
    nil
  end

  def self.johto_installed?
    !lab_johto_points.nil?
  end
end
