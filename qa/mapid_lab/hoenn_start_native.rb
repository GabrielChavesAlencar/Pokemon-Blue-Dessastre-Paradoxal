
module BlueMapIDHoennStartQA
  def self.rejected(src, expected)
    path = "Data/map_metadata.dat"
    before = File.binread(path)
    catalog = Marshal.dump(GameData::MapMetadata::DATA)
    error = nil
    begin
      BlueMapIDCompileGeography.compile_hoenn_start(src)
    rescue RuntimeError => e
      error = e.message
    end
    raise "Hoenn opening negative control accepted: #{expected}" unless error == expected
    raise "negative control wrote metadata" unless File.binread(path) == before &&
      Marshal.dump(GameData::MapMetadata::DATA) == catalog
  end

  def self.prove(src)
    bad = "Data/blue-mapid-hoenn-negative.txt"
    raise "Hoenn negative fixture exists" if File.exist?(bad)
    raw = File.binread(src)
    begin
      [raw.sub("[2000]", "[700]").sub("[2004]", "[701]"),
       raw.sub("[2000]", "[3000]")].each do |variant|
        File.binwrite(bad, variant)
        rejected(bad, "unexpected Hoenn opening metadata")
      end
    ensure
      File.delete(bad) if File.file?(bad)
    end
    rejected(src, "occupied Hoenn opening metadata")
    before = File.binread("Data/map_metadata.dat")
    paths = %w[MapInfos.rxdata Tilesets.rxdata Map2000.rxdata Map2002.rxdata Map2003.rxdata Map2004.rxdata]
    maps = paths.to_h { |name| [name, File.binread("Data/#{name}")] }
    Game.set_up_system
    Game.start_new
    result = BlueMapIDIntegratedHoenn.prove_roundtrip
    raise "Hoenn Dive witness differs" unless result == [2002,2003,2002,10,3] &&
      File.binread("Data/map_metadata.dat") == before &&
      maps.all? { |name, original| File.binread("Data/#{name}") == original }
  end
end
