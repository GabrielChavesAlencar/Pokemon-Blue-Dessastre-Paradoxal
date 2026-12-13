# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wilds"
module BlueAlolaV01PoniWildEncounters
  P=BlueAlolaV01PoniWilds
  PATH="Data/alola-primary-v01-poni-grass.csv"
  RATE=18
  SEAM=[[20,34],[20,35],[2,25],[3,25],[50,41],[49,41]].freeze
  class << self
    def install!
      weights=[]
      @table=File.readlines(PATH,chomp:true).map do |line|
        sp,form,wt,lo,hi=line.split(",")
        p=GameData::Species.get_species_form(sp.to_sym,Integer(form))
        raise "Poni USUM encounter form missing: #{sp}/#{form}" unless p && p.species==sp.to_sym && p.form==Integer(form)
        weights << Integer(wt)
        row=[Integer(wt),p.id,Integer(lo),Integer(hi)]
        raise "Poni Wilds level outside 41–44" unless row[2,2]==[41,44]
        row.freeze
      end.freeze
      raise "Poni Wilds weights do not total 100" unless weights==[20,30,10,20,20]
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
      true
    end
    def owns_map?
      $game_map && $game_map.map_id==6074 && [$game_map.width,$game_map.height]==[52,43]
    end
    def grass?(x,y)
      return false unless owns_map? && (1...51).cover?(x) && (1...42).cover?(y) && !SEAM.include?([x,y]) &&
        !$game_map.events.values.any? { |o| [o.x,o.y]==[x,y] }
      [0,1,2].map { |z| $game_map.data[x,y,z] }==[390,0,0] && $game_map.terrain_tag(x,y).land_wild_encounters
    end
    def table
      return nil unless @table && P.ready? && $game_player && !$PokemonGlobal.surfing &&
        !$game_temp.player_transferring && !$game_temp.in_menu && !$game_system.encounter_disabled &&
        !pbMapInterpreterRunning? && grass?($game_player.x,$game_player.y)
      @table
    end
  end
  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01PoniWildEncounters.owns_map?
      sync_poni_wilds
    end
    def encounter_type
      return super unless BlueAlolaV01PoniWildEncounters.owns_map?
      :Land if sync_poni_wilds
    end
    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01PoniWildEncounters.owns_map?
      return nil unless sync_poni_wilds && type==:Land
      super
    end
    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01PoniWildEncounters.owns_map?
      return false unless sync_poni_wilds && type==:Land
      super
    end
    private
    def sync_poni_wilds
      p=BlueAlolaV01PoniWildEncounters.table
      if p
        @step_chances[:Land]=BlueAlolaV01PoniWildEncounters::RATE
        @encounter_tables[:Land]=p.map(&:dup)
        true
      else
        @step_chances.delete(:Land)
        @encounter_tables.delete(:Land)
        false
      end
    end
  end
end
