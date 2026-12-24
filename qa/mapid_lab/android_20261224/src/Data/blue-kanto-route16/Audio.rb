# Only the signed Celadon-west local route owners; no battle overrides.
module BluePocoRoute16Music
  CUES={653=>32,654=>15,655=>40}.freeze
  FILES={
    15=>"f4f69378dc1fb62498203d9c13be6f78cc4928a003de4091746249c1120fa328",
    32=>"6296ec387f4536e24b22e7480e689f0bb03981dd7b458a24c72e97c21dbde84e",
    40=>"62973dc49046110a2312cb19bf624bd64232e7caa9b7046d1d881be14b4d6965"
  }.freeze
  def self.install!(crypto)
    return false unless defined?(BlueKantoPocoRoute16) && defined?(BlueMusic) &&
                        CUES.keys.all? { |id| BlueKantoPocoRoute16.name(id) } &&
                        FILES.all? { |track,pin|
      p="Audio/BGM/Blue_Kanto_FRLG_#{track}.ogg"
      File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==pin
    }
    BlueMusic.singleton_class.prepend(Apply) unless BlueMusic.singleton_class.ancestors.include?(Apply)
    true
  end
  module Apply
    def apply_map(game_map)
      previous=super
      id=game_map && game_map.map_id
      track=BluePocoRoute16Music::CUES[id]
      if track && BlueKantoPocoRoute16.name(id) && !BlueMusic.entry("map",id)
        native=game_map.instance_variable_get(:@map)
        if native && File.file?("Audio/BGM/Blue_Kanto_FRLG_#{track}.ogg")
          native.bgm=RPG::AudioFile.new("Blue_Kanto_FRLG_#{track}",85,100)
          native.autoplay_bgm=true
        end
      end
      previous
    end
  end
end
