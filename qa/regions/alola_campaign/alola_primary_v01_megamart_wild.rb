# frozen_string_literal: true
require_relative "alola_primary_v01_mimikyu_trial"
module BlueAlolaV01MegamartWild
  T=BlueAlolaV01MimikyuTrial
  SOURCE=[[:GOLBAT,20],[:HAUNTER,30],[:SHUPPET,30],[:KLEFKI,15],[:MIMIKYU,5]].freeze
  class << self
    def install!
      raise "Megamart encounter weights" unless SOURCE.sum(&:last)==100
      @pool=SOURCE.map do |species,w|
        raise "Megamart missing encounter species #{species}" unless GameData::Species.exists?(species)
        [w,species,31,34].freeze
      end.freeze
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
    end
    def map?; $game_map && $game_map.map_id==6104 && [$game_map.width,$game_map.height]==[36,44]; end
    def current
      return nil unless map? && @pool && T.cleared? && $game_player &&
        !$game_system.encounter_disabled && !$game_temp.player_transferring &&
        !$game_temp.in_menu && !$PokemonGlobal.surfing && !pbMapInterpreterRunning?
      x,y=$game_player.x,$game_player.y
      return nil unless (1..34).cover?(x) && (2..22).cover?(y) && [x,y]!=[17,22] &&
        !$game_map.events.values.any? { |e| [e.x,e.y]==[x,y] }
      @pool
    end
  end
  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01MegamartWild.map?
      !!blue_alola_v01_megamart_post_trial
    end
    def encounter_type
      return super unless BlueAlolaV01MegamartWild.map?
      blue_alola_v01_megamart_post_trial
    end
    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01MegamartWild.map?
      type==:Cave && blue_alola_v01_megamart_post_trial ? super : nil
    end
    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01MegamartWild.map?
      type==:Cave && blue_alola_v01_megamart_post_trial ? super : false
    end
    private
    def blue_alola_v01_megamart_post_trial
      pool=BlueAlolaV01MegamartWild.current
      if pool
        @step_chances[:Cave]=12
        @encounter_tables[:Cave]=pool.map(&:dup)
        return :Cave
      end
      @step_chances.delete(:Cave)
      @encounter_tables.delete(:Cave)
      nil
    end
  end
end
