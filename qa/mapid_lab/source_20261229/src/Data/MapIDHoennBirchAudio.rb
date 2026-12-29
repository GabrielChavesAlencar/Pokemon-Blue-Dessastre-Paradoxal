# encoding: UTF-8
# Exact scripted opening encounter; reuse the already installed Emerald wild cue.
# No music downloads, map changes, explicit BGM variable changes, or playback calls.
module MapIDHoennBirchAudio
  extend self
  FRAME=:mapid_hoenn_birch_audio_v1
  ROUTE=2001
  CUE="Blue_Hoenn_Emerald_Wild.ogg".freeze
  Attempt=Struct.new(:map,:flags,:player,:global,keyword_init:true)
  def frame_for
    return nil unless defined?(BlueHoennPilot) && $game_map && $game_map.map_id==ROUTE &&
      $game_map.width==20 && $game_map.height==20 && $player && $PokemonGlobal &&
      BlueHoennPilot.on_birch_route? && BlueHoennPilot.starter
    flags=BlueHoennPilot.state
    return nil unless flags && flags["birch_rescue_active"] && !flags["birch_rescued"] && !flags["met_birch"] &&
      $player.able_pokemon_count>0 && !BlueHoennPilot.instance_variable_get(:@birch_battle_in_progress)
    Attempt.new(map:$game_map,flags:flags,player:$player,global:$PokemonGlobal)
  end
  def exact_fight?(party)
    f=Thread.current[FRAME]
    return false unless f && f.map.equal?($game_map) && f.player.equal?($player) && f.global.equal?($PokemonGlobal) &&
      f.flags.equal?(BlueHoennPilot.state) && f.flags["birch_rescue_active"] && !f.flags["birch_rescued"] &&
      !f.flags["met_birch"] && BlueHoennPilot.instance_variable_get(:@birch_battle_in_progress) &&
      !MapIDRegionalWildRestore.random?
    list=Array(party)
    list.length==1 && list[0].respond_to?(:species) && list[0].species==:ZIGZAGOON &&
      (!list[0].respond_to?(:form) || list[0].form==0)
  end
  def existing_cue
    return nil unless MapIDRegionalWildAudio.ready? && MapIDRegionalWildAudio::CUES[2].first==CUE
    MapIDRegionalWildAudio.audio(2)
  end
  module Rescue
    def rescue_birch_battle(*args,**kw,&block)
      return super if Thread.current[MapIDHoennBirchAudio::FRAME]
      attempt=MapIDHoennBirchAudio.frame_for
      return super unless attempt
      begin
        Thread.current[MapIDHoennBirchAudio::FRAME]=attempt
        super
      ensure
        Thread.current[MapIDHoennBirchAudio::FRAME]=nil
      end
    end
  end
  module WildCue
    def pbGetWildBattleBGM(party,*args,**kw,&block)
      return super unless MapIDHoennBirchAudio.exact_fight?(party)
      # Preserve native explicit story cues and the player's explicit preferences.
      scripted=$PokemonGlobal.nextBattleBGM
      return scripted.clone if scripted
      row=BlueMusic.entry("global","wild")
      return RPG::AudioFile.new("",100,100) if row && row[1]=="mute"
      return super if row && (row[1]=="custom" || (row[1]=="random" && !BlueMusic.kanto_factory_pool?("wild",row)))
      MapIDHoennBirchAudio.existing_cue || super
    end
    private :pbGetWildBattleBGM
  end
  def bind!
    return true if @ready
    return false unless defined?(BlueHoennPilot) && BlueHoennPilot.respond_to?(:rescue_birch_battle) &&
      defined?(BlueMusic) && BlueMusic.respond_to?(:kanto_factory_pool?) &&
      defined?(MapIDRegionalWildAudio) && defined?(MapIDRegionalWildRestore) &&
      Object.private_method_defined?(:pbGetWildBattleBGM) && existing_cue
    BlueHoennPilot.singleton_class.prepend(Rescue) unless BlueHoennPilot.singleton_class.ancestors.include?(Rescue)
    Object.prepend(WildCue) unless Object.ancestors.include?(WildCue)
    @ready=true
    Paldea02.note("MAPID_HOENN_BIRCH_AUDIO_READY exact scripted Zigzagoon Map2001; existing Emerald cue")
    true
  end
  module Boot
    def note(msg)
      r=super
      if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin
          warn("MAPID_HOENN_BIRCH_AUDIO_REFUSED") unless MapIDHoennBirchAudio.bind!
        rescue StandardError,ScriptError=>e
          warn("MAPID_HOENN_BIRCH_AUDIO_REFUSED #{e.class}: #{e.message}")
        end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDHoennBirchAudio::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDHoennBirchAudio::Boot)
