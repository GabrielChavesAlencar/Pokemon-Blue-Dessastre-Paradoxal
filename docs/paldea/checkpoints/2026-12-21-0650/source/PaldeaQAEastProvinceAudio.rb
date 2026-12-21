# Signed test copy only. Preserve all non-target field and battle cues.
module PaldeaQAEastProvinceAudio
  TRACK={
    8008=>"Blue_Paldea_Artazon.ogg",
    8021=>"Blue_Paldea_SV2024_2_30.ogg",
    8022=>"Blue_Paldea_SV2024_2_30.ogg",
    8023=>"Blue_Paldea_SV2024_2_29.ogg"
  }.freeze
  PINS={
    "Blue_Paldea_Artazon.ogg"=>"940d0d5ab645d198e2abbc45ead46e1749c622064ce17a839851cfce8d680c0b",
    "Blue_Paldea_SV2024_2_29.ogg"=>"cda84cb74284b6e188320fa66dadd4696960b8c89c6f73065227d7c80b56b278",
    "Blue_Paldea_SV2024_2_30.ogg"=>"d2ad4c55444d0860850127d146b67860bad6c0bf3123bc4baf099f950b3bb469"
  }.freeze
  module Engine
    def apply_map(world)
      result=super
      return result unless world && PaldeaQAEastProvinceAudio::TRACK.key?(world.map_id) &&
        BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(world.map_id)
      data=world.instance_variable_get(:@map)
      return result unless data
      name=PaldeaQAEastProvinceAudio::TRACK.fetch(world.map_id)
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
    Paldea02.note("PALDEA_EAST_FIELD_AUDIO_BOUND")
    true
  end
end
PaldeaQAEastProvinceAudio.bind!
