# Native all-map proof in the same Windows process as the Gate A crossings.
module BlueMapIDIntegratedLoads
  def self.run
    index = File.binread("Data/blue-mapid-ib03-index.txt").split(",").map { |n| Integer(n,10) }
    raise "wrong combined index" unless index.size == 990 && index.uniq.sort == index &&
      load_data("Data/MapInfos.rxdata").keys.sort == index

    # Johto created its own visible spritesets; release those before visiting
    # map objects without a player path or initialized renderer per map.
    $scene.disposeSpritesets if $scene.respond_to?(:disposeSpritesets)
    new_terrain = (2000..2210).to_a + (3000..3143).to_a + (5000..5164).to_a
    index.map do |id|
      begin
        raw=load_data(sprintf("Data/Map%03d.rxdata",id))
        tiles=$data_tilesets.fetch(raw.tileset_id)
        raise "no native palette" unless tiles
        if new_terrain.include?(id)
          raise "terrain gained events/encounters" unless raw.events.empty? && raw.encounter_list.empty?
        end
        $map_factory.setup(id)
        map=$game_map
        raise "native identity differs" unless map.map_id==id &&
          [map.width,map.height]==[raw.width,raw.height] && map.tileset_name==tiles.tileset_name
        id
      rescue Exception => e
        raise "native setup of #{id}: #{e.full_message}"
      end
    end
  end
end
