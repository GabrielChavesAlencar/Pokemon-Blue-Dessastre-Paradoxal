# frozen_string_literal: true
# Only the two existing Team Star recruits at the Mesagoza Academy stairs.
module PaldeaRouteRecruitAudioQA
  EVENT=:paldea_route_recruit_audio_event
  NATIVE=:paldea_route_recruit_audio_native
  MAP=8002
  PATH="Audio/BGM/Blue_Paldea_SV_039.ogg".freeze
  PIN="60bbb248f5ef87091b10fcd45105d6a5f5440989faa5a2f81dcff31a6c395811".freeze
  OWNERS={
    0=>[2,"Paldea: Team Star Shroodle [QA]",:PALDEA_QA_STAR_F].freeze,
    2=>[4,"Paldea: Team Star Yungoos [QA]",:PALDEA_QA_STAR_M].freeze
  }.freeze
  def self.owner?(ctx)
    return false unless @ready && ctx && $game_map && $game_map.map_id==MAP && $game_map.equal?(ctx[0])
    row=OWNERS[ctx[1]]
    event=ctx[2]
    row && $game_map.events[row[0]].equal?(event) && event.name==row[1] &&
      PaldeaOpeningStarField.active_owner?($game_map,event,row[0],ctx[1])
  end
  def self.match?(trainers)
    ctx=Thread.current[NATIVE]
    return false unless owner?(ctx)
    row=OWNERS.fetch(ctx[1])
    args=Array(trainers)
    args.length==1 && args[0].respond_to?(:trainer_type) && args[0].trainer_type==row[2]
  end
  module Context
    def on_actor(phase,id,event)
      row=OWNERS[phase]
      return super unless row && id==row[0] && !Thread.current[EVENT]
      ctx=[$game_map,phase,event].freeze
      return super unless PaldeaRouteRecruitAudioQA.owner?(ctx)
      begin
        Thread.current[EVENT]=ctx
        super
      ensure
        Thread.current[EVENT]=nil
      end
    end
  end
  module Native
    def native(phase,data)
      ctx=Thread.current[EVENT]
      return super unless PaldeaRouteRecruitAudioQA.owner?(ctx) && ctx[1]==phase &&
        !Thread.current[NATIVE]
      begin
        Thread.current[NATIVE]=ctx
        super
      ensure
        Thread.current[NATIVE]=nil
      end
    end
  end
  module Music
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      return super unless PaldeaRouteRecruitAudioQA.match?(args[0])
      Paldea02.note("L5_RECRUIT_OWNED_BATTLE_AUDIO #{args[0].first.trainer_type}")
      pbStringToAudioFile(File.basename(PATH))
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaOpeningStarField) &&
      defined?(PaldeaOpeningTeamStar)
    return true if @ready
    bytes=PaldeaAndroidDisposableProfile.verify!(PATH,PIN,BlueMapIDKalosStartSeal.crypto,18_000_000)
    return false unless bytes.start_with?("OggS")
    PaldeaOpeningStarField.singleton_class.prepend(Context)
    PaldeaOpeningTeamStar.singleton_class.prepend(Native)
    Object.prepend(Music)
    @ready=true
  end
end
# Staged only. Bind from the signed QA manifest after pilot acceptance.

