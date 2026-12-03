# Installed only by the isolated Windows MapID recipe.
module BlueRegionTravel
  LAB_NEW_BARK = 1002
  LAB_NEW_BARK_ANCHOR = [13,35].freeze

  def self.lab_johto_walkable?(map, x, y, direction)
    map.valid?(x,y) && map.events.values.none? { |event| event.x == x && event.y == y } &&
      map.passable?(x,y,direction)
  end

  def self.lab_johto_points
    return nil unless installed?
    index = load_data("Data/MapInfos.rxdata")
    return nil unless index.is_a?(Hash) && index.size == 990 &&
      index[1000]&.name == "Goldenrod City" && index[LAB_NEW_BARK]&.name == "New Bark Town"
    path = sprintf("Data/Map%03d.rxdata", LAB_NEW_BARK)
    return nil unless pbRgssExists?(path)
    stock = load_data(path)
    return nil unless [stock.width,stock.height] == [22,48]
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
    nil
  rescue StandardError
    nil
  end

  def self.johto_installed?
    !lab_johto_points.nil?
  end
end
