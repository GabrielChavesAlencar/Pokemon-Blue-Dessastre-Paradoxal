# All audio files are supplied by Gabriel from his local Windows folder.
# This module leaves every other region and explicit map-level choices intact.
module MapIDGalarMusic
  MAP_TRACK={7000=>3,7001=>14,7011=>5,7012=>5,7022=>9,7021=>3,7100=>3,
    7024=>16,7025=>16,7023=>27,7102=>27,7101=>19,
    7038=>28,7039=>28,7042=>28,7002=>36,7105=>38,7103=>52,7104=>43,
    7013=>44,7014=>44,7026=>46,7003=>51,7106=>52,7107=>55,7108=>55}.freeze
  WILD="SwSh 010 Battle! (Wild Pokémon)"
  WILD_WIN="SwSh 011 Victory! (Wild Pokémon)"
  TRAINER="SwSh 024 Battle! (Trainer)"
  TRAINER_WIN="SwSh 025 Victory! (Trainer)"
  GYM="SwSh 060 Battle! (Gym Leader)"
  GYM_WIN="SwSh 062 Victory! (Gym Leader)"
  CUP="SwSh 096 Battle! (Pokemon League Tournament)"
  CUP_WIN="SwSh 098 Victory! (Pokemon League Tournament)"
  LEON="SwSh 109 Battle! (Champion Leon)"
  LEON_WIN="SwSh 110 Victory! (Champion Leon)"
  def self.region?
    s=$PokemonGlobal&.blue_regions
    (s.is_a?(Hash) && s["current"]=="GALAR") ||
      (defined?(MapIDGalarEdges) && MapIDGalarEdges.context?)
  end
  def self.scope?
    region? && $game_map && (7000...8000).include?($game_map.map_id)
  end
  def self.code(n);sprintf("Blue_Galar_%03d",n);end
  def self.available?(name,folder="BGM");File.file?("Audio/#{folder}/#{name}.ogg");end
  def self.audio(name,folder="BGM")
    return nil unless available?(name,folder)
    RPG::AudioFile.new(name,100,100)
  end
  def self.muted?(kind)
    row=BlueMusic.entry("global",kind) if defined?(BlueMusic)
    row && row[1]=="mute"
  end
  def self.name_and_type(value)
    t=Array(value).first
    return ["",""] unless t
    [t.respond_to?(:name) ? t.name.to_s : "", t.respond_to?(:trainer_type) ? t.trainer_type.to_s : t.to_s]
  end
  STORY_CUES={"weald"=>6,"sonia"=>17,"sonia_turf"=>17,"gym_registered"=>53}.freeze
  BATTLE_CUES={"hop"=>4,"bede"=>49,"yell1"=>40,"yell2"=>40,
    "lauren"=>23,"benjamin"=>22,"jake"=>22,"rei"=>23,"tad"=>22,"marvin"=>22,"peter"=>22,
    "hannah"=>23,"kayleigh"=>23,"keith"=>47,"georgia"=>47,"sandra"=>47,"russel"=>47,
    "mia"=>22,"rhys"=>22,"shane"=>22,"sunny"=>23,"bradley"=>45,"jaime"=>45,
    "gym_samuel"=>56,"gym_mark"=>56,"gym_leah"=>56}.freeze
  def self.with_cue(n)
    return yield unless n && scope? && available?(code(n))
    map=$game_map
    pbBGMPlay(audio(code(n)))
    begin;yield;ensure;map.autoplay if $game_map.equal?(map) && !$game_temp.in_battle;end
  end
  def self.play_me(n)
    pbMEPlay(code(n)) if scope? && available?(code(n),"ME")
  end
  module StoryAudio
    def interact(i)
      r=Array(MapIDGalarFirstGym::ACTORS[$game_map&.map_id]).find{|a|a[0]==i.instance_variable_get(:@event_id)}
      if r && STORY_CUES.key?(r[1])
        return MapIDGalarMusic.with_cue(STORY_CUES[r[1]]){super}
      end
      super
    end
    def fight(key)
      return super unless BATTLE_CUES.key?(key) && MapIDGalarFirstGym.flags && !MapIDGalarFirstGym.flags[:wins][key]
      MapIDGalarMusic.with_cue(BATTLE_CUES[key]) do
        pbMessage("Prepare-se para a batalha!")
        super
      end
    end
  end
  module SwitchAudio
    def pbPartyScreen(*args,**kw,&block)
      gym=defined?(MapIDGalarDynamax) && MapIDGalarDynamax.scoped?(@battle) &&
          @battle.instance_variable_get(:@mapid_galar_dynamax_role)==:gym
      return super unless gym && MapIDGalarMusic.available?(MapIDGalarMusic.code(61))
      old=$game_system.getPlayingBGM if $game_system.respond_to?(:getPlayingBGM)
      pbBGMPlay(MapIDGalarMusic.audio(MapIDGalarMusic.code(61)))
      begin;super;ensure;pbBGMPlay(old || MapIDGalarMusic.audio(GYM));end
    end
  end
  def self.trainer_theme(value,victory=false)
    name,type=name_and_type(value)
    venue=defined?(MapIDGalarDynamax) ? MapIDGalarDynamax.venue : nil
    return victory ? LEON_WIN : LEON if name=="Leon" || type.end_with?("_LEON")
    if venue==:cup
      return victory ? CUP_WIN : CUP
    end
    if venue==:gym || type.match?(/_(MILO|NESSA|KABU|BEA|ALLISTER|OPAL|GORDIE|MELONY|PIERS|RAIHAN)\z/)
      return victory ? GYM_WIN : (name=="Piers" || type.end_with?("_PIERS") ? "SwSh 084 Battle! (Gym Leader Piers)" : GYM)
    end
    return victory ? TRAINER_WIN : code(8) if name=="Hop" && available?(code(8))
    return victory ? TRAINER_WIN : "SwSh 050 Battle! (Bede)" if name=="Bede" || type.end_with?("_BEDE")
    return victory ? TRAINER_WIN : "SwSh 041 Battle! (Team Yell)" if type.include?("YELL_GRUNT")
    return victory ? TRAINER_WIN : "SwSh 068 Battle! (Marnie)" if name=="Marnie" || type.end_with?("_MARNIE")
    if victory && $game_map&.map_id==7107 && available?(code(57),"ME")
      return code(57)
    end
    victory ? TRAINER_WIN : TRAINER
  end
  module MapMusic
    def apply_map(game_map)
      r=super
      id=game_map.map_id
      n=MAP_TRACK[id]
      return r unless n && MapIDGalarMusic.region?
      # An explicit per-map mute or custom track is the player's choice.
      row=entry("map",id)
      return r if row && ["mute","custom"].include?(row[1])
      map=game_map.instance_variable_get(:@map)
      return r unless map
      a=MapIDGalarMusic.audio(MapIDGalarMusic.code(n))
      # Never carry the preceding Kanto track into a known Galar map.
      map.autoplay_bgm=true
      map.bgm=a || RPG::AudioFile.new("",100,100)
      r
    end
  end
  module CombatMusic
    def pbGetWildBattleBGM(*args)
      return super unless MapIDGalarMusic.scope?
      return RPG::AudioFile.new("",100,100) if MapIDGalarMusic.muted?("wild")
      return pbResolveAudioFile($PokemonGlobal.nextBattleBGM) if $PokemonGlobal&.nextBattleBGM
      if $game_map.map_id==7022 && Array(args[0]).any?{|p|p.respond_to?(:species) && [:ZACIAN,:ZAMAZENTA].include?(p.species)}
        ghost=MapIDGalarMusic.audio(MapIDGalarMusic.code(13))
        return ghost if ghost
      end
      MapIDGalarMusic.audio(WILD) || super
    end
    def pbGetTrainerBattleBGM(*args)
      return super unless MapIDGalarMusic.scope?
      key=MapIDGalarMusic.trainer_theme(args[0])
      pool=(key==GYM || key==CUP || key==LEON) ? "gym" : "trainer"
      return RPG::AudioFile.new("",100,100) if MapIDGalarMusic.muted?(pool)
      return pbResolveAudioFile($PokemonGlobal.nextBattleBGM) if $PokemonGlobal&.nextBattleBGM
      MapIDGalarMusic.audio(key) || super
    end
    def pbGetTrainerBattleBGMFromType(*args)
      return super unless MapIDGalarMusic.scope?
      key=MapIDGalarMusic.trainer_theme(args[0])
      return pbResolveAudioFile($PokemonGlobal.nextBattleBGM) if $PokemonGlobal&.nextBattleBGM
      MapIDGalarMusic.audio(key) || super
    end
    def pbGetWildVictoryBGM(*args)
      return super unless MapIDGalarMusic.scope?
      return RPG::AudioFile.new("",100,100) if MapIDGalarMusic.muted?("wildVictory")
      return super if $PokemonGlobal&.nextBattleVictoryBGM
      a=MapIDGalarMusic.audio(WILD_WIN)
      return super unless a
      a.name="../../Audio/BGM/"+a.name
      a
    end
    def pbGetTrainerVictoryBGM(*args)
      return super unless MapIDGalarMusic.scope?
      return RPG::AudioFile.new("",100,100) if MapIDGalarMusic.muted?("trainerVictory")
      return super if $PokemonGlobal&.nextBattleVictoryBGM
      key=MapIDGalarMusic.trainer_theme(args[0],true)
      return RPG::AudioFile.new(key,100,100) if MapIDGalarMusic.available?(key,"ME")
      a=MapIDGalarMusic.audio(key)
      return super unless a
      a.name="../../Audio/BGM/"+a.name
      a
    end
    private :pbGetWildBattleBGM,:pbGetTrainerBattleBGM,:pbGetTrainerBattleBGMFromType,:pbGetWildVictoryBGM,:pbGetTrainerVictoryBGM
  end
  def self.install!
    return true if @ready
    raise "BlueMusic unavailable" unless defined?(BlueMusic) && BlueMusic.respond_to?(:apply_map)
    raise "Galar source music missing" unless [WILD,WILD_WIN,TRAINER,TRAINER_WIN,GYM,GYM_WIN,CUP,CUP_WIN,LEON,LEON_WIN].all?{|name|available?(name)}
    BlueMusic.singleton_class.prepend(MapMusic)
    Object.prepend(CombatMusic)
    MapIDGalarFirstGym.singleton_class.prepend(StoryAudio) if defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym.ready?
    Battle::Scene.prepend(SwitchAudio)
    @ready=true
    Paldea02.note("MAPID_GALAR_MUSIC_READY maps=#{MAP_TRACK.size}")
    true
  end
  def self.ready?;@ready==true;end
  module Boot
    def note(message)
      r=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin;MapIDGalarMusic.install!;rescue StandardError,ScriptError=>e;warn("MAPID_GALAR_MUSIC_REFUSED #{e.class}: #{e.message}");end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarMusic::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarMusic::Boot)


