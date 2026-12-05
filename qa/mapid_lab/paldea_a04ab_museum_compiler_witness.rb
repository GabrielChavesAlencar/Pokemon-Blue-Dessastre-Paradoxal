# A04ab hosted QA only: witness the existing Compiler::MapData#saveMap.
# Does not modify a map, compiler inputs, scene state, or save data.
module PaldeaA04abMuseumCompilerWitness
  MAP_ID=300
  WITNESS="academy-museum-precompile-witness.bin"

  def saveMap(mapID)
    return super unless mapID==MAP_ID
    source=caller_locations(1,1).first
    raise "Map300 save did not come from compile_trainer_events" unless
      source && source.base_label=="compile_trainer_events"
    profile,nonce=PaldeaA04abMuseumCompilerWitness.profile
    expected=File.realpath("Data/Map300.rxdata")
    actual=File.realpath(mapFilename(mapID))
    raise "Map300 compiler changed its target path" unless actual.casecmp?(expected)
    result=super
    size=File.size(expected)
    raise "Map300 compiler result size is invalid" unless (1..31_999_900).cover?(size)
    witness=File.join(profile,WITNESS)
    File.open(witness,File::WRONLY | File::CREAT | File::EXCL | File::BINARY) do |fh|
      fh.write(nonce+"\n")
      fh.write(File.binread(expected))
    end
    result
  end

  def self.profile
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE"))
    nonce=ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    raise "Museum compiler witness is not in the disposable Academy precompile" unless
      ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY")=="1" &&
      ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE")=="prepare" &&
      File.basename(profile).casecmp?("blue-paldea-nemona-fight-profile") &&
      File.dirname(saves).casecmp?(profile) && Dir.empty?(saves) &&
      nonce.match?(/\A[0-9a-f]{24}\z/) && !File.exist?("Data/Map8031.rxdata")
    [profile,nonce]
  end
end

PaldeaA04abMuseumCompilerWitness.profile
compiler_save=Compiler::MapData.instance_method(:saveMap).source_location
compiler_run=Compiler.method(:compile_trainer_events).source_location
raise "Map300 compiler functions are not the exact Decades section" unless
  compiler_save && compiler_run && compiler_save[0]==compiler_run[0] &&
  compiler_run[1]-compiler_save[1]==1256
Compiler::MapData.prepend(PaldeaA04abMuseumCompilerWitness)
