# Area Zero approach ambience. This does not authorize the route or any reward.
module PaldeaQAZeroFieldAudio
  MAP=8051
  TRACK="Blue_Paldea_SV2024_4_09.ogg".freeze
  SHA="a620b703b366d10dd66b34ede9fc983c2600cadebdf4b47e6985d39c807edd65".freeze

  module Engine
    def apply_map(world)
      result=super
      if world && world.map_id==MAP && BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(MAP)
        data=world.instance_variable_get(:@map)
        if data
          data.autoplay_bgm=true
          data.bgm=RPG::AudioFile.new(TRACK,80,100)
        end
      end
      result
    end
  end

  def self.bind!
    return false if @bound || !BlueKalosAndroidBoot.owned? ||
      !defined?(PaldeaIntegrated) || !defined?(BlueMusic) ||
      Paldea02::PREFIX!="Paldea02-20261219-8f61-"
    verified=PaldeaAndroidDisposableProfile.verify!("Audio/BGM/"+TRACK,SHA,BlueMapIDKalosStartSeal.crypto,35_000_000)
    return false unless verified.start_with?("OggS")
    BlueMusic.singleton_class.prepend(Engine)
    @bound=true
    Paldea02.note("PALDEA_QA_ZERO_FIELD_AUDIO_BOUND")
    true
  end
end
