# Signed test copy only. Preserve all non-target field and battle cues.
module PaldeaQANorthProvinceAudio
  TRACK={
    8024=>"Blue_Paldea_SV2024_3_06.ogg",
    8025=>"Blue_Paldea_SV2024_3_09.ogg",
    8026=>"Blue_Paldea_SV2024_3_06.ogg",
    8036=>"Blue_Paldea_SV2024_3_07.ogg",
    8040=>"Blue_Paldea_SV2024_3_06.ogg"
  }.freeze
  PINS={
    "Blue_Paldea_SV2024_3_06.ogg"=>"f5c8866b516fd70cc13c86c3a9d3b90a2658b4a686c1cd45b494b6695144aa98",
    "Blue_Paldea_SV2024_3_07.ogg"=>"9ee8c47f1106da308ca11a2a400c748d6a0350f2a097ffd173f5e37651d59dfc",
    "Blue_Paldea_SV2024_3_09.ogg"=>"e25c814124632d3e4cb8a9c12fbea0d73c2972b04eec1ee2b33f70d87f5090a0"
  }.freeze
  module Engine
    def apply_map(world)
      result=super
      return result unless world && PaldeaQANorthProvinceAudio::TRACK.key?(world.map_id) &&
        BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(world.map_id)
      data=world.instance_variable_get(:@map)
      return result unless data
      name=PaldeaQANorthProvinceAudio::TRACK.fetch(world.map_id)
      data.autoplay_bgm=true
      data.bgm=RPG::AudioFile.new(name,80,100)
      result
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    PINS.each do |name,sha|
      PaldeaAndroidDisposableProfile.verify!("Audio/BGM/"+name,sha,BlueMapIDKalosStartSeal.crypto,35_000_000)
    end
    BlueMusic.singleton_class.prepend(Engine) unless BlueMusic.singleton_class.ancestors.include?(Engine)
    Paldea02.note("PALDEA_NORTH_FIELD_AUDIO_BOUND")
    true
  end
end
PaldeaQANorthProvinceAudio.bind!
