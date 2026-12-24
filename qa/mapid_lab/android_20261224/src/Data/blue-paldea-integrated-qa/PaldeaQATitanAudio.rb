# Checked owner-only cues from Gabriel's three original audio attachments.
module PaldeaQATitanAudio
  MAIN="Blue_Paldea_Titan_Battle.ogg".freeze
  TRANSITION="Blue_Paldea_Titan_Transition.ogg".freeze
  VICTORY="Blue_Paldea_Titan_Victory.ogg".freeze
  ASSET_PINS={
    ("Audio/BGM/"+MAIN)=>"f5ad827e88ad1303811932355692ae3d3af59c9125da5458d2e787d30ca5bb17",
    ("Audio/ME/"+TRANSITION)=>"0828bfc96af1ae9918007ee5be1a00c498e5efa80697bcd59a6f3b0d30eb15a0",
    ("Audio/ME/"+VICTORY)=>"efcef9ac54de01187eef3e428ec3df9d43fb613c29f8426fb93f02f0a4ddcd0c"
  }.freeze
  KEY=:paldea_qa_titan_audio_current

  def self.mode(map,species,partner)
    return :completion if map==8036 && species==:TATSUGIRI
    return :retreat unless partner
    map==8036 && species==:DONDOZO ? :between_dragons : :completion
  end
  def self.scope
    Thread.current[KEY]
  end
  def self.matches?(mon)
    s=scope
    !!(s && s[0].equal?(mon) && MapIDPaldeaTitan.owns_authored_foe?(mon))
  end
  def self.start_cue(name,s)
    pbMEPlay(name)
    Paldea02.note("TITAN_AUDIO_ME #{s[1]} #{s[0].species} #{name}")
  rescue StandardError=>e
    Paldea02.fail_at("TITAN_AUDIO_ME_FAIL",e)
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    ASSET_PINS.each do |path,pin|
      bytes=PaldeaAndroidDisposableProfile.verify!(path,pin,BlueMapIDKalosStartSeal.crypto,18_000_000)
      raise "wrong Titan audio encoding" unless bytes.start_with?("OggS")
    end
    MapIDPaldeaTitan.singleton_class.prepend(Start)
    Battle::Scene.prepend(Victory)
    Object.prepend(BattleTheme)
    Paldea02.note("TITAN_AUDIO_BOUND count=3")
    true
  rescue StandardError=>e
    Paldea02.fail_at("TITAN_AUDIO_BIND_FAIL",e)
    false
  end

  module Start
    def start(mon)
      map=$game_map
      return super unless map && mon.is_a?(Pokemon) && $PokemonGlobal &&
        !BattleCreationHelperMethods.skip_battle? &&
        MapIDPaldeaTitan::OWNERS.fetch(map.map_id,[]).include?(mon.species) &&
        PaldeaQATitanAudio.scope.nil? && @scope.nil?
      prev=Thread.current[PaldeaQATitanAudio::KEY]
      s=[mon,map.map_id,PaldeaQATitanAudio.mode(map.map_id,mon.species,$PokemonGlobal.partner)]
      Thread.current[PaldeaQATitanAudio::KEY]=s
      begin
        # A quick retrigger must not leave this encounter's one-shot over the next fight.
        if @qa_titan_transition && @qa_titan_transition[0].equal?(map)
          pbMEStop if System.uptime<@qa_titan_transition[1]
        end
        @qa_titan_transition=nil
        result=super
        if result==1 && s[2]==:retreat && $game_map.equal?(map)
          PaldeaQATitanAudio.start_cue(PaldeaQATitanAudio::TRANSITION,s)
          @qa_titan_transition=[map,System.uptime+33.04]
        elsif result==1 && s[2]==:completion && !s[3] && $game_map.equal?(map)
          PaldeaQATitanAudio.start_cue(PaldeaQATitanAudio::VICTORY,s)
        end
        result
      ensure
        Thread.current[PaldeaQATitanAudio::KEY]=prev
      end
    end
  end

  module BattleTheme
    private
    def pbGetWildBattleBGM(party)
      if party.is_a?(Array) && party.length==1 && PaldeaQATitanAudio.matches?(party.first)
        Paldea02.note("TITAN_AUDIO_BGM #{PaldeaQATitanAudio.scope[1]} #{party.first.species} #{PaldeaQATitanAudio::MAIN}")
        return pbStringToAudioFile(PaldeaQATitanAudio::MAIN)
      end
      super
    end
  end

  module Victory
    def pbWildBattleSuccess
      mon=@battle&.pbParty(1)&.first
      return super unless PaldeaQATitanAudio.matches?(mon)
      prev=@qa_suppress_ordinary_victory
      @qa_suppress_ordinary_victory=true
      begin
        result=super
        s=PaldeaQATitanAudio.scope
        if s[2]==:completion && @battle.decision==1
          PaldeaQATitanAudio.start_cue(PaldeaQATitanAudio::VICTORY,s)
          s[3]=true
        end
        result
      ensure
        @qa_suppress_ordinary_victory=prev
      end
    end

    private
    def pbGetWildVictoryBGM
      return nil if @qa_suppress_ordinary_victory
      super
    end
  end
end
PaldeaQATitanAudio.bind!
