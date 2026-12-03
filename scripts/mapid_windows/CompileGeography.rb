# Windows MapID Lab runtime preparation. Loaded only during build-time compilation.
# Keep playthrough probes, test parties and synthetic saves out of this file.
module BlueMapIDCompileGeography
  def self.need(ok,message)
    raise message unless ok
  end

  def self.compile_johto(src)
    ids=(1000..1073).to_a
    data="Data/map_connections.dat"
    before=load_data(data)
    sides={"North"=>"N","South"=>"S","East"=>"E","West"=>"W"}
    expected=File.readlines(src,chomp:true).map do |line|
      a,sa,x,b,sb,y=line.split(",",-1)
      [Integer(a),sides.fetch(sa),Integer(x),Integer(b),sides.fetch(sb),Integer(y)]
    end
    need(expected.size==42 && expected.uniq==expected &&
         expected.all? { |r| ids.include?(r[0]) && ids.include?(r[3]) } &&
         expected.include?([1001,"N",0,1000,"S",0]),"audited Johto graph mismatch")
    need(before.is_a?(Array) && (before.flat_map { |r| r.values_at(0,3) } & ids).empty?,
         "native Kanto/base graph overlaps Johto")
    Compiler.send(:compile_connections,src)
    actual=load_data(data)
    need(actual==expected,"compiled native Johto graph mismatch")
    save_data(before+actual,data)
    need(load_data(data)==before+expected,"combined native graph mismatch")
    MapFactoryHelper.clear
    expected.size
  end

  def self.compile_hoenn(src)
    original=GameData::MapMetadata::DATA.dup
    need(!original.key?(2002) && !original.key?(2003) &&
         original.values.none? { |record| record.dive_map_id==2003 },"existing Dive destination would collide")
    Compiler.send(:compile_map_metadata,src)
    compiled=GameData::MapMetadata::DATA.dup
    need(compiled.keys.sort==[2002,2003] && compiled.fetch(2002).dive_map_id==2003 &&
         compiled.fetch(2003).dive_map_id.nil?,"native compiler read a different Dive link")
    GameData::MapMetadata::DATA.replace(original.merge(compiled))
    GameData::MapMetadata.save
    GameData::MapMetadata.load
    need(GameData::MapMetadata::DATA.keys.sort==(original.keys+[2002,2003]).sort &&
         original.all? { |id,rec| Marshal.dump(GameData::MapMetadata.get(id))==Marshal.dump(rec) },
         "prior native map metadata changed")
    compiled.size
  end

  HOENN_START_PBS = <<~PBS.freeze
    [2000]
    Name = Vila Littleroot
    Outdoor = true
    SnapEdges = true
    [2004]
    Name = Casa do jogador
  PBS

  def self.compile_hoenn_start(src)
    need(File.binread(src) == HOENN_START_PBS, "unexpected Hoenn opening metadata")
    ids = [2000, 2004]
    index = load_data("Data/MapInfos.rxdata")
    catalog = GameData::MapMetadata::DATA
    need(ids.all? { |id| index.key?(id) && File.file?("Data/Map#{id}.rxdata") },
         "missing Hoenn opening map")
    need((catalog.keys & ids).empty?, "occupied Hoenn opening metadata")
    original = catalog.dup
    baseline = original.transform_values { |record| Marshal.dump(record) }
    path = "Data/map_metadata.dat"
    before = File.binread(path)
    begin
      Compiler.send(:compile_map_metadata, src)
      projected = catalog.dup
      need(projected.keys.sort == ids, "compiled Hoenn opening IDs differ")
      town, room = projected.values_at(*ids)
      need(town.real_name == "Vila Littleroot" && town.outdoor_map == true && town.snap_edges == true &&
           room.real_name == "Casa do jogador" && !room.outdoor_map && !room.snap_edges &&
           [town,room].all? { |row| row.town_map_position.nil? && row.dive_map_id.nil? },
           "compiled Hoenn opening fields differ")
      catalog.replace(original.merge(projected))
      GameData::MapMetadata.save
      GameData::MapMetadata.load
      catalog = GameData::MapMetadata::DATA
      need(catalog.keys.sort == (baseline.keys + ids).sort &&
           baseline.all? { |id, raw| Marshal.dump(catalog.fetch(id)) == raw } &&
           projected.all? { |id, record| Marshal.dump(catalog.fetch(id)) == Marshal.dump(record) },
           "Hoenn opening merge changed another record or failed to roundtrip")
    rescue StandardError
      GameData::MapMetadata::DATA.replace(original)
      File.binwrite(path, before)
      raise
    end
    ids.size
  end

  def self.compile_unova(src)
    existing=GameData::Encounter::DATA.dup
    need(!existing.key?(:"4004_0"),"Unova opening would overwrite stock encounters")
    Compiler.send(:compile_encounters,src)
    new_data=GameData::Encounter::DATA.dup
    need(new_data.keys==[:"4004_0"] && GameData::Encounter.get(4004,0),
               "Unova encounter compiler used the wrong scope")
    GameData::Encounter::DATA.replace(existing.merge(new_data))
    GameData::Encounter.save
    GameData::Encounter.load
    need(GameData::Encounter::DATA.keys.sort_by(&:to_s)==(existing.keys+[:"4004_0"]).sort_by(&:to_s) &&
         existing.all? { |id, rec| Marshal.dump(GameData::Encounter::DATA.fetch(id))==Marshal.dump(rec) },
         "another region's encounters changed")
    new_data.size
  end

  def self.mount_kalos(overlay)
    ids = (5000..5010).to_a
    cfg = load_data("#{overlay}/config.dat")
    need(cfg.fetch("ids") == ids, "wrong Kalos opening IDs")
    original_index = File.binread("Data/MapInfos.rxdata")
    original_palette = File.binread("Data/Tilesets.rxdata")
    ids.each do |id|
      name = "Map#{id}.rxdata"
      target = "Data/#{name}"
      need(load_data(target).events.empty?, "Kalos map already has events: #{id}")
      File.binwrite(target, File.binread("#{overlay}/#{name}"))
    end
    need(File.binread("Data/MapInfos.rxdata") == original_index &&
               File.binread("Data/Tilesets.rxdata") == original_palette, "Kalos rewrote shared tables")
    edges = cfg.fetch("doors").to_h { |door| [door.values_at("source", "destination"), door] }
    journey = cfg.fetch("journey")
    need(edges.size == 20 && journey.size == 21 && journey.uniq.sort == ids &&
               journey.first == 5000 && journey.last == 5000, "wrong Kalos route")
    cfg
  end
end
