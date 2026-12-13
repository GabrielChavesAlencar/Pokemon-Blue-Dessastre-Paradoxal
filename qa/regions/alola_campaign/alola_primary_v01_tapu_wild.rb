# frozen_string_literal: true
require_relative "alola_primary_v01_tapu_village"

module BlueAlolaV01TapuWild
  T=BlueAlolaV01TapuVillage
  COMMON=[[:PELIPPER,0,30],[:ABSOL,0,10],[:SNORUNT,0,20]].freeze
  VARIANT={"ULTRA_SUN"=>[:VULPIX,1,10],"ULTRA_MOON"=>[:SANDSHREW,1,10]}.freeze
  PERIOD={day:[:GUMSHOOS,0,30],night:[:RATICATE,1,30]}.freeze
  SOURCE=VARIANT.to_h do |edition,variant|
    [edition,PERIOD.transform_values { |p| [p,variant,*COMMON].freeze }.freeze]
  end.freeze
  class << self
    def install!
      @pool=SOURCE.transform_values do |edition|
        edition.transform_values do |rows|
          raise "Tapu Village encounter rate not 100" unless rows.sum(&:last)==100
          rows.map do |sp,form,w|
            f=GameData::Species.get_species_form(sp,form)
            raise "Tapu Village missing #{sp} / #{form}" unless f && f.species==sp && f.form==form
            [w,f.id,30,33].freeze
          end.freeze
        end.freeze
      end.freeze
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
    end
    def owns?; $game_map && $game_map.map_id==T::MAP; end
    def period; PBDayNight.isNight? ? :night : :day; end
    def grass?(m,x,y)
      (1..76).cover?(x) && (1..40).cover?(y) && [390,391].include?(m.data[x,y,0]) &&
        m.data[x,y,1]==0 && m.data[x,y,2]==0 && !m.events.values.any? { |e| e.x==x && e.y==y }
    end
    def current
      return nil unless @pool && owns? && T.ready? && $game_player && !$game_system.encounter_disabled &&
        !$game_temp.player_transferring && !$game_temp.in_menu && !pbMapInterpreterRunning?
      m=$game_map
      return nil unless [m.width,m.height]==[78,42] && grass?(m,$game_player.x,$game_player.y)
      @pool.fetch(T.edition).fetch(period)
    end
  end
  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01TapuWild.owns?
      !!blue_alola_v01_bind_tapu
    end
    def encounter_type
      return super unless BlueAlolaV01TapuWild.owns?
      blue_alola_v01_bind_tapu
    end
    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01TapuWild.owns?
      type==:Land && blue_alola_v01_bind_tapu ? super : nil
    end
    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01TapuWild.owns?
      type==:Land && blue_alola_v01_bind_tapu ? super : false
    end

    private

    def blue_alola_v01_bind_tapu
      pool=BlueAlolaV01TapuWild.current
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
