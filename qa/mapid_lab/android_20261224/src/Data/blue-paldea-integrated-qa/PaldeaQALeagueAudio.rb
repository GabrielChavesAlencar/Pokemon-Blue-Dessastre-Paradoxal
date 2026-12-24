# QA: original League cues; no save, progression, species, or opponent edits.
module PaldeaQALeagueAudio
  PATHS={
    interview:["BGM","Blue_Paldea_SV2024_3_12.ogg","1a28c00d9a531bac9afa8895a60b985650628d801a3b69ac7bce6069e33bfbfc"],
    passed:["ME","Blue_Paldea_SV2024_3_13.ogg","098a86005e72774a82a3a9da968f4d0c80ddb32943b31b9ad121938e6a4bdbb3"],
    field:["BGM","Blue_Paldea_SV2024_3_14.ogg","5292dd7233ab054fc7e9448cf6b39c91aa3dba0cf1c3b8081dcb9f87e66920a8"],
    battle:["BGM","Blue_Paldea_SV2024_3_15.ogg","7e4d54b159092c0800ad3a640f15fc25a9d4fe1f22d035370d5697d411588aaa"]
  }.transform_values(&:freeze).freeze
  ROLES={rika:[108,1].freeze,poppy:[111,2].freeze,larry:[114,3].freeze,hassel:[117,4].freeze}.freeze
  MAP=8033

  def self.live?(map)
    @bound && BlueKalosAndroidBoot.owned? && map && map.map_id==MAP && PaldeaIntegrated.approved?(MAP)
  end
  def self.track(key)
    PATHS.fetch(key)[1]
  end

  module MapAudio
    def apply_map(world)
      result=super
      if PaldeaQALeagueAudio.live?(world)
        data=world.instance_variable_get(:@map)
        if data
          data.autoplay_bgm=true
          data.bgm=RPG::AudioFile.new(PaldeaQALeagueAudio.track(:field),80,100)
        end
      end
      result
    end
  end
  module League
    def ask
      map=$game_map
      return super unless PaldeaQALeagueAudio.live?(map) && $game_system && $game_player &&
        [$game_player.x,$game_player.y,$game_player.direction]==[77,13,8] &&
        PaldeaVictoryRoad.stage($PokemonGlobal)==0
      previous=$game_system.getPlayingBGM
      begin
        pbBGMPlay(PaldeaQALeagueAudio.track(:interview))
        super
      ensure
        if $game_map.equal?(map)
          previous ? pbBGMPlay(previous) : pbBGMStop
        end
      end
    end

    def assess(**args)
      result=super
      if result==:passed && args[:map].equal?($game_map) && PaldeaQALeagueAudio.live?($game_map)
        pbMEPlay(PaldeaQALeagueAudio.track(:passed))
      end
      result
    end

    def native(role,name,team,gender)
      state=$PokemonGlobal
      row=PaldeaQALeagueAudio::ROLES[role]
      return super unless state && row && $game_player && PaldeaQALeagueAudio.live?($game_map) &&
        [$game_player.x,$game_player.y,$game_player.direction]==[row[0],11,8] &&
        PaldeaVictoryRoad.stage(state)==row[1] && state.nextBattleBGM.nil?
      cue=RPG::AudioFile.new(PaldeaQALeagueAudio.track(:battle),85,100)
      state.nextBattleBGM=cue
      begin
        super
      ensure
        state.nextBattleBGM=nil if state.nextBattleBGM.equal?(cue)
      end
    end
  end
  def self.bind!
    return false if @bound || !BlueKalosAndroidBoot.owned? || Paldea02::PREFIX!="Paldea02-20261219-8f61-"
    return false unless defined?(BlueMusic) && defined?(PaldeaVictoryRoad)
    PATHS.each_value do |dir,name,sha|
      PaldeaAndroidDisposableProfile.verify!("Audio/#{dir}/#{name}",sha,BlueMapIDKalosStartSeal.crypto,35_000_000)
    end
    BlueMusic.singleton_class.prepend(MapAudio)
    PaldeaVictoryRoad.singleton_class.prepend(League)
    @bound=true
    Paldea02.note("PALDEA_QA_LEAGUE_AUDIO_BOUND")
    true
  end
end
