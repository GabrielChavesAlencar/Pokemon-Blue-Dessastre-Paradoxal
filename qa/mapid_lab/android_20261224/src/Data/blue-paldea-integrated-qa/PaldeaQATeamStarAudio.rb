# QA-only original Team Star cues. Does not edit progression.
module PaldeaQATeamStarAudio
  EVENT_KEY=:paldea_qa_teamstar_audio_event
  NATIVE_KEY=:paldea_qa_teamstar_audio_native
  THEMES={
    guard:"Blue_Paldea_Star_Guard.ogg",
    bell:"Blue_Paldea_Star_Barrage.ogg",
    boss:"Blue_Paldea_Star_BossBattle.ogg",
    clavell:"Blue_Paldea_Star_Clavell.ogg",
    penny:"Blue_Paldea_Star_Penny.ogg"
  }.freeze
  BOSS_VICTORY="Blue_Paldea_Star_BossVictory.ogg".freeze
  BOSS_INTRO="Blue_Paldea_Star_BossIntro.ogg".freeze
  PINS={
    "Blue_Paldea_Star_Guard.ogg"=>"ee5cad08a0610aba0660440710efbca1ab830fcb91c0a1260295ba448611b5e7",
    "Blue_Paldea_Star_Barrage.ogg"=>"405c9f487b139f615904016532f38042db9169227c0223974349ee07e5fe6a10",
    "Blue_Paldea_Star_BossIntro.ogg"=>"39146446b98d9d23113373d65b98eb2117ddb83161de84876c0d94c8db05e459",
    "Blue_Paldea_Star_BossBattle.ogg"=>"cc2f825c6126b22be6bc76c795e4b71a8711909ec77b4d2fd0234c5ae0f41b49",
    "Blue_Paldea_Star_BossVictory.ogg"=>"dfc25e6a5e04398ac2367005a99c459e9b7b70d60b0b74f76487909462c5129a",
    "Blue_Paldea_Star_Clavell.ogg"=>"23f7d96c524cfea0275294ff003700b9b2c553052c37d40e252ac1fe490c74eb",
    "Blue_Paldea_Star_Penny.ogg"=>"90ae4bc794b0cf1002a2b1d6542dc0744192c11059a4f45d7b6e9f9ac38500c0"
  }.freeze

  def self.tag_for(role,crew)
    case role
    when :guard then crew && :"guard_#{crew}"
    when :bell then crew && :wave
    when :boss then crew
    when :clavell,:penny then crew.nil? ? role : nil
    end
  end
  def self.owner_now?(ctx)
    ctx && ctx[:map].equal?($game_map) && ctx[:player].equal?($game_player) &&
      PaldeaStarfall.owned?(ctx[:role],ctx[:crew],ctx[:map],ctx[:event],ctx[:id],ctx[:player])
  end
  def self.cue(victory=false)
    ctx=Thread.current[NATIVE_KEY]
    return nil unless @ready && owner_now?(ctx) && PaldeaStarfallBattles.native_active?
    return (ctx[:role]==:boss ? BOSS_VICTORY : nil) if victory
    THEMES[ctx[:role]]
  end

  module EventScope
    def challenge(role,crew,**kw)
      return super unless PaldeaQATeamStarAudio.tag_for(role,crew) && !Thread.current[EVENT_KEY]
      ctx={role:role,crew:crew,map:kw[:map],event:kw[:event],id:kw[:id],player:kw[:player]}.freeze
      return super unless PaldeaQATeamStarAudio.owner_now?(ctx)
      begin
        Thread.current[EVENT_KEY]=ctx
        super
      ensure
        Thread.current[EVENT_KEY]=nil
      end
    end
  end
  module NativeScope
    def native(tag,team)
      ctx=Thread.current[EVENT_KEY]
      return super unless PaldeaQATeamStarAudio.owner_now?(ctx) &&
        PaldeaQATeamStarAudio.tag_for(ctx[:role],ctx[:crew])==tag &&
        !Thread.current[NATIVE_KEY]
      begin
        Thread.current[NATIVE_KEY]=ctx
        super
      ensure
        Thread.current[NATIVE_KEY]=nil
      end
    end
  end
  BOSS_IDS={
    segin: :MAPID_STAR_GIACOMO,schedar: :MAPID_STAR_MELA,navi: :MAPID_STAR_ATTICUS,
    ruchbah: :MAPID_STAR_ORTEGA,caph: :MAPID_STAR_ERI
  }.freeze
  module ExactEntrance
    def run(map_id,trainer,&fight)
      ctx=Thread.current[NATIVE_KEY]
      return super unless fight && ctx && ctx[:role]==:boss &&
        PaldeaQATeamStarAudio.owner_now?(ctx) && PaldeaStarfallBattles.native_active? &&
        ctx[:map].map_id==map_id && BOSS_IDS.fetch(ctx[:crew],nil)==trainer.trainer_type
      super(map_id,trainer) do
        signed=PaldeaKofuExactDuel.scope
        if !signed || !signed[:opponent].equal?(trainer)
          fight.call
        else
          previous=$game_system.getPlayingBGM
          begin
            pbBGMPlay(BOSS_INTRO)
            Paldea02.note("TEAMSTAR_AUDIO_INTRO #{map_id} #{BOSS_INTRO}")
            pbMessage("#{trainer.name} apareceu para o desafio.")
            fight.call
          ensure
            if $game_map.equal?(ctx[:map])
              previous ? pbBGMPlay(previous) : pbBGMStop
            end
          end
        end
      end
    end
  end

  module Engine
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      name=PaldeaQATeamStarAudio.cue
      return super unless name
      Paldea02.note("TEAMSTAR_AUDIO_BATTLE #{$game_map.map_id} #{name}")
      pbStringToAudioFile(name)
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      name=PaldeaQATeamStarAudio.cue
      return super unless name
      pbStringToAudioFile(name)
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      name=PaldeaQATeamStarAudio.cue(true)
      return super unless name
      Paldea02.note("TEAMSTAR_AUDIO_VICTORY #{$game_map.map_id} #{name}")
      pbStringToAudioFile(name)
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    return true if @ready
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each do |name,pin|
      head=PaldeaAndroidDisposableProfile.verify!("Audio/BGM/#{name}",pin,crypto,18_000_000)
      raise "wrong Team Star audio encoding" unless head.start_with?("OggS")
    end
    PaldeaStarfall.singleton_class.prepend(EventScope)
    PaldeaStarfallBattles.singleton_class.prepend(NativeScope)
    PaldeaKofuExactDuel.singleton_class.prepend(ExactEntrance)
    Object.prepend(Engine)
    @ready=true
    Paldea02.note("TEAMSTAR_AUDIO_BOUND battle=5 victory=1 intro=1")
    true
  rescue StandardError=>e
    Paldea02.fail_at("TEAMSTAR_AUDIO_BIND_FAIL",e)
    false
  end
end
PaldeaQATeamStarAudio.bind!
