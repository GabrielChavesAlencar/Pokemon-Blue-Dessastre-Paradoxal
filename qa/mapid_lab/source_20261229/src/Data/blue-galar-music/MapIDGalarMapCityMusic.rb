# encoding: UTF-8
# Galar base: local owner-supplied tracks only. No map/event/save mutation.
# Blue_Galar_### uses this user-supplied catalog's numbering, distinct from SwSh files.
module MapIDGalarMapCityMusic
  extend self
  MAPS={7005=>73,7119=>73,7016=>74,7006=>76,7007=>80,7127=>80,
    7008=>81,7009=>82,7010=>86,7020=>84,7036=>87,7138=>88,
    7048=>70,7049=>70,7050=>70,7051=>70,7052=>70,7053=>70,7054=>70,7055=>70,
    7037=>91,7143=>91,7144=>92,7035=>101,7145=>101,7146=>101}.freeze
  RESERVED={85=>"Route 10 has no authenticated separate approaching-Wyndon sector",
    72=>"ordinary Max Raid capture chance has no installed ordinary den capture owner",
    75=>"Weird Trainer encounter cue has no independently verified exact actor binding"}.freeze
  ME_SCENES={"finals_ready"=>[:wyndon_locker,7138,94],
    "rose_leon"=>[:rose_roof,7144,98],
    "leon_cannot_capture"=>[:summit,7146,103]}.freeze
  BGM_SCENES={"darkest_day_broadcast"=>[:wyndon_arena,7139,100],
    "retrieve_both_relics"=>[:weald_altar,7022,99],
    "return_artifacts"=>[:weald_altar,7022,99]}.freeze
  def note(message)
    Paldea02.note("MAPID_GALAR_MAP_CITY_MUSIC #{message}") if defined?(Paldea02)
  rescue StandardError
    nil
  end
  def code(n);MapIDGalarMusic.code(n);end
  def ready?
    defined?(MapIDGalarMusic) && defined?(BlueMusic) && MapIDGalarMusic.region?
  end
  def default_map?(id)
    return false unless ready?
    row=BlueMusic.entry("map",id)
    !(row && ["mute","custom"].include?(row[1]))
  rescue StandardError
    false
  end
  def bgm(n);MapIDGalarMusic.audio(code(n));end
  def available?(n,folder="BGM");MapIDGalarMusic.available?(code(n),folder);end
  def track_for(id)
    return 113 if id==7037 && defined?(MapIDGalarFinale) &&
      MapIDGalarFinale.respond_to?(:complete?) && MapIDGalarFinale.complete?(:battle_tower_reopen)
    MAPS[id]
  end
  def safe_play_bgm(audio)
    return false unless audio
    pbBGMPlay(audio)
    true
  rescue StandardError=>e
    note("BGM_REFUSED #{e.class}")
    false
  end
  def safe_play_me(n)
    return false unless $game_map && default_map?($game_map.map_id) && available?(n,"ME")
    MapIDGalarMusic.play_me(n)
    true
  rescue StandardError=>e
    note("ME_REFUSED #{e.class}")
    false
  end
  def restore_map(map)
    map.autoplay if map && $game_map.equal?(map) && $game_temp && !$game_temp.in_battle
  rescue StandardError=>e
    note("RESTORE_REFUSED #{e.class}")
  end
  def with_bgm(n)
    map=$game_map
    played=map && default_map?(map.map_id) && safe_play_bgm(bgm(n))
    begin
      yield
    ensure
      restore_map(map) if played
    end
  end
  def battle_default?(kind)
    return false unless ready? && !MapIDGalarMusic.muted?(kind)
    row=BlueMusic.entry("global",kind)
    !(row && ["mute","custom"].include?(row[1]))
  rescue StandardError
    false
  end
  def scoped_actor?(i,mid,eid)
    ready? && $game_map && $game_map.map_id==mid && $game_temp && !$game_temp.in_battle &&
      i && i.instance_variable_get(:@event_id)==eid
  end
  def mural_scope?;@mural_scope==true;end
  def scoped_mural
    old=@mural_scope;@mural_scope=true
    begin;yield;ensure;@mural_scope=old;end
  end
  def battle_file(n)
    available?(n) ? "#{code(n)}.ogg" : nil
  end
  def scene_row(key,role,data,host)
    return nil unless ready? && host.region_key=="GALAR" && $game_map && $game_temp && !$game_temp.in_battle
    return nil if defined?(MapIDGalarFinale) && MapIDGalarFinale.complete?(key)
    id=data["id"]; r=ME_SCENES[id] || BGM_SCENES[id]
    return nil unless r && r[0]==role.to_sym && $game_map.map_id==r[1] && default_map?(r[1])
    r
  rescue StandardError
    nil
  end
  module MapAudio
    def apply_map(game_map)
      r=super
      id=game_map.map_id;n=MapIDGalarMapCityMusic.track_for(id)
      return r unless n && MapIDGalarMapCityMusic.default_map?(id)
      m=game_map.instance_variable_get(:@map)
      a=MapIDGalarMapCityMusic.bgm(n)
      if m && a
        m.autoplay_bgm=true
        m.bgm=a
      end
      r
    end
  end
  module FourthActor
    def interact(i)
      return super unless MapIDGalarMapCityMusic.scoped_actor?(i,7006,9967)
      MapIDGalarMapCityMusic.scoped_mural{super}
    end
  end
  module FifthActor
    def interact(i)
      return super unless MapIDGalarMapCityMusic.scoped_actor?(i,7124,9857)
      s=flags
      return super unless s && s[:flags].is_a?(Hash) && !s[:flags]["marnie"]
      MapIDGalarMapCityMusic.with_bgm(42){super}
    end
  end
  module MuralCue
    def with_cue(n)
      return super unless n==17 && MapIDGalarMapCityMusic.mural_scope? &&
        $game_map && MapIDGalarMapCityMusic.default_map?($game_map.map_id) && MapIDGalarMapCityMusic.available?(78)
      MapIDGalarMapCityMusic.with_bgm(78) do
        MapIDGalarMapCityMusic.safe_play_me(77)
        yield
      end
    end
  end
  module LateBinding
    def mount_finale!(*a,**kw,&b)
      r=super
      MapIDGalarMapCityMusic.bind_finale! if r
      r
    end
  end
  module TrainerAudio
    def music_for(key)
      if key.to_s.start_with?("hop_semi_") && MapIDGalarMapCityMusic.battle_default?("trainer") &&
        MapIDGalarMapCityMusic.available?(90)
        return MapIDGalarMapCityMusic.code(90)
      end
      super
    end
  end
  module WildAudio
    def call(key,role,data,token,host)
      d=data["wild"];id=data["id"]; n=nil;slot=nil
      if d && host.region_key=="GALAR" && role.to_sym==:summit && MapIDGalarMapCityMusic.battle_default?("wild")
        sp=d.dig("pokemon","species")
        if sp=="ETERNATUS" && id=="eternatus" && d["kind"]=="wild_ko"
          n=104;slot="eternatus"
        elsif ["ZACIAN","ZAMAZENTA"].include?(sp) &&
          id.to_s.match?(/\A(?:anger|capture)_(?:zacian|zamazenta)\z/)
          n=112;slot=id.start_with?("capture_") ? "hero_capture" : "eternatus"
        end
      end
      file=n && MapIDGalarMapCityMusic.battle_file(n)
      return super unless file && @catalog.is_a?(Hash) && @catalog["music"].is_a?(Hash)
      prior=@catalog
      @catalog=prior.merge("music"=>prior["music"].merge(slot=>[file]+Array(prior["music"][slot])))
      begin;super;ensure;@catalog=prior;end
    end
  end
  module MaxRaidAudio
    def call(key,role,data,token,host)
      d=data["wild"];id=data["id"];n=nil;slot=nil
      if d && host.region_key=="GALAR" && MapIDGalarMapCityMusic.battle_default?("wild")
        if id=="eternamax" && d["kind"]=="story_raid_capture" && d.dig("pokemon","species")=="ETERNATUS"
          n=105;slot="eternatus"
        elsif id.to_s.start_with?("raid_") && %w[forced_dynamax_raid forced_dynamax_solo].include?(d["kind"]) && d["capture"]!=true
          n=71;slot="hero_capture"
        end
      end
      file=n && MapIDGalarMapCityMusic.battle_file(n)
      return super unless file && @catalog.is_a?(Hash) && @catalog["music"].is_a?(Hash)
      prior=@catalog
      @catalog=prior.merge("music"=>prior["music"].merge(slot=>[file]+Array(prior["music"][slot])))
      begin;super;ensure;@catalog=prior;end
    end
  end
  module MaxPhaseAudio
    def pbAttackPhase(*a,**kw,&b)
      s=MapIDGalarFinale::NativeMaxRaidRunner.scope
      prior=s && s[:scripted]
      r=super
      if s && s.equal?(MapIDGalarFinale::NativeMaxRaidRunner.scope) && s[:capture]==true &&
        s[:species]=="ETERNATUS" && s[:required_scripted]>0 && prior<s[:required_scripted] &&
        s[:scripted]==s[:required_scripted] && MapIDGalarMapCityMusic.battle_default?("wild")
        audio=MapIDGalarMapCityMusic.bgm(106)
        if MapIDGalarMapCityMusic.safe_play_bgm(audio)
          # Native raid runner restores this transient global in its existing ensure.
          $PokemonGlobal.nextBattleBGM=audio
          MapIDGalarMapCityMusic.note("ETERNATUS_PHASE3_NATIVE_TRANSITION")
        end
      end
      r
    end
  end
  module CupSwitchAudio
    def pbPartyScreen(*a,**kw,&b)
      s=MapIDGalarFinale::NativeTrainerRunner.scope
      current=$PokemonGlobal && $PokemonGlobal.nextBattleBGM
      return super unless s && s[:role].to_sym==:wyndon_arena && $game_map && $game_map.map_id==7139 &&
        current && current.name=="SwSh 096 Battle! (Pokemon League Tournament)" &&
        MapIDGalarMapCityMusic.battle_default?("gym")
      audio=MapIDGalarMapCityMusic.bgm(96)
      before=$game_system.getPlayingBGM if $game_system && $game_system.respond_to?(:getPlayingBGM)
      played=MapIDGalarMapCityMusic.safe_play_bgm(audio)
      begin;super;ensure;MapIDGalarMapCityMusic.safe_play_bgm(before||current) if played;end
    end
  end
  module SceneAudio
    def call(key,role,data,token,host)
      row=MapIDGalarMapCityMusic.scene_row(key,role,data,host)
      return super unless row
      id=data["id"]
      if MapIDGalarFinale::NativeSceneRunner::SPECIAL.key?(id)
        return super unless @drivers[id].respond_to?(:call)
      end
      if MapIDGalarMapCityMusic::ME_SCENES.key?(id)
        MapIDGalarMapCityMusic.safe_play_me(row[2])
        super
      else
        MapIDGalarMapCityMusic.with_bgm(row[2]){super}
      end
    end
  end
  module TitleAudio
    def award(global,owner)
      prior=owned?(global,owner)
      result=super
      if result && !prior && global.equal?($PokemonGlobal) && $player && $player.id==owner &&
        $game_map && $game_map.map_id==7139
        MapIDGalarMapCityMusic.safe_play_me(110)
      end
      result
    end
  end
  module TowerAudio
    def interact(i,key)
      prior=complete?(:battle_tower_reopen) if key.to_s=="battle_tower_reopen"
      r=super
      if key.to_s=="battle_tower_reopen" && !prior && complete?(:battle_tower_reopen) &&
        $game_map && $game_map.map_id==7037 && MapIDGalarMapCityMusic.default_map?(7037)
        BlueMusic.apply_map($game_map)
        MapIDGalarMapCityMusic.restore_map($game_map)
      end
      r
    end
  end
  def prepend_once(type,addon)
    type.prepend(addon) unless type.ancestors.include?(addon)
  end
  def bind_finale!
    return false unless defined?(MapIDGalarFinale::NativeTrainerRunner) && defined?(MapIDGalarFinale::NativeWildRunner) &&
      defined?(MapIDGalarFinale::NativeMaxRaidRunner) && defined?(MapIDGalarFinale::NativeSceneRunner) &&
      defined?(MapIDGalarFinale::NativeLocalTitle) && defined?(Battle::Scene)
    prepend_once(MapIDGalarFinale::NativeTrainerRunner,TrainerAudio)
    prepend_once(MapIDGalarFinale::NativeWildRunner,WildAudio)
    prepend_once(MapIDGalarFinale::NativeMaxRaidRunner,MaxRaidAudio)
    prepend_once(MapIDGalarFinale::NativeSceneRunner,SceneAudio)
    prepend_once(MapIDGalarFinale::NativeLocalTitle.singleton_class,TitleAudio)
    prepend_once(Battle,MaxPhaseAudio)
    prepend_once(Battle::Scene,CupSwitchAudio)
    prepend_once(MapIDGalarFinale.singleton_class,TowerAudio)
    note("FINALE_AUDIO_READY")
    true
  end
  def activate!
    return false unless defined?(MapIDGalarMusic) && defined?(BlueMusic) && defined?(MapIDGalarFourthGym) &&
      defined?(MapIDGalarFifthGym) && defined?(MapIDGalarPostG5Bridge)
    prepend_once(BlueMusic.singleton_class,MapAudio)
    prepend_once(MapIDGalarFourthGym.singleton_class,FourthActor)
    prepend_once(MapIDGalarFifthGym.singleton_class,FifthActor)
    prepend_once(MapIDGalarMusic.singleton_class,MuralCue)
    prepend_once(MapIDGalarPostG5Bridge.singleton_class,LateBinding)
    bind_finale! if defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
    note("MAP_AUDIO_READY #{MAPS.size} reserved=#{RESERVED.keys.join(',')}")
    true
  end
  module Boot
    def note(message)
      r=super
      MapIDGalarMapCityMusic.activate! if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarMapCityMusic::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarMapCityMusic::Boot)



