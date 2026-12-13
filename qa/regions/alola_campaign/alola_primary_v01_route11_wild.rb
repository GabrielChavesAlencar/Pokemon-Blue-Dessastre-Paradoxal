# frozen_string_literal: true
require_relative "alola_primary_v01_route11"

module BlueAlolaV01Route11Wild
  T=BlueAlolaV01Route11
  SOURCE={
    day:[[:PARASECT,10],[:LEDIAN,20],[:PANCHAM,20],[:TRUMBEAK,20],[:KOMALA,30]],
    night:[[:SHIINOTIC,10],[:ARIADOS,20],[:PANCHAM,20],[:TRUMBEAK,20],[:KOMALA,30]],
  }.freeze
  class << self
    def install!
      @pool=SOURCE.transform_values do |rows|
        raise "Route 11 encounter rate not 100" unless rows.sum(&:last)==100
        rows.map do |sp,w|
          raise "Route 11 missing #{sp}" unless GameData::Species.exists?(sp)
          [w,sp,26,29].freeze
        end.freeze
      end.freeze
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
    end
    def owns?; $game_map && $game_map.map_id==T::MAP; end
    def period; PBDayNight.isNight? ? :night : :day; end
    def grass?(m,x,y)
      (1..54).cover?(x) && (1..20).cover?(y) && [390,391].include?(m.data[x,y,0]) &&
        m.data[x,y,1]==0 && m.data[x,y,2]==0 && !m.events.values.any? { |e| e.x==x && e.y==y }
    end
    def current
      return nil unless @pool && owns? && T.ready? && $game_player && !$game_system.encounter_disabled &&
        !$game_temp.player_transferring && !$game_temp.in_menu && !pbMapInterpreterRunning?
      m=$game_map
      return nil unless [m.width,m.height]==[56,22] && grass?(m,$game_player.x,$game_player.y)
      @pool.fetch(period)
    end
  end
  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01Route11Wild.owns?
      !!blue_alola_v01_bind_ul11
    end
    def encounter_type
      return super unless BlueAlolaV01Route11Wild.owns?
      blue_alola_v01_bind_ul11
    end
    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01Route11Wild.owns?
      type==:Land && blue_alola_v01_bind_ul11 ? super : nil
    end
    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01Route11Wild.owns?
      type==:Land && blue_alola_v01_bind_ul11 ? super : false
    end

    private

    def blue_alola_v01_bind_ul11
      pool=BlueAlolaV01Route11Wild.current
      if pool
        @step_chances[:Land]=18
        @encounter_tables[:Land]=pool.map(&:dup)
        return :Land
      end
      @step_chances.delete(:Land)
      @encounter_tables.delete(:Land)
      nil
    end
  end
end
