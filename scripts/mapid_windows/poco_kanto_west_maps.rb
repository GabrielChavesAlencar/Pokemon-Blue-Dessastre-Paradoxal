# Compile the authenticated POCO west/south map delta into a staged Windows game.
# Call from the native builder only after supplying the hashed, inert source files
# and proving Windows row/atlas compatibility for the exact used tiles.
module BlueWindowsKantoWestMaps
  SEED_IDS = [352,365,369].freeze
  NEW_IDS = [650,651,652].freeze
  ADD_EVENTS = {
    352=>[],
    365=>[1,2,3,6,7,8,9,10,11,12,14,15,16,17,18,19,20,21],
    369=>[4]
  }.freeze
  DIMENSIONS = {
    352=>[30,20,40],365=>[68,46,28],369=>[20,49,28],
    650=>[30,119,28],651=>[33,15,29],652=>[20,15,29]
  }.freeze
  SOUTH = [352,"S",0,650,"N",0].freeze

  def self.need(ok, message)
    raise "Windows west Kanto: #{message}" unless ok
  end

  def self.map_name(id)
    "Map%03d.rxdata" % id
  end

  def self.checked_source(root, file, sha, digest)
    path = File.join(root, file)
    need(File.file?(path) && !File.symlink?(path) &&
         digest.call(File.binread(path)) == sha, "invalid donor #{file}")
    load_data(path)
  end

  def self.signature(event)
    [event.id,event.x,event.y,event.name]
  end

  def self.prepare(donor_root, hashes, digest, prove_tiles)
    need(hashes.keys.sort == (SEED_IDS+NEW_IDS).sort, "unexpected source IDs")
    donors = hashes.to_h do |id, hash|
      r = checked_source(donor_root,map_name(id),hash,digest)
      need([r.width,r.height,r.tileset_id] == DIMENSIONS.fetch(id), "donor #{id} changed")
      need(r.events.all? { |key,e| e.id == key && e.x.between?(0,r.width-1) &&
                           e.y.between?(0,r.height-1) }, "invalid event anchor #{id}")
      need(prove_tiles.call(id, r) == true, "unproven Windows tile closure #{id}")
      [id,r]
    end

    index = load_data("Data/MapInfos.rxdata")
    graph = load_data("Data/map_connections.dat")
    need(NEW_IDS.none? { |id| index.key?(id) || File.exist?("Data/#{map_name(id)}") },
         "extension IDs already allocated")
    need(graph.is_a?(Array) && graph.all? { |row| row.is_a?(Array) && row.size == 6 } &&
         graph.none? { |row| (row.values_at(0,3) & NEW_IDS).any? } &&
         graph.any? { |row| row.values_at(0,3).sort == [348,352] },
         "unaligned Lavender connection baseline")

    merged = SEED_IDS.to_h do |id|
      current = load_data("Data/#{map_name(id)}")
      source = donors.fetch(id)
      need(index.key?(id) && [current.width,current.height,current.tileset_id] == DIMENSIONS.fetch(id) &&
           Marshal.dump(current.data) == Marshal.dump(source.data), "Windows geometry changed #{id}")
      need((source.events.keys-current.events.keys).sort == ADD_EVENTS.fetch(id),
           "unexpected new event IDs #{id}")
      need(current.events.all? { |k,v| source.events.key?(k) &&
           signature(source.events.fetch(k)) == signature(v) }, "legacy event anchors changed #{id}")
      ADD_EVENTS.fetch(id).each { |key| current.events[key] = source.events.fetch(key) }
      [id,current]
    end
    { patched: merged.reject { |id,_| ADD_EVENTS.fetch(id).empty? },
      added: NEW_IDS.to_h { |id| [id,donors.fetch(id)] },
      index: index, graph: graph, connection: SOUTH.dup }
  end
end
